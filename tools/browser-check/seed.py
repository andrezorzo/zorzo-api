"""Seed a throwaway, migrated database for the browser check of the dashboard's visual layer (F02-T11).

It writes traces on each of the last 30 UTC days (spans of every step on those of the last 14),
14 `budget_daily` rows, a fresh gateway state (its `models_sha256` the models file's, so the chain shows),
and one trace with a retrieval of four hits, claims citing two sources, one source, a source not among the
hits (#99) and none, and an `answer` span with a fallback.
It prints that trace's id, the second argument of check.mjs.

Usage: uv run python tools/browser-check/seed.py <database-url> [models-file] [--force-database-name]
(models-file defaults to config/models.local.yaml). It refuses a database that already holds traces, budget
rows or a gateway state, and one whose name doesn't contain "check" unless --force-database-name is given.
"""

import argparse
import hashlib
import random
import sys
import uuid
from datetime import UTC, datetime, timedelta
from pathlib import Path

import psycopg
from psycopg.types.json import Jsonb

THROWAWAY_MARK = "check"  # a throwaway database's name contains it (zorzo_check)
# Tables that must be empty: rows in any of them mean a database in use.
MUST_BE_EMPTY = ("public_traces", "budget_daily", "gateway_states")
REPO = Path(__file__).resolve().parents[2]
DEFAULT_MODELS = REPO / "config" / "models.local.yaml"
SEED = 7  # the random generator's seed, so two runs write the same figures
DAYS_OF_TRACES = 30  # the 30-day charts
DAYS_OF_SPANS = 14  # the time per step chart
TRACES_PER_DAY = (2, 6)
LATENCY_MS = (1200, 4200)
SESSIONS = 40
SLOW_DAY = 4  # days back: one day whose steps are slower, so the chart has a ridge
SLOW_EXTRA = 0.35
JITTER = (0.8, 0.4)  # a span's latency is its step's mean * (base + random * spread)
TTL_DAYS = 30
TRACE_TTL_DAYS = 29
ANSWERED_COST = 0.000071
BUDGET_REQUESTS = 10
BUDGET_COST = (0.01, 0.06)
BUDGET_DIGITS = 6
LAST_HOUR = 23
# Each step's mean latency in ms, in the pipeline's order.
STEPS = {
    "guard": 110,
    "route": 190,
    "cache": 12,
    "retrieve": 240,
    "rerank": 410,
    "assess": 300,
    "answer": 980,
    "verify": 360,
}
OUTCOMES = ["answered"] * 6 + ["abstained", "declined", "cached"]
INTENTS = ["career", "projects", "site", "stack"]

# The trace of the highlight checks.
TRACE_AGE = timedelta(minutes=5)
TRACE_LATENCY_MS = 2780
TRACE_COST = 0.0004
TRACE_CORPUS = 7
TOKENS_IN = 1800
TOKENS_OUT = 60
HITS = [
    {
        "id": 11,
        "title": "FAQ: What kind of distributed systems has he built on AWS?",
        "score": 0.94,
        "similarity": 0.82,
        "excerpt": (
            "Event-driven pipelines on AWS: queues between stages, Lambda workers for enrichment and routing."
        ),
    },
    {
        "id": 12,
        "title": "Career narrative",
        "score": 0.81,
        "similarity": 0.74,
        "excerpt": "Most of the systems were pipelines: queues, Lambda processing with enrichment.",
    },
    {
        "id": 13,
        "title": "How this site was built",
        "score": 0.66,
        "similarity": None,
        "excerpt": "The API is FastAPI with Postgres; retrieval uses pgvector with a hybrid search.",
    },
    {
        "id": 14,
        "title": "Résumé",
        "score": 0.41,
        "similarity": 0.59,
        "excerpt": "Senior software engineer. Python, AWS.",
    },
]
EVENTS = [
    {"kind": "guard", "action": "pass"},
    {"kind": "retrieval", "hits": HITS},
    {
        "kind": "claim",
        "text": "He has built event-driven pipelines on AWS, with queues feeding Lambda workers.",
        "verdict": "supported",
        "sources": [11, 12],
    },
    {
        "kind": "claim",
        "text": "Most of these systems ran in several stages, with a queue between each stage.",
        "verdict": "supported",
        "sources": [11],
    },
    {
        "kind": "claim",
        "text": "He also built the API behind this site.",
        "verdict": "partial",
        "sources": [13, 99],
    },
    {
        "kind": "claim",
        "text": "Those pipelines handled millions of events per day.",
        "verdict": "gap",
        "sources": [],
    },
]
# (step, start ms, latency ms, model)
SPANS = [
    ("guard", 0, 140, None),
    ("route", 140, 210, "groq/llama-3.1-8b"),
    ("cache", 350, 12, None),
    ("retrieve", 362, 230, None),
    ("rerank", 592, 420, None),
    ("assess", 1012, 310, "groq/llama-3.3-70b"),
    ("answer", 1322, 1098, "cerebras/llama-3.3-70b"),
    ("verify", 2420, 360, "groq/llama-3.1-8b"),
]
FALLBACK_STEP = "answer"
FALLBACK_REASON = "rate_limited"


