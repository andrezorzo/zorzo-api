"""The figures of the activity page, `/dash/` (LLD "Dashboard pages", "Window", "Activity figures" and "Time
per step").

A window is whole UTC days, today included: window N holds the rows created from 00:00 UTC of the day N - 1
days before today and not past `expires_at`, hidden and removed ones included (a count shows no question).
The time per step has its own `STEP_DAYS`, over the same rows.
"""

import uuid
from dataclasses import dataclass, field
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from typing import Any

from data.models import ACTIVE_VERSION, Document, PublicTrace
from django.db import connection
from django.db.models import Count, Q
from django.db.models.fields.json import KT
from django.db.models.functions import Now, TruncDate
from django.http import HttpRequest

from pages import format as fmt

WINDOWS = (7, 30)  # DASH_WINDOWS (LLD "9. Values and configuration")
DEFAULT_WINDOW = 30
RECENT_QUESTIONS_MAX = 6
CITED_SOURCES_MAX = 7
# The questions-per-day series, one per stored outcome, `cached` counted as answered.
SERIES = ("answered", "abstained", "declined", "degraded", "blocked", "error")
SERIES_OF = {"cached": "answered"}
# The agent handled them from its sources: the success figure counts them, and only they are recent questions.
SUCCESS_OUTCOMES = ("answered", "cached", "abstained")
PUBLISHED_VERDICTS = ("supported", "partial")
MEDIAN, P95 = 0.5, 0.95
STEP_DAYS = 14  # STEP_DAYS (LLD "9. Values and configuration")
# The step the headline's model figures leave out: its model may be the local cross-encoder, never a chat
# model, so the fallback rate and the tokens stay the chat models' (F05-T33).
RERANK_STEP = "rerank"
# The pipeline's order of the steps, the stream schema's; the dashboard doesn't import `core` (ADR 0015).
STEP_ORDER = (
    "guard",
    "route",
    "cache",
    "retrieve",
    "rerank",
    "tools",
    "assess",
    "reformulate",
    "answer",
    "verify",
    "repair",
    "finish",
)

HEADLINE_SQL = """
WITH w AS (
    SELECT id, outcome, latency_ms, session_hash FROM public_traces
    WHERE created_at >= %(start)s AND expires_at > now()
), s AS (
    SELECT trace_id, bool_or(model IS NOT NULL) AS called, bool_or(fallback_reason IS NOT NULL) AS fell_back,
           sum(tokens_in) AS tokens_in, sum(tokens_out) AS tokens_out
    FROM trace_spans WHERE trace_id IN (SELECT id FROM w) AND step <> %(rerank)s GROUP BY trace_id
)
SELECT count(*), count(DISTINCT w.session_hash),
       percentile_disc(%(median)s) WITHIN GROUP (ORDER BY w.latency_ms),
       percentile_disc(%(p95)s) WITHIN GROUP (ORDER BY w.latency_ms),
       count(*) FILTER (WHERE w.outcome = ANY(%(success)s)),
       count(*) FILTER (WHERE s.called), count(*) FILTER (WHERE s.called AND s.fell_back),
       coalesce(sum(s.tokens_in), 0), coalesce(sum(s.tokens_out), 0)
FROM w LEFT JOIN s ON s.trace_id = w.id
"""
# Each document's answers in the window whose published claims cite one of its chunks, by the claims' chunk
# ids (a cached answer's trace has claims but no retrieval hits). Ids compared as text, so a stored id that
# isn't a number matches nothing instead of failing the page. Title and kind from the newest version that
# has the document.
CITED_SQL = """
WITH cites AS (
    SELECT DISTINCT t.id AS trace_id, d.doc_key
    FROM public_traces t
    CROSS JOIN LATERAL jsonb_array_elements(
        CASE WHEN jsonb_typeof(t.payload -> 'events') = 'array' THEN t.payload -> 'events' END) e
    CROSS JOIN LATERAL jsonb_array_elements_text(
        CASE WHEN e ->> 'kind' = 'claim' AND e ->> 'verdict' = ANY(%(verdicts)s)
             AND jsonb_typeof(e -> 'sources') = 'array' THEN e -> 'sources' END) source
    JOIN chunks c ON c.id::text = source
    JOIN documents d ON d.id = c.document_id
    WHERE t.created_at >= %(start)s AND t.expires_at > now()
), latest AS (
    SELECT DISTINCT ON (doc_key) doc_key, title, kind FROM documents ORDER BY doc_key, corpus_version DESC
)
SELECT l.title, l.kind, count(*) AS answers
FROM cites JOIN latest l USING (doc_key)
GROUP BY l.doc_key, l.title, l.kind
ORDER BY answers DESC, l.title
LIMIT %(limit)s
"""
# Each step's mean span time per UTC day of the trace's creation, over the rows of "Activity figures".
STEPS_SQL = """
SELECT s.step, (t.created_at AT TIME ZONE 'UTC')::date AS day, avg(s.latency_ms) AS mean_ms
FROM trace_spans s JOIN public_traces t ON t.id = s.trace_id
WHERE t.created_at >= %(start)s AND t.expires_at > now() AND s.step <> 'tool'  -- inside `tools`' time
GROUP BY s.step, day
"""


