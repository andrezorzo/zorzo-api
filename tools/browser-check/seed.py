"""Seed a throwaway, migrated database for the browser check of the dashboard's visual layer (F02-T11).

It writes traces on each of the last 30 UTC days but one (spans of every step on those of the last 14, their
model steps naming the models file's entries, every FALLBACK_EVERY-th with a fallback on `answer`), their
intents keys of domains/zorzo/src/domain_zorzo/intents.yaml and one of them rare, `budget_daily` rows on 13
of the last 14 days, a fresh gateway state (its `models_sha256` the models file's, so the chain shows), an
uptime snapshot, and one trace with a retrieval of four hits, claims citing two sources, one source each and
none, and an `answer` span with a fallback. The figures of the "Reading the dashboard" posts are captured
from this scene (F02-T38, with config/models.yaml and figures.mjs next to this file).
It prints that trace's id (the second argument of check.mjs) and the path of a JSON file of the values the
dashboard should plot (check.mjs's `--expected`), computed here from the rows written, following docs/lld.md
"Dashboard pages" (time per step, activity figures, budget figures), not by the dashboard's code.

With --paid-share (F02-T53) each budget_daily row is that share of its day's estimated cost (the oracle's), so
the figures' spending sits under the estimate, as when most answers come from free models; it needs a models
file with a paid price for every stage (config/models.yaml), and without it nothing changes.

With --evals (F05-T12) it also writes example eval runs and defense events (seed_evals.py, next to this
file), for the figures of the evals and defenses pages; the browser check runs without it, so its oracle
doesn't move.

Usage: uv run python tools/browser-check/seed.py <database-url> [models-file] [--force-database-name]
                                                [--expected-out <file>] [--evals]
                                                [--paid-share <0 to 1>]
(models-file defaults to config/models.local.yaml). It refuses a database that already holds traces, budget
rows or a gateway state (with --evals, also corpus versions, eval runs or defense events), and one whose name
isn't lowercase letters, digits and underscores ending in "_check" (zorzo_check) unless --force-database-name
is given.
"""

import argparse
import json
import random
import re
import sys
import tempfile
import uuid
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import UTC, date, datetime, timedelta
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation
from pathlib import Path
from typing import Any

import psycopg
from psycopg.types.json import Jsonb
from rag_dashboard.models_file import Chains, Entry, ModelsFileError, read_chains
from seed_evals import MUST_BE_EMPTY as EVALS_MUST_BE_EMPTY
from seed_evals import seed_evals

THROWAWAY_NAME = re.compile(r"[a-z0-9_]*_check")  # a throwaway database's whole name (zorzo_check)
# The oracle (docs/lld.md "Dashboard pages"): the pipeline's order of the time per step's columns, the
# questions-per-day series (each stored outcome, `cached` counted as answered) and the windows.
PIPELINE = (
    "guard", "route", "cache", "retrieve", "rerank", "assess", "reformulate", "answer", "verify", "repair",
    "finish",
)  # fmt: skip
SERIES = ("answered", "abstained", "declined", "degraded", "blocked", "error")
SERIES_OF = {"cached": "answered"}
# The share under which a step is small (`SMALL_STEP_SHARE`), in a file values.mjs reads too: values.mjs fits
# no such step (bars of a pixel or two) and places its floor between the two steps around it, so one can't be
# first or last.
SMALL_STEP_SHARE_FILE = Path(__file__).with_name("small-step-share.json")
WHOLE = Decimal(1)
COST_STEP = Decimal("0.000001")
# Tables that must be empty: rows in any of them mean a database in use.
MUST_BE_EMPTY = ("public_traces", "budget_daily", "gateway_states", "external_snapshots")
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
INTENTS = ["about_andre", "projects_live", "about_system", "career_fact"]  # keys of intents.yaml
# The empty days and the rare topic of F02-T35: the seed draws the same random numbers on those days and only
# skips the insert or overrides the intent, so every other figure stays as F02-T22 measured it.
EMPTY_QUESTION_DAY_BACK = 20  # days back: no question that day, past the 14 span days (3D chart untouched)
EMPTY_SPEND_DAY_BACK = 9  # days back: no `budget_daily` row that day, inside the 14 spending days
RARE_INTENT = "contact"  # one question's intent, so the topics' counts differ in width (1 beside tens)
RARE_INTENT_DAY_BACK = 5  # the day of that question (its first), inside the shortest window
# The model steps (F02-T38): each step's models file stage, as the recorder names them. A span takes its stage
# chain's first entry, or its second when it falls back; a step whose chain is empty keeps no model.
STAGE_OF = {"route": "route", "assess": "route", "answer": "answer", "verify": "judge"}
# Every 8th day trace with spans, in insert order, falls back on its answer step: no random draw, so the
# generator's sequence and every measured figure stay.
FALLBACK_EVERY = 8
PRICED_STAGES = ("route", "answer", "judge")  # the stages the estimated cost needs a paid price for
MILLION = 1_000_000
TOKENS_IN = 1800  # a model span's tokens
TOKENS_OUT = 60
# The UptimeRobot snapshot of the status panel.
UPTIME_PERCENT = 99.94
UPTIME_DAYS = 30

