"""AC1, AC2, AC3, AC8: the ingest command, run as a subprocess against a fresh migrated database. F01-T11 AC3
and AC4: the activation gate on a linked eval run. F04-T09 AC1, AC3 and AC4: a corpus post pair, an unreviewed
post and an image in the text. F05-T28 AC1 and AC2: nothing in the source folder silences the secret
scan, and the folder holds only the corpus documents."""

import json
import os
import shutil
import signal
import socket
import subprocess
import sys
from collections.abc import Callable, Collection, Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import psycopg
import pytest
import yaml
from rag_core.domain import load_domain, load_intents, load_prompts
from rag_core.evals.config import load_eval_config
from rag_core.evals.datasets import DATASETS, load_eval_set
from rag_core.evals.scope import fingerprints
from rag_core.limits import load_limits
from rag_core.models_config import config_version, load_models
from rag_core.ports import EMBEDDING_DIM

from tests.conftest import (
    FIXTURE_DOMAINS,
    MADE_UP_KEY,
    NOTES_ON_THE_SITE,
    ROOT,
    DomainFactory,
    create_migrated_database,
    drop_database,
    gitleaks_fingerprints,
    json_line,
    run_ingest,
    run_ingest_in_production,
)
from tests.fakes.s3 import S3Tls

FIXTURE_CORPUS = ROOT / "tests" / "fixtures" / "corpus"
EXAMPLES = ROOT / "domains" / "zorzo" / "src" / "domain_zorzo" / "examples.yaml"
FAKE_TAG = "fake-hash-v1"
DOCUMENTED_SIGTERM_EXIT = 143  # the SIGTERM exit code apps/ingest/AGENTS.md documents


@dataclass
class Run:
    code: int
    output: str
    summary: dict[str, Any]


@pytest.fixture
def db() -> Iterator[str]:
    url = create_migrated_database()
    yield url
    drop_database(url)


@pytest.fixture
def source(tmp_path: Path) -> Path:
    folder = tmp_path / "corpus"
    shutil.copytree(FIXTURE_CORPUS, folder)
    return folder


def ingest(
    db: str, data_dir: Path, *args: str, embedder: str = "fake", production: S3Tls | None = None
) -> Run:
    """The ingest command, locally, or in production (publishing to moto over TLS) with `production`."""
    if production is not None:
        result = run_ingest_in_production(production, db, data_dir, *args, embedder=embedder)
    else:
        result = run_ingest(db, data_dir, *args, embedder=embedder)
    return Run(result.returncode, result.stdout + result.stderr, json_line(result.stdout, "summary"))


def rows(db: str, sql: str, *params: object) -> list[tuple[Any, ...]]:
    with psycopg.connect(db) as conn:
        return conn.execute(sql, params).fetchall()


def status(db: str, version: int) -> str:
    return str(rows(db, "SELECT status FROM corpus_versions WHERE version = %s", version)[0][0])


def write_doc(folder: Path, name: str, body: str, reviewed: bool = True) -> None:
    (folder / name).write_text(
        "---\n"
        f"doc_key: {name.removesuffix('.md')}\n"
        "title: Extra\nkind: post\nlang: en\nauthority: 1\n"
        f"reviewed_by_owner: {'true' if reviewed else 'false'}\n"
        "---\n# Extra\n\n" + body + "\n"
    )


def assert_rejected(db: str, run: Run, filename: str) -> None:
    assert run.code == 1, run.output
    assert filename in run.output, run.output
    assert run.summary["status"] == "rejected", run.output
    version = run.summary["version"]
    assert status(db, version) == "rejected"
    assert rows(db, "SELECT count(*) FROM documents WHERE corpus_version = %s", version)[0][0] == 0
    assert rows(db, "SELECT count(*) FROM chunks WHERE corpus_version = %s", version)[0][0] == 0


def test_rejects_an_unreviewed_document(db: str, source: Path, tmp_path: Path) -> None:
    write_doc(source, "draft.md", "Not reviewed yet.", reviewed=False)
    assert_rejected(db, ingest(db, tmp_path / "data", "--source", str(source)), "draft.md")


def test_rejects_a_document_with_an_image_in_its_text(db: str, source: Path, tmp_path: Path) -> None:
    write_doc(source, "figure.md", "The gate, drawn:\n\n![The gate](gate.png)")
    run = ingest(db, tmp_path / "data", "--source", str(source))
    assert_rejected(db, run, "figure.md")
    assert "image in the text" in run.output


