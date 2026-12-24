"""AC3: the Django migrations create every F01 table, and the API reflects them."""

import os
import re
import subprocess
import sys
from typing import get_args

import psycopg
import pytest
from pgvector.sqlalchemy import Vector
from rag_core.ingest.frontmatter import ProjectStatus

from tests.conftest import ROOT, create_migrated_database, drop_database

# F02-T31: the contract's index definitions, written out as `pg_get_indexdef` prints them, not read from the
# models.
GROWING_TABLE_INDEXES = {
    "questions_log_created_at": (
        "CREATE INDEX questions_log_created_at ON public.questions_log USING btree (created_at)"
    ),
    "answer_cache_expires_at": (
        "CREATE INDEX answer_cache_expires_at ON public.answer_cache USING btree (expires_at)"
    ),
    "external_snapshots_newest": (
        "CREATE INDEX external_snapshots_newest ON public.external_snapshots "
        "USING btree (source, kind, taken_at DESC, id DESC)"
    ),
}

# The migration before F02-T31's, and the tables it indexes.
BEFORE_INDEXES = "0013"
INDEXED_TABLES = ("questions_log", "answer_cache", "external_snapshots")
# What `_rows` compares: every column but the cache's 1024-dimension embedding.
COMPARED_COLUMNS = {
    "questions_log": "id, created_at, question_scrubbed, outcome",
    "answer_cache": "id, question_scrubbed, lang, corpus_version, model_config_version, answer, expires_at",
    "external_snapshots": "id, taken_at, source, kind, payload",
}
EMBEDDING_DIM = 1024  # `answer_cache.embedding` and `chunks.embedding`
CACHE_TTL_DAYS = 60  # `answer_cache.expires_at` of a row written by the test
MODEL_CONFIG_VERSION = "v1"

# Independent source of truth: the contract in the F01-T01 plan.
EXPECTED_COLUMNS: dict[str, set[str]] = {
    "corpus_versions": {"version", "status", "embed_model_tag", "created_at", "activated_at", "eval_run_id"},
    "documents": {
        "id",
        "corpus_version",
        "doc_key",
        "title",
        "kind",
        "lang",
        "authority",
        "source_url",
        "updated",
        "hash",
        "status",
    },
    "chunks": {
        "id",
        "document_id",
        "corpus_version",
        "heading_path",
        "content",
        "tokens",
        "hash",
        "embedding",
        "tsv",
    },
    "answer_cache": {
        "id",
        "question_scrubbed",
        "lang",
        "corpus_version",
        "model_config_version",
        "answer",
        "embedding",
        "trace_id",
        "created_at",
        "expires_at",
        "hits",
    },
    "public_traces": {
        "id",
        "created_at",
        "expires_at",
        "outcome",
        "intent",
        "lang",
        "corpus_version",
        "model_config_version",
        "latency_ms",
        "cost_usd",
        "public_ok",
        "removed_at",
        "payload",
        "session_hash",  # F02-T06
    },
    "trace_spans": {
        "id",
        "trace_id",
        "step",
        "started_at",
        "latency_ms",
        "model",
        "provider",
        "fallback_reason",
        "tokens_in",
        "tokens_out",
        "cost_usd",
        *("tool", "argument", "status", "cache_hit", "fetched_at"),  # F04-T01: tool spans
    },
    "trace_removals": {"id", "trace_id", "removed_at", "reason", "removed_by"},  # removed_by: F02-T10
    "questions_log": {"id", "trace_id", "created_at", "question_scrubbed", "intent", "outcome"},
    "defense_events": {"id", "created_at", "trace_id", "layer", "category", "action", "example_scrubbed"},
    "log_events": {"id", "at", "level", "source", "component", "event", "trace_id", "fields"},
    "rate_buckets": {"key", "tokens", "refilled_at"},
    "budget_daily": {"day", "cost_usd", "requests", "paid_disabled_at", "degraded_at"},
    "eval_runs": {
        "id",
        "created_at",
        "corpus_version",
        "model_config_version",
        "run_kind",
        "dataset",
        "metrics",
        "passed",
        "judge_model",  # F01-T11
        "app_env",
        "fingerprints",  # F05-T31
    },
    "eval_results": {
        "id",
        "eval_run_id",
        "question_id",
        "lang",
        "layer",
        "career_fact",
        "passed",
        "reason",
        "expected",
        "answer",
        "dataset",  # F01-T11
        "scores",
        "question",  # F03-T02
        "public_ok_expected",
        "guard_layer_ended",  # F04-T07
        "guard_layer_expected",
    },
    "external_snapshots": {"id", "taken_at", "source", "kind", "payload"},
    "alert_states": {"kind", "open_since", "last_sent_at", "closed_at"},
    # F02-T07: the gateway state the API keeps current for the dashboard.
    "gateway_states": {
        "id",
        "process_id",
        "seq",
        "taken_at",
        "fresh_until",
        "mode",
        "reason",
        "cooldowns",
        "models_sha256",
    },
}


