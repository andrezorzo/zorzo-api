"""Corpus tables in Postgres (ADR 0001, ADR 0013): the hybrid search and the ingest writes.

Vectors travel as pgvector's text form (`[1,2,3]`) with explicit casts, so no driver adapter is needed.
"""

from collections.abc import AsyncIterator, Collection, Iterable, Mapping, Sequence
from contextlib import asynccontextmanager
from types import MappingProxyType

import structlog
from pgvector import Vector
from sqlalchemy import TextClause, text
from sqlalchemy.exc import ProgrammingError

from rag_core.adapters.factory import ConfigError
from rag_core.adapters.postgres import Database, store_errors
from rag_core.ports import (
    ActiveCorpus,
    ChunkRow,
    DocumentInfo,
    DocumentRow,
    Fingerprints,
    LinkedRun,
    PublishedChunk,
    SearchHit,
)

log = structlog.get_logger()

INGEST_LOCK_KEY = 0x7A6F727A6F  # one ingest run at a time (LLD "Concurrency and idempotency")

HYBRID_SEARCH = """
WITH vec AS (
    SELECT c.id, row_number() OVER (ORDER BY c.embedding <=> CAST(:vector AS vector)) AS rank,
        1 - (c.embedding <=> CAST(:vector AS vector)) AS similarity
    FROM chunks c JOIN documents d ON d.id = c.document_id
    -- Nearest neighbours always exist; below the floor they aren't a match (LLD "Values and configuration").
    WHERE c.corpus_version = :version AND 1 - (c.embedding <=> CAST(:vector AS vector)) >= :min_similarity
        AND (CAST(:kinds AS text[]) IS NULL OR d.kind = ANY(CAST(:kinds AS text[])))
    ORDER BY c.embedding <=> CAST(:vector AS vector)
    LIMIT :k
), query AS (
    -- Any term of the question matches (OR), ranked by how many and how close; the question's language
    -- isn't known here, so every configuration of the domain is searched.
    SELECT {QUERY} AS q
), fts AS (
    -- No vector term here: a passage only full text found has no similarity.
    SELECT c.id, row_number() OVER (ORDER BY ts_rank_cd(c.tsv, query.q) DESC, c.id) AS rank,
        CAST(NULL AS double precision) AS similarity
    FROM chunks c JOIN documents d ON d.id = c.document_id, query
    WHERE c.corpus_version = :version AND c.tsv @@ query.q
        AND (CAST(:kinds AS text[]) IS NULL OR d.kind = ANY(CAST(:kinds AS text[])))
    ORDER BY ts_rank_cd(c.tsv, query.q) DESC, c.id
    LIMIT :k
), fused AS (
    SELECT id, sum(1.0 / (:rrf_k + rank)) AS score, max(similarity) AS similarity  -- max ignores the NULL
    FROM (SELECT * FROM vec UNION ALL SELECT * FROM fts) ranked
    GROUP BY id
), hit_docs AS (
    -- A mirrored document's `doc_key` is `<base>-<lang>`, with `<lang>` its own language (LLD "6.3 Agent
    -- run", "Mirrored documents"); any other `doc_key` has no base, so no twin.
    SELECT d.id, d.lang, max(f.score) AS best,
        CASE WHEN length(d.doc_key) > length(d.lang) + 1
                AND right(d.doc_key, length(d.lang) + 1) = '-' || d.lang
            THEN left(d.doc_key, length(d.doc_key) - length(d.lang) - 1) END AS base
    FROM fused f JOIN chunks c ON c.id = f.id JOIN documents d ON d.id = c.document_id
    GROUP BY d.id
), kept AS (
    -- One document per base: the question's language when it has a hit, otherwise the best hit.
    SELECT id FROM (
        SELECT id, base, row_number() OVER (
            PARTITION BY base
            ORDER BY coalesce(lang = CAST(:lang AS text), false) DESC, best DESC, id
        ) AS place
        FROM hit_docs
    ) ranked_docs
    WHERE base IS NULL OR place = 1
)
SELECT c.id, d.title, c.content, f.score, d.authority, f.similarity
FROM fused f
JOIN chunks c ON c.id = f.id
JOIN documents d ON d.id = c.document_id
WHERE d.id IN (SELECT id FROM kept)
ORDER BY f.score DESC, c.id
"""


DOCUMENTS = text(
    "SELECT doc_key, title, kind, lang, status, source_url FROM documents WHERE corpus_version = :v "
    "ORDER BY doc_key"
)
DOCUMENT_CHUNKS = text("""
SELECT c.id, d.title, c.content, d.authority
FROM chunks c JOIN documents d ON d.id = c.document_id
WHERE c.corpus_version = :v AND d.doc_key = :doc_key
ORDER BY c.id
""")


