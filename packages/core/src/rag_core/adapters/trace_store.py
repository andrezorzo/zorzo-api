"""The stored trace of a finished request (LLD "3. Cross-cutting implementation concepts", "Transactions")."""

import json
from dataclasses import asdict

import structlog
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection

from rag_core.adapters.answer_cache import insert_entry
from rag_core.adapters.postgres import Database
from rag_core.ports import CacheEntry, StoredTrace

log = structlog.get_logger()

INSERT_TRACE = text("""
INSERT INTO public_traces (id, expires_at, outcome, intent, lang, corpus_version, model_config_version,
                           latency_ms, cost_usd, public_ok, payload, session_hash)
VALUES (:id, :expires_at, :outcome, :intent, :lang, :corpus_version, :model_config_version,
        :latency_ms, :cost_usd, :public_ok, CAST(:payload AS jsonb), :session_hash)
""")
INSERT_SPAN = text("""
INSERT INTO trace_spans (trace_id, step, started_at, latency_ms, model, provider, fallback_reason,
                         tokens_in, tokens_out, cost_usd, tool, argument, status, cache_hit, fetched_at)
VALUES (:trace_id, :step, :started_at, :latency_ms, :model, :provider, :fallback_reason,
        :tokens_in, :tokens_out, :cost_usd, :tool, :argument, :status, :cache_hit, :fetched_at)
""")
INSERT_QUESTION = text("""
INSERT INTO questions_log (trace_id, question_scrubbed, intent, outcome)
VALUES (:trace_id, :question_scrubbed, :intent, :outcome)
""")


class PostgresTraceStore:
    def __init__(self, db: Database) -> None:
        self.db = db

    async def write(self, trace: StoredTrace) -> None:
        """The trace, its spans, its answer cache entry and its questions-log row in one transaction: all or
        none, except the entry, which is dropped alone when it fails (LLD "6.9 Answer cache": a write that
        fails is a miss). A failing database raises `StoreUnavailableError`."""
        facts = trace.facts
        trace_id = str(facts.trace_id)
        async with self.db.short_transaction() as conn:
            await conn.execute(
                INSERT_TRACE,
                {
                    "id": trace_id,
                    "expires_at": trace.expires_at,
                    "outcome": trace.outcome,
                    "intent": facts.intent,
                    "lang": facts.lang,
                    "corpus_version": facts.corpus_version,
                    "model_config_version": facts.model_config_version,
                    "latency_ms": trace.latency_ms,
                    "cost_usd": trace.cost_usd,
                    "public_ok": facts.shown_in_public,
                    "payload": json.dumps(trace.payload, ensure_ascii=False),
                    "session_hash": facts.session_hash,
                },
            )
            if trace.spans:
                await conn.execute(
                    INSERT_SPAN, [{**asdict(span), "trace_id": trace_id} for span in trace.spans]
                )
            if trace.cache is not None:
                await self._cache_entry(conn, trace.cache, trace_id)
            # Last: the row the log keeps after the trace expires, so its failure leaves nothing behind.
            await conn.execute(
                INSERT_QUESTION,
                {
                    "trace_id": trace_id,
                    "question_scrubbed": facts.question,
                    "intent": facts.intent,
                    "outcome": trace.outcome,
                },
            )

    @staticmethod
    async def _cache_entry(conn: AsyncConnection, entry: CacheEntry, trace_id: str) -> None:
        """The answer cache entry, pointing at the trace row just inserted, inside a savepoint: its failure
        rolls back the savepoint only and is logged by type, since its text may quote the question."""
        try:
            async with conn.begin_nested():
                await insert_entry(conn, entry, trace_id)
        except Exception as exc:
            log.warning("cache_write_failed", error=type(exc).__name__)