def test_rejects_a_document_with_a_secret(db: str, source: Path, tmp_path: Path) -> None:
    write_doc(source, "leak.md", f'config: openai_api_key = "{MADE_UP_KEY}"')
    run = ingest(db, tmp_path / "data", "--source", str(source))
    assert_rejected(db, run, "leak.md")
    assert MADE_UP_KEY not in run.output


def _allow_everything(source: Path) -> None:
    (source / ".gitleaks.toml").write_text("[allowlist]\npaths = ['''.*''']\n")


def _ignore_the_findings(source: Path) -> None:
    (source / ".gitleaksignore").write_text(gitleaks_fingerprints(source))


@pytest.mark.parametrize(
    ("marker", "silence", "named"),
    [
        ("", _allow_everything, "leak.md"),
        # No gitleaks flag stops it reading this file, so the gate refuses the entry itself.
        ("", _ignore_the_findings, ".gitleaksignore"),
        ("  # gitleaks:allow", lambda source: None, "leak.md"),
    ],
    ids=["config", "ignore file", "inline marker"],
)
def test_a_secret_is_rejected_whatever_the_folder_carries_to_silence_the_scan(
    db: str, source: Path, tmp_path: Path, marker: str, silence: Callable[[Path], None], named: str
) -> None:
    write_doc(source, "leak.md", f'config: openai_api_key = "{MADE_UP_KEY}"{marker}')
    silence(source)
    run = ingest(db, tmp_path / "data", "--source", str(source))
    assert_rejected(db, run, named)
    if named == "leak.md":
        assert "secret:" in run.output, run.output  # the scan itself still found it
    assert MADE_UP_KEY not in run.output


@pytest.mark.parametrize(
    ("entry", "is_folder"), [(".notes", False), ("notes.txt", False), ("drafts", True), ("old.md", True)]
)
def test_rejects_any_entry_besides_the_corpus_documents(
    db: str, source: Path, tmp_path: Path, entry: str, is_folder: bool
) -> None:
    if is_folder:
        (source / entry).mkdir()
        (source / entry / "inside.md").write_text("text\n")
    else:
        (source / entry).write_text("text\n")
    run = ingest(db, tmp_path / "data", "--source", str(source))
    assert_rejected(db, run, entry)
    assert "not a corpus document" in run.output, run.output


def test_rejects_a_document_with_personal_data(db: str, source: Path, tmp_path: Path) -> None:
    write_doc(source, "contact.md", "Reach Maria at maria.silva@example.org or +55 11 98765-4321.")
    run = ingest(db, tmp_path / "data", "--source", str(source))
    assert_rejected(db, run, "contact.md")
    assert "maria.silva@example.org" not in run.output
    assert "98765-4321" not in run.output


def test_rejects_personal_data_in_the_front_matter(db: str, source: Path, tmp_path: Path) -> None:
    (source / "titled.md").write_text(
        "---\ndoc_key: titled\ntitle: Contact joao.silva@gmail.com\nkind: post\nlang: en\nauthority: 1\n"
        "reviewed_by_owner: true\n---\n# Clean\n\nNothing here.\n"
    )
    assert_rejected(db, ingest(db, tmp_path / "data", "--source", str(source)), "titled.md")


def test_rejects_a_repeated_doc_key(db: str, source: Path, tmp_path: Path) -> None:
    (source / "faq-copy.md").write_text((source / "faq-en.md").read_text())
    run = ingest(db, tmp_path / "data", "--source", str(source))
    # Files are read in name order, so the second one with the key is the one reported.
    assert_rejected(db, run, "faq-en.md")
    assert "duplicate doc_key" in run.output


def test_rejects_the_candidate_when_embedding_fails(db: str, source: Path, tmp_path: Path) -> None:
    run = ingest(db, tmp_path / "data", "--source", str(source), embedder="ollama")
    assert run.code == 1
    versions = rows(db, "SELECT status FROM corpus_versions")
    assert versions == [("rejected",)]
    assert run.summary == {}  # only a finished run or a gate rejection prints a summary


def test_refuses_to_activate_a_version_that_is_not_a_candidate(db: str, source: Path, tmp_path: Path) -> None:
    active = ingest(db, tmp_path / "data", "--source", str(source), "--activate")
    again = ingest(db, tmp_path / "data", "--activate-version", str(active.summary["version"]))
    assert again.code == 1
    assert "activation_refused" in again.output
    assert again.summary == {}  # a refused activation prints no summary
    missing = ingest(db, tmp_path / "data", "--activate-version", "9999")
    assert missing.code == 1 and missing.summary == {}