@dataclass(frozen=True)
class Headline:
    conversations: int
    questions: int
    median_ms: int | None
    p95_ms: int | None
    success: float | None  # a ratio; None with no question
    fallback: float | None  # a ratio; None with no model call
    tokens_in: int | None  # None with no model call
    tokens_out: int | None


@dataclass(frozen=True)
class Day:
    day: date
    counts: dict[str, int]

    @property
    def total(self) -> int:
        return sum(self.counts.values())


@dataclass(frozen=True)
class Topic:
    intent: str
    questions: int
    share: float  # a ratio of the window's questions that have an intent


@dataclass(frozen=True)
class Cited:
    title: str
    kind: str
    answers: int


@dataclass(frozen=True)
class Recent:
    id: uuid.UUID
    created_at: datetime
    question: str
    outcome: str
    latency_ms: int | None


@dataclass(frozen=True)
class Activity:
    window: int
    headline: Headline
    days: list[Day]
    topics: list[Topic] = field(default_factory=list)
    cited: list[Cited] = field(default_factory=list)
    recent: list[Recent] = field(default_factory=list)
    source_count: int = 0


@dataclass(frozen=True)
class StepDay:
    day: date
    ms: list[int | None]  # one per step of `StepTimes.steps`; None with no span that day


@dataclass(frozen=True)
class StepTimes:
    steps: list[str]  # those with a span in the days, in the pipeline's order, unknown ones last as stored
    days: list[StepDay]  # one per UTC day of the last STEP_DAYS, today last


def page_window(request: HttpRequest) -> int:
    """The `window` query parameter, as Django reads it (the last one when repeated); anything but a listed
    value is the default."""
    value = request.GET.get("window")
    return next((window for window in WINDOWS if value == str(window)), DEFAULT_WINDOW)


def day_range(first: date, count: int) -> list[date]:
    """`count` days from `first`, in order."""
    return [first + timedelta(days=n) for n in range(count)]


def window_start(window: int, now: datetime) -> datetime:
    today = now.astimezone(UTC).replace(hour=0, minute=0, second=0, microsecond=0)
    return today - timedelta(days=window - 1)


def activity(window: int, now: datetime | None = None) -> Activity:
    now = now or datetime.now(UTC)
    start = window_start(window, now)
    traces = PublicTrace.objects.filter(created_at__gte=start, expires_at__gt=Now())
    return Activity(
        window=window,
        headline=_headline(start),
        days=_days(traces, start.date(), window),
        topics=_topics(traces),
        cited=_cited(start),
        recent=_recent(),
        source_count=Document.objects.filter(corpus_version__status=ACTIVE_VERSION).count(),
    )


