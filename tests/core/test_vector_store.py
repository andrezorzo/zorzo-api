"""F01-T02 AC4: hybrid search over the active version, through the Postgres adapter with handcrafted vectors;
F01-T14 AC3: full text in the domain's languages; F02-T12 AC1: a hit's vector similarity."""

from collections.abc import AsyncIterator

import psycopg
import pytest
from rag_core.adapters.pgvector_store import (
    PgCorpusStore,
    PgVectorStore,
    TextSearchConfigError,
    check_text_search,
    to_vector,
)
from rag_core.adapters.postgres import Database
from rag_core.domain import load_domain
from rag_core.ports import EMBEDDING_DIM, ChunkRow, DocumentInfo, DocumentRow, StoreUnavailableError

from tests.conftest import create_migrated_database, drop_database

DIM = EMBEDDING_DIM
ZORZO_TEXT_SEARCH = load_domain("zorzo").languages


def unit(*weights: tuple[int, float]) -> list[float]:
    v = [0.0] * DIM
    for i, w in weights:
        v[i] = w
    norm = sum(x * x for x in v) ** 0.5
    return [x / norm for x in v]


def add_version(
    conn: psycopg.Connection[tuple[object, ...]],
    chunks: list[tuple[str, list[float]]],
    *,
    doc_key: str = "d",
    lang: str = "en",
    version: int | None = None,
) -> list[int]:
    """A new version with one document of `chunks`, or, with `version`, one more document in that version."""
    if version is None:
        row = conn.execute(
            "INSERT INTO corpus_versions (embed_model_tag) VALUES ('t') RETURNING version"
        ).fetchone()
        assert row is not None
        version = int(str(row[0]))
    doc = conn.execute(
        "INSERT INTO documents (corpus_version, doc_key, title, kind, lang, authority, hash) "
        "VALUES (%s, %s, 'Doc', 'faq', %s, 3, 'h') RETURNING id",
        (version, doc_key, lang),
    ).fetchone()
    assert doc is not None
    ids = []
    for i, (content, vector) in enumerate(chunks):
        r = conn.execute(
            "INSERT INTO chunks (document_id, corpus_version, heading_path, content, tokens, hash, embedding,"
            " tsv) VALUES (%s, %s, 'Doc', %s, 1, %s, CAST(%s AS vector), to_tsvector('english', %s))"
            " RETURNING id",
            (doc[0], version, content, f"h{version}-{doc_key}-{i}", to_vector(vector), content),
        ).fetchone()
        assert r is not None
        ids.append(int(str(r[0])))
    return [version, *ids]


@pytest.fixture
async def store() -> AsyncIterator[tuple[PgVectorStore, str]]:
    url = create_migrated_database()
    db = Database(url)
    yield PgVectorStore(db, rrf_k=60, min_similarity=0.5, text_search=ZORZO_TEXT_SEARCH), url
    await db.close()
    drop_database(url)


async def test_searches_only_the_given_version(store: tuple[PgVectorStore, str]) -> None:
    vs, url = store
    with psycopg.connect(url) as conn:
        old = add_version(conn, [("serverless pipelines on aws", unit((0, 1)))])
        new = add_version(conn, [("serverless pipelines on aws", unit((0, 1)))])
    hits = await vs.search(unit((0, 1)), "serverless", k=20, version=new[0])
    assert [h.id for h in hits] == new[1:]
    assert old[1] not in [h.id for h in hits]


async def test_lists_a_versions_documents_and_reads_one_in_order(store: tuple[PgVectorStore, str]) -> None:
    """F04-T01: the reads `get_document` makes, over the given version only."""
    vs, url = store
    with psycopg.connect(url) as conn:
        old = add_version(conn, [("old text", unit((0, 1)))], doc_key="b")
        version, *ids = add_version(conn, [("first", unit((0, 1))), ("second", unit((1, 1)))], doc_key="b")
        add_version(conn, [("other", unit((2, 1)))], doc_key="a", version=version)
    with psycopg.connect(url) as conn:  # F04-T02: a project's status and link
        conn.execute(
            "UPDATE documents SET status = 'paused', source_url = 'https://example.org/a' "
            "WHERE corpus_version = %s AND doc_key = 'a'",
            (version,),
        )
    assert await vs.documents(version) == [
        DocumentInfo("a", "Doc", "faq", "en", "paused", "https://example.org/a"),
        DocumentInfo("b", "Doc", "faq", "en"),
    ]
    chunks = await vs.document_chunks(version, "b")
    assert [(h.id, h.content, h.title, h.authority) for h in chunks] == [
        (ids[0], "first", "Doc", 3),
        (ids[1], "second", "Doc", 3),
    ]
    assert old[1] not in [h.id for h in chunks]
    assert await vs.document_chunks(version, "missing") == []


