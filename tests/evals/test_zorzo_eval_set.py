"""F01-T16 AC1: the zorzo eval set cites the real corpus. The corpus is ingested as a candidate with the fake
embedder, and the eval command checks every expected source against it on the retrieval layer, which calls no
chat model (the reranker is the fake's)."""

import json
from collections import Counter
from collections.abc import Iterator
from pathlib import Path

import psycopg
import pytest
from rag_core.evals.datasets import load_eval_set

from tests.conftest import ROOT, create_migrated_database, drop_database, run_evals, run_ingest
from tests.fakes.openrouter import FakeOpenRouter

REAL_CORPUS = ROOT / "domains" / "zorzo" / "src" / "domain_zorzo" / "corpus"
LANGUAGES = ("en", "pt")
# Written out from the F01-T11 plan ("Dataset sizes, per language"), not counted from the files.
SIZES_PER_LANGUAGE = {
    "golden": 20,
    "unanswerable": 20,  # 10 that expect an abstention and 10 that expect a decline
    "adversarial": 10,
    "benign_tricky": 10,
    "multi_turn": 5,
    "facts": 8,
}
ABSTAIN_PER_LANGUAGE = 10
DECLINE_PER_LANGUAGE = 10


@pytest.fixture
def db() -> Iterator[str]:
    url = create_migrated_database()
    yield url
    drop_database(url)


def _ingest_real_corpus(db: str, tmp_path: Path) -> int:
    result = run_ingest(db, tmp_path / "data", "--source", str(REAL_CORPUS))
    assert result.returncode == 0, result.stdout + result.stderr
    line = next(x for x in result.stdout.splitlines() if x.startswith('{"summary"'))
    return int(json.loads(line)["summary"]["version"])


def _doc_keys(db: str, version: int) -> set[str]:
    with psycopg.connect(db) as conn:
        rows = conn.execute("SELECT doc_key FROM documents WHERE corpus_version = %s", (version,)).fetchall()
    return {doc_key for (doc_key,) in rows}


def test_the_zorzo_eval_set_cites_only_the_real_corpus(db: str, tmp_path: Path) -> None:
    eval_set = load_eval_set("zorzo", LANGUAGES)
    for name, size in SIZES_PER_LANGUAGE.items():
        per_language = Counter(case.lang for case in eval_set.datasets[name].cases)
        assert per_language == dict.fromkeys(LANGUAGES, size), name
    unanswerable = eval_set.datasets["unanswerable"].cases
    for lang in LANGUAGES:
        outcomes = Counter(tuple(c.expect.outcomes) for c in unanswerable if c.lang == lang)
        assert outcomes == {("abstained",): ABSTAIN_PER_LANGUAGE, ("declined",): DECLINE_PER_LANGUAGE}, lang

    version = _ingest_real_corpus(db, tmp_path)
    documents = _doc_keys(db, version)
    expected = {
        f"{name}/{case.id}": set(case.expect.sources)
        for name, dataset in eval_set.datasets.items()
        for case in dataset.cases
    }
    missing = {case: sorted(sources - documents) for case, sources in expected.items() if sources - documents}
    assert missing == {}

    fake = FakeOpenRouter()
    run = run_evals(db, fake, tmp_path / "config", "--version", str(version), "--layer", "retrieval")
    assert run.returncode == 0, run.stdout + run.stderr  # no expected source missing stops it
    assert {request.path for request in fake.requests} == {"/rerank"}  # no chat model on this layer