def test_refuses_to_activate_an_empty_candidate(db: str, tmp_path: Path) -> None:
    version = rows(
        db, "INSERT INTO corpus_versions (embed_model_tag) VALUES ('fake-hash-v1') RETURNING version"
    )
    run = ingest(db, tmp_path / "data", "--activate-version", str(version[0][0]))
    assert run.code == 1
    assert status(db, version[0][0]) == "candidate"


def test_rejects_a_symlinked_document(db: str, source: Path, tmp_path: Path) -> None:
    outside = tmp_path / "outside.md"
    outside.write_text((source / "faq-en.md").read_text().replace("faq-en", "linked"))
    (source / "linked.md").symlink_to(outside)
    assert_rejected(db, ingest(db, tmp_path / "data", "--source", str(source)), "linked.md")


def test_a_failed_publish_leaves_the_version_active(db: str, source: Path, tmp_path: Path) -> None:
    data = tmp_path / "data"
    data.write_text("")  # a file where the data folder should be: publishing fails, even as root
    run = ingest(db, data, "--source", str(source), "--activate")
    assert run.code == 1
    assert "publish_failed" in run.output
    assert run.summary == {}
    assert rows(db, "SELECT status FROM corpus_versions") == [("active",)]


def test_lets_the_owners_listed_contact_through(db: str, source: Path, tmp_path: Path) -> None:
    write_doc(source, "contact.md", "Write to andre_zorzo@yahoo.com.")
    run = ingest(db, tmp_path / "data", "--source", str(source))
    assert run.code == 0, run.output
    assert run.summary["status"] == "candidate"


def test_splits_by_headers_and_stores_embedded_chunks(db: str, source: Path, tmp_path: Path) -> None:
    run = ingest(db, tmp_path / "data", "--source", str(source))
    assert run.code == 0, run.output
    version = run.summary["version"]
    assert rows(db, "SELECT embed_model_tag FROM corpus_versions WHERE version = %s", version) == [
        (FAKE_TAG,)
    ]
    assert rows(db, "SELECT count(*) FROM documents WHERE corpus_version = %s", version)[0][0] == 3

    chunks = rows(
        db,
        "SELECT heading_path, tokens, vector_dims(embedding), length(tsv), hash FROM chunks "
        "WHERE corpus_version = %s ORDER BY heading_path",
        version,
    )
    paths = [c[0] for c in chunks]
    assert "FAQ > Cloud" in paths
    assert "Narrativa de carreira > Sistemas distribuídos" in paths
    assert all(c[1] > 0 and c[2] == EMBEDDING_DIM and c[3] > 0 for c in chunks)
    assert len({c[4] for c in chunks}) == len(chunks)
    assert run.summary["chunks"] == len(chunks)
    assert run.summary["embedded"] == len(chunks) and run.summary["copied"] == 0


def documents_and_chunks(db: str, version: int) -> tuple[set[tuple[Any, ...]], set[tuple[Any, ...]]]:
    """A version's documents (key, kind, hash) and chunks (key, heading path, hash)."""
    documents = rows(db, "SELECT doc_key, kind, hash FROM documents WHERE corpus_version = %s", version)
    chunks = rows(
        db,
        "SELECT d.doc_key, c.heading_path, c.hash FROM chunks c JOIN documents d ON d.id = c.document_id "
        "WHERE c.corpus_version = %s",
        version,
    )
    return set(documents), set(chunks)


def test_a_post_pair_with_its_series_ingests_and_leaves_the_other_documents_as_they_were(
    db: str, source: Path, tmp_path: Path
) -> None:
    alone = ingest(db, tmp_path / "data", "--source", str(source))
    assert alone.code == 0, alone.output
    for name, text in NOTES_ON_THE_SITE.items():
        (source / name).write_text(text)
    run = ingest(db, tmp_path / "data", "--source", str(source), "--activate")
    assert run.code == 0, run.output
    assert run.summary["status"] == "active"

    before_documents, before_chunks = documents_and_chunks(db, alone.summary["version"])
    documents, chunks = documents_and_chunks(db, run.summary["version"])
    posts = {d for d in documents if d[0].startswith("notes-on-the-site-")}
    assert {(key, kind) for key, kind, _ in posts} == {
        ("notes-on-the-site-en", "post"),
        ("notes-on-the-site-pt", "post"),
    }
    assert documents - posts == before_documents
    post_chunks = {c for c in chunks if c[0].startswith("notes-on-the-site-")}
    assert {(key, path) for key, path, _ in post_chunks} == {
        ("notes-on-the-site-en", "Notes on the site > The gate"),
        ("notes-on-the-site-en", "Notes on the site > The answer"),
        ("notes-on-the-site-pt", "Notas sobre o site > O portão"),
        ("notes-on-the-site-pt", "Notas sobre o site > A resposta"),
    }
    assert chunks - post_chunks == before_chunks