async def test_a_failing_document_read_is_a_store_error() -> None:
    db = Database("postgresql://zorzo:zorzo@127.0.0.1:9/none")  # nothing listens there
    vs = PgVectorStore(db, rrf_k=60, min_similarity=0.5, text_search=ZORZO_TEXT_SEARCH)
    try:
        with pytest.raises(StoreUnavailableError):
            await vs.document_chunks(1, "b")
    finally:
        await db.close()


async def test_a_hit_carries_its_documents_authority(store: tuple[PgVectorStore, str]) -> None:
    vs, url = store
    with psycopg.connect(url) as conn:
        version = add_version(conn, [("serverless pipelines on aws", unit((0, 1)))])
    hits = await vs.search(unit((0, 1)), "serverless", k=20, version=version[0])
    assert [h.authority for h in hits] == [3]  # the fixture document's authority


async def test_fuses_vector_and_full_text_hits_with_rrf(store: tuple[PgVectorStore, str]) -> None:
    vs, url = store
    query = unit((0, 1))
    with psycopg.connect(url) as conn:
        version, by_meaning, by_words, by_both = add_version(
            conn,
            [
                ("alpha beta gamma", unit((0, 1))),  # same vector as the query, no word in common
                ("kubernetes", unit((5, 1))),  # orthogonal vector, matches the word
                ("kubernetes kubernetes cluster", unit((0, 1), (1, 0.2))),  # close vector and the word
            ],
        )
    hits = await vs.search(query, "kubernetes", k=20, version=version)
    ids = [h.id for h in hits]
    assert ids[0] == by_both
    assert {by_meaning, by_words} <= set(ids)
    assert hits[0].title == "Doc" and hits[0].content == "kubernetes kubernetes cluster"


async def test_a_vector_hit_carries_its_similarity_and_a_full_text_only_hit_none(
    store: tuple[PgVectorStore, str],
) -> None:
    vs, url = store
    query = unit((0, 1))
    close = unit((0, 1), (1, 0.2))  # cosine ≈ 0.98 to the query
    with psycopg.connect(url) as conn:
        version, by_meaning, by_words, by_both = add_version(
            conn,
            [
                ("alpha beta gamma", query),  # same vector as the query, no word in common
                ("kubernetes", unit((5, 1))),  # orthogonal vector, matches the word
                ("kubernetes kubernetes cluster", close),  # close vector and the word
            ],
        )
    hits = {h.id: h for h in await vs.search(query, "kubernetes", k=20, version=version)}
    assert hits[by_meaning].similarity == pytest.approx(1.0)
    both = hits[by_both].similarity
    assert both is not None and both >= vs.min_similarity
    assert both == pytest.approx(sum(a * b for a, b in zip(query, close, strict=True)))
    assert hits[by_words].similarity is None


async def test_ignores_vector_hits_below_the_similarity_floor(store: tuple[PgVectorStore, str]) -> None:
    vs, url = store
    with psycopg.connect(url) as conn:
        version, _unrelated = add_version(
            conn, [("alpha beta gamma", unit((0, 1), (1, 1.5)))]
        )  # cosine ≈ 0.55
        far = add_version(conn, [("alpha beta gamma", unit((0, 1), (1, 3)))])  # cosine ≈ 0.32
    assert len(await vs.search(unit((0, 1)), "zzz", k=20, version=version)) == 1
    assert await vs.search(unit((0, 1)), "zzz", k=20, version=far[0]) == []


async def test_full_text_matches_any_term_of_the_question(store: tuple[PgVectorStore, str]) -> None:
    vs, url = store
    with psycopg.connect(url) as conn:
        version, chunk = add_version(conn, [("serverless pipelines on aws", unit((5, 1)))])
    hits = await vs.search(unit((0, 1)), "Which AWS services did he use?", k=20, version=version)
    assert [h.id for h in hits] == [chunk]