# The trace of the highlight checks.
TRACE_AGE = timedelta(minutes=5)
TRACE_LATENCY_MS = 2780
TRACE_COST = 0.0004
TRACE_CORPUS = 7
TRACE_INTENT = "about_andre"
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
        "sources": [13],
    },
    {
        "kind": "claim",
        "text": "Those pipelines handled millions of events per day.",
        "verdict": "gap",
        "sources": [],
    },
]
# (step, start ms, latency ms); the model steps' models come from the models file (STAGE_OF)
SPANS = [
    ("guard", 0, 140),
    ("route", 140, 210),
    ("cache", 350, 12),
    ("retrieve", 362, 230),
    ("rerank", 592, 420),
    ("assess", 1012, 310),
    ("answer", 1322, 1098),
    ("verify", 2420, 360),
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
    # The model spans (F02-T51): the trace's UTC day and expiry, the step, the tokens in and out.
    model_spans: list[tuple[date, datetime, str, int, int]] = field(default_factory=list)


def last_days(today: date, count: int) -> list[date]:
    """The last `count` UTC days, oldest first, today last."""
    return [today - timedelta(days=back) for back in range(count - 1, -1, -1)]


def first(cursor: Any) -> Any:
    """The first column of the one row a query returns (every query here returns one)."""
    row = cursor.fetchone()
    if row is None:
        raise RuntimeError("a query that returns one row returned none")
    return row[0]


def expected(ledger: Ledger, now: datetime, sums: dict[date, Decimal] | None) -> dict[str, Any]:
    """The figures the dashboard should show for these rows at `now`: rows past `expires_at` left out, hidden
    ones counted (docs/lld.md "Activity figures"). Each day carries its offset from today too. `sums` are the
    days' estimated costs (`estimate_sums`), None when a stage has no paid price."""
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

    # empty, so null on every day, when a stage has no paid price (docs/lld.md "Estimated cost")
    estimated = (
        {}
        if sums is None
        else {day: str(total.quantize(COST_STEP, ROUND_HALF_UP)) for day, total in sums.items()}
    )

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
            {
                **dated(day),
                "cost": str(ledger.budget.get(day, Decimal(0)).quantize(COST_STEP)),
                "estimated": estimated.get(day),
            }
            for day in last_days(today, DAYS_OF_SPANS)
        ],
    }


def estimate_sums(
    ledger: Ledger, now: datetime, prices: dict[str, tuple[Decimal, Decimal]] | None
) -> dict[date, Decimal] | None:
    """Each of the last DAYS_OF_SPANS days' estimated cost, unrounded: the stored tokens of the model spans
    not yet expired, at the paid `prices` (`paid_prices`); None when they are None."""
    if prices is None:
        return None
    sums = {day: Decimal(0) for day in last_days(now.date(), DAYS_OF_SPANS)}
    for day, expires, step, tokens_in, tokens_out in ledger.model_spans:
        if day in sums and expires > now:
            price_in, price_out = prices[STAGE_OF[step]]
            sums[day] += (tokens_in * price_in + tokens_out * price_out) / MILLION
    return sums


def apply_paid_share(
    conn: psycopg.Connection, ledger: Ledger, share: Decimal, sums: dict[date, Decimal]
) -> None:
    """Each `budget_daily` row's cost becomes `share` of its day's estimate, rounded half up (F02-T53 D3);
    `requests` stays, and the ledger's budget takes the new values."""
    for day in ledger.budget:
        ledger.budget[day] = (share * sums[day]).quantize(COST_STEP, ROUND_HALF_UP)
        conn.execute("UPDATE budget_daily SET cost_usd = %s WHERE day = %s", (ledger.budget[day], day))