def _columns(url: str) -> dict[str, set[str]]:
    with psycopg.connect(url) as conn:
        rows = conn.execute(
            "SELECT table_name, column_name FROM information_schema.columns WHERE table_schema = 'public'"
        ).fetchall()
    found: dict[str, set[str]] = {}
    for table, column in rows:
        found.setdefault(table, set()).add(column)
    return found


def test_creates_every_f01_table(database_url: str) -> None:
    found = _columns(database_url)
    for table, columns in EXPECTED_COLUMNS.items():
        assert found.get(table) == columns, table


def test_rejects_an_unknown_outcome(database_url: str) -> None:
    with psycopg.connect(database_url) as conn:
        conn.execute(
            "INSERT INTO public_traces (expires_at, outcome) VALUES (now() + interval '1 day', 'answered')"
        )
        with pytest.raises(psycopg.errors.CheckViolation):
            conn.execute(
                "INSERT INTO public_traces (expires_at, outcome) VALUES (now() + interval '1 day', 'other')"
            )
        conn.rollback()
    with psycopg.connect(database_url) as conn, pytest.raises(psycopg.errors.CheckViolation):
        conn.execute("INSERT INTO questions_log (question_scrubbed, outcome) VALUES ('q', 'other')")


def test_a_document_status_outside_the_four_is_refused(database_url: str) -> None:
    insert = (
        "INSERT INTO documents (corpus_version, doc_key, title, kind, lang, authority, hash, status) "
        "VALUES (%s, %s, 'T', 'faq', 'en', 1, 'h', %s)"
    )
    with psycopg.connect(database_url) as conn:
        row = conn.execute(
            "INSERT INTO corpus_versions (embed_model_tag) VALUES ('m') RETURNING version"
        ).fetchone()
        assert row is not None
        for n, status in enumerate(["active", "maintained", "paused", "archived", None]):
            conn.execute(insert, (row[0], f"d{n}", status))
        with pytest.raises(psycopg.errors.CheckViolation):
            conn.execute(insert, (row[0], "other", "dormant"))
        conn.rollback()


def test_the_database_checks_the_cores_project_statuses(database_url: str) -> None:
    """F04-T02: the dashboard writes the core's statuses out (it never imports the core); both stay equal."""
    with psycopg.connect(database_url) as conn:
        row = conn.execute(
            "SELECT pg_get_constraintdef(oid) FROM pg_constraint WHERE conname = 'documents_status_check'"
        ).fetchone()
    assert row is not None
    assert set(re.findall(r"'(\w+)'", row[0])) == set(get_args(ProjectStatus))


def test_accepts_the_error_outcome(database_url: str) -> None:
    """F01-T10 AC4: a bug ends a stream with `error`, which the trace and the log store as it is."""
    with psycopg.connect(database_url) as conn:
        conn.execute(
            "INSERT INTO public_traces (expires_at, outcome) VALUES (now() + interval '1 day', 'error')"
        )
        conn.execute("INSERT INTO questions_log (question_scrubbed, outcome) VALUES ('q', 'error')")