def test_copies_unchanged_chunks_into_the_new_version(db: str, source: Path, tmp_path: Path) -> None:
    first = ingest(db, tmp_path / "data", "--source", str(source))
    faq = source / "faq-en.md"
    faq.write_text(faq.read_text().replace("twenty years", "two decades"))
    second = ingest(db, tmp_path / "data", "--source", str(source))
    assert second.code == 0, second.output

    changed = rows(
        db,
        "SELECT count(*) FROM chunks c JOIN documents d ON d.id = c.document_id "
        "WHERE c.corpus_version = %s AND d.doc_key = 'faq-en' AND c.heading_path = 'FAQ > Experience'",
        second.summary["version"],
    )[0][0]
    assert second.summary["embedded"] == changed
    assert second.summary["copied"] == second.summary["chunks"] - changed
    same = rows(
        db,
        "SELECT count(*) FROM chunks a JOIN chunks b ON a.hash = b.hash "
        "WHERE a.corpus_version = %s AND b.corpus_version = %s AND a.embedding = b.embedding",
        first.summary["version"],
        second.summary["version"],
    )[0][0]
    assert same == second.summary["copied"]


JUDGE_1, JUDGE_2 = "openrouter/judge-one", "openrouter/judge-two"
AGREEMENT_MIN = 0.90  # JUDGE_AGREEMENT_MIN in config/evals.yaml
OLD_CONFIG = "a" * 64  # a models config that is no longer the live one


def live_config() -> str:
    """The `model_config_version` the API would serve in production: config/models.yaml, the limits, and the
    zorzo prompts and intents."""
    intents = load_intents("zorzo", load_domain("zorzo").document_kinds)
    models = load_models(ROOT / "config" / "models.yaml")
    return config_version(
        models, load_limits(ROOT / "config" / "limits.yaml"), load_prompts("zorzo", intents), intents
    )


LIVE_CONFIG = live_config()
# The eval set version of the repository being deployed, as the eval command records it (LLD "6.12 Eval run").
REPOSITORY_EVAL_SET = load_eval_set("zorzo", load_domain("zorzo").languages).version
OLD_EVAL_SET = "zorzo@000000000000"  # an eval set the repository no longer holds


def seed_run(
    db: str,
    version: int,
    *,
    of_version: int | None = None,
    passed: bool = True,
    judge: str = JUDGE_1,
    config: str = LIVE_CONFIG,
    eval_set: str = REPOSITORY_EVAL_SET,
    agreement: float | None = None,
    app_env: str = "production",
    link: bool = True,
    run_kind: str = "pre_release",
    fingerprints: dict[str, Any] | None = None,
    asked: Collection[str] = (),
    swept: int | None = None,
) -> int:
    """A stored eval run of `of_version` (the version by default), linked to `version` as it stands in the
    database (unless `link` is false), whatever the eval command would have linked; with its `fingerprints`,
    an `end_to_end` result row per `asked` case (`<dataset>/<id>`) and, for a short run, the version its
    sweep compared (`swept`)."""
    metrics: dict[str, Any] = {"languages": {}, "judge_agreement": agreement}
    if swept is not None:
        metrics["sweep"] = {"active_version": swept, "passed": True}
    with psycopg.connect(db) as conn:
        row = conn.execute(
            "INSERT INTO eval_runs (corpus_version, model_config_version, run_kind, dataset, metrics, passed,"
            " judge_model, app_env, fingerprints) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s) RETURNING id",
            (
                of_version or version,
                config,
                run_kind,
                eval_set,
                json.dumps(metrics),
                passed,
                judge,
                app_env,
                None if fingerprints is None else json.dumps(fingerprints),
            ),
        ).fetchone()
        assert row is not None
        for case in asked:
            dataset, case_id = case.split("/", 1)
            conn.execute(
                "INSERT INTO eval_results (eval_run_id, dataset, question_id, lang, layer, passed)"
                " VALUES (%s, %s, %s, 'en', 'end_to_end', true)",
                (row[0], dataset, case_id),
            )
        if link:
            conn.execute("UPDATE corpus_versions SET eval_run_id = %s WHERE version = %s", (row[0], version))
    return int(row[0])


def candidate(db: str, source: Path, tmp_path: Path) -> int:
    return int(ingest(db, tmp_path / "data", "--source", str(source)).summary["version"])


