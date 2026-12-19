"""F01-T09 AC1 (integration): the Postgres answer cache's lookup and write against a real database."""

from collections.abc import AsyncIterator
from datetime import timedelta
from pathlib import Path
from typing import Any, cast

import psycopg
import pytest
from rag_core.adapters.answer_cache import PgAnswerCache, insert_entry
from rag_core.adapters.fake_embedder import HashEmbedder
from rag_core.adapters.postgres import Database
from rag_core.limits import load_limits
from rag_core.ports import AnswerCache, CacheEntry
from rag_core.services.answer_cache import AnswerCacheService, DisabledAnswerCache
from rag_core.services.redact import Redactor
from structlog.testing import capture_logs

from tests.conftest import reset_tables

CLAIMS: list[dict[str, Any]] = [{"i": 0, "text": "He used EC2.", "sources": [1], "verdict": "supported"}]
SIMILARITY = 0.95
LIMITS = Path(__file__).parents[2] / "config" / "limits.yaml"
TTL_S = 3600.0
VERSION = "cfg-1"
QUESTION = "Which AWS services has he used"
ALLOWED_ADDRESS = "andre_zorzo@yahoo.com"  # the zorzo domain's `pii_allowlist`
SECRET = "sk-or-v1-0123456789abcdef0123456789abcdef"  # a secret value the app holds


@pytest.fixture
async def cache(corpus_database: str) -> AsyncIterator[PgAnswerCache]:
    reset_tables(corpus_database, "answer_cache")
    db = Database(corpus_database)
    yield PgAnswerCache(db)
    await db.close()
    reset_tables(corpus_database, "answer_cache")


def active_version(url: str) -> int:
    with psycopg.connect(url) as conn:
        row = conn.execute("SELECT version FROM corpus_versions WHERE status = 'active'").fetchone()
    assert row is not None
    return int(row[0])


async def vector_of(text: str) -> list[float]:
    return (await HashEmbedder().embed([text]))[0]


async def entry(url: str, question: str = QUESTION, **changes: Any) -> CacheEntry:
    values: dict[str, Any] = {
        "question": question,
        "lang": "en",
        "corpus_version": active_version(url),
        "model_config_version": VERSION,
        "claims": CLAIMS,
        "vector": await vector_of(question),
        "ttl_s": TTL_S,
    }
    return CacheEntry(**{**values, **changes})


async def store_entry(cache: PgAnswerCache, entry: CacheEntry, trace_id: str | None = None) -> None:
    """Seeds a row as the trace store writes it: in a transaction of its own."""
    async with cache.db.short_transaction() as conn:
        await insert_entry(conn, entry, trace_id)


async def lookup(cache: PgAnswerCache, url: str, question: str = QUESTION, **changes: Any) -> Any:
    values: dict[str, Any] = {
        "lang": "en",
        "corpus_version": active_version(url),
        "model_config_version": VERSION,
    }
    values.update(changes)
    return await cache.lookup(
        await vector_of(question),
        values["lang"],
        values["corpus_version"],
        values["model_config_version"],
        SIMILARITY,
    )


def cache_service(store: AnswerCache) -> AnswerCacheService:
    """The service over `store`, in English, with the repository's limits and no allowlist."""
    return AnswerCacheService(store, HashEmbedder(), load_limits(LIMITS), VERSION, ["en"], Redactor())


def hits(url: str) -> list[int]:
    with psycopg.connect(url) as conn:
        return [r[0] for r in conn.execute("SELECT hits FROM answer_cache ORDER BY id").fetchall()]


async def test_a_hit_needs_the_same_language_and_versions(cache: PgAnswerCache, corpus_database: str) -> None:
    await store_entry(cache, await entry(corpus_database))
    found = await lookup(cache, corpus_database)
    assert found is not None and found.claims == CLAIMS and found.similarity >= SIMILARITY
    # Each of the three differs alone from the stored row, and none matches.
    assert await lookup(cache, corpus_database, lang="pt") is None
    assert await lookup(cache, corpus_database, model_config_version="cfg-2") is None
    assert await lookup(cache, corpus_database, corpus_version=active_version(corpus_database) + 1) is None


async def test_a_similar_enough_question_hits_and_a_farther_one_misses(
    cache: PgAnswerCache, corpus_database: str
) -> None:
    await store_entry(cache, await entry(corpus_database))
    assert await lookup(cache, corpus_database, "which AWS services has he used?") is not None
    assert await lookup(cache, corpus_database, QUESTION + " in production") is None


async def test_an_expired_entry_never_matches(cache: PgAnswerCache, corpus_database: str) -> None:
    await store_entry(cache, await entry(corpus_database))
    with psycopg.connect(corpus_database) as conn:
        conn.execute("UPDATE answer_cache SET expires_at = now() - interval '1 second'")
    assert await lookup(cache, corpus_database) is None
    assert hits(corpus_database) == [0]


async def test_the_nearest_entry_wins_and_counts_the_hit(cache: PgAnswerCache, corpus_database: str) -> None:
    nearer = "Which AWS services has he used"
    farther = "Which AWS services has he used before"  # similar enough to match too
    await store_entry(
        cache, await entry(corpus_database, farther, claims=[{**CLAIMS[0], "text": "Farther."}])
    )
    await store_entry(cache, await entry(corpus_database, nearer, claims=[{**CLAIMS[0], "text": "Nearer."}]))
    found = await cache.lookup(await vector_of(nearer), "en", active_version(corpus_database), VERSION, 0.5)
    assert found is not None and found.claims == [{**CLAIMS[0], "text": "Nearer."}]
    assert hits(corpus_database) == [0, 1]  # only the nearest counts it