def _or_query(configs: Iterable[str]) -> tuple[str, dict[str, str]]:
    """The question's terms OR-ed in every configuration, as SQL with one bound parameter per configuration
    (never a name in the SQL text), and those parameters."""
    params = {f"config_{n}": config for n, config in enumerate(dict.fromkeys(configs))}
    sql = "\n        || ".join(
        f"replace(plainto_tsquery(CAST(:{name} AS regconfig), :text)::text, '&', '|')::tsquery"
        for name in params
    )
    return sql, params


class TextSearchConfigError(ConfigError):
    """A text search configuration the domain names is missing from Postgres."""


async def check_text_search(db: Database, configs: Collection[str]) -> None:
    """Raises `TextSearchConfigError` naming each configuration Postgres doesn't have. Each name goes
    through the queries' own `CAST(… AS regconfig)` (case folding, schema, `search_path`), in a savepoint."""
    missing = []
    async with db.engine.begin() as conn:
        for name in sorted(set(configs)):
            try:
                async with conn.begin_nested():
                    await conn.execute(text("SELECT CAST(:name AS regconfig)"), {"name": name})
            except ProgrammingError:  # an unknown name; a lost connection still raises as itself
                missing.append(name)
    if missing:
        raise TextSearchConfigError(f"Postgres has no text search configuration {missing}")


def to_vector(values: list[float]) -> str:
    return str(Vector(values).to_text())


def from_vector(text_value: str) -> list[float]:
    return [float(v) for v in Vector.from_text(text_value).to_list()]


class PgVectorStore:
    """Read side, used by the API."""

    def __init__(
        self, db: Database, rrf_k: int, min_similarity: float, text_search: Mapping[str, str]
    ) -> None:
        """`text_search`: the domain's languages, each with its Postgres text search configuration."""
        self.db = db
        self.rrf_k = rrf_k
        self.min_similarity = min_similarity
        query, self._configs = _or_query(text_search.values())
        self._search = text(HYBRID_SEARCH.replace("{QUERY}", query))

    async def active_corpus(self) -> ActiveCorpus | None:
        async with self.db.engine.connect() as conn:
            row = (
                await conn.execute(
                    text("SELECT version, embed_model_tag FROM corpus_versions WHERE status = 'active'")
                )
            ).first()
        return ActiveCorpus(row.version, row.embed_model_tag) if row else None

    async def search(
        self,
        vector: list[float],
        text_query: str,
        k: int,
        version: int,
        kinds: Sequence[str] | None = None,
        lang: str | None = None,
    ) -> list[SearchHit]:
        async with self.db.engine.begin() as conn:
            # Keep scanning the HNSW graph until enough rows pass the version filter (pgvector 0.8).
            await conn.execute(text("SET LOCAL hnsw.iterative_scan = relaxed_order"))
            rows = await conn.execute(
                self._search,
                {
                    **self._configs,
                    "vector": to_vector(vector),
                    "text": text_query,
                    "k": k,
                    "version": version,
                    "rrf_k": self.rrf_k,
                    "min_similarity": self.min_similarity,
                    "kinds": list(kinds) if kinds is not None else None,
                    "lang": lang,
                },
            )
            return [
                SearchHit(
                    r.id,
                    r.title,
                    r.content,
                    float(r.score),
                    r.authority,
                    None if r.similarity is None else float(r.similarity),
                )
                for r in rows
            ]

    async def documents(self, version: int) -> list[DocumentInfo]:
        async with store_errors(), self.db.engine.connect() as conn:
            rows = await conn.execute(DOCUMENTS, {"v": version})
            return [DocumentInfo(r.doc_key, r.title, r.kind, r.lang, r.status, r.source_url) for r in rows]

    async def document_chunks(self, version: int, doc_key: str) -> list[SearchHit]:
        async with store_errors(), self.db.engine.connect() as conn:
            rows = await conn.execute(DOCUMENT_CHUNKS, {"v": version, "doc_key": doc_key})
            return [SearchHit(r.id, r.title, r.content, 0.0, r.authority) for r in rows]