def activate_in_production(db: str, version: int, tmp_path: Path, tls: S3Tls) -> Run:
    return ingest(db, tmp_path / "data", "--activate-version", str(version), production=tls)


def active_with_run(db: str, source: Path, tmp_path: Path, judge: str, config: str) -> int:
    """The active version, made live with a run of the judge and models config of its time."""
    version = candidate(db, source, tmp_path)
    seed_run(db, version, judge=judge, config=config)
    rows(db, "UPDATE corpus_versions SET status = 'active' WHERE version = %s RETURNING version", version)
    return version


def test_refuses_a_candidate_without_a_passing_run_of_its_own_version(
    db: str, source: Path, tmp_path: Path, s3_tls: S3Tls
) -> None:
    other = candidate(db, source, tmp_path)
    version = candidate(db, source, tmp_path)
    no_run = activate_in_production(db, version, tmp_path, s3_tls)
    assert no_run.code == 1 and "no linked eval run" in no_run.output
    seed_run(db, version, passed=False)
    failed = activate_in_production(db, version, tmp_path, s3_tls)
    assert failed.code == 1 and "did not pass" in failed.output
    seed_run(db, version, of_version=other)
    foreign = activate_in_production(db, version, tmp_path, s3_tls)
    assert foreign.code == 1 and f"of corpus version {other}" in foreign.output
    assert status(db, version) == "candidate"


def test_refuses_a_pass_a_newer_run_of_the_version_overrides(
    db: str, source: Path, tmp_path: Path, s3_tls: S3Tls
) -> None:
    version = candidate(db, source, tmp_path)
    seed_run(db, version)
    seed_run(db, version, passed=False, link=False)  # a later full run failed: the old pass no longer holds
    run = activate_in_production(db, version, tmp_path, s3_tls)
    assert run.code == 1 and "newer eval run" in run.output
    assert status(db, version) == "candidate"


def test_refuses_a_run_of_another_models_config_than_the_live_one(
    db: str, source: Path, tmp_path: Path, s3_tls: S3Tls
) -> None:
    version = candidate(db, source, tmp_path)
    seed_run(db, version, config=OLD_CONFIG)
    run = activate_in_production(db, version, tmp_path, s3_tls)
    assert run.code == 1 and "live models config" in run.output
    assert status(db, version) == "candidate"


def test_refuses_a_run_of_another_eval_set_than_the_repositorys(
    db: str, source: Path, tmp_path: Path, s3_tls: S3Tls
) -> None:
    # F01-T17 AC1: a changed dataset or judge prompt needs a new run before activation.
    version = candidate(db, source, tmp_path)
    run_id = seed_run(db, version, eval_set=OLD_EVAL_SET)
    run = activate_in_production(db, version, tmp_path, s3_tls)
    assert run.code == 1, run.output
    assert "activation_refused" in run.output
    assert f"run {run_id}" in run.output
    assert OLD_EVAL_SET in run.output and REPOSITORY_EVAL_SET in run.output
    assert status(db, version) == "candidate"


def test_refuses_a_run_made_locally(db: str, source: Path, tmp_path: Path, s3_tls: S3Tls) -> None:
    version = candidate(db, source, tmp_path)
    seed_run(db, version, app_env="local")
    run = activate_in_production(db, version, tmp_path, s3_tls)
    assert run.code == 1 and "APP_ENV=local" in run.output
    assert status(db, version) == "candidate"


def test_activates_a_candidate_with_its_passing_run(
    db: str, source: Path, tmp_path: Path, s3_tls: S3Tls
) -> None:
    version = candidate(db, source, tmp_path)
    seed_run(db, version)
    run = activate_in_production(db, version, tmp_path, s3_tls)
    assert run.code == 0, run.output
    assert status(db, version) == "active"


def test_refuses_a_judge_change_together_with_a_models_change(
    db: str, source: Path, tmp_path: Path, s3_tls: S3Tls
) -> None:
    active = active_with_run(db, source, tmp_path, JUDGE_1, OLD_CONFIG)
    version = candidate(db, source, tmp_path)
    seed_run(db, version, judge=JUDGE_2, agreement=1.0)
    run = activate_in_production(db, version, tmp_path, s3_tls)
    assert run.code == 1 and "judge and the models config" in run.output
    assert (status(db, version), status(db, active)) == ("candidate", "active")