async def test_a_stored_row_has_what_the_writer_sets(cache: PgAnswerCache, corpus_database: str) -> None:
    await store_entry(cache, await entry(corpus_database))
    with psycopg.connect(corpus_database) as conn:
        row = conn.execute(
            "SELECT question_scrubbed, lang, model_config_version, answer, expires_at - created_at, "
            "trace_id, hits FROM answer_cache"
        ).fetchone()
    assert row is not None
    assert row[:4] == (QUESTION, "en", VERSION, {"claims": CLAIMS})
    assert row[4] == timedelta(seconds=TTL_S) and row[5] is None and row[6] == 0


async def test_a_row_the_service_refuses_is_deleted_and_never_shadows_a_new_one(
    cache: PgAnswerCache, corpus_database: str
) -> None:
    service = cache_service(cache)
    version = active_version(corpus_database)
    # An unreadable row (a claim without its `verdict`), then a good one for the same question.
    await store_entry(cache, await entry(corpus_database, claims=[{"i": 0, "text": "x", "sources": []}]))
    found = await service.lookup(QUESTION, "en", version, 1e12, lambda _: True)
    assert found.claims is None and found.vector is not None
    assert hits(corpus_database) == []  # deleted: it never counts as a hit
    await store_entry(cache, await entry(corpus_database))
    found = await service.lookup(QUESTION, "en", version, 1e12, lambda _: False)  # refused by the checks
    assert found.claims is None and hits(corpus_database) == []
    await store_entry(cache, await entry(corpus_database))
    found = await service.lookup(QUESTION, "en", version, 1e12, lambda _: True)
    assert found.claims is not None and hits(corpus_database) == [1]


@pytest.mark.parametrize(
    "answer",
    ['{"claims": {"i": 0, "text": "x", "sources": [], "verdict": "supported"}}', '{"claims": "x"}', "[1]"],
    ids=["claims-an-object", "claims-a-string", "answer-a-list"],
)
async def test_a_row_whose_claims_are_not_a_list_is_a_miss_and_deleted(
    cache: PgAnswerCache, corpus_database: str, answer: str
) -> None:
    service = cache_service(cache)
    await store_entry(cache, await entry(corpus_database))
    with psycopg.connect(corpus_database) as conn:
        conn.execute("UPDATE answer_cache SET answer = CAST(%s AS jsonb)", (answer,))
    with capture_logs() as logs:
        found = await service.lookup(QUESTION, "en", active_version(corpus_database), 1e12, lambda _: True)
    assert found.claims is None and found.vector is not None
    assert hits(corpus_database) == [] and logs == []  # deleted, and a quiet miss, as an unreadable claim is


class FailingDelete(PgAnswerCache):
    async def delete(self, entry_id: int) -> None:
        raise OSError("connection lost while deleting row with question text")


async def test_a_failing_delete_of_a_refused_row_is_logged_and_the_lookup_misses(
    corpus_database: str, cache: PgAnswerCache
) -> None:
    failing = FailingDelete(cache.db)
    service = cache_service(failing)
    await store_entry(cache, await entry(corpus_database))
    with capture_logs() as logs:
        found = await service.lookup(QUESTION, "en", active_version(corpus_database), 1e12, lambda _: False)
    assert found.claims is None and found.vector is not None  # a miss that keeps the vector, nothing raised
    assert logs == [{"event": "cache_delete_failed", "log_level": "warning", "error": "OSError"}]
    assert len(hits(corpus_database)) == 1  # the row stays until a later lookup deletes it, or it expires


async def test_a_disabled_cache_looks_nothing_up_and_stores_nothing() -> None:
    """F01-T11: an eval run's cache, injected whole: no embedding, no lookup, no write."""
    cache = DisabledAnswerCache()
    assert cache.skips(QUESTION, "en") is True
    found = await cache.lookup(QUESTION, "en", 1, deadline_at=float("inf"), publishable=lambda _: True)
    assert (found.claims, found.vector) == (None, None)
    assert cache.entry(QUESTION, "en", 1, [0.1], []) is None


@pytest.mark.parametrize(
    ("question", "skipped"),
    [
        # Personal data the raw text hides and the redactor finds after decoding (F02-T50).
        ("Has joao&amp;#64;gmail.com used AWS?", True),  # two entity layers
        ("Has joao\N{FULLWIDTH COMMERCIAL AT}gmail.com used AWS?", True),  # fullwidth, read in NFKC
        ("Has joao@gm\N{SOFT HYPHEN}ail.com used AWS?", True),  # a hidden character
        ("Is cpf 529&amp;#46;982.247-25 his?", True),
        ("Write to joao &amp;amp;amp;amp;#64; gmail", True),  # still decoding after the last layer
        # Found by both readings.
        ("Has joao@gmail.com used AWS?", True),
        ("Has joao&#64;gmail.com used AWS?", True),
        # Cached: no personal data, only the allowlisted address, or a secret-shaped token alone.
        (QUESTION, False),
        (f"Is {ALLOWED_ADDRESS} his address?", False),
        ("Is andre_zorzo&amp;#64;yahoo.com his address?", False),
        ("Is ANDRE_ZORZO@yahoo.com his address?", False),
        (f"What is {SECRET}?", False),
    ],
)
def test_the_skip_reads_personal_data_as_the_redactor_does(question: str, skipped: bool) -> None:
    """F02-T50 AC3: a question whose personal data shows only after decoding is skipped; one with no personal
    data, or only allowlisted data, is not."""
    service = AnswerCacheService(
        cast(AnswerCache, None),  # no database: `skips` reads only the text
        HashEmbedder(),
        load_limits(LIMITS),
        VERSION,
        ["en"],
        redactor=Redactor([ALLOWED_ADDRESS], [SECRET]),
    )
    assert service.skips(question, "en") is skipped