def _headline(start: datetime) -> Headline:
    params: dict[str, Any] = {
        "start": start,
        "median": MEDIAN,
        "p95": P95,
        "success": list(SUCCESS_OUTCOMES),
        "rerank": RERANK_STEP,
    }
    with connection.cursor() as cursor:
        cursor.execute(HEADLINE_SQL, params)
        row = cursor.fetchone()
    questions, conversations, median, p95, succeeded, called, fell_back, tokens_in, tokens_out = row
    return Headline(
        conversations=conversations,
        questions=questions,
        median_ms=median,
        p95_ms=p95,
        success=succeeded / questions if questions else None,
        fallback=fell_back / called if called else None,
        tokens_in=tokens_in if called else None,
        tokens_out=tokens_out if called else None,
    )


def _days(traces: Any, first: date, window: int) -> list[Day]:
    counts = {day: dict.fromkeys(SERIES, 0) for day in day_range(first, window)}
    rows = (
        traces.annotate(day=TruncDate("created_at", tzinfo=UTC))
        .values("day", "outcome")
        .annotate(questions=Count("id"))
    )
    for row in rows:
        series = SERIES_OF.get(row["outcome"], row["outcome"])
        if row["day"] in counts and series in counts[row["day"]]:
            counts[row["day"]][series] += row["questions"]
    return [Day(day, by_series) for day, by_series in counts.items()]


def _topics(traces: Any) -> list[Topic]:
    rows = list(
        traces.filter(intent__isnull=False).values("intent").annotate(questions=Count("id")).order_by()
    )
    total = sum(row["questions"] for row in rows)
    topics = [Topic(row["intent"], row["questions"], row["questions"] / total) for row in rows]
    return sorted(topics, key=lambda topic: (-topic.questions, topic.intent))


def _cited(start: datetime) -> list[Cited]:
    params: dict[str, Any] = {
        "start": start,
        "verdicts": list(PUBLISHED_VERDICTS),
        "limit": CITED_SOURCES_MAX,
    }
    with connection.cursor() as cursor:
        cursor.execute(CITED_SQL, params)
        return [Cited(title, kind, answers) for title, kind, answers in cursor.fetchall()]


def _recent() -> list[Recent]:
    allowed = Q(outcome__in=SUCCESS_OUTCOMES, public_ok=True, removed_at__isnull=True, expires_at__gt=Now())
    rows = (
        PublicTrace.objects.filter(allowed)
        .annotate(question=KT("payload__question"))
        .order_by("-created_at", "-id")
        .values("id", "created_at", "question", "outcome", "latency_ms")[:RECENT_QUESTIONS_MAX]
    )
    return [
        Recent(row["id"], row["created_at"], row["question"] or "", row["outcome"], row["latency_ms"])
        for row in rows
    ]


def step_times(now: datetime | None = None) -> StepTimes:
    """Each step's mean time per UTC day of the last `STEP_DAYS`, today included, rounded half up to whole ms;
    no steps when none ran in those days."""
    start = window_start(STEP_DAYS, now or datetime.now(UTC))
    with connection.cursor() as cursor:
        cursor.execute(STEPS_SQL, {"start": start})
        means = {(step, day): mean for step, day, mean in cursor.fetchall()}
    rank = {step: index for index, step in enumerate(STEP_ORDER)}
    steps = sorted({step for step, _ in means}, key=lambda step: (rank.get(step, len(STEP_ORDER)), step))
    return StepTimes(
        steps=steps,
        days=[
            StepDay(day, [_whole_ms(means.get((step, day))) for step in steps])
            for day in day_range(start.date(), STEP_DAYS)
        ],
    )


def _whole_ms(mean: Decimal | None) -> int | None:
    return None if mean is None else fmt.whole_ms(mean)