def test_refuses_a_judge_change_without_its_agreement(
    db: str, source: Path, tmp_path: Path, s3_tls: S3Tls
) -> None:
    active_with_run(db, source, tmp_path, JUDGE_1, LIVE_CONFIG)
    version = candidate(db, source, tmp_path)
    seed_run(db, version, judge=JUDGE_2, agreement=AGREEMENT_MIN - 0.01)
    run = activate_in_production(db, version, tmp_path, s3_tls)
    assert run.code == 1 and "agreement" in run.output
    assert status(db, version) == "candidate"
    seed_run(db, version, judge=JUDGE_2, agreement=AGREEMENT_MIN)
    assert activate_in_production(db, version, tmp_path, s3_tls).code == 0
    assert status(db, version) == "active"


def test_accepts_a_models_change_with_the_same_judge(
    db: str, source: Path, tmp_path: Path, s3_tls: S3Tls
) -> None:
    active_with_run(db, source, tmp_path, JUDGE_1, OLD_CONFIG)
    version = candidate(db, source, tmp_path)
    seed_run(db, version, judge=JUDGE_1)
    run = activate_in_production(db, version, tmp_path, s3_tls)
    assert run.code == 0, run.output
    assert status(db, version) == "active"


def test_accepts_any_judge_on_the_first_gated_activation(
    db: str, source: Path, tmp_path: Path, s3_tls: S3Tls
) -> None:
    first = ingest(db, tmp_path / "data", "--source", str(source), "--activate")  # local: no linked run
    version = candidate(db, source, tmp_path)
    seed_run(db, version, judge=JUDGE_2)
    run = activate_in_production(db, version, tmp_path, s3_tls)
    assert run.code == 0, run.output
    assert (status(db, first.summary["version"]), status(db, version)) == ("retired", "active")


def test_activates_without_an_eval_run_only_when_local(
    db: str, source: Path, tmp_path: Path, s3_tls: S3Tls
) -> None:
    candidate = ingest(db, tmp_path / "data", "--source", str(source))
    version = candidate.summary["version"]

    refused = ingest(db, tmp_path / "data", "--activate-version", str(version), production=s3_tls)
    assert refused.code == 1
    assert "eval run" in refused.output
    assert status(db, version) == "candidate"
    # In production the linked run must be a passing run of that version (F01-T11).
    seed_run(db, version, passed=False)
    assert activate_in_production(db, version, tmp_path, s3_tls).code == 1
    assert status(db, version) == "candidate"

    accepted = ingest(db, tmp_path / "data", "--activate-version", str(version))
    assert accepted.code == 0, accepted.output
    assert status(db, version) == "active"


def sample_ingest(
    db: str, data_dir: Path, *args: str, production: S3Tls | None = None
) -> subprocess.CompletedProcess[str]:
    """The ingest command on the `sample` test domain, whose package has no `evals/` folder; in production
    with `production`."""
    if production is not None:
        return run_ingest_in_production(
            production, db, data_dir, *args, domain="sample", domains_dir=FIXTURE_DOMAINS
        )
    return run_ingest(db, data_dir, *args, domain="sample", domains_dir=FIXTURE_DOMAINS)


def test_a_gated_activation_stops_when_the_eval_set_cant_be_loaded(
    db: str, tmp_path: Path, s3_tls: S3Tls
) -> None:
    # F01-T17 AC2: the eval set is loaded at startup, before the database.
    assert sample_ingest(db, tmp_path / "data").returncode == 0
    version = int(rows(db, "SELECT max(version) FROM corpus_versions")[0][0])
    result = sample_ingest(db, tmp_path / "data", "--activate-version", str(version), production=s3_tls)
    assert result.returncode == 1, result.stdout + result.stderr
    assert "refusing to start" in result.stderr
    assert "domain_sample/evals/golden.yaml" in result.stderr
    assert status(db, version) == "candidate"


def test_a_local_activation_doesnt_load_the_eval_set(db: str, tmp_path: Path) -> None:
    # F01-T17 AC3: locally, activation needs no eval run and no eval set.
    result = sample_ingest(db, tmp_path / "data", "--activate")
    assert result.returncode == 0, result.stdout + result.stderr
    assert rows(db, "SELECT status FROM corpus_versions") == [("active",)]


def test_activation_retires_the_previous_version(db: str, source: Path, tmp_path: Path) -> None:
    first = ingest(db, tmp_path / "data", "--source", str(source), "--activate")
    second = ingest(db, tmp_path / "data", "--source", str(source), "--activate")
    assert second.code == 0, second.output
    assert status(db, first.summary["version"]) == "retired"
    assert status(db, second.summary["version"]) == "active"