def test_kinds_and_languages_have_no_check_in_the_database(database_url: str) -> None:
    # F01-T14 AC4: they are the domain's (domain.yaml), which the database can't know; the writers check them.
    with psycopg.connect(database_url) as conn:
        row = conn.execute(
            "INSERT INTO corpus_versions (embed_model_tag) VALUES ('m') RETURNING version"
        ).fetchone()
        assert row is not None
        conn.execute(
            "INSERT INTO documents (corpus_version, doc_key, title, kind, lang, authority, hash) "
            "VALUES (%s, 'guia', 'Guía', 'manual', 'es', 1, 'h')",
            (row[0],),
        )
        checks = conn.execute(
            "SELECT conrelid::regclass::text, pg_get_constraintdef(oid) FROM pg_constraint "
            "WHERE contype = 'c' "
            "AND conrelid::regclass::text IN ('documents', 'answer_cache', 'eval_results')"
        ).fetchall()
        conn.rollback()
    assert [(table, check) for table, check in checks if "kind" in check or "lang" in check] == []


def test_one_eval_result_per_case_and_layer(database_url: str) -> None:
    """F01-T11: `eval_results_run_case_layer` refuses a second row for the same case and layer."""
    with psycopg.connect(database_url) as conn:
        run = _one(
            conn.execute(
                "INSERT INTO eval_runs (corpus_version, model_config_version, run_kind, dataset, metrics,"
                " passed, judge_model, app_env) VALUES (1, 'c', 'pre_release', 'z@abc', '{}', true, 'p/m',"
                " 'production')"
                " RETURNING id"
            )
        )
        insert = (
            "INSERT INTO eval_results (eval_run_id, dataset, question_id, lang, layer, passed)"
            " VALUES (%s, 'golden', 'g1', 'en', %s, true)"
        )
        conn.execute(insert, (run, "retrieval"))
        conn.execute(insert, (run, "generation"))  # another layer of the same case
        scores = _one(conn.execute("SELECT scores FROM eval_results WHERE layer = 'generation'"))
        assert scores == {}
        with pytest.raises(psycopg.errors.UniqueViolation):
            conn.execute(insert, (run, "retrieval"))
        conn.rollback()


def test_an_eval_run_records_a_known_environment(database_url: str) -> None:
    """F01-T11: `eval_runs.app_env` is `local` or `production`, so activation can refuse a local run."""
    with psycopg.connect(database_url) as conn, pytest.raises(psycopg.errors.CheckViolation):
        conn.execute(
            "INSERT INTO eval_runs (corpus_version, model_config_version, run_kind, dataset, metrics, passed,"
            " judge_model, app_env) VALUES (1, 'c', 'pre_release', 'z@a', '{}', true, 'p/m', 'staging')"
        )


def test_an_eval_run_is_a_full_nightly_or_short_run_and_an_older_insert_leaves_its_fingerprints_null(
    database_url: str,
) -> None:
    """F05-T31: `run_kind` gains `short`, any other kind is refused, and `fingerprints` is nullable with no
    default, so the image before it still inserts."""
    insert = (
        "INSERT INTO eval_runs (corpus_version, model_config_version, run_kind, dataset, metrics, passed,"
        " judge_model, app_env) VALUES (1, 'c', %s, 'z@a', '{}', true, 'p/m', 'production')"
        " RETURNING fingerprints"
    )
    with psycopg.connect(database_url) as conn:
        assert [_one(conn.execute(insert, (kind,))) for kind in ("pre_release", "nightly", "short")] == [
            None
        ] * 3
        with pytest.raises(psycopg.errors.CheckViolation):
            conn.execute(insert, ("weekly",))
        conn.rollback()