def seed_days(conn: psycopg.Connection, rng: random.Random, now: datetime, today: datetime) -> None:
    """Traces on each of the last 30 days, with spans of every step on those of the last 14."""
    for back in range(DAYS_OF_TRACES):
        day = today - timedelta(days=back)
        last_hour = min(LAST_HOUR, now.hour) if back == 0 else LAST_HOUR
        for n in range(rng.randint(*TRACES_PER_DAY)):
            created = day + timedelta(hours=rng.randint(0, last_hour), minutes=n)
            if created >= now:  # today's last hour: keep it in the past
                created = max(today, now - timedelta(minutes=n + 1))
            outcome = rng.choice(OUTCOMES)
            trace_id = conn.execute(
                "INSERT INTO public_traces (created_at, expires_at, outcome, intent, latency_ms, public_ok,"
                " cost_usd, session_hash, payload) VALUES (%s, %s, %s, %s, %s, true, %s, %s, %s)"
                " RETURNING id",
                (
                    created,
                    now + timedelta(days=TTL_DAYS),
                    outcome,
                    rng.choice(INTENTS),
                    rng.randint(*LATENCY_MS),
                    ANSWERED_COST if outcome == "answered" else 0,
                    f"{rng.randint(0, SESSIONS):064x}",
                    Jsonb({"question": "Which AWS services has he used?", "events": [], "cut": []}),
                ),
            ).fetchone()[0]
            if back >= DAYS_OF_SPANS:
                continue
            started = created
            for step, mean in STEPS.items():
                factor = JITTER[0] + rng.random() * JITTER[1] + (SLOW_EXTRA if back == SLOW_DAY else 0)
                latency = round(mean * factor)
                conn.execute(
                    "INSERT INTO trace_spans (trace_id, step, started_at, latency_ms)"
                    " VALUES (%s, %s, %s, %s)",
                    (trace_id, step, started, latency),
                )
                started += timedelta(milliseconds=latency)


def seed_budget_and_gateway(
    conn: psycopg.Connection, rng: random.Random, now: datetime, today: datetime, models: Path
) -> None:
    for back in range(DAYS_OF_SPANS):
        cost = round(BUDGET_COST[0] + rng.random() * BUDGET_COST[1], BUDGET_DIGITS)
        conn.execute(
            "INSERT INTO budget_daily (day, cost_usd, requests) VALUES (%s, %s, %s)",
            ((today - timedelta(days=back)).date(), cost, BUDGET_REQUESTS),
        )
    conn.execute(
        "INSERT INTO gateway_states (id, process_id, seq, taken_at, fresh_until, mode, cooldowns,"
        " models_sha256) VALUES (1, %s, 1, %s, %s, 'normal', '[]', %s)",
        (uuid.uuid4(), now, now + timedelta(days=1), hashlib.sha256(models.read_bytes()).hexdigest()),
    )


def seed_trace(conn: psycopg.Connection, now: datetime) -> str:
    """The trace with claims and sources; returns its id."""
    created = now - TRACE_AGE
    trace_id = conn.execute(
        "INSERT INTO public_traces (created_at, expires_at, outcome, intent, lang, corpus_version,"
        " latency_ms, public_ok, cost_usd, payload)"
        " VALUES (%s, %s, 'answered', 'career', 'en', %s, %s, true, %s, %s)"
        " RETURNING id",
        (
            created,
            now + timedelta(days=TRACE_TTL_DAYS),
            TRACE_CORPUS,
            TRACE_LATENCY_MS,
            TRACE_COST,
            Jsonb(
                {
                    "question": "What kind of distributed systems has he built on AWS?",
                    "events": EVENTS,
                    "cut": [],
                }
            ),
        ),
    ).fetchone()[0]
    for step, start, latency, model in SPANS:
        conn.execute(
            "INSERT INTO trace_spans (trace_id, step, started_at, latency_ms, model, provider,"
            " fallback_reason, tokens_in, tokens_out, cost_usd)"
            " VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)",
            (
                trace_id,
                step,
                created + timedelta(milliseconds=start),
                latency,
                model,
                model.split("/")[0] if model else None,
                FALLBACK_REASON if step == FALLBACK_STEP else None,
                TOKENS_IN if model else None,
                TOKENS_OUT if model else None,
                TRACE_COST if step == FALLBACK_STEP else 0,
            ),
        )
    return str(trace_id)


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description="Seed a throwaway database for tools/browser-check.")
    parser.add_argument("database_url")
    parser.add_argument("models_file", nargs="?", type=Path, default=DEFAULT_MODELS)
    parser.add_argument(
        "--force-database-name",
        action="store_true",
        help=f'seed a database whose name lacks "{THROWAWAY_MARK}"',
    )
    args = parser.parse_args(argv)
    if not args.models_file.is_file():
        print(f"models file not found: {args.models_file}", file=sys.stderr)
        return 2
    rng = random.Random(SEED)
    now = datetime.now(UTC)
    today = now.replace(hour=0, minute=0, second=0, microsecond=0)
    with psycopg.connect(args.database_url) as conn:
        name = conn.execute("SELECT current_database()").fetchone()[0]
        if THROWAWAY_MARK not in name and not args.force_database_name:
            print(
                f'refusing: database "{name}" does not look like a throwaway one'
                f' (no "{THROWAWAY_MARK}" in its name); pass --force-database-name if it is',
                file=sys.stderr,
            )
            return 1
        for table in MUST_BE_EMPTY:
            if conn.execute(f"SELECT EXISTS (SELECT 1 FROM {table})").fetchone()[0]:
                print(f"refusing: {table} already has rows; seed a fresh, migrated database", file=sys.stderr)
                return 1
        seed_days(conn, rng, now, today)
        seed_budget_and_gateway(conn, rng, now, today, args.models_file)
        print(seed_trace(conn, now))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
