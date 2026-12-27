"""F05-T04 (AC4's supporting tests): the backup command, run as a subprocess against a migrated test database
and moto's S3 server (tests/fakes/s3.py). It needs `pg_dump` and `pg_restore` 17 on the PATH
(apps/backup/AGENTS.md, "Prerequisites")."""

import os
import shutil
import subprocess
import sys
from collections.abc import Callable, Iterator
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import psycopg
import pytest
from sqlalchemy import make_url

from tests.conftest import (
    ROOT,
    create_corpus_database,
    create_empty_database,
    create_migrated_database,
    drop_database,
    seed_version,
)
from tests.fakes.s3 import S3Server

BACKUP_BUCKET = "zorzo-backups"
COMMAND_TIMEOUT_S = 120

# Skipped locally without the client tools; in CI (`CI` set), which installs them, a missing one fails.
pytestmark = pytest.mark.skipif(
    not os.environ.get("CI") and (shutil.which("pg_dump") is None or shutil.which("pg_restore") is None),
    reason="needs pg_dump and pg_restore 17 (apps/backup/AGENTS.md)",
)


@pytest.fixture
def db() -> Iterator[str]:
    url = create_migrated_database()
    yield url
    drop_database(url)


def today_key() -> str:
    return f"pg/{datetime.now(UTC).date().isoformat()}.dump"


def backup(
    db: str, s3: S3Server, *args: str, bucket: str = BACKUP_BUCKET, env: dict[str, str] | None = None
) -> subprocess.CompletedProcess[str]:
    """The backup command with only the variables it reads (plus `env`)."""
    return subprocess.run(
        [sys.executable, "-m", "rag_backup", *args],
        cwd=ROOT,
        env={
            "PATH": os.environ["PATH"],
            "HOME": os.environ.get("HOME", "/tmp"),
            "APP_ENV": "local",
            "DATABASE_URL": db,
            "BACKUP_BUCKET": bucket,
            **s3.env("R2_BACKUP_WRITER"),
            **(env or {}),
        },
        capture_output=True,
        text=True,
        timeout=COMMAND_TIMEOUT_S,
    )


def rows(db: str, query: str, *params: object) -> list[tuple[Any, ...]]:
    with psycopg.connect(db) as conn:
        return conn.execute(query, params).fetchall()


def events(db: str, event: str) -> list[dict[str, Any]]:
    found = rows(db, "SELECT level, component, fields FROM log_events WHERE event = %s ORDER BY id", event)
    return [{"level": level, "component": component, **fields} for level, component, fields in found]


def execute(db: str, *statements: str) -> None:
    with psycopg.connect(db, autocommit=True) as conn:
        for statement in statements:
            conn.execute(statement)


def test_a_dump_goes_to_the_bucket_under_its_date(db: str, tmp_path: Path) -> None:
    execute(db, "CREATE SCHEMA langgraph", "CREATE TABLE langgraph.checkpoints (thread_id text)")
    with S3Server([BACKUP_BUCKET]) as s3:
        done = backup(db, s3, "dump")
        assert done.returncode == 0, done.stdout + done.stderr

        assert s3.keys(BACKUP_BUCKET) == [today_key()]
        body, _ = s3.get(BACKUP_BUCKET, today_key())
    dump = tmp_path / "got.dump"
    dump.write_bytes(body)
    listed = subprocess.run(["pg_restore", "--list", str(dump)], capture_output=True, text=True, check=False)
    assert listed.returncode == 0, listed.stderr
    assert "TABLE public corpus_versions" in listed.stdout
    assert "langgraph" not in listed.stdout  # the conversations stay out
    assert events(db, "backup_written") == [
        {"level": "info", "component": "backup", "key": today_key(), "size": len(body)}
    ]


def test_a_second_dump_the_same_day_replaces_it(db: str) -> None:
    with S3Server([BACKUP_BUCKET], record=True) as s3:
        assert backup(db, s3, "dump").returncode == 0
        seed_version(db, status="candidate")  # the second dump differs
        second = backup(db, s3, "dump")
        assert second.returncode == 0, second.stdout + second.stderr

        puts = [r.path for r in s3.requests() if r.method == "PUT"]
        assert puts == [f"/{BACKUP_BUCKET}/{today_key()}"] * 2
        assert s3.keys(BACKUP_BUCKET) == [today_key()]
        body, _ = s3.get(BACKUP_BUCKET, today_key())
    assert events(db, "backup_written")[-1]["size"] == len(body)  # the object is the second dump


def alert(db: str, kind: str) -> tuple[bool, bool] | None:
    """Whether the kind's incident was opened, and whether it is closed; None without a row."""
    found = rows(
        db, "SELECT open_since IS NOT NULL, closed_at IS NOT NULL FROM alert_states WHERE kind = %s", kind
    )
    return (bool(found[0][0]), bool(found[0][1])) if found else None