def test_publishes_corpus_and_example_data_on_activation(db: str, source: Path, tmp_path: Path) -> None:
    data = tmp_path / "data"
    run = ingest(db, data, "--source", str(source), "--activate")
    assert run.code == 0, run.output
    version = run.summary["version"]

    manifest = json.loads((data / "manifest.json").read_text())
    assert manifest["corpus_version"] == version
    assert manifest["embed_model_tag"] == FAKE_TAG
    folder = data / manifest["path"].removeprefix("data/")
    assert folder.name in manifest["path"] and len(folder.name) == 64

    corpus = json.loads((folder / "corpus.json").read_text())
    db_ids = {r[0] for r in rows(db, "SELECT id FROM chunks WHERE corpus_version = %s", version)}
    assert corpus["corpus_version"] == version
    assert {c["id"] for c in corpus["chunks"]} == db_ids
    assert all(len(c["p"]) == 3 and all(-1 <= x <= 1 for x in c["p"]) for c in corpus["chunks"])
    assert all(c["text"] and c["title"] and c["heading"] for c in corpus["chunks"])

    examples = json.loads((folder / "examples.json").read_text())
    expected = [
        {"id": e["id"], "lang": e["lang"], "text": e["text"]} for e in yaml.safe_load(EXAMPLES.read_text())
    ]
    assert examples == expected


def test_sigterm_rejects_the_candidate(db: str, source: Path, tmp_path: Path) -> None:
    # An "Ollama" that accepts the connection and never answers: the run waits inside embedding.
    with socket.create_server(("127.0.0.1", 0)) as server:
        server.settimeout(60)
        port = server.getsockname()[1]
        process = subprocess.Popen(
            [sys.executable, "-m", "rag_ingest", "--source", str(source)],
            cwd=ROOT,
            env={
                **os.environ,
                "DATABASE_URL": db,
                "APP_ENV": "local",
                "DOMAIN": "zorzo",
                "EMBEDDER": "ollama",
                "OLLAMA_URL": f"http://127.0.0.1:{port}",
                "DATA_DIR": str(tmp_path / "data"),
            },
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
        )
        try:
            connection, _ = server.accept()  # embedding has started
            with connection:
                process.send_signal(signal.SIGTERM)
                output, _ = process.communicate(timeout=60)
        finally:
            if process.poll() is None:
                process.kill()
                print(process.communicate()[0])
    assert process.returncode == DOCUMENTED_SIGTERM_EXIT, output
    assert "ingest_interrupted" in output
    assert rows(db, "SELECT status FROM corpus_versions") == [("rejected",)]


def test_refuses_a_text_search_configuration_postgres_lacks(
    db: str, tmp_path: Path, make_domain: DomainFactory
) -> None:
    # F01-T14 AC3: checked before the run writes anything.
    name = make_domain(
        "klingon",
        {
            "domain.yaml": (
                "name: klingon\nlanguages: {en: english, es: klingon}\n"
                "language_names: {en: English, es: Klingon}\ndocument_kinds: [manual]\n"
            )
        },
        from_sample=True,
    )
    result = run_ingest(db, tmp_path / "data", domain=name, domains_dir=make_domain.folder)
    assert result.returncode == 1
    assert "klingon" in result.stderr
    assert rows(db, "SELECT version FROM corpus_versions") == []


# -- F05-T31 AC1: a linked short run, checked again at activation ------------------------------------------

ZORZO_EVALS = ROOT / "domains" / "zorzo" / "src" / "domain_zorzo" / "evals"
FINGERPRINTS = fingerprints(
    load_eval_set("zorzo", load_domain("zorzo").languages), load_eval_config(ROOT / "config" / "evals.yaml")
)
CURRENT_FINGERPRINTS = {"ruler": FINGERPRINTS.ruler, "cases": dict(FINGERPRINTS.cases)}
CHANGED = "faq-en"  # the fixture corpus document the candidate changes
SHORT_RUN_MAX_DOCUMENTS = 4  # config/evals.yaml


def _chosen() -> list[str]:
    """The zorzo eval set's base set (its nightly subset) and each case expecting `CHANGED`, read from the
    files as written, in the eval set's order."""
    subset = yaml.safe_load((ZORZO_EVALS / "nightly.yaml").read_text())
    chosen: list[str] = []
    for dataset in DATASETS:
        for case in yaml.safe_load((ZORZO_EVALS / f"{dataset}.yaml").read_text()):
            if case["id"] in subset.get(dataset, []) or CHANGED in case["expect"].get("sources", []):
                chosen.append(f"{dataset}/{case['id']}")
    return chosen


