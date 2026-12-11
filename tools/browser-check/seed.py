"""Seed a throwaway, migrated database for the browser check of the dashboard's visual layer (F02-T11).

It writes traces on each of the last 30 UTC days but one (spans of every step on those of the last 14), one
of them with a rare intent, `budget_daily` rows on 13 of the last 14 days, a fresh gateway state (its
`models_sha256` the models file's, so the chain shows), and one trace with a retrieval of four hits, claims
citing two sources, one source, a source not among the hits (#99) and none,
and an `answer` span with a fallback.
It prints that trace's id (the second argument of check.mjs) and the path of a JSON file of the values the
dashboard should plot (check.mjs's `--expected`), computed here from the rows written, following docs/lld.md
"Dashboard pages" (time per step, activity figures, budget figures), not by the dashboard's code.

Usage: uv run python tools/browser-check/seed.py <database-url> [models-file] [--force-database-name]
                                                [--expected-out <file>]
(models-file defaults to config/models.local.yaml). It refuses a database that already holds traces, budget
rows or a gateway state, and one whose name isn't lowercase letters, digits and underscores ending in
"_check" (zorzo_check) unless --force-database-name is given.
"""

import argparse
import hashlib
import json
import random
import re
import sys
import tempfile
import uuid
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import UTC, date, datetime, timedelta
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path
from typing import Any

import psycopg
from psycopg.types.json import Jsonb

THROWAWAY_NAME = re.compile(r"[a-z0-9_]*_check")  # a throwaway database's whole name (zorzo_check)
# The oracle (docs/lld.md "Dashboard pages"): the pipeline's order of the time per step's columns, the
# questions-per-day series (each stored outcome, `cached` counted as answered) and the windows.
PIPELINE = (
    "guard", "route", "cache", "retrieve", "rerank", "assess", "reformulate", "answer", "verify", "repair",
    "finish",
)  # fmt: skip
SERIES = ("answered", "abstained", "declined", "degraded", "blocked", "error")
SERIES_OF = {"cached": "answered"}
# values.mjs owns the share under which a step is small (`SMALL_STEP_SHARE`): it fits no such step (bars of a
# pixel or two) and places its floor between the two steps around it, so one can't be first or last. The seed
# reads the share from there.
VALUES_FILE = Path(__file__).with_name("values.mjs")
SMALL_STEP_SHARE_LINE = re.compile(r"^(?:export )?const SMALL_STEP_SHARE = ([0-9.]+);", re.MULTILINE)
WHOLE = Decimal(1)
COST_STEP = Decimal("0.000001")
# Tables that must be empty: rows in any of them mean a database in use.
MUST_BE_EMPTY = ("public_traces", "budget_daily", "gateway_states")
REPO = Path(__file__).resolve().parents[2]
DEFAULT_MODELS = REPO / "config" / "models.local.yaml"
SEED = 7  # the random generator's seed, so two runs write the same figures
JSON_INDENT = 1  # the expected file's indentation
DAYS_OF_TRACES = 30  # the 30-day charts, and the questions-per-day window (the default `window`)
DAYS_OF_SPANS = 14  # the time per step chart (STEP_DAYS) and the daily spending (SPEND_DAYS)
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
# The empty days and the rare topic of F02-T35: the seed draws the same random numbers on those days and only
# skips the insert or overrides the intent, so every other figure stays as F02-T22 measured it.
EMPTY_QUESTION_DAY_BACK = 20  # days back: no question that day, past the 14 span days (3D chart untouched)
EMPTY_SPEND_DAY_BACK = 9  # days back: no `budget_daily` row that day, inside the 14 spending days
RARE_INTENT = "contact"  # one question's intent, so the topics' counts differ in width (1 beside tens)
RARE_INTENT_DAY_BACK = 5  # the day of that question (its first), inside the shortest window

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

