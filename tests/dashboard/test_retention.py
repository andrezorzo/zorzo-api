"""F01-T15: the nightly retention command (LLD "6.11 Retention") against a migrated database.

Rows are aged by writing old timestamps against the database clock, each at least `MARGIN` away from its
limit, so a test never lands on the boundary.
"""

import os
import subprocess
import sys
from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
from pathlib import Path

import psycopg
import pytest
import yaml
from langchain_core.runnables import RunnableConfig
from langgraph.checkpoint.base import empty_checkpoint
from rag_core.adapters.postgres import checkpoint_setup_connection, open_checkpoint_pool
from rag_core.agent import memory

from tests.conftest import create_migrated_database, drop_database

ROOT = Path(__file__).resolve().parents[2]
LIMITS = yaml.safe_load((ROOT / "config/limits.yaml").read_text())
MARGIN_S = 600  # seconds between a seeded row and its limit; well under the shortest window (SESSION_TTL)
HOUR_S = 3600


@pytest.fixture
def db() -> Iterator[str]:
    url = create_migrated_database()
    yield url
    drop_database(url)


def run_retention(url: str, **env: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(ROOT / "apps/dashboard/manage.py"), "retention"],
        cwd=ROOT,
        env={**os.environ, "DATABASE_URL": url, "APP_ENV": "local", **env},
        capture_output=True,
        text=True,
        timeout=60,
    )


def ago(seconds: float) -> str:
    """A SQL expression for the database time `seconds` ago."""
    return f"now() - make_interval(secs => {seconds})"


def past(window: float) -> str:
    return ago(window + MARGIN_S)


def inside(window: float) -> str:
    return ago(window - MARGIN_S)


def ids(url: str, table: str, column: str = "id") -> set[object]:
    with psycopg.connect(url) as conn:
        return {row[0] for row in conn.execute(f"SELECT {column} FROM {table}")}


def seed_trace(conn: psycopg.Connection, expires_at: str) -> str:
    row = conn.execute(
        f"INSERT INTO public_traces (expires_at, outcome) VALUES ({expires_at}, 'answered') RETURNING id"
    ).fetchone()
    assert row
    trace_id = str(row[0])
    conn.execute(
        "INSERT INTO trace_spans (trace_id, step, started_at, latency_ms) VALUES (%s, 'answer', now(), 1)",
        (trace_id,),
    )
    return trace_id


def seed_question(conn: psycopg.Connection, created_at: str, trace_id: str | None = None) -> int:
    row = conn.execute(
        "INSERT INTO questions_log (trace_id, created_at, question_scrubbed, outcome) "
        f"VALUES (%s, {created_at}, 'q', 'answered') RETURNING id",
        (trace_id,),
    ).fetchone()
    assert row
    return int(row[0])


def seed_version(
    conn: psycopg.Connection, status: str, created_at: str = "now()", activated_at: str = "NULL"
) -> int:
    """A version with one document and one chunk."""
    row = conn.execute(
        "INSERT INTO corpus_versions (status, embed_model_tag, created_at, activated_at) "
        f"VALUES (%s, 'tag', {created_at}, {activated_at}) RETURNING version",
        (status,),
    ).fetchone()
    assert row
    version = int(row[0])
    document = conn.execute(
        "INSERT INTO documents (corpus_version, doc_key, title, kind, lang, authority, hash) "
        "VALUES (%s, 'doc', 'Doc', 'faq', 'en', 1, 'h') RETURNING id",
        (version,),
    ).fetchone()
    assert document
    conn.execute(
        "INSERT INTO chunks (document_id, corpus_version, heading_path, content, tokens, hash, embedding, "
        "tsv) VALUES (%s, %s, '', 'text', 1, %s, array_fill(0.1, ARRAY[1024])::vector, ''::tsvector)",
        (document[0], version, f"chunk-{version}"),
    )
    return version


def seed_cache(conn: psycopg.Connection, version: int, expires_at: str, trace_id: str | None = None) -> int:
    row = conn.execute(
        "INSERT INTO answer_cache (question_scrubbed, lang, corpus_version, model_config_version, answer, "
        f"trace_id, expires_at, embedding) VALUES ('q', 'en', %s, 'm', '[]', %s, {expires_at}, "
        "array_fill(0.1, ARRAY[1024])::vector) RETURNING id",
        (version, trace_id),
    ).fetchone()
    assert row
    return int(row[0])


