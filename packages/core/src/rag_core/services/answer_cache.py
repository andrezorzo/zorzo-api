"""The answer cache's rules (ADR 0014, LLD "6.9 Answer cache"): what is looked up, what a hit replays and
what is stored. The statements are the adapter's.

The cache never fails a question: a lookup that raises or runs out of time is a miss, and a write that
fails (in the trace store) is dropped; each is logged at `warning` with the error type only, never the
question.
"""

import asyncio
from collections.abc import Callable, Collection, Sequence
from dataclasses import dataclass
from typing import Protocol
from uuid import UUID

import structlog
from pydantic import TypeAdapter, ValidationError

from rag_core.events import Claim, ContactOption, Done, Usage
from rag_core.limits import Limits
from rag_core.ports import AnswerCache, CacheEntry, Embedder, TraceSink
from rag_core.services.redact import Redactor

log = structlog.get_logger()

STORED_CLAIMS = TypeAdapter(list[Claim])  # the one check of a stored row's claims, whatever the adapter read


@dataclass(frozen=True)
class Lookup:
    """What a lookup found: the stored claims on a hit, or the question's vector (kept for the row a miss
    may store) on a miss. Both are None when the embedding itself failed."""

    claims: list[Claim] | None = None
    vector: list[float] | None = None
    # The served row's `trace_id`, with `claims` only: the trace the hit reused (None when the row had none).
    reused_from: UUID | None = None


@dataclass(frozen=True)
class CacheHit:
    """What a degraded-mode hit sent: the stored claims, and the trace they were first sent in."""

    claims: list[Claim]
    reused_from: UUID | None


class AnswerCacheService:
    def __init__(
        self,
        store: AnswerCache,
        embedder: Embedder,
        limits: Limits,
        model_config_version: str,
        languages: Collection[str],
        redactor: Redactor,
    ) -> None:
        self.store = store
        self.embedder = embedder
        self.limits = limits
        self.model_config_version = model_config_version
        self.languages = frozenset(languages)
        self._redactor = redactor

    def skips(self, question: str, lang: str | None) -> bool:
        """Whether the question is neither looked up nor stored: a language the domain doesn't declare (its
        answer carries the note naming the site's languages), or personal data in the question as the trace
        redactor reads it (after hidden characters, NFKC and the entity layers; a text that still decodes
        counts), so every stored question has nothing to scrub. The language is checked first: a question
        in an undeclared language is never scanned."""
        return lang not in self.languages or self._redactor.personal_data(question)

    async def lookup(
        self,
        question: str,
        lang: str,
        corpus_version: int,
        deadline_at: float,
        publishable: Callable[[Sequence[Claim]], bool],
    ) -> Lookup:
        """The nearest stored answer to `question`; a miss on any failure or when `deadline_at` passes. A
        stored answer that no longer reads as claims, or that `publishable` refuses (the checks every
        published claim passes), is a miss and is deleted, so it can't shadow the row stored after it."""
        vector: list[float] | None = None
        claims: list[Claim] | None = None
        reused_from: UUID | None = None
        try:
            async with asyncio.timeout_at(deadline_at):
                [vector] = await self.embedder.embed([question])
                found = await self.store.lookup(
                    vector, lang, corpus_version, self.model_config_version, self.limits.cache_similarity
                )
                if found is not None:
                    claims = _read(found.claims)
                    if claims is None or not publishable(claims):
                        claims = None
                        await self._discard(found.id)
                    else:
                        reused_from = found.trace_id
        except Exception as exc:  # a cache that fails is a miss, never an error for the visitor
            log.warning("cache_lookup_failed", error=type(exc).__name__)
            return Lookup(vector=vector)
        return Lookup(claims=claims, vector=vector, reused_from=reused_from)

    async def _discard(self, entry_id: int) -> None:
        try:
            await self.store.delete(entry_id)
        except Exception as exc:  # best effort: the row stays until it expires
            log.warning("cache_delete_failed", error=type(exc).__name__)

    def entry(
        self, question: str, lang: str, corpus_version: int, vector: list[float], claims: Sequence[Claim]
    ) -> CacheEntry:
        """The verified answer as a row to store. The trace store writes it in the trace's transaction, so
        the write never holds the answer (LLD "6.9 Answer cache")."""
        return CacheEntry(
            question=question,
            lang=lang,
            corpus_version=corpus_version,
            model_config_version=self.model_config_version,
            claims=[claim.model_dump(mode="json") for claim in claims],
            vector=vector,
            ttl_s=self.limits.cache_ttl,
        )


class AnswerCaching(Protocol):
    """What the agent's steps use of the answer cache: `AnswerCacheService`, or `DisabledAnswerCache`."""

    def skips(self, question: str, lang: str | None) -> bool: ...

    async def lookup(
        self,
        question: str,
        lang: str,
        corpus_version: int,
        deadline_at: float,
        publishable: Callable[[Sequence[Claim]], bool],
    ) -> Lookup: ...

    def entry(
        self, question: str, lang: str, corpus_version: int, vector: list[float], claims: Sequence[Claim]
    ) -> CacheEntry | None: ...


class DisabledAnswerCache:
    """No answer cache, for an eval run (LLD "6.12 Eval run"): every question is skipped, so nothing is
    embedded, looked up or stored."""

    def skips(self, question: str, lang: str | None) -> bool:
        return True

    async def lookup(
        self,
        question: str,
        lang: str,
        corpus_version: int,
        deadline_at: float,
        publishable: Callable[[Sequence[Claim]], bool],
    ) -> Lookup:
        return Lookup()

    def entry(
        self, question: str, lang: str, corpus_version: int, vector: list[float], claims: Sequence[Claim]
    ) -> CacheEntry | None:
        return None


def end_with_hit(
    sink: TraceSink,
    claims: Sequence[Claim],
    usage: Usage,
    trace_id: UUID,
    contact: Sequence[ContactOption],
) -> None:
    """The end of a cache hit, for every path that serves one: the stored claims as they were first sent
    (the lookup already held them to the publish checks), `usage`, then `done` as a cached answer."""
    for claim in claims:
        sink.record(claim)
    sink.record(usage)
    sink.record(
        Done(trace_id=trace_id, outcome="answered", cached=True, suggestion=None, contact=list(contact))
    )


def _read(stored: object) -> list[Claim] | None:
    """The stored claims validated as the stream's `Claim` events, in order; None (a miss) when there are
    none, they aren't a list, or one no longer reads as a claim (a later change to the event)."""
    try:
        claims = STORED_CLAIMS.validate_python(stored)
    except ValidationError:
        return None
    return claims or None