# Rows that test the oracle's rules: an expired trace (left out everywhere), a hidden one (counted, as
# "Activity figures" counts hidden traces), a removed one (counted too) and one span of a step the pipeline's
# order doesn't know (its column last; a single one, so the order among unknown steps can't matter).
EXPIRED_DAYS_BACK = 2
EXPIRED_AGE = timedelta(hours=1)  # how long before now the expired trace's `expires_at` is
HIDDEN_DAYS_BACK = 1
REMOVED_DAYS_BACK = 3
REMOVED_AFTER = timedelta(hours=1)  # how long after its creation the removed trace was removed
EDGE_HOUR = 1  # hours after midnight: always in the past for days back
EXPIRED_MS = 9000  # far above any step's mean, so counting it would show
UNKNOWN_STEP = "summarize"
UNKNOWN_MS = 77


@dataclass
class Ledger:
    """What the seed wrote, for the oracle: each trace's UTC day, outcome and expiry, each span's trace day,
    step, latency and trace expiry, each budget day's cost."""

    traces: list[tuple[date, str, datetime]] = field(default_factory=list)
    spans: list[tuple[date, str, int, datetime]] = field(default_factory=list)
    budget: dict[date, Decimal] = field(default_factory=dict)


def last_days(today: date, count: int) -> list[date]:
    """The last `count` UTC days, oldest first, today last."""
    return [today - timedelta(days=back) for back in range(count - 1, -1, -1)]


def first(cursor: Any) -> Any:
    """The first column of the one row a query returns (every query here returns one)."""
    row = cursor.fetchone()
    if row is None:
        raise RuntimeError("a query that returns one row returned none")
    return row[0]


def expected(ledger: Ledger, now: datetime) -> dict[str, Any]:
    """The figures the dashboard should show for these rows at `now`: rows past `expires_at` left out, hidden
    ones counted (docs/lld.md "Activity figures"). Each day carries its offset from today too."""
    today = now.date()
    step_days = last_days(today, DAYS_OF_SPANS)
    latencies: dict[tuple[date, str], list[int]] = defaultdict(list)
    for day, step, latency, expires in ledger.spans:
        if day in step_days and expires > now:
            latencies[day, step].append(latency)
    present = {step for _, step in latencies}
    known = [step for step in PIPELINE if step in present]
    steps = known + sorted(present - set(PIPELINE))

    def mean(values: list[int]) -> int | None:
        return int((Decimal(sum(values)) / len(values)).quantize(WHOLE, ROUND_HALF_UP)) if values else None

    counts = {day: dict.fromkeys(SERIES, 0) for day in last_days(today, DAYS_OF_TRACES)}
    totals = dict.fromkeys(counts, 0)  # every trace of the day: "questions are every such trace"
    for day, outcome, expires in ledger.traces:
        if day not in counts or expires <= now:
            continue
        series = SERIES_OF.get(outcome, outcome)
        if series not in SERIES:
            raise ValueError(f"outcome {outcome!r} is in no series; add it to SERIES")
        counts[day][series] += 1
        totals[day] += 1

    def dated(day: date) -> dict[str, Any]:
        return {"offset": (day - today).days, "date": day.isoformat()}

    return {
        "today": today.isoformat(),
        "steps": steps,
        "series": list(SERIES),
        "step_days": [
            {**dated(day), "ms": {step: mean(latencies.get((day, step), [])) for step in steps}}
            for day in step_days
        ],
        "question_days": [
            {**dated(day), "counts": {**by_series, "total": totals[day]}} for day, by_series in counts.items()
        ],
        "spend_days": [
            {**dated(day), "cost": str(ledger.budget.get(day, Decimal(0)).quantize(COST_STEP))}
            for day in last_days(today, DAYS_OF_SPANS)
        ],
    }


def small_step_share() -> float:
    """`SMALL_STEP_SHARE`, read from values.mjs, which owns it."""
    found = SMALL_STEP_SHARE_LINE.search(VALUES_FILE.read_text(encoding="utf-8"))
    if found is None:
        raise RuntimeError(f"no SMALL_STEP_SHARE in {VALUES_FILE.name}")
    return float(found[1])


def small_step_at_an_end(values: dict[str, Any]) -> str | None:
    """A small step (values.mjs's `SMALL_STEP_SHARE`, over every day and step of the oracle, as values.mjs
    classifies it) first or last among the time per step's columns, if any."""
    largest = {step: max((d["ms"][step] or 0) for d in values["step_days"]) for step in values["steps"]}
    top = max(largest.values())
    ends = {values["steps"][0], values["steps"][-1]}
    small = [step for step in ends if largest[step] < small_step_share() * top]
    return small[0] if small else None