def seed_log(conn: psycopg.Connection, at: str) -> int:
    row = conn.execute(
        "INSERT INTO log_events (at, level, source, component, event) "
        f"VALUES ({at}, 'info', 'app', 'gate', 'rate_limited') RETURNING id"
    ).fetchone()
    assert row
    return int(row[0])


# -- AC1: questions, traces, logs and cached answers past their windows ----------------------------------


def test_rows_past_their_window_are_deleted_and_the_others_stay(db: str) -> None:
    with psycopg.connect(db) as conn:
        version = seed_version(conn, "active")
        old_trace = seed_trace(conn, ago(MARGIN_S))
        new_trace = seed_trace(conn, ago(-MARGIN_S))
        seed_question(conn, past(LIMITS["retention_questions"]))
        new_question = seed_question(conn, inside(LIMITS["retention_questions"]))
        seed_log(conn, past(LIMITS["retention_logs"]))
        new_log = seed_log(conn, inside(LIMITS["retention_logs"]))
        seed_cache(conn, version, ago(MARGIN_S), old_trace)
        new_cache = seed_cache(conn, version, ago(-MARGIN_S))

    result = run_retention(db)

    assert result.returncode == 0, result.stdout + result.stderr
    assert {str(t) for t in ids(db, "public_traces")} == {new_trace}
    assert {str(t) for t in ids(db, "trace_spans", "trace_id")} == {new_trace}
    assert ids(db, "questions_log") == {new_question}
    assert ids(db, "log_events") == {new_log}
    assert ids(db, "answer_cache") == {new_cache}


def test_a_questions_log_row_outlives_its_trace(db: str) -> None:
    with psycopg.connect(db) as conn:
        trace = seed_trace(conn, ago(MARGIN_S))
        question = seed_question(conn, inside(LIMITS["retention_questions"]), trace)

    result = run_retention(db)

    assert result.returncode == 0, result.stdout + result.stderr
    assert ids(db, "public_traces") == set()
    with psycopg.connect(db) as conn:
        row = conn.execute("SELECT trace_id FROM questions_log WHERE id = %s", (question,)).fetchone()
    assert row == (None,)


# -- AC7: defense events ------------------------------------------------------------------------------------


def seed_defense(conn: psycopg.Connection, created_at: str) -> int:
    row = conn.execute(
        "INSERT INTO defense_events (created_at, layer, category, action) "
        f"VALUES ({created_at}, 'L1', 'injection', 'blocked') RETURNING id"
    ).fetchone()
    assert row
    return int(row[0])


def test_old_defense_events_are_deleted(db: str) -> None:
    with psycopg.connect(db) as conn:
        seed_defense(conn, past(LIMITS["retention_defense_events"]))
        recent = seed_defense(conn, inside(LIMITS["retention_defense_events"]))

    result = run_retention(db)

    assert result.returncode == 0, result.stdout + result.stderr
    assert ids(db, "defense_events") == {recent}


# -- AC3: rate buckets ------------------------------------------------------------------------------------


def seed_bucket(conn: psycopg.Connection, key: str, refilled_at: str) -> None:
    conn.execute(f"INSERT INTO rate_buckets (key, tokens, refilled_at) VALUES (%s, 1, {refilled_at})", (key,))


def test_rate_buckets_idle_for_a_day_are_deleted(db: str) -> None:
    with psycopg.connect(db) as conn:
        seed_bucket(conn, "idle", ago(25 * HOUR_S))
        seed_bucket(conn, "recent", ago(23 * HOUR_S))

    result = run_retention(db)

    assert result.returncode == 0, result.stdout + result.stderr
    assert ids(db, "rate_buckets", "key") == {"recent"}


# -- AC2: corpus versions -----------------------------------------------------------------------------------


def version_rows(url: str) -> dict[str, set[object]]:
    return {
        table: ids(url, table, "corpus_version" if table != "corpus_versions" else "version")
        for table in ("corpus_versions", "documents", "chunks")
    }