# A candidate's stored runs are its full and short runs (LLD "6.12 Eval run"; nightly runs are of the active
# version), so a later row of the same version is a newer pre-release run of either kind, which overrides it.
_RUN_COLUMNS = """
    r.id, r.corpus_version, r.passed, r.judge_model, r.model_config_version, r.dataset, r.app_env,
    r.metrics -> 'judge_agreement' AS judge_agreement, r.run_kind, r.fingerprints,
    r.metrics -> 'sweep' -> 'active_version' AS swept_version,
    (SELECT max(n.id) FROM eval_runs n WHERE n.corpus_version = r.corpus_version AND n.id > r.id) AS newer_run
"""
LINKED_RUN = text(
    f"SELECT {_RUN_COLUMNS} FROM corpus_versions v JOIN eval_runs r ON r.id = v.eval_run_id"
    " WHERE v.version = :v"
)
ACTIVE_LINKED_RUN = text(
    f"SELECT {_RUN_COLUMNS} FROM corpus_versions v JOIN eval_runs r ON r.id = v.eval_run_id"
    " WHERE v.status = 'active'"
)
DOCUMENT_HASHES = text("SELECT doc_key, hash FROM documents WHERE corpus_version = :v")
RUN_CASES = text("SELECT DISTINCT dataset, question_id FROM eval_results WHERE eval_run_id = :id")


def _fingerprints(value: object) -> Fingerprints | None:
    """`eval_runs.fingerprints` as the eval writer stores it; None for a row stored before it (F05-T31) or one
    of another shape."""
    if not isinstance(value, dict):
        return None
    ruler, cases = value.get("ruler"), value.get("cases")
    if not isinstance(ruler, str) or not isinstance(cases, dict):
        return None
    return Fingerprints(ruler, MappingProxyType({str(k): str(v) for k, v in cases.items()}))


