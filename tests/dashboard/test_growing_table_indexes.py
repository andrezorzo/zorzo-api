"""F02-T31 AC2: the retention steps and the newest-snapshot reads use the new indexes.

The statements are the ones the code really sends: the retention job runs in process and the two pages render
through Django's test client, with every statement captured, then each statement on an indexed table is
explained. No planner setting is changed: the test proves the planner chooses the index on a table seeded in
the shape a nightly run and a page render meet, then `ANALYZE`d.
"""

import json
import re
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import psycopg
import pytest
from rag_core.adapters.answer_cache import LOOKUP
from rag_core.adapters.pgvector_store import to_vector

from tests.conftest import bind_dashboard, create_migrated_database, drop_database
from tests.dashboard.conftest import PLAIN_STATIC_STORAGE, visible_text

# The seeds of the plan's AC2: one day past each window (`RETENTION_QUESTIONS` 90 days, `CACHE_TTL` 60 days),
# and both snapshot sources every 15 minutes for 30 days.
ROWS_A_DAY = 20
QUESTION_DAYS = 91
CACHE_DAYS = 61
CACHE_TTL_DAYS = 60
SNAPSHOT_EVERY_MIN = 15
SNAPSHOT_DAYS = 30
SNAPSHOTS_A_DAY = 24 * 60 // SNAPSHOT_EVERY_MIN
SNAPSHOTS_PER_SOURCE = SNAPSHOTS_A_DAY * SNAPSHOT_DAYS
# The newest snapshot is a minute old.
NEWEST_SNAPSHOT_AGE = "1 minute"
# Each seeded day's rows sit half a day inside it, away from the window's edge.
HALF_DAY = "12 hours"
# The rows past their window: the oldest seeded day of each table.
DELETED_A_TABLE = 20
MODEL_CONFIG_VERSION = "m"
EMBEDDING_DIM = 1024
LOOKUP_SIMILARITY = 0.95  # `cache_similarity` in `config/limits.yaml`; the plan doesn't depend on it

# The newest snapshot of each source differs from every older one, so a page showing an older row fails.
NEWEST_UPTIME = {"uptime_percent": 99.96, "from": "2026-11-09T10:00:00Z", "to": "2026-12-09T10:00:00Z"}
OLDER_UPTIME = {"uptime_percent": 97.5, "from": "2026-12-02T10:00:00Z", "to": "2026-12-09T10:00:00Z"}
NEWEST_STATS = {
    "runs": 1240,
    "latency_p50_s": 2.345,
    "latency_p99_s": 9.876,
    "error_rate": 0.054,
    "from": "2026-11-25T10:00:00Z",
    "to": "2026-12-09T10:00:00Z",
}
OLDER_STATS = {**NEWEST_STATS, "runs": 7, "latency_p50_s": 1.0, "latency_p99_s": 3.0, "error_rate": 0.5}
UPTIME_SHOWN = "Uptime 30 d 99.9%"
STATS_SHOWN = "Traces 1,240 Median latency 2.3 s p99 latency 9.9 s Error rate 5.4%"

# The index each statement on an indexed table must read through.
NEW_INDEX = {
    "questions_log": "questions_log_created_at",
    "answer_cache": "answer_cache_expires_at",
    "external_snapshots": "external_snapshots_newest",
}
# The statements expected on them: one delete each, and one newest-row read per page.
STATEMENTS_A_TABLE = {"questions_log": 1, "answer_cache": 1, "external_snapshots": 2}
INDEX_SCANS = ("Index Scan", "Index Only Scan", "Bitmap Index Scan")
TABLE = re.compile(r'\b(?:FROM|INTO|UPDATE)\s+"?(questions_log|answer_cache|external_snapshots)"?\b', re.I)


def seed_questions(url: str) -> None:
    """`questions_log`: 91 days at 20 rows a day, `ANALYZE`d."""
    with psycopg.connect(url) as conn:
        conn.execute(
            "INSERT INTO questions_log (created_at, question_scrubbed, outcome) "
            "SELECT now() - make_interval(days => day) - %s::interval, 'q', 'answered' "
            "FROM generate_series(0, %s - 1) day, generate_series(1, %s) n",
            (HALF_DAY, QUESTION_DAYS, ROWS_A_DAY),
        )
        conn.execute("ANALYZE questions_log")


def seed_answer_cache(url: str) -> int:
    """`answer_cache`: 61 days at 20 entries a day with a 60-day `expires_at`, `ANALYZE`d; returns their
    corpus version."""
    with psycopg.connect(url) as conn:
        row = conn.execute(
            "INSERT INTO corpus_versions (embed_model_tag, status) VALUES ('m', 'active') RETURNING version"
        ).fetchone()
        assert row is not None
        version = int(row[0])
        conn.execute(
            "INSERT INTO answer_cache (question_scrubbed, lang, corpus_version, model_config_version, "
            "answer, created_at, expires_at, embedding) "
            "SELECT 'q', 'en', %s, %s, '[]', written, written + make_interval(days => %s), "
            "array_fill(0.1, ARRAY[%s])::vector "
            "FROM (SELECT now() - make_interval(days => day) - %s::interval AS written "
            "FROM generate_series(0, %s - 1) day, generate_series(1, %s) n) entries",
            (
                version,
                MODEL_CONFIG_VERSION,
                CACHE_TTL_DAYS,
                EMBEDDING_DIM,
                HALF_DAY,
                CACHE_DAYS,
                ROWS_A_DAY,
            ),
        )
        conn.execute("ANALYZE answer_cache")
    return version