def seed_days(
    conn: psycopg.Connection, rng: random.Random, now: datetime, today: datetime, ledger: Ledger
) -> None:
    """Traces on each of the last 30 days, with spans of every step on those of the last 14."""
    for back in range(DAYS_OF_TRACES):
        day = today - timedelta(days=back)
        last_hour = min(LAST_HOUR, now.hour) if back == 0 else LAST_HOUR
        for n in range(rng.randint(*TRACES_PER_DAY)):
            created = day + timedelta(hours=rng.randint(0, last_hour), minutes=n)
            if created >= now:  # today's last hour: keep it in the past
                created = max(today, now - timedelta(minutes=n + 1))
            outcome = rng.choice(OUTCOMES)
            expires = now + timedelta(days=TTL_DAYS)
            intent = rng.choice(INTENTS)
            latency_ms = rng.randint(*LATENCY_MS)
            session = f"{rng.randint(0, SESSIONS):064x}"
            if back == EMPTY_QUESTION_DAY_BACK:
                continue  # the same draws, nothing written; no spans that far back
            if back == RARE_INTENT_DAY_BACK and n == 0:
                intent = RARE_INTENT
            trace_id = first(
                conn.execute(
                    "INSERT INTO public_traces (created_at, expires_at, outcome, intent, latency_ms,"
                    " public_ok, cost_usd, session_hash, payload)"
                    " VALUES (%s, %s, %s, %s, %s, true, %s, %s, %s)"
                    " RETURNING id",
                    (
                        created,
                        expires,
                        outcome,
                        intent,
                        latency_ms,
                        ANSWERED_COST if outcome == "answered" else 0,
                        session,
                        Jsonb({"question": "Which AWS services has he used?", "events": [], "cut": []}),
                    ),
                )
            )
            ledger.traces.append((created.date(), outcome, expires))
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
                ledger.spans.append((created.date(), step, latency, expires))
                started += timedelta(milliseconds=latency)


def seed_budget_and_gateway(
    conn: psycopg.Connection, rng: random.Random, now: datetime, today: datetime, models: Path, ledger: Ledger
) -> None:
    for back in range(DAYS_OF_SPANS):
        cost = Decimal(str(round(BUDGET_COST[0] + rng.random() * BUDGET_COST[1], BUDGET_DIGITS)))
        if back == EMPTY_SPEND_DAY_BACK:
            continue  # the same draw, no row: a day with no spending
        ledger.budget[(today - timedelta(days=back)).date()] = cost
        conn.execute(
            "INSERT INTO budget_daily (day, cost_usd, requests) VALUES (%s, %s, %s)",
            ((today - timedelta(days=back)).date(), cost, BUDGET_REQUESTS),
        )
    conn.execute(
        "INSERT INTO gateway_states (id, process_id, seq, taken_at, fresh_until, mode, cooldowns,"
        " models_sha256) VALUES (1, %s, 1, %s, %s, 'normal', '[]', %s)",
        (uuid.uuid4(), now, now + timedelta(days=1), hashlib.sha256(models.read_bytes()).hexdigest()),
    )


def seed_edge_cases(conn: psycopg.Connection, now: datetime, today: datetime, ledger: Ledger) -> None:
    """The expired trace, the hidden one, the removed one and the span of an unknown step."""
    expired = (
        today - timedelta(days=EXPIRED_DAYS_BACK, hours=-EDGE_HOUR),
        now - EXPIRED_AGE,
        "declined",
        True,
        None,
    )
    hidden = (
        today - timedelta(days=HIDDEN_DAYS_BACK, hours=-EDGE_HOUR),
        now + timedelta(days=TTL_DAYS),
        "abstained",
        False,
        None,
    )
    removed_day = today - timedelta(days=REMOVED_DAYS_BACK, hours=-EDGE_HOUR)
    removed = (removed_day, now + timedelta(days=TTL_DAYS), "answered", True, removed_day + REMOVED_AFTER)
    for created, expires, outcome, public_ok, removed_at in (expired, hidden, removed):
        trace_id = first(
            conn.execute(
                "INSERT INTO public_traces (created_at, expires_at, outcome, latency_ms, public_ok, cost_usd,"
                " removed_at, payload) VALUES (%s, %s, %s, %s, %s, 0, %s, %s) RETURNING id",
                (
                    created,
                    expires,
                    outcome,
                    LATENCY_MS[0],
                    public_ok,
                    removed_at,
                    Jsonb({"question": "Edge case", "events": [], "cut": []}),
                ),
            )
        )
        ledger.traces.append((created.date(), outcome, expires))
        if removed_at is not None:
            continue  # no span: only the count of removed traces is tested
        spans = {step: EXPIRED_MS if expires < now else mean for step, mean in STEPS.items()}
        if not public_ok:
            spans[UNKNOWN_STEP] = UNKNOWN_MS
        for step, latency in spans.items():
            conn.execute(
                "INSERT INTO trace_spans (trace_id, step, started_at, latency_ms) VALUES (%s, %s, %s, %s)",
                (trace_id, step, created, latency),
            )
            ledger.spans.append((created.date(), step, latency, expires))