def _active_and_short(
    db: str,
    source: Path,
    tmp_path: Path,
    *,
    active_run: dict[str, Any] | None = None,
    edit: Callable[[Path], None] | None = None,
    **short: Any,
) -> tuple[int, int, int]:
    """Version 1 active, linked to a full run (`active_run` changes its fields), and version 2, the fixture
    corpus with `CHANGED` changed (and `edit` made to it), linked to a passing short run that asked every
    chosen case and swept version 1 (`short` changes its fields). Returns both versions and the short run's
    id."""
    active = candidate(db, source, tmp_path)
    seed_run(db, active, **{"fingerprints": CURRENT_FINGERPRINTS, **(active_run or {})})
    rows(db, "UPDATE corpus_versions SET status = 'active' WHERE version = %s RETURNING version", active)
    changed = source / f"{CHANGED}.md"
    changed.write_text(changed.read_text() + "\nOne more line.\n")
    if edit is not None:
        edit(source)
    version = candidate(db, source, tmp_path)
    fields: dict[str, Any] = {
        "run_kind": "short",
        "fingerprints": CURRENT_FINGERPRINTS,
        "asked": _chosen(),
        "swept": active,
        **short,
    }
    return active, version, seed_run(db, version, **fields)


def test_activates_a_candidate_with_a_short_run_that_asked_every_chosen_case(
    db: str, source: Path, tmp_path: Path, s3_tls: S3Tls
) -> None:
    assert len(_chosen()) > len(yaml.safe_load((ZORZO_EVALS / "nightly.yaml").read_text()))
    active, version, _ = _active_and_short(db, source, tmp_path)
    run = activate_in_production(db, version, tmp_path, s3_tls)
    assert run.code == 0, run.output
    assert (status(db, active), status(db, version)) == ("retired", "active")


def test_refuses_a_short_run_that_misses_a_chosen_case_naming_it(
    db: str, source: Path, tmp_path: Path, s3_tls: S3Tls
) -> None:
    chosen = _chosen()
    missed = [case for case in chosen if case.endswith(tuple(f"/{c}" for c in _expecting_changed()))][:1]
    assert missed  # a case the change chose, not one of the base set's
    _, version, run_id = _active_and_short(
        db, source, tmp_path, asked=[case for case in chosen if case not in missed]
    )
    run = activate_in_production(db, version, tmp_path, s3_tls)
    assert run.code == 1, run.output
    assert f"the linked short run {run_id} didn't ask {missed[0]}" in run.output
    assert status(db, version) == "candidate"


def _expecting_changed() -> set[str]:
    found: set[str] = set()
    for dataset in DATASETS:
        for case in yaml.safe_load((ZORZO_EVALS / f"{dataset}.yaml").read_text()):
            if CHANGED in case["expect"].get("sources", []):
                found.add(case["id"])
    return found


def _remove_a_document(source: Path) -> None:
    (source / "site-en.md").unlink()


def _add_documents(source: Path) -> None:
    for n in range(SHORT_RUN_MAX_DOCUMENTS + 1):
        write_doc(source, f"extra-{n}.md", f"Extra document {n}.")


@pytest.mark.parametrize(
    ("change", "reason"),
    [
        ({"active_run": {"config": OLD_CONFIG}}, "a full run is needed (models config changed)"),
        ({"active_run": {"judge": JUDGE_2}, "agreement": 1.0}, "a full run is needed (eval judge changed)"),
        ({"edit": _remove_a_document}, "a full run is needed (documents removed: site-design)"),
        (
            {"edit": _add_documents},
            f"a full run is needed (6 documents changed or new, more than SHORT_RUN_MAX_DOCUMENTS"
            f" ({SHORT_RUN_MAX_DOCUMENTS}))",
        ),
        ({"active_run": {"fingerprints": None}}, "has no fingerprints"),
        (
            {"active_run": {"fingerprints": {**CURRENT_FINGERPRINTS, "ruler": "f" * 12}}},
            "a full run is needed (eval ruler changed)",
        ),
        ({"swept": 99}, "swept version 99, and version"),
    ],
    ids=["models", "judge", "removed", "too many", "no fingerprints", "ruler", "another active version"],
)
def test_refuses_a_short_run_when_the_change_needs_a_full_run_naming_the_reason(
    db: str, source: Path, tmp_path: Path, change: dict[str, Any], reason: str, s3_tls: S3Tls
) -> None:
    active, version, run_id = _active_and_short(db, source, tmp_path, **change)
    run = activate_in_production(db, version, tmp_path, s3_tls)
    assert run.code == 1, run.output
    assert "activation_refused" in run.output and f"short run {run_id}" in run.output
    assert reason in run.output
    assert (status(db, active), status(db, version)) == ("active", "candidate")
