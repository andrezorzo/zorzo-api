"""F01-T10 AC2 (integration): the end of a request writes the trace, its spans and its questions-log row in
one transaction, against a real database."""

from collections.abc import AsyncIterator
from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import uuid4

import psycopg
import pytest
from rag_core.adapters.postgres import Database
from rag_core.adapters.trace_store import PostgresTraceStore
from rag_core.ports import CacheEntry, SpanRow, StoredTrace, StoreUnavailableError, TraceFacts
from structlog.testing import capture_logs

from tests.conftest import count_rows, reset_tables

NOW = datetime(2026, 11, 27, 12, 0, tzinfo=UTC)


def a_trace(**changes: Any) -> StoredTrace:
    spans = [
        SpanRow("route", NOW, 120, "test/route:free", "openrouter", "rate_limited", 100, 20, 0.0),
        SpanRow("retrieve", NOW, 35, None, None, None, None, None, 0.0),
    ]
    facts = TraceFacts(
        trace_id=uuid4(),
        question=changes.pop("question", "Which AWS services?"),
        intent="about_andre",
        lang="en",
        public_ok=True,
        corpus_version=1,
        model_config_version="abc",
        retention=timedelta(days=30),
    )
    values: dict[str, Any] = {
        "facts": facts,
        "outcome": "answered",
        "latency_ms": 900,
        "cost_usd": 0.000321,
        "expires_at": NOW + timedelta(days=30),
        "payload": {"question": "Which AWS services?", "events": [], "cut": [], "done": {"cached": False}},
        "spans": spans,
    }
    return StoredTrace(**{**values, **changes})


@pytest.fixture
async def store(database_url: str) -> AsyncIterator[PostgresTraceStore]:
    reset_tables(database_url, "questions_log", "public_traces")
    db = Database(database_url)
    yield PostgresTraceStore(db)
    await db.close()


def rows(url: str) -> tuple[int, int, int]:
    with psycopg.connect(url) as conn:
        return (
            count_rows(conn, "public_traces"),
            count_rows(conn, "trace_spans"),
            count_rows(conn, "questions_log"),
        )


async def test_a_trace_is_written_in_one_transaction(store: PostgresTraceStore, database_url: str) -> None:
    trace = a_trace()
    await store.write(trace)
    assert rows(database_url) == (1, 2, 1)
    with psycopg.connect(database_url) as conn:
        stored = conn.execute(
            "SELECT t.outcome, t.public_ok, t.expires_at, t.payload, l.question_scrubbed, l.outcome "
            "FROM public_traces t JOIN questions_log l ON l.trace_id = t.id WHERE t.id = %s",
            (str(trace.facts.trace_id),),
        ).fetchone()
        steps = conn.execute(
            "SELECT step, fallback_reason FROM trace_spans WHERE trace_id = %s ORDER BY id",
            (str(trace.facts.trace_id),),
        ).fetchall()
    assert stored == ("answered", True, trace.expires_at, trace.payload, "Which AWS services?", "answered")
    assert steps == [("route", "rate_limited"), ("retrieve", None)]


async def test_a_row_the_database_refuses_leaves_nothing(
    store: PostgresTraceStore, database_url: str
) -> None:
    # A NUL can't be stored in a text column: the questions-log row, written last, is refused.
    with pytest.raises(StoreUnavailableError):
        await store.write(a_trace(question="Which\x00 AWS services?"))
    assert rows(database_url) == (0, 0, 0)


async def test_a_refused_trace_leaves_no_question_row(store: PostgresTraceStore, database_url: str) -> None:
    with pytest.raises(StoreUnavailableError):
        await store.write(a_trace(outcome="other"))  # the outcome check
    assert rows(database_url) == (0, 0, 0)