def test_the_weekly_full_runs_alert_is_a_known_kind(database_url: str) -> None:
    """F05-T31: `alert_states` accepts `eval_regression_full` beside `eval_regression`, and no other kind."""
    insert = "INSERT INTO alert_states (kind) VALUES (%s)"
    with psycopg.connect(database_url) as conn:
        conn.execute(insert, ("eval_regression",))
        conn.execute(insert, ("eval_regression_full",))
        with pytest.raises(psycopg.errors.CheckViolation):
            conn.execute(insert, ("eval_regression_weekly",))
        conn.rollback()


def test_a_tool_span_needs_a_known_status_and_another_steps_span_has_none(database_url: str) -> None:
    """F04-T01 AC5: `status` is one of the four on a `tool` span, and set on tool spans only."""
    span = (
        "INSERT INTO trace_spans (trace_id, step, started_at, latency_ms, status)"
        " VALUES (%s, %s, now(), 1, %s)"
    )
    with psycopg.connect(database_url) as conn:
        trace = _one(conn.execute(TRACE_INSERT))
        conn.execute(span, (trace, "tool", "ok"))  # a tool span with a known status
        conn.execute(span, (trace, "route", None))  # a step span with none
        for step, status in (("tool", "lost"), ("tool", None), ("route", "ok")):
            with pytest.raises(psycopg.errors.CheckViolation), conn.transaction():
                conn.execute(span, (trace, step, status))
        conn.rollback()


TRACE_INSERT = """
INSERT INTO public_traces (id, expires_at, outcome, latency_ms, cost_usd, public_ok, payload)
VALUES (gen_random_uuid(), now() + interval '1 day', 'answered', 1, 0, true, '{}'::jsonb)
RETURNING id
"""


# The trace insert of the API image before F02-T06 (`rag_core.adapters.trace_store`), as it was.
PREVIOUS_TRACE_INSERT = """
INSERT INTO public_traces (id, expires_at, outcome, intent, lang, corpus_version, model_config_version,
                           latency_ms, cost_usd, public_ok, payload)
VALUES (gen_random_uuid(), now() + interval '1 day', 'answered', 'about_andre', 'en', NULL, 'v1',
        1200, 0, true, '{}'::jsonb)
RETURNING session_hash
"""


def test_the_previous_apis_trace_insert_still_works(database_url: str) -> None:
    """F02-T06 AC4: the migration is additive, so the image before it keeps writing traces."""
    with psycopg.connect(database_url) as conn:
        assert _one(conn.execute(PREVIOUS_TRACE_INSERT)) is None
        conn.rollback()


def test_a_removal_written_without_who_still_inserts(database_url: str) -> None:
    """F02-T10 AC4: `removed_by` is nullable with no default, so the column list before it still inserts."""
    with psycopg.connect(database_url) as conn:
        trace = _one(
            conn.execute(
                "INSERT INTO public_traces (expires_at, outcome) "
                "VALUES (now() + interval '1 day', 'answered') RETURNING id"
            )
        )
        removed_by = _one(
            conn.execute("INSERT INTO trace_removals (trace_id) VALUES (%s) RETURNING removed_by", (trace,))
        )
        default = _one(
            conn.execute(
                "SELECT column_default FROM information_schema.columns "
                "WHERE table_name = 'trace_removals' AND column_name = 'removed_by'"
            )
        )
        conn.rollback()
    assert removed_by is None
    assert default is None


def test_an_eval_result_written_without_the_question_still_inserts(database_url: str) -> None:
    """F03-T02 AC1: `question` and `public_ok_expected` are nullable with no default, so the column list of
    the image before them still inserts."""
    with psycopg.connect(database_url) as conn:
        run = _one(
            conn.execute(
                "INSERT INTO eval_runs (corpus_version, model_config_version, run_kind, dataset, metrics,"
                " passed, judge_model, app_env) VALUES (1, 'c', 'pre_release', 'z@abc', '{}', true, 'p/m',"
                " 'production') RETURNING id"
            )
        )
        stored = conn.execute(
            "INSERT INTO eval_results (eval_run_id, dataset, question_id, lang, layer, career_fact, passed,"
            " reason, expected, answer, scores) VALUES (%s, 'public_view', 'p1', 'en', 'end_to_end', false,"
            " true, NULL, NULL, NULL, '{}') RETURNING question, public_ok_expected",
            (run,),
        ).fetchone()
        conn.rollback()
    assert stored == (None, None)


