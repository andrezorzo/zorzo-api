"""F05-T04 AC1: an ingest with the R2 adapter writes the version's folder and then the manifest to the data
bucket, against moto's S3 server (tests/fakes/s3.py), with the ingest command run as a subprocess."""

import json
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import psycopg
import pytest
import yaml

from tests.conftest import (
    DATA_BUCKET,
    ROOT,
    copy_database,
    create_migrated_database,
    drop_database,
    ingest_candidate,
    json_line,
    run_ingest,
)
from tests.fakes.s3 import S3Server

FIXTURE_CORPUS = ROOT / "tests/fixtures/corpus"
EXAMPLES = ROOT / "domains/zorzo/src/domain_zorzo/examples.yaml"
MANIFEST = "manifest.json"
HASH_LENGTH = 64
JSON = "application/json"
UNREACHABLE = "http://127.0.0.1:9"  # nothing listens on the discard port


@pytest.fixture
def db() -> Iterator[str]:
    url = create_migrated_database()
    yield url
    drop_database(url)


def r2_env(endpoint_env: dict[str, str]) -> dict[str, str]:
    return {"DATA_PUBLISHER": "r2", "DATA_BUCKET": DATA_BUCKET, **endpoint_env}


def ingest_to(db: str, tmp_path: Path, env: dict[str, str]) -> tuple[int, str, dict[str, Any]]:
    result = run_ingest(db, tmp_path / "data", "--source", str(FIXTURE_CORPUS), "--activate", env=env)
    return result.returncode, result.stdout + result.stderr, json_line(result.stdout, "summary")


def puts(s3: S3Server) -> list[str]:
    """The keys of every PUT, in order, without the bucket."""
    prefix = f"/{DATA_BUCKET}/"
    return [r.path.removeprefix(prefix) for r in s3.requests() if r.method == "PUT"]


def test_writes_the_folder_and_then_the_manifest_to_the_bucket(db: str, tmp_path: Path) -> None:
    with S3Server([DATA_BUCKET], record=True) as s3:
        code, output, summary = ingest_to(db, tmp_path, r2_env(s3.env("R2_DATA_WRITER")))
        assert code == 0, output

        written = puts(s3)
        manifest_body, manifest_type = s3.get(DATA_BUCKET, MANIFEST)
        manifest = json.loads(manifest_body)
        digest = manifest["path"].removeprefix("data/").removesuffix("/")
        assert manifest["path"] == f"data/{digest}/" and len(digest) == HASH_LENGTH
        assert written == [f"{digest}/corpus.json", f"{digest}/examples.json", MANIFEST]
        assert manifest["corpus_version"] == summary["version"]
        assert manifest_type == JSON

        corpus_body, corpus_type = s3.get(DATA_BUCKET, f"{digest}/corpus.json")
        examples_body, examples_type = s3.get(DATA_BUCKET, f"{digest}/examples.json")
    assert (corpus_type, examples_type) == (JSON, JSON)
    corpus = json.loads(corpus_body)
    with psycopg.connect(db) as conn:
        chunk_ids = {
            row[0]
            for row in conn.execute("SELECT id FROM chunks WHERE corpus_version = %s", (summary["version"],))
        }
    assert corpus["corpus_version"] == summary["version"]
    assert {c["id"] for c in corpus["chunks"]} == chunk_ids
    expected = [
        {"id": e["id"], "lang": e["lang"], "text": e["text"]} for e in yaml.safe_load(EXAMPLES.read_text())
    ]
    assert json.loads(examples_body) == expected


def test_publishing_the_same_data_again_writes_the_same_keys(db: str, tmp_path: Path) -> None:
    """The same candidate activated in two copies of one database: the same version, chunks and examples, so
    the same folder, rewritten with the same bytes, and the manifest replaced."""
    version = ingest_candidate(db, tmp_path / "data", FIXTURE_CORPUS)
    twin = copy_database(db)
    try:
        with S3Server([DATA_BUCKET], record=True) as s3:
            env = r2_env(s3.env("R2_DATA_WRITER"))
            first = run_ingest(db, tmp_path / "data", "--activate-version", str(version), env=env)
            assert first.returncode == 0, first.stdout + first.stderr
            keys = s3.keys(DATA_BUCKET)
            corpus = {key: s3.get(DATA_BUCKET, key)[0] for key in keys if key != MANIFEST}

            again = run_ingest(twin, tmp_path / "data", "--activate-version", str(version), env=env)
            assert again.returncode == 0, again.stdout + again.stderr

            assert puts(s3) == [*sorted(corpus), MANIFEST] * 2
            assert s3.keys(DATA_BUCKET) == keys
            assert {key: s3.get(DATA_BUCKET, key)[0] for key in corpus} == corpus
    finally:
        drop_database(twin)


def test_an_unreachable_bucket_fails_the_publish_and_leaves_the_version_active(
    db: str, tmp_path: Path
) -> None:
    with S3Server([DATA_BUCKET], record=True) as s3:
        env = {**r2_env(s3.env("R2_DATA_WRITER")), "R2_ENDPOINT": UNREACHABLE}
        code, output, summary = ingest_to(db, tmp_path, env)
        assert s3.requests() == []  # the server that exists got nothing: no manifest anywhere

    assert code == 1
    assert "publish_failed" in output
    assert summary == {}
    with psycopg.connect(db) as conn:
        assert conn.execute("SELECT status FROM corpus_versions").fetchall() == [("active",)]