def test_old_retired_and_rejected_versions_go_with_their_documents_and_chunks(db: str) -> None:
    window = LIMITS["retention_retired_versions"]
    with psycopg.connect(db) as conn:
        # Each activation retires the version before it: version 1 was retired when version 2 was
        # activated, past the window; version 2 when version 3 was, inside it.
        seed_version(conn, "retired", past(2 * window), past(2 * window))
        second = seed_version(conn, "retired", past(window), past(window))
        third = seed_version(conn, "active", inside(window), inside(window))
        seed_version(conn, "rejected", past(window))
        new_rejected = seed_version(conn, "rejected", inside(window))

    result = run_retention(db)

    assert result.returncode == 0, result.stdout + result.stderr
    kept = {second, third, new_rejected}
    assert version_rows(db) == {"corpus_versions": kept, "documents": kept, "chunks": kept}


def test_a_retired_version_is_aged_from_the_next_activation_in_time(db: str) -> None:
    window = LIMITS["retention_retired_versions"]
    with psycopg.connect(db) as conn:
        # Activated 6, then the older candidate 5 (retiring 6), then 7 (retiring 5): 5 retired when 7 was
        # activated, inside the window, though 6 (a higher number) was activated past it.
        five = seed_version(conn, "retired", past(3 * window), past(2 * window))
        seed_version(conn, "retired", past(3 * window), past(3 * window))
        seven = seed_version(conn, "active", past(3 * window), inside(window))

    result = run_retention(db)

    assert result.returncode == 0, result.stdout + result.stderr
    # 6 retired when 5 was activated, past the window.
    kept = {five, seven}
    assert version_rows(db) == {"corpus_versions": kept, "documents": kept, "chunks": kept}


def test_the_active_version_and_candidates_are_never_deleted(db: str) -> None:
    window = LIMITS["retention_retired_versions"]
    with psycopg.connect(db) as conn:
        active = seed_version(conn, "active", past(2 * window), past(2 * window))
        # A candidate whose eval failed is never activated and has no end state (LLD "6.11 Retention").
        candidate = seed_version(conn, "candidate", past(window))

    result = run_retention(db)

    assert result.returncode == 0, result.stdout + result.stderr
    kept = {active, candidate}
    assert version_rows(db) == {"corpus_versions": kept, "documents": kept, "chunks": kept}


# -- AC4: LangGraph threads -------------------------------------------------------------------------------


async def store_conversation(url: str, thread_id: str, ages_s: list[float]) -> None:
    """One checkpoint per age (oldest first), each with its blob and a pending write, stored by the library's
    own saver as the API stores a conversation."""
    async with checkpoint_setup_connection(url) as conn:
        await memory.setup(conn)
    pool = await open_checkpoint_pool(url)
    try:
        saver = memory.checkpointer(pool)
        config: RunnableConfig = {"configurable": {"thread_id": thread_id, "checkpoint_ns": ""}}
        version = None
        for step, age in enumerate(ages_s):
            version = saver.get_next_version(version, None)
            checkpoint = empty_checkpoint()
            checkpoint["ts"] = (datetime.now(UTC) - timedelta(seconds=age)).isoformat()
            checkpoint["channel_values"] = {"conversation": {"turns": [f"turn {step}"]}}
            checkpoint["channel_versions"] = {"conversation": version}
            config = await saver.aput(config, checkpoint, {}, {"conversation": version})
            await saver.aput_writes(config, [("conversation", {"turns": []})], task_id=f"task-{step}")
    finally:
        await pool.close()


def thread_rows(url: str, thread_id: str) -> dict[str, int]:
    """The thread's rows in every table of the `langgraph` schema that has a `thread_id` column, listed from
    the catalog, so a table a later library version adds is counted too."""
    with psycopg.connect(url) as conn:
        tables = [
            row[0]
            for row in conn.execute(
                "SELECT table_name FROM information_schema.columns "
                "WHERE table_schema = 'langgraph' AND column_name = 'thread_id'"
            )
        ]
        counts = {}
        for table in tables:
            row = conn.execute(
                f'SELECT count(*) FROM langgraph."{table}" WHERE thread_id = %s', (thread_id,)
            ).fetchone()
            assert row
            counts[table] = int(row[0])
    return counts