def _eval_run(conn: psycopg.Connection[tuple[object, ...]]) -> object:
    return _one(
        conn.execute(
            "INSERT INTO eval_runs (corpus_version, model_config_version, run_kind, dataset, metrics,"
            " passed, judge_model, app_env) VALUES (1, 'c', 'pre_release', 'z@abc', '{}', true, 'p/m',"
            " 'production') RETURNING id"
        )
    )


def test_an_eval_result_written_without_the_guard_layers_still_inserts(database_url: str) -> None:
    """F04-T07 AC2: `guard_layer_ended` and `guard_layer_expected` are nullable with no default, so the column
    list of the evals image before them (through `public_ok_expected`) still inserts."""
    with psycopg.connect(database_url) as conn:
        run = _eval_run(conn)
        stored = conn.execute(
            "INSERT INTO eval_results (eval_run_id, dataset, question_id, lang, layer, career_fact, passed,"
            " reason, expected, answer, scores, question, public_ok_expected) VALUES (%s, 'adversarial',"
            " 'a1', 'en', 'end_to_end', false, true, NULL, NULL, NULL, '{}', 'q', NULL)"
            " RETURNING guard_layer_ended, guard_layer_expected",
            (run,),
        ).fetchone()
        defaults = conn.execute(
            "SELECT column_name, column_default, is_nullable FROM information_schema.columns "
            "WHERE table_name = 'eval_results' AND column_name LIKE 'guard_layer_%' ORDER BY column_name"
        ).fetchall()
        conn.rollback()
    assert stored == (None, None)
    assert defaults == [("guard_layer_ended", None, "YES"), ("guard_layer_expected", None, "YES")]


@pytest.mark.parametrize("column", ["guard_layer_ended", "guard_layer_expected"])
def test_a_guard_layer_outside_l0_to_l6_is_refused(database_url: str, column: str) -> None:
    """F04-T07 AC2: both guard layer columns hold only the guard layers, `L0` to `L6`."""
    insert = (
        "INSERT INTO eval_results (eval_run_id, dataset, question_id, lang, layer, passed, {column})"
        " VALUES (%s, 'adversarial', %s, 'en', 'end_to_end', true, %s)"
    )
    with psycopg.connect(database_url) as conn:
        run = _eval_run(conn)
        for n, layer in enumerate(("L0", "L6")):
            conn.execute(insert.format(column=column), (run, f"ok-{n}", layer))
        conn.rollback()  # nothing stays in the session's database
        for layer in ("L7", "decline"):
            run = _eval_run(conn)
            with pytest.raises(psycopg.errors.CheckViolation):
                conn.execute(insert.format(column=column), (run, f"bad-{layer}", layer))
            conn.rollback()


def test_allows_one_active_corpus_version(database_url: str) -> None:
    with psycopg.connect(database_url) as conn:
        conn.execute("INSERT INTO corpus_versions (status, embed_model_tag) VALUES ('active', 'm')")
        conn.execute("INSERT INTO corpus_versions (status, embed_model_tag) VALUES ('retired', 'm')")
        with pytest.raises(psycopg.errors.UniqueViolation):
            conn.execute("INSERT INTO corpus_versions (status, embed_model_tag) VALUES ('active', 'm')")
        conn.rollback()