def small_step_share() -> float:
    """`SMALL_STEP_SHARE`, read from the file values.mjs reads too."""
    return float(json.loads(SMALL_STEP_SHARE_FILE.read_text(encoding="utf-8"))["SMALL_STEP_SHARE"])


def small_step_at_an_end(values: dict[str, Any]) -> str | None:
    """A small step (values.mjs's `SMALL_STEP_SHARE`, over every day and step of the oracle, as values.mjs
    classifies it) first or last among the time per step's columns, if any."""
    largest = {step: max((d["ms"][step] or 0) for d in values["step_days"]) for step in values["steps"]}
    top = max(largest.values())
    ends = {values["steps"][0], values["steps"][-1]}
    small = [step for step in ends if largest[step] < small_step_share() * top]
    return small[0] if small else None


def paid_prices(chains: Chains) -> dict[str, tuple[Decimal, Decimal]] | None:
    """Each priced stage's paid entry price (US$ per Mtok in, out), written here from the file's chains; None
    unless every stage of `PRICED_STAGES` has one."""
    found = {}
    for stage in chains.stages:
        paid = next((e.price for e in stage.entries if e.paid and e.price is not None), None)
        if stage.name in PRICED_STAGES and paid is not None:
            found[stage.name] = (paid.input_per_mtok, paid.output_per_mtok)
    return found if all(name in found for name in PRICED_STAGES) else None


def span_entry(chains: Chains, step: str, fell_back: bool) -> Entry | None:
    """The models file entry a span of `step` names: its stage chain's first, or its second (the first when it
    has one) on a fallback; None for a step without a model call or an empty chain."""
    stage = STAGE_OF.get(step)
    chain = next((c.entries for c in chains.stages if c.name == stage), [])
    if not chain:
        return None
    return chain[min(1, len(chain) - 1)] if fell_back else chain[0]


def span_cost(entry: Entry | None) -> float:
    """A span's cost: TRACE_COST when its entry is paid, else 0."""
    return TRACE_COST if entry is not None and entry.paid else 0


def insert_span(
    conn: psycopg.Connection,
    chains: Chains,
    trace_id: Any,
    step: str,
    started: datetime,
    latency: int,
    fell_back: bool,
) -> Entry | None:
    """One span; a model step carries its entry's model and provider (span_entry), tokens and cost. Returns
    the entry, None for a step without a model."""
    entry = span_entry(chains, step, fell_back)
    model_columns: tuple[Any, ...] = (None,) * 5
    if entry is not None:
        reason = FALLBACK_REASON if fell_back else None
        model_columns = (entry.model, entry.provider, reason, TOKENS_IN, TOKENS_OUT)
    conn.execute(
        "INSERT INTO trace_spans (trace_id, step, started_at, latency_ms, model, provider, fallback_reason,"
        " tokens_in, tokens_out, cost_usd) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)",
        (trace_id, step, started, latency, *model_columns, span_cost(entry)),
    )
    return entry


def seed_days(
    conn: psycopg.Connection,
    rng: random.Random,
    now: datetime,
    today: datetime,
    chains: Chains,
    ledger: Ledger,
) -> None:
    """Traces on each of the last 30 days, with spans of every step on those of the last 14 (fallbacks:
    FALLBACK_EVERY)."""
    with_spans = 0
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
            with_spans += 1
            started = created
            for step, mean in STEPS.items():
                factor = JITTER[0] + rng.random() * JITTER[1] + (SLOW_EXTRA if back == SLOW_DAY else 0)
                latency = round(mean * factor)
                fell_back = step == FALLBACK_STEP and with_spans % FALLBACK_EVERY == 0
                entry = insert_span(conn, chains, trace_id, step, started, latency, fell_back)
                ledger.spans.append((created.date(), step, latency, expires))
                if entry is not None:
                    ledger.model_spans.append((created.date(), expires, step, TOKENS_IN, TOKENS_OUT))
                started += timedelta(milliseconds=latency)


