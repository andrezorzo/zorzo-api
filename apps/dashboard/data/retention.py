"""The nightly retention job (LLD "6.11 Retention"): every stored row past its window is deleted.

Plain SQL, not the ORM: the delete rules live in Postgres (migration 0002), and Django's `delete()` would
emulate them in Python, loading every chunk of a version to delete it. Every condition is strict and against
the database clock, so a repeat right after a run deletes nothing more. Each step runs in its own
transaction with a lock timeout, and a failed step doesn't stop the others.
"""

import json
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass
from datetime import timedelta

import psycopg
from django.db import connection, transaction
from django.db.backends.utils import CursorWrapper

# A bucket not refilled for this long is gone: its burst has refilled and its day has passed.
RATE_BUCKET_IDLE = timedelta(days=1)
# How long a step waits for a lock before it fails (LLD "9. Values and configuration").
RETENTION_LOCK_TIMEOUT = timedelta(seconds=2)
MS_PER_S = 1000

# The values the job reads from `limits.yaml`; traces and cache entries carry their own `expires_at`.
RETENTION_NAMES = (
    "retention_questions",
    "retention_logs",
    "retention_retired_versions",
    "retention_defense_events",
    "session_ttl",
)

# The library's own `prune(strategy="delete")` statements (langgraph-checkpoint-postgres), schema-qualified;
# the dashboard doesn't depend on the library (ADR 0015).
LANGGRAPH_DELETES = (
    "DELETE FROM langgraph.checkpoints WHERE thread_id = ANY(%s)",
    "DELETE FROM langgraph.checkpoint_blobs WHERE thread_id = ANY(%s)",
    "DELETE FROM langgraph.checkpoint_writes WHERE thread_id = ANY(%s)",
)


@dataclass(frozen=True)
class StepResult:
    name: str
    deleted: int  # rows; threads for the `langgraph` step
    error: Exception | None = None


Step = Callable[[CursorWrapper, Mapping[str, float]], int]


def _public_traces(cursor: CursorWrapper, limits: Mapping[str, float]) -> int:
    # Spans and removals go with the trace; questions, logs and cache entries keep a null trace_id.
    cursor.execute("DELETE FROM public_traces WHERE expires_at < now()")
    return int(cursor.rowcount)


def _questions_log(cursor: CursorWrapper, limits: Mapping[str, float]) -> int:
    cursor.execute(
        "DELETE FROM questions_log WHERE created_at < now() - make_interval(secs => %s)",
        [limits["retention_questions"]],
    )
    return int(cursor.rowcount)


def _log_events(cursor: CursorWrapper, limits: Mapping[str, float]) -> int:
    cursor.execute(
        "DELETE FROM log_events WHERE at < now() - make_interval(secs => %s)", [limits["retention_logs"]]
    )
    return int(cursor.rowcount)


def _defense_events(cursor: CursorWrapper, limits: Mapping[str, float]) -> int:
    cursor.execute(
        "DELETE FROM defense_events WHERE created_at < now() - make_interval(secs => %s)",
        [limits["retention_defense_events"]],
    )
    return int(cursor.rowcount)


def _answer_cache(cursor: CursorWrapper, limits: Mapping[str, float]) -> int:
    cursor.execute("DELETE FROM answer_cache WHERE expires_at < now()")
    return int(cursor.rowcount)


def _rate_buckets(cursor: CursorWrapper, limits: Mapping[str, float]) -> int:
    # A take that refills the row meanwhile makes Postgres recheck the condition, so it stays.
    cursor.execute(
        "DELETE FROM rate_buckets WHERE refilled_at < now() - make_interval(secs => %s)",
        [RATE_BUCKET_IDLE.total_seconds()],
    )
    return int(cursor.rowcount)


def _corpus_versions(cursor: CursorWrapper, limits: Mapping[str, float]) -> int:
    # Documents, chunks and cache entries go with the version. A rejected version is rejected by the run that
    # created it; a retired one by the activation of the first later version that was activated, whose
    # `activated_at` is its retirement time. The active version and candidates are never deleted.
    cursor.execute(
        """
        DELETE FROM corpus_versions v
        WHERE (v.status = 'rejected' AND v.created_at < now() - make_interval(secs => %(window)s))
           OR (v.status = 'retired' AND (
                SELECT n.activated_at FROM corpus_versions n
                WHERE n.version > v.version AND n.activated_at IS NOT NULL
                ORDER BY n.version LIMIT 1
              ) < now() - make_interval(secs => %(window)s))
        """,
        {"window": limits["retention_retired_versions"]},
    )
    return int(cursor.rowcount)


def _langgraph(cursor: CursorWrapper, limits: Mapping[str, float]) -> int:
    """Threads whose newest checkpoint `ts` (written by LangGraph with each checkpoint) is older than
    `SESSION_TTL`, with every row; the count is of threads."""
    cursor.execute("SELECT to_regclass('langgraph.checkpoints') IS NOT NULL")
    (exists,) = cursor.fetchone() or (False,)
    if not exists:  # the API never started on this database
        return 0
    cursor.execute(
        "SELECT thread_id FROM langgraph.checkpoints GROUP BY thread_id "
        "HAVING max((checkpoint->>'ts')::timestamptz) < now() - make_interval(secs => %s)",
        [limits["session_ttl"]],
    )
    threads = [row[0] for row in cursor.fetchall()]
    if threads:
        for statement in LANGGRAPH_DELETES:
            cursor.execute(statement, [threads])
    return len(threads)


STEPS: tuple[tuple[str, Step], ...] = (
    ("public_traces", _public_traces),
    ("questions_log", _questions_log),
    ("log_events", _log_events),
    ("defense_events", _defense_events),
    ("answer_cache", _answer_cache),
    ("rate_buckets", _rate_buckets),
    ("corpus_versions", _corpus_versions),
    ("langgraph", _langgraph),
)


def run(limits: Mapping[str, float]) -> list[StepResult]:
    """Every step, each in its own transaction; a failed step is reported, not raised."""
    results = []
    for name, step in STEPS:
        try:
            with transaction.atomic(), connection.cursor() as cursor:
                cursor.execute(
                    "SELECT set_config('lock_timeout', %s, true)",
                    [f"{int(RETENTION_LOCK_TIMEOUT.total_seconds() * MS_PER_S)}ms"],
                )
                results.append(StepResult(name, step(cursor, limits)))
        except Exception as exc:
            results.append(StepResult(name, 0, exc))
    return results


def _cause(error: Exception) -> Exception:
    """The driver's error under Django's wrapper, which names the Postgres condition."""
    cause = error.__cause__
    return cause if isinstance(cause, psycopg.Error) else error


def record_failures(results: Iterable[StepResult]) -> None:
    """One `log_events` row per failed step: its class and SQLSTATE, never its text, which could quote a
    value (LLD "6.11 Retention", steps and failures)."""
    with connection.cursor() as cursor:
        for result in results:
            if result.error is None:
                continue
            error = _cause(result.error)
            fields = {
                "step": result.name,
                "error": type(error).__name__,
                "sqlstate": error.sqlstate if isinstance(error, psycopg.Error) else None,
            }
            cursor.execute(
                "INSERT INTO log_events (level, source, component, event, fields) "
                "VALUES ('error', 'app', 'retention', 'retention_failed', %s::jsonb)",
                [json.dumps(fields)],
            )