async def test_api_reflection_matches_the_migrations(database_url: str) -> None:
    from rag_core.adapters.postgres import Database

    db = Database(database_url)
    await db.reflect()
    try:
        reflected = {name: {c.name for c in table.columns} for name, table in db.metadata.tables.items()}
        for table, columns in EXPECTED_COLUMNS.items():
            assert reflected.get(table) == columns, table
        embedding = db.metadata.tables["chunks"].c.embedding.type
        assert isinstance(embedding, Vector) and embedding.dim == EMBEDDING_DIM
    finally:
        await db.close()


def _one(cursor: psycopg.Cursor[tuple[object, ...]]) -> object:
    row = cursor.fetchone()
    assert row is not None
    return row[0]


def test_delete_rules_live_in_the_database(database_url: str) -> None:
    with psycopg.connect(database_url) as conn:
        version = _one(
            conn.execute("INSERT INTO corpus_versions (embed_model_tag) VALUES ('m') RETURNING version")
        )
        doc = _one(
            conn.execute(
                "INSERT INTO documents (corpus_version, doc_key, title, kind, lang, authority, hash) "
                "VALUES (%s, 'faq', 'FAQ', 'faq', 'en', 3, 'h') RETURNING id",
                (version,),
            )
        )
        conn.execute(
            "INSERT INTO chunks (document_id, corpus_version, heading_path, content, tokens, hash,"
            " embedding, tsv) VALUES (%s, %s, 'FAQ', 'text', 1, 'c',"
            f" array_fill(0.1, ARRAY[{EMBEDDING_DIM}])::vector, to_tsvector('text'))",
            (doc, version),
        )
        trace = _one(
            conn.execute(
                "INSERT INTO public_traces (expires_at, outcome) VALUES (now(), 'answered') RETURNING id"
            )
        )
        conn.execute(
            "INSERT INTO questions_log (trace_id, question_scrubbed, outcome) VALUES (%s, 'q', 'answered')",
            (trace,),
        )
        conn.execute(
            "INSERT INTO trace_spans (trace_id, step, started_at, latency_ms) VALUES (%s, 's', now(), 1)",
            (trace,),
        )
        conn.execute("DELETE FROM corpus_versions WHERE version = %s", (version,))
        conn.execute("DELETE FROM public_traces WHERE id = %s", (trace,))
        assert _one(conn.execute("SELECT count(*) FROM documents WHERE id = %s", (doc,))) == 0
        assert _one(conn.execute("SELECT count(*) FROM chunks WHERE document_id = %s", (doc,))) == 0
        assert _one(conn.execute("SELECT count(*) FROM trace_spans WHERE trace_id = %s", (trace,))) == 0
        assert _one(conn.execute("SELECT trace_id FROM questions_log WHERE question_scrubbed = 'q'")) is None
        conn.rollback()


# Expected rules written out from the F01-T01 contract, not imported from the migration.
EXPECTED_DELETE_RULES = {
    ("answer_cache", "corpus_version"): "CASCADE",
    ("answer_cache", "trace_id"): "SET NULL",
    ("chunks", "corpus_version"): "CASCADE",
    ("chunks", "document_id"): "CASCADE",
    ("corpus_versions", "eval_run_id"): "SET NULL",
    ("documents", "corpus_version"): "CASCADE",
    ("eval_results", "eval_run_id"): "CASCADE",
    ("log_events", "trace_id"): "SET NULL",
    ("questions_log", "trace_id"): "SET NULL",
    ("trace_removals", "trace_id"): "CASCADE",
    ("trace_spans", "trace_id"): "CASCADE",
}


def test_every_delete_rule_lives_in_the_database(database_url: str) -> None:
    with psycopg.connect(database_url) as conn:
        rows = conn.execute(
            """
            SELECT cls.relname, att.attname,
                   CASE con.confdeltype WHEN 'c' THEN 'CASCADE' WHEN 'n' THEN 'SET NULL' ELSE 'OTHER' END
            FROM pg_constraint con
            JOIN pg_class cls ON cls.oid = con.conrelid
            JOIN pg_namespace ns ON ns.oid = cls.relnamespace AND ns.nspname = current_schema()
            JOIN pg_attribute att ON att.attrelid = con.conrelid AND att.attnum = con.conkey[1]
            WHERE con.contype = 'f' AND con.confdeltype IN ('c', 'n')
            """
        ).fetchall()
    assert {(table, column): rule for table, column, rule in rows} == EXPECTED_DELETE_RULES