async def test_a_tool_span_is_written_with_its_call(store: PostgresTraceStore, database_url: str) -> None:
    """F04-T01 AC5: the tool span's five columns reach `trace_spans`."""
    tool = SpanRow("tool", NOW, 8, None, None, None, None, None, 0.0, "get_document", "faq-en", "ok", True)
    trace = a_trace(spans=[tool])
    await store.write(trace)
    with psycopg.connect(database_url) as conn:
        stored = conn.execute(
            "SELECT step, tool, argument, status, cache_hit, fetched_at FROM trace_spans WHERE trace_id = %s",
            (str(trace.facts.trace_id),),
        ).fetchall()
    assert stored == [("tool", "get_document", "faq-en", "ok", True, None)]


# -- F02-T52 AC2: the answer cache entry is written with its trace ------------------------------------------

CACHE_TTL_S = 3600.0
EMBEDDING_DIM = 1024  # `answer_cache.embedding`


@pytest.fixture
async def cached_store(corpus_database: str) -> AsyncIterator[PostgresTraceStore]:
    reset_tables(corpus_database, "questions_log", "public_traces", "answer_cache")
    db = Database(corpus_database)
    yield PostgresTraceStore(db)
    await db.close()
    reset_tables(corpus_database, "questions_log", "public_traces", "answer_cache")


def an_entry(url: str, **changes: Any) -> CacheEntry:
    with psycopg.connect(url) as conn:
        version = conn.execute("SELECT version FROM corpus_versions WHERE status = 'active'").fetchone()
    assert version is not None
    values: dict[str, Any] = {
        "question": "Which AWS services?",
        "lang": "en",
        "corpus_version": version[0],
        "model_config_version": "abc",
        "claims": [{"i": 0, "text": "He used EC2.", "sources": [1], "verdict": "supported"}],
        "vector": [0.5] + [0.0] * (EMBEDDING_DIM - 1),
        "ttl_s": CACHE_TTL_S,
    }
    return CacheEntry(**{**values, **changes})


def cache_rows(url: str) -> list[tuple[Any, ...]]:
    with psycopg.connect(url) as conn:
        return conn.execute("SELECT trace_id, question_scrubbed FROM answer_cache").fetchall()


async def test_the_cache_entry_is_written_with_its_trace_id_in_the_trace_transaction(
    cached_store: PostgresTraceStore, corpus_database: str
) -> None:
    trace = a_trace(cache=an_entry(corpus_database))
    await cached_store.write(trace)
    assert cache_rows(corpus_database) == [(trace.facts.trace_id, "Which AWS services?")]
    assert rows(corpus_database) == (1, 2, 1)
    with psycopg.connect(corpus_database) as conn:
        ttl = conn.execute("SELECT extract(epoch FROM expires_at - created_at) FROM answer_cache").fetchone()
    assert ttl is not None and float(ttl[0]) == pytest.approx(CACHE_TTL_S, abs=1)


async def test_a_failing_cache_entry_is_rolled_back_alone_and_the_trace_commits(
    cached_store: PostgresTraceStore, corpus_database: str
) -> None:
    # A NUL can't be stored in a text column: the entry's INSERT is refused inside its savepoint.
    trace = a_trace(cache=an_entry(corpus_database, question="Which\x00 AWS services?"))
    with capture_logs() as logs:
        await cached_store.write(trace)
    assert cache_rows(corpus_database) == []
    assert rows(corpus_database) == (1, 2, 1)  # the trace, its spans and the questions-log row commit
    failed = [line for line in logs if line["event"] == "cache_write_failed"]
    assert len(failed) == 1 and failed[0]["log_level"] == "warning"
    assert set(failed[0]) == {"event", "log_level", "error"} and "AWS" not in str(failed[0])


async def test_a_trace_that_fails_writes_no_cache_entry(
    cached_store: PostgresTraceStore, corpus_database: str
) -> None:
    trace = a_trace(question="Which\x00 AWS services?", cache=an_entry(corpus_database))  # last row refused
    with pytest.raises(StoreUnavailableError):
        await cached_store.write(trace)
    assert cache_rows(corpus_database) == []
    assert rows(corpus_database) == (0, 0, 0)