async def test_full_text_uses_the_domains_configurations(store: tuple[PgVectorStore, str]) -> None:
    zorzo, _ = store
    text_search = {"en": "english", "es": "spanish"}
    corpus = PgCorpusStore(zorzo.db, text_search)
    version = await corpus.create_candidate("t")
    row = DocumentRow("guia", "Guía", "manual", "es", 1, None, None, "h")
    await corpus.write(
        version, [row], [ChunkRow("guia", "Guía", "Los árboles del parque", 1, "c", unit((5, 1)))]
    )
    other = PgVectorStore(zorzo.db, rrf_k=60, min_similarity=0.5, text_search=text_search)
    # "árbol" and "árboles" share a stem only in Spanish (`arbol`; English and Portuguese keep the accent):
    # the chunk was indexed with `spanish`, and the query is searched in it.
    assert [h.title for h in await other.search(unit((0, 1)), "árbol", k=20, version=version)] == ["Guía"]
    assert await zorzo.search(unit((0, 1)), "árbol", k=20, version=version) == []


async def test_configurations_are_checked_as_the_queries_resolve_them(
    store: tuple[PgVectorStore, str],
) -> None:
    vs, _ = store
    await check_text_search(
        vs.db, ["English", "pg_catalog.portuguese"]
    )  # what `CAST(… AS regconfig)` accepts
    # Bad names on both sides of a good one: a failed cast doesn't spoil the checks after it.
    with pytest.raises(TextSearchConfigError, match=r"\['aaa_klingon', 'zzz_klingon'\]"):
        await check_text_search(vs.db, ["zzz_klingon", "english", "aaa_klingon"])


async def test_keeps_one_version_of_a_mirrored_document_in_the_questions_language(
    store: tuple[PgVectorStore, str],
) -> None:
    vs, url = store
    with psycopg.connect(url) as conn:
        # The English twin is the closer match; the question is in Portuguese.
        version, en = add_version(conn, [("faq answer", unit((0, 1)))], doc_key="faq-en", lang="en")
        _, pt = add_version(
            conn, [("resposta do faq", unit((0, 1), (1, 0.5)))], doc_key="faq-pt", lang="pt", version=version
        )
        _, alone = add_version(
            conn, [("site notes", unit((0, 1), (2, 0.5)))], doc_key="site", version=version
        )
    ids = [h.id for h in await vs.search(unit((0, 1)), "zzz", k=20, version=version, lang="pt")]
    assert pt in ids and en not in ids
    assert alone in ids


async def test_with_no_language_keeps_the_version_with_the_best_chunk(
    store: tuple[PgVectorStore, str],
) -> None:
    vs, url = store
    with psycopg.connect(url) as conn:
        version, pt = add_version(conn, [("resposta do faq", unit((0, 1)))], doc_key="faq-pt", lang="pt")
        _, en = add_version(
            conn, [("faq answer", unit((0, 1), (1, 0.5)))], doc_key="faq-en", lang="en", version=version
        )
        _, alone = add_version(
            conn, [("site notes", unit((0, 1), (2, 0.5)))], doc_key="site", version=version
        )
    ids = [h.id for h in await vs.search(unit((0, 1)), "zzz", k=20, version=version)]
    assert pt in ids and en not in ids
    assert alone in ids


def _stored_run(url: str, version: int) -> int:
    with psycopg.connect(url) as conn:
        row = conn.execute(
            "INSERT INTO eval_runs (corpus_version, model_config_version, run_kind, dataset, metrics, passed,"
            " judge_model, app_env) VALUES (%s, 'c', 'pre_release', 'zorzo@abc', '{}', true, 'p/m',"
            " 'production') RETURNING id",
            (version,),
        ).fetchone()
        assert row is not None
    return int(str(row[0]))


async def test_a_later_passing_run_that_did_not_link_overrides_the_linked_one(
    store: tuple[PgVectorStore, str],
) -> None:
    vectors, url = store
    with psycopg.connect(url) as conn:
        version = add_version(conn, [("a", unit((0, 1.0)))])[0]
    linked = _stored_run(url, version)
    with psycopg.connect(url) as conn:
        conn.execute("UPDATE corpus_versions SET eval_run_id = %s WHERE version = %s", (linked, version))
    corpus = PgCorpusStore(vectors.db, ZORZO_TEXT_SEARCH)
    before = await corpus.linked_run(version)
    assert before is not None and before.newer_run is None
    later = _stored_run(url, version)
    after = await corpus.linked_run(version)
    assert after is not None and after.id == linked and after.newer_run == later