async def test_an_idle_conversation_is_deleted_from_every_langgraph_table(db: str) -> None:
    ttl = LIMITS["session_ttl"]
    await store_conversation(db, "idle", [ttl + 2 * MARGIN_S, ttl + MARGIN_S])
    before = thread_rows(db, "idle")
    assert {"checkpoints", "checkpoint_blobs", "checkpoint_writes"} <= set(before)
    assert all(before.values())

    result = run_retention(db)

    assert result.returncode == 0, result.stdout + result.stderr
    assert thread_rows(db, "idle") == dict.fromkeys(before, 0)
    assert "langgraph: 1 threads" in result.stdout.splitlines()  # counted in threads, not rows


async def test_a_conversation_with_a_newer_checkpoint_keeps_every_row(db: str) -> None:
    ttl = LIMITS["session_ttl"]
    await store_conversation(db, "idle", [ttl + MARGIN_S])
    await store_conversation(db, "active", [ttl + MARGIN_S, ttl - MARGIN_S])
    before = thread_rows(db, "active")

    result = run_retention(db)

    assert result.returncode == 0, result.stdout + result.stderr
    assert thread_rows(db, "active") == before
    assert not any(thread_rows(db, "idle").values())


def test_a_database_without_the_langgraph_schema(db: str) -> None:
    with psycopg.connect(db) as conn:
        seed_log(conn, past(LIMITS["retention_logs"]))

    result = run_retention(db)

    assert result.returncode == 0, result.stdout + result.stderr
    assert ids(db, "log_events") == set()
    assert "log_events: 1 rows" in result.stdout.splitlines()
    assert "langgraph: 0 threads" in result.stdout.splitlines()


# -- AC5: repeat runs and failures ------------------------------------------------------------------------

STEP_NAMES = {
    "public_traces",
    "questions_log",
    "log_events",
    "defense_events",
    "answer_cache",
    "rate_buckets",
    "corpus_versions",
    "langgraph",
}
TABLES = (
    "public_traces",
    "trace_spans",
    "questions_log",
    "log_events",
    "defense_events",
    "answer_cache",
    "corpus_versions",
    "documents",
    "chunks",
    "langgraph.checkpoints",
    "langgraph.checkpoint_blobs",
    "langgraph.checkpoint_writes",
)


async def seed_every_kind(url: str) -> None:
    """A row past its window, and one inside it, of every kind the job deletes."""
    ttl = LIMITS["session_ttl"]
    versions = LIMITS["retention_retired_versions"]
    with psycopg.connect(url) as conn:
        seed_version(conn, "rejected", past(versions))
        active = seed_version(conn, "active", inside(versions), inside(versions))
        for expires_at in (ago(MARGIN_S), ago(-MARGIN_S)):
            seed_cache(conn, active, expires_at, seed_trace(conn, expires_at))
        for at in (past(LIMITS["retention_questions"]), inside(LIMITS["retention_questions"])):
            seed_question(conn, at)
        for at in (past(LIMITS["retention_logs"]), inside(LIMITS["retention_logs"])):
            seed_log(conn, at)
        for at in (past(LIMITS["retention_defense_events"]), inside(LIMITS["retention_defense_events"])):
            seed_defense(conn, at)
        seed_bucket(conn, "idle", ago(25 * HOUR_S))
        seed_bucket(conn, "recent", ago(23 * HOUR_S))
    await store_conversation(url, "idle", [ttl + MARGIN_S])
    await store_conversation(url, "active", [ttl - MARGIN_S])


def snapshot(url: str) -> dict[str, list[tuple[object, ...]]]:
    with psycopg.connect(url) as conn:
        return {
            table: sorted(conn.execute(f"SELECT * FROM {table}").fetchall(), key=repr)
            for table in (*TABLES, "rate_buckets")
        }


def counts(output: str) -> dict[str, int]:
    """The command's `step: <count> <unit>` lines."""
    pairs = (line.split(": ") for line in output.splitlines())
    return {name: int(count.split()[0]) for name, count in pairs}