def test_a_failed_upload_opens_backup_failed_and_the_next_dump_closes_it(db: str) -> None:
    with S3Server([BACKUP_BUCKET]) as s3:
        failed = backup(db, s3, "dump", bucket="zorzo-no-such-bucket")
        assert failed.returncode == 1
        assert alert(db, "backup_failed") == (True, False)
        assert events(db, "backup_failed") == [
            {"level": "error", "component": "backup", "step": "upload", "error": "NoSuchBucket"}
        ]
        assert s3.keys(BACKUP_BUCKET) == []

        done = backup(db, s3, "dump")
        assert done.returncode == 0, done.stdout + done.stderr
    assert alert(db, "backup_failed") == (True, True)
    assert [e["key"] for e in events(db, "backup_written")] == [today_key()]


@pytest.fixture
def corpus_db() -> Iterator[str]:
    """A database with the fixture corpus ingested and active."""
    url = create_corpus_database()
    yield url
    drop_database(url)


def database_exists(url: str, name: str) -> bool:
    return bool(rows(url, "SELECT 1 FROM pg_database WHERE datname = %s", name))


def scratch(url: str) -> str:
    return f"{make_url(url).database}_restore_test"


def test_the_restore_test_restores_the_latest_dump_passes_and_drops_the_scratch_database(
    corpus_db: str,
) -> None:
    with S3Server([BACKUP_BUCKET]) as s3:
        older = f"pg/{(datetime.now(UTC).date() - timedelta(days=1)).isoformat()}.dump"
        s3.client().put_object(Bucket=BACKUP_BUCKET, Key=older, Body=b"not a dump")  # older: never chosen
        assert backup(corpus_db, s3, "dump").returncode == 0

        done = backup(corpus_db, s3, "restore-test")
        assert done.returncode == 0, done.stdout + done.stderr

    [passed] = events(corpus_db, "restore_passed")
    assert passed["key"] == today_key()
    counts = passed["counts"]
    assert counts["corpus_versions"] == 1
    assert counts["chunks"] == rows(corpus_db, "SELECT count(*) FROM chunks")[0][0] > 0
    assert set(counts) >= {"documents", "log_events", "alert_states"}
    assert not database_exists(corpus_db, scratch(corpus_db))
    assert alert(corpus_db, "restore_failed") is None  # nothing was open, so nothing to close


# More copies than the HNSW search's candidate list (pgvector's `hnsw.ef_search`, 40 by default).
REUSED_COPIES = 50
# The fixture corpus is too small for the planner to pick the HNSW index on its own: libpq's PGOPTIONS steers
# the job's own connections onto it (pg_dump and pg_restore get no PG* variable).
HNSW_PATH = {"PGOPTIONS": "-c enable_seqscan=off -c enable_bitmapscan=off -c enable_sort=off"}


def test_the_restore_test_passes_when_another_version_reuses_the_probes_embedding(corpus_db: str) -> None:
    # A retired version holding the probe chunk's vector many times over (an unchanged text keeps its
    # embedding across versions), searched through the HNSW index: the version filter drops those candidates,
    # and the iterative scan keeps the search going until the version's own chunk comes back.
    retired = seed_version(corpus_db, status="retired")
    execute(
        corpus_db,
        f"""
        WITH probe AS (SELECT * FROM chunks ORDER BY id LIMIT 1),
        document AS (
            INSERT INTO documents (doc_key, title, kind, lang, authority, source_url, updated, hash,
                                   corpus_version, status)
            SELECT d.doc_key, d.title, d.kind, d.lang, d.authority, d.source_url, d.updated, d.hash,
                   {retired}, d.status
            FROM documents d JOIN probe ON probe.document_id = d.id
            RETURNING id
        )
        INSERT INTO chunks (heading_path, content, tokens, hash, corpus_version, document_id, embedding, tsv)
        SELECT probe.heading_path, probe.content, probe.tokens, probe.hash || copy, {retired}, document.id,
               probe.embedding, probe.tsv
        FROM probe, document, generate_series(1, {REUSED_COPIES}) AS copy
        """,
    )
    with S3Server([BACKUP_BUCKET]) as s3:
        assert backup(corpus_db, s3, "dump").returncode == 0
        done = backup(corpus_db, s3, "restore-test", env=HNSW_PATH)
        assert done.returncode == 0, done.stdout + done.stderr

    assert len(events(corpus_db, "restore_passed")) == 1


def stale(s3: S3Server) -> None:
    """Moves today's dump to a key older than RESTORE_DUMP_MAX_AGE (2 days)."""
    old = f"pg/{(datetime.now(UTC).date() - timedelta(days=3)).isoformat()}.dump"
    client = s3.client()
    client.copy_object(
        Bucket=BACKUP_BUCKET, Key=old, CopySource={"Bucket": BACKUP_BUCKET, "Key": today_key()}
    )
    client.delete_object(Bucket=BACKUP_BUCKET, Key=today_key())