def seed_trace(conn: psycopg.Connection, now: datetime, ledger: Ledger) -> str:
    """The trace with claims and sources; returns its id."""
    created = now - TRACE_AGE
    expires = now + timedelta(days=TRACE_TTL_DAYS)
    trace_id = first(
        conn.execute(
            "INSERT INTO public_traces (created_at, expires_at, outcome, intent, lang, corpus_version,"
            " latency_ms, public_ok, cost_usd, payload)"
            " VALUES (%s, %s, 'answered', 'career', 'en', %s, %s, true, %s, %s)"
            " RETURNING id",
            (
                created,
                expires,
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
        )
    )
    ledger.traces.append((created.date(), "answered", expires))
    for step, start, latency, model in SPANS:
        ledger.spans.append((created.date(), step, latency, expires))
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
    parser = argparse.ArgumentParser(
        description="Seed a throwaway database for tools/browser-check.", allow_abbrev=False
    )
    parser.add_argument("database_url")
    parser.add_argument("models_file", nargs="?", type=Path, default=DEFAULT_MODELS)
    parser.add_argument(
        "--force-database-name",
        action="store_true",
        help=f"seed a database whose name doesn't match {THROWAWAY_NAME.pattern}",
    )
    parser.add_argument(
        "--expected-out",
        type=Path,
        help="where to write the expected values (default: browser-check-expected-<trace id>.json, temp dir)",
    )
    args = parser.parse_args(argv)
    if not args.models_file.is_file():
        print(f"models file not found: {args.models_file}", file=sys.stderr)
        return 2
    rng = random.Random(SEED)
    now = datetime.now(UTC)
    today = now.replace(hour=0, minute=0, second=0, microsecond=0)
    with psycopg.connect(args.database_url) as conn:
        name = first(conn.execute("SELECT current_database()"))
        if not THROWAWAY_NAME.fullmatch(name) and not args.force_database_name:
            print(
                f'refusing: database "{name}" does not look like a throwaway one'
                f" (its name doesn't match {THROWAWAY_NAME.pattern}); pass --force-database-name if it is",
                file=sys.stderr,
            )
            return 1
        for table in MUST_BE_EMPTY:
            if first(conn.execute(f"SELECT EXISTS (SELECT 1 FROM {table})")):
                print(f"refusing: {table} already has rows; seed a fresh, migrated database", file=sys.stderr)
                return 1
        ledger = Ledger()
        seed_days(conn, rng, now, today, ledger)
        seed_budget_and_gateway(conn, rng, now, today, args.models_file, ledger)
        seed_edge_cases(conn, now, today, ledger)
        trace_id = seed_trace(conn, now, ledger)
        values = expected(ledger, now)
        edge = small_step_at_an_end(values)
        if edge:
            conn.rollback()
            print(
                f"refusing: small step {edge} would be first or last, which values.mjs can't measure",
                file=sys.stderr,
            )
            return 1
        # Before the transaction ends: an unwritable path then leaves no seeded database without its oracle.
        out = args.expected_out or Path(tempfile.gettempdir()) / f"browser-check-expected-{trace_id}.json"
        out.write_text(json.dumps(values, indent=JSON_INDENT), encoding="utf-8")
    print(trace_id)
    print(f"expected values: {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