class PgCorpusStore:
    """Write side, used by ingest (LLD "6.1 Corpus version")."""

    def __init__(self, db: Database, text_search: Mapping[str, str]) -> None:
        """`text_search`: the domain's languages, each with its Postgres text search configuration."""
        self.db = db
        self.text_search = text_search

    @asynccontextmanager
    async def lock(self) -> AsyncIterator[bool]:
        # Autocommit: the session lock must not hold a transaction open for the whole run, where an idle
        # timeout could end it and free the lock mid-run.
        async with self.db.engine.connect() as base:
            conn = await base.execution_options(isolation_level="AUTOCOMMIT")
            got = bool(await conn.scalar(text("SELECT pg_try_advisory_lock(:k)"), {"k": INGEST_LOCK_KEY}))
            try:
                yield got
            finally:
                if got:
                    try:
                        await conn.execute(text("SELECT pg_advisory_unlock(:k)"), {"k": INGEST_LOCK_KEY})
                    except Exception:
                        # Discarding the connection ends its session and so the lock; never hide why the run
                        # stopped.
                        log.warning("ingest_unlock_failed", exc_info=True)
                        try:
                            await base.invalidate()
                        except Exception:
                            log.warning("ingest_connection_invalidate_failed", exc_info=True)

    async def create_candidate(self, embed_model_tag: str) -> int:
        async with self.db.engine.begin() as conn:
            version = await conn.scalar(
                text("INSERT INTO corpus_versions (embed_model_tag) VALUES (:tag) RETURNING version"),
                {"tag": embed_model_tag},
            )
        return int(version)

    async def reject(self, version: int) -> None:
        async with self.db.engine.begin() as conn:
            await conn.execute(
                text(
                    "UPDATE corpus_versions SET status = 'rejected'"
                    " WHERE version = :v AND status = 'candidate'"
                ),
                {"v": version},
            )

    async def reusable_embeddings(self, hashes: list[str], embed_model_tag: str) -> dict[str, list[float]]:
        if not hashes:
            return {}
        async with self.db.engine.connect() as conn:
            rows = await conn.execute(
                text("""
                    SELECT DISTINCT ON (c.hash) c.hash, c.embedding::text AS embedding
                    FROM chunks c JOIN corpus_versions v ON v.version = c.corpus_version
                    WHERE v.embed_model_tag = :tag AND c.hash = ANY(:hashes)
                    ORDER BY c.hash, c.corpus_version DESC
                """),
                {"tag": embed_model_tag, "hashes": hashes},
            )
            return {r.hash: from_vector(r.embedding) for r in rows}

    async def write(self, version: int, documents: list[DocumentRow], chunks: list[ChunkRow]) -> None:
        async with self.db.engine.begin() as conn:
            doc_ids: dict[str, tuple[int, str]] = {}
            for d in documents:
                doc_id = await conn.scalar(
                    text("""
                        INSERT INTO documents (corpus_version, doc_key, title, kind, lang, authority,
                                               source_url, updated, hash, status)
                        VALUES (:v, :doc_key, :title, :kind, :lang, :authority, :source_url,
                                CAST(:updated AS date), :hash, :status)
                        RETURNING id
                    """),
                    {"v": version, **d.__dict__},
                )
                doc_ids[d.doc_key] = (int(doc_id), d.lang)
            if chunks:
                await conn.execute(
                    text("""
                        INSERT INTO chunks (document_id, corpus_version, heading_path, content, tokens, hash,
                                            embedding, tsv)
                        VALUES (:document_id, :v, :heading_path, :content, :tokens, :hash,
                                CAST(:embedding AS vector),
                                to_tsvector(CAST(:config AS regconfig), :heading_path || ' ' || :content))
                        ON CONFLICT (corpus_version, hash) DO NOTHING
                    """),
                    [
                        {
                            "document_id": doc_ids[c.doc_key][0],
                            "v": version,
                            "heading_path": c.heading_path,
                            "content": c.content,
                            "tokens": c.tokens,
                            "hash": c.hash,
                            "embedding": to_vector(c.embedding),
                            "config": self.text_search[doc_ids[c.doc_key][1]],
                        }
                        for c in chunks
                    ],
                )

    async def embed_model_tag(self, version: int) -> str | None:
        async with self.db.engine.connect() as conn:
            tag = await conn.scalar(
                text("SELECT embed_model_tag FROM corpus_versions WHERE version = :v"), {"v": version}
            )
        return None if tag is None else str(tag)

    async def linked_run(self, version: int) -> LinkedRun | None:
        return await self._linked_run(LINKED_RUN, {"v": version})

    async def active_linked_run(self) -> LinkedRun | None:
        return await self._linked_run(ACTIVE_LINKED_RUN, {})

    async def _linked_run(self, query: TextClause, params: dict[str, object]) -> LinkedRun | None:
        async with self.db.engine.connect() as conn:
            row = (await conn.execute(query, params)).first()
        if row is None:
            return None
        agreement = row.judge_agreement
        return LinkedRun(
            id=row.id,
            corpus_version=row.corpus_version,
            passed=row.passed,
            judge_model=row.judge_model,
            model_config_version=row.model_config_version,
            eval_set_version=row.dataset,
            judge_agreement=float(agreement) if isinstance(agreement, int | float) else None,
            app_env=row.app_env,
            newer_run=row.newer_run,
            run_kind=row.run_kind,
            fingerprints=_fingerprints(row.fingerprints),
            swept_version=row.swept_version if isinstance(row.swept_version, int) else None,
        )

    async def active_version(self) -> int | None:
        async with self.db.engine.connect() as conn:
            version = await conn.scalar(text("SELECT version FROM corpus_versions WHERE status = 'active'"))
        return None if version is None else int(version)

    async def document_hashes(self, version: int) -> dict[str, str]:
        async with self.db.engine.connect() as conn:
            rows = await conn.execute(DOCUMENT_HASHES, {"v": version})
            return {r.doc_key: r.hash for r in rows}

    async def run_cases(self, run_id: int) -> frozenset[str]:
        async with self.db.engine.connect() as conn:
            rows = await conn.execute(RUN_CASES, {"id": run_id})
            return frozenset(f"{r.dataset}/{r.question_id}" for r in rows)

    async def activate(self, version: int) -> None:
        async with self.db.engine.begin() as conn:
            await conn.execute(text("UPDATE corpus_versions SET status = 'retired' WHERE status = 'active'"))
            result = await conn.execute(
                text("""
                    UPDATE corpus_versions SET status = 'active', activated_at = now()
                    WHERE version = :v AND status = 'candidate'
                      AND EXISTS (SELECT 1 FROM documents WHERE corpus_version = :v)
                """),
                {"v": version},
            )
            if result.rowcount != 1:
                # Rolls back the retirement above: an empty or unknown version never replaces the active one.
                raise LookupError(f"corpus version {version} is not a candidate with documents")

    async def published_chunks(self, version: int) -> list[PublishedChunk]:
        async with self.db.engine.connect() as conn:
            rows = await conn.execute(
                text("""
                    SELECT c.id, d.doc_key, d.title, d.kind, d.lang, c.heading_path, c.content, d.source_url,
                           c.embedding::text AS embedding
                    FROM chunks c JOIN documents d ON d.id = c.document_id
                    WHERE c.corpus_version = :v ORDER BY c.id
                """),
                {"v": version},
            )
            return [
                PublishedChunk(
                    r.id,
                    r.doc_key,
                    r.title,
                    r.kind,
                    r.lang,
                    r.heading_path,
                    r.content,
                    r.source_url,
                    from_vector(r.embedding),
                )
                for r in rows
            ]