def seed_budget_and_gateway(
    conn: psycopg.Connection,
    rng: random.Random,
    now: datetime,
    today: datetime,
    chains: Chains,
    ledger: Ledger,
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
        (uuid.uuid4(), now, now + timedelta(days=1), chains.sha256),
    )


def seed_snapshot(conn: psycopg.Connection, now: datetime) -> None:
    """The UptimeRobot uptime the status panel shows, over the last UPTIME_DAYS."""
    window = {"from": (now - timedelta(days=UPTIME_DAYS)).isoformat(), "to": now.isoformat()}
    conn.execute(
        "INSERT INTO external_snapshots (taken_at, source, kind, payload)"
        " VALUES (%s, 'uptimerobot', 'uptime', %s)",
        (now, Jsonb({"uptime_percent": UPTIME_PERCENT, **window})),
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


def seed_trace(conn: psycopg.Connection, now: datetime, chains: Chains, ledger: Ledger) -> str:
    """The trace with claims and sources; returns its id. Its cost is its spans' (a paid entry's), and its
    models config version the models file's SHA-256, standing in for the API's."""
    created = now - TRACE_AGE
    expires = now + timedelta(days=TRACE_TTL_DAYS)
    cost = sum(span_cost(span_entry(chains, step, step == FALLBACK_STEP)) for step, _, _ in SPANS)
    trace_id = first(
        conn.execute(
            "INSERT INTO public_traces (created_at, expires_at, outcome, intent, lang, corpus_version,"
            " model_config_version, latency_ms, public_ok, cost_usd, payload)"
            " VALUES (%s, %s, 'answered', %s, 'en', %s, %s, %s, true, %s, %s)"
            " RETURNING id",
            (
                created,
                expires,
                TRACE_INTENT,
                TRACE_CORPUS,
                chains.sha256,
                TRACE_LATENCY_MS,
                cost,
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
    for step, start, latency in SPANS:
        ledger.spans.append((created.date(), step, latency, expires))
        started = created + timedelta(milliseconds=start)
        entry = insert_span(conn, chains, trace_id, step, started, latency, step == FALLBACK_STEP)
        if entry is not None:
            ledger.model_spans.append((created.date(), expires, step, TOKENS_IN, TOKENS_OUT))
    return str(trace_id)


def paid_share_value(text: str) -> Decimal:
    """`--paid-share`'s value: a number from 0 to 1 (NaN and Infinity are not)."""
    message = f"{text!r} is not a number from 0 to 1"
    try:
        value = Decimal(text)
    except InvalidOperation:
        raise argparse.ArgumentTypeError(message) from None
    if not value.is_finite() or not 0 <= value <= 1:
        raise argparse.ArgumentTypeError(message)
    return value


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
    parser.add_argument(
        "--evals",
        action="store_true",
        help="also write example eval runs and defense events, for the figures (not the browser check)",
    )
    parser.add_argument(
        "--paid-share",
        type=paid_share_value,
        help="each budget day's spending is this share of its estimated cost (F02-T53, for the figures)",
    )
    args = parser.parse_args(argv)
    try:
        chains = read_chains(args.models_file)
    except ModelsFileError as exc:
        print(f"models file: {exc}", file=sys.stderr)
        return 2
    prices = paid_prices(chains)
    if args.paid_share is not None and prices is None:
        print("--paid-share needs a paid price for every stage in the models file", file=sys.stderr)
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
        for table in (*MUST_BE_EMPTY, *(EVALS_MUST_BE_EMPTY if args.evals else ())):
            if first(conn.execute(f"SELECT EXISTS (SELECT 1 FROM {table})")):
                print(f"refusing: {table} already has rows; seed a fresh, migrated database", file=sys.stderr)
                return 1
        ledger = Ledger()
        seed_days(conn, rng, now, today, chains, ledger)
        seed_budget_and_gateway(conn, rng, now, today, chains, ledger)
        seed_snapshot(conn, now)
        seed_edge_cases(conn, now, today, ledger)
        trace_id = seed_trace(conn, now, chains, ledger)
        if args.evals:
            seed_evals(conn, now, TRACE_CORPUS, chains.sha256)
        sums = estimate_sums(ledger, now, prices)
        if args.paid_share is not None:
            if sums is None:  # the check before the connection rules this out
                raise RuntimeError("--paid-share without paid prices")
            apply_paid_share(conn, ledger, args.paid_share, sums)
        values = expected(ledger, now, sums)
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