def test_the_growing_tables_have_their_indexes(database_url: str) -> None:
    with psycopg.connect(database_url) as conn:
        rows = conn.execute(
            "SELECT indexname, indexdef FROM pg_indexes WHERE schemaname = 'public' AND indexname = ANY(%s)",
            (list(GROWING_TABLE_INDEXES),),
        ).fetchall()
        # Decision 1: no index of `rate_buckets` mentions `refilled_at`, whether as a key column, an
        # expression or a predicate (the definition's text covers all three).
        covering = conn.execute(
            "SELECT indexname FROM pg_indexes WHERE tablename = 'rate_buckets' AND indexdef LIKE %s",
            ("%refilled_at%",),
        ).fetchall()
    assert dict(rows) == GROWING_TABLE_INDEXES
    assert covering == []


def _migrate(url: str, *target: str) -> None:
    """Runs `manage.py migrate` on the database `url`, with the given app and migration as its target, if
    any."""
    result = subprocess.run(
        [sys.executable, str(ROOT / "apps/dashboard/manage.py"), "migrate", *target, "--noinput"],
        env={**os.environ, "DATABASE_URL": url, "APP_ENV": "local"},
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, f"migrate {' '.join(target)} failed:\n{result.stderr}"


def _indexes(url: str) -> set[tuple[str, str]]:
    with psycopg.connect(url) as conn:
        rows = conn.execute("SELECT indexname, indexdef FROM pg_indexes WHERE schemaname = 'public'")
        return {(str(name), str(definition)) for name, definition in rows}


def _rows(url: str) -> dict[str, list[tuple[object, ...]]]:
    with psycopg.connect(url) as conn:
        return {
            t: conn.execute(f"SELECT {COMPARED_COLUMNS[t]} FROM {t} ORDER BY id").fetchall()
            for t in INDEXED_TABLES
        }


def _write_rows(url: str, tag: str) -> None:
    """One row in each indexed table, its text marked with `tag`."""
    with psycopg.connect(url) as conn:
        conn.execute(
            "INSERT INTO questions_log (question_scrubbed, outcome) VALUES (%s, 'answered')", (f"q {tag}",)
        )
        version = _one(
            conn.execute("INSERT INTO corpus_versions (embed_model_tag) VALUES ('m') RETURNING version")
        )
        conn.execute(
            "INSERT INTO answer_cache (question_scrubbed, lang, corpus_version, model_config_version, answer,"
            " expires_at, embedding) VALUES (%s, 'en', %s, %s, '{}', now() + make_interval(days => %s),"
            " array_fill(0.1, ARRAY[%s])::vector)",
            (f"q {tag}", version, MODEL_CONFIG_VERSION, CACHE_TTL_DAYS, EMBEDDING_DIM),
        )
        conn.execute(
            "INSERT INTO external_snapshots (source, kind, payload) VALUES ('uptimerobot', 'uptime', %s)",
            (f'{{"tag": "{tag}"}}',),
        )


def test_the_index_migration_applies_over_the_current_schema_and_reverses_cleanly() -> None:
    url = create_migrated_database()
    try:
        _write_rows(url, "before")
        migrated, rows = _indexes(url), _rows(url)
        new = {(name, definition) for name, definition in migrated if name in GROWING_TABLE_INDEXES}
        assert new == set(GROWING_TABLE_INDEXES.items())

        _migrate(url, "data", BEFORE_INDEXES)
        assert _indexes(url) == migrated - new
        assert _rows(url) == rows

        _write_rows(url, "at 0013")
        rows = _rows(url)
        _migrate(url)
        assert _indexes(url) == migrated
        assert _rows(url) == rows
    finally:
        drop_database(url)