def seed_snapshots(url: str) -> None:
    """`external_snapshots`: both sources every 15 minutes for 30 days, `ANALYZE`d."""
    with psycopg.connect(url) as conn:
        for source, kind, newest, older in (
            ("uptimerobot", "uptime", NEWEST_UPTIME, OLDER_UPTIME),
            ("langsmith", "project_stats", NEWEST_STATS, OLDER_STATS),
        ):
            conn.execute(
                "INSERT INTO external_snapshots (taken_at, source, kind, payload) "
                "SELECT now() - %s::interval - make_interval(mins => %s * k), %s, %s, "
                "CASE WHEN k = 0 THEN %s::jsonb ELSE %s::jsonb END "
                "FROM generate_series(0, %s - 1) k",
                (
                    NEWEST_SNAPSHOT_AGE,
                    SNAPSHOT_EVERY_MIN,
                    source,
                    kind,
                    json.dumps(newest),
                    json.dumps(older),
                    SNAPSHOTS_PER_SOURCE,
                ),
            )
        conn.execute("ANALYZE external_snapshots")


def count(url: str, table: str) -> int:
    with psycopg.connect(url) as conn:
        row = conn.execute(f"SELECT count(*) FROM {table}").fetchone()
    assert row is not None
    return int(row[0])


def index_names(plan: Any) -> set[str]:
    """The indexes scanned anywhere in an `EXPLAIN (FORMAT JSON)` plan."""
    names = set()
    if plan.get("Node Type") in INDEX_SCANS:
        names.add(plan["Index Name"])
    for child in plan.get("Plans", []):
        names |= index_names(child)
    return names


def explained(url: str, statement: str) -> set[str]:
    with psycopg.connect(url) as conn:
        row = conn.execute(f"EXPLAIN (FORMAT JSON) {statement}").fetchone()
    assert row is not None
    return index_names(row[0][0]["Plan"])


@pytest.fixture
def db() -> Iterator[str]:
    url = create_migrated_database()
    yield url
    drop_database(url)


@pytest.fixture
def client(db: str, tmp_path: Path) -> Iterator[Any]:
    """Django's test client bound to the test's own database, with production's DEBUG off and the plain
    static storage, as on the evals page."""
    bind_dashboard(db)
    from django.conf import settings
    from django.test import Client, override_settings

    storages = {**settings.STORAGES, "staticfiles": {"BACKEND": PLAIN_STATIC_STORAGE}}
    with override_settings(DEBUG=False, STORAGES=storages, STATIC_ROOT=tmp_path):
        yield Client()


def test_the_retention_steps_and_the_newest_snapshot_reads_use_the_new_indexes(client: Any, db: str) -> None:
    seed_questions(db)
    seed_answer_cache(db)
    seed_snapshots(db)
    from data import retention
    from django.conf import settings
    from django.db import connection
    from django.test.utils import CaptureQueriesContext
    from rag_dashboard.limits import read_limits

    limits = read_limits(settings.LIMITS_FILE, retention.RETENTION_NAMES)
    with CaptureQueriesContext(connection) as captured:
        results = retention.run(limits)
        status = client.get("/dash/")
        evals = client.get("/dash/evals")

    assert [r.name for r in results if r.error is not None] == []
    deleted = {r.name: r.deleted for r in results}
    assert deleted["questions_log"] == DELETED_A_TABLE
    assert deleted["answer_cache"] == DELETED_A_TABLE
    assert count(db, "questions_log") == QUESTION_DAYS * ROWS_A_DAY - DELETED_A_TABLE
    assert count(db, "answer_cache") == CACHE_DAYS * ROWS_A_DAY - DELETED_A_TABLE
    assert status.status_code == evals.status_code == 200
    assert UPTIME_SHOWN in visible_text(status.content.decode())
    assert STATS_SHOWN in visible_text(evals.content.decode())

    seen: dict[str, int] = {}
    for query in captured.captured_queries:
        found = TABLE.search(query["sql"])
        if found is None:
            continue
        table = found.group(1)
        seen[table] = seen.get(table, 0) + 1
        assert NEW_INDEX[table] in explained(db, query["sql"]), query["sql"]
    assert seen == STATEMENTS_A_TABLE


def test_the_answer_cache_lookup_keeps_its_plan(db: str) -> None:
    version = seed_answer_cache(db)
    statement = LOOKUP.bindparams(
        vector=to_vector([0.1] * EMBEDDING_DIM),
        lang="en",
        corpus_version=version,
        model_config_version=MODEL_CONFIG_VERSION,
        min_similarity=LOOKUP_SIMILARITY,
    ).compile(compile_kwargs={"literal_binds": True})

    assert NEW_INDEX["answer_cache"] not in explained(db, str(statement))