def broken(s3: S3Server) -> None:
    s3.client().put_object(Bucket=BACKUP_BUCKET, Key=today_key(), Body=b"not a dump")


def emptied(s3: S3Server) -> None:
    s3.client().delete_object(Bucket=BACKUP_BUCKET, Key=today_key())


@pytest.mark.parametrize(
    ("change", "check"), [(emptied, "no_dump"), (stale, "stale_dump"), (broken, "restore")]
)
def test_the_restore_test_fails_and_opens_restore_failed_with_no_dump_a_stale_dump_or_a_dump_that_wont_restore(  # noqa: E501
    corpus_db: str, change: Callable[[S3Server], None], check: str
) -> None:
    with S3Server([BACKUP_BUCKET]) as s3:
        assert backup(corpus_db, s3, "dump").returncode == 0
        change(s3)

        failed = backup(corpus_db, s3, "restore-test")

    assert failed.returncode == 1
    [event] = events(corpus_db, "restore_failed")
    assert (event["level"], event["component"], event["check"]) == ("error", "backup", check)
    assert alert(corpus_db, "restore_failed") == (True, False)
    assert events(corpus_db, "restore_passed") == []
    assert not database_exists(corpus_db, scratch(corpus_db))


@pytest.fixture
def empty_db() -> Iterator[str]:
    """A database with no table, as a rebuild's new server has."""
    url = create_empty_database()
    yield url
    drop_database(url)


def target(url: str) -> dict[str, str]:
    """The recovery's target database, named in the environment, never on the command line."""
    return {"RESTORE_TARGET_URL": url}


def test_restore_refuses_a_database_with_tables(corpus_db: str, db: str, empty_db: str) -> None:
    with S3Server([BACKUP_BUCKET]) as s3:
        assert backup(corpus_db, s3, "dump").returncode == 0
        before = rows(db, "SELECT count(*) FROM corpus_versions")

        refused = backup(corpus_db, s3, "restore", env=target(db))
        assert refused.returncode == 1
        assert "refusing to restore: the target database has tables" in refused.stderr
        assert rows(db, "SELECT count(*) FROM corpus_versions") == before

        # The recovery path itself: an empty database gets the latest dump.
        done = backup(corpus_db, s3, "restore", env=target(empty_db))
        assert done.returncode == 0, done.stdout + done.stderr
    assert rows(empty_db, "SELECT status FROM corpus_versions") == [("active",)]
    assert rows(empty_db, "SELECT count(*) FROM chunks") == rows(corpus_db, "SELECT count(*) FROM chunks")


def test_a_failed_restore_leaves_the_target_empty_so_it_can_be_retried(corpus_db: str, empty_db: str) -> None:
    # A type named like a table of the dump: the target has no table, so the restore starts, and fails at that
    # table, after others were created. One transaction rolls them back.
    execute(empty_db, "CREATE TYPE chunks AS (x integer)")
    with S3Server([BACKUP_BUCKET]) as s3:
        assert backup(corpus_db, s3, "dump").returncode == 0

        failed = backup(corpus_db, s3, "restore", env=target(empty_db))
        assert failed.returncode == 1
        assert rows(empty_db, "SELECT count(*) FROM pg_tables WHERE schemaname = 'public'") == [(0,)]

        execute(empty_db, "DROP TYPE chunks")
        done = backup(corpus_db, s3, "restore", env=target(empty_db))
        assert done.returncode == 0, done.stdout + done.stderr
    assert rows(empty_db, "SELECT count(*) FROM chunks") == rows(corpus_db, "SELECT count(*) FROM chunks")


@pytest.mark.parametrize("env", [{}, {"RESTORE_TARGET_URL": ""}, {"RESTORE_TARGET_URL": "  "}])
def test_restore_refuses_to_start_without_a_target_and_takes_none_on_the_command_line(
    corpus_db: str, empty_db: str, env: dict[str, str]
) -> None:
    with S3Server([BACKUP_BUCKET]) as s3:
        assert backup(corpus_db, s3, "dump").returncode == 0

        refused = backup(corpus_db, s3, "restore", env=env)
        assert refused.returncode == 1
        assert "refusing to restore: set RESTORE_TARGET_URL" in refused.stderr

        # The URL holds the password: an argument would show it in the process list and the shell history.
        argument = backup(corpus_db, s3, "restore", "--target-url", empty_db, env=target(empty_db))
        assert argument.returncode != 0
        assert "unrecognized arguments: --target-url" in argument.stderr
    assert rows(empty_db, "SELECT count(*) FROM pg_tables WHERE schemaname = 'public'") == [(0,)]