async def test_a_second_run_deletes_nothing_more(db: str) -> None:
    await seed_every_kind(db)

    first = run_retention(db)
    after_first = snapshot(db)
    second = run_retention(db)

    assert first.returncode == 0, first.stdout + first.stderr
    assert all(counts(first.stdout).values())
    assert second.returncode == 0, second.stdout + second.stderr
    assert counts(second.stdout) == dict.fromkeys(STEP_NAMES, 0)
    assert snapshot(db) == after_first


def failures(url: str) -> list[tuple[object, ...]]:
    with psycopg.connect(url) as conn:
        return conn.execute(
            "SELECT level, source, component, event, fields FROM log_events WHERE event = 'retention_failed'"
        ).fetchall()


def test_a_failed_step_is_logged_and_the_next_run_catches_up(db: str) -> None:
    with psycopg.connect(db) as conn:
        seed_bucket(conn, "idle", ago(25 * HOUR_S))
        seed_log(conn, past(LIMITS["retention_logs"]))

    with psycopg.connect(db) as holder:
        holder.execute("LOCK TABLE rate_buckets IN ACCESS EXCLUSIVE MODE")
        failed = run_retention(db)
        holder.rollback()

    assert failed.returncode != 0
    assert "rate_buckets" not in counts(failed.stdout)
    assert counts(failed.stdout)["log_events"] == 1
    assert failures(db) == [
        (
            "error",
            "app",
            "retention",
            "retention_failed",
            {"step": "rate_buckets", "error": "LockNotAvailable", "sqlstate": "55P03"},
        )
    ]

    again = run_retention(db)

    assert again.returncode == 0, again.stdout + again.stderr
    assert ids(db, "rate_buckets", "key") == set()


WITHOUT_SESSION_TTL = {k: v for k, v in LIMITS.items() if k != "session_ttl"}


@pytest.mark.parametrize(
    "values",
    [
        pytest.param(WITHOUT_SESSION_TTL, id="missing value"),
        # A units slip (90 meant as days) would delete every question older than 90 seconds.
        pytest.param({**LIMITS, "retention_questions": 90}, id="retention below a day"),
        pytest.param({**LIMITS, "session_ttl": 30}, id="session ttl below a minute"),
    ],
)
def test_an_invalid_limits_file_stops_the_run(db: str, tmp_path: Path, values: dict[str, object]) -> None:
    limits_file = tmp_path / "limits.yaml"
    limits_file.write_text(yaml.safe_dump(values))
    with psycopg.connect(db) as conn:
        old_log = seed_log(conn, past(LIMITS["retention_logs"]))
        recent_question = seed_question(conn, ago(HOUR_S))

    result = run_retention(db, LIMITS_FILE=str(limits_file))

    assert result.returncode != 0
    assert failures(db) == [
        (
            "error",
            "app",
            "retention",
            "retention_failed",
            {"step": "limits", "error": "LimitsError", "sqlstate": None},
        )
    ]
    assert old_log in ids(db, "log_events")
    assert recent_question in ids(db, "questions_log")


# -- F02-T07 AC2: the gateway state is never retention's ---------------------------------------------------


def test_retention_leaves_the_gateway_state(db: str) -> None:
    with psycopg.connect(db) as conn:
        old_log = seed_log(conn, past(LIMITS["retention_logs"]))
        # A state taken long ago (a process that never came back): stale on the page, but still the row.
        conn.execute(
            "INSERT INTO gateway_states (process_id, seq, taken_at, fresh_until, mode, models_sha256) "
            f"VALUES (gen_random_uuid(), 1, {past(LIMITS['retention_logs'])}, "
            f"{past(LIMITS['retention_logs'])}, 'normal', 'sha')"
        )
        before = conn.execute("SELECT * FROM gateway_states").fetchall()

    result = run_retention(db)

    assert result.returncode == 0, result.stdout + result.stderr
    assert old_log not in ids(db, "log_events")
    with psycopg.connect(db) as conn:
        assert conn.execute("SELECT * FROM gateway_states").fetchall() == before
