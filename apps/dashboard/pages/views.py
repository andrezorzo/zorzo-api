"""The public pages (LLD "Dashboard pages"): the activity page, `/dash/`, and the trace page, `/dash/t/<id>`,
read from the database only.

Every response, the expired and removed pages included, carries the language it was rendered in and the
edge cache's `max-age` (`DASH_CACHE_TTL`); a trace page's is capped at the whole seconds left to its
`expires_at`, so the edge never serves it past its expiry (F02-T34).
"""

import uuid
from collections import defaultdict
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from functools import cached_property
from typing import Any

from data.models import PublicTrace, TraceSpan
from django.conf import settings
from django.db.models.functions import Now
from django.http import HttpRequest, HttpResponse
from django.utils import translation
from django.utils.dateformat import format as format_date
from django.utils.html import conditional_escape, format_html
from django.utils.http import urlencode
from django.utils.safestring import mark_safe
from django.utils.timesince import timeuntil
from django.utils.translation import gettext_lazy as _
from django.utils.translation import pgettext_lazy
from rag_dashboard.models_file import Entry, Price

from pages import activity as figures
from pages import budget as spending
from pages import charts, estimate, trace_tools
from pages import format as fmt
from pages import status as gateway_status
from pages.defense_catalog import category_label
from pages.http import render_public
from pages.labels import NO_VALUE, OUTCOMES, SEPARATOR, label
from pages.language import page_language

TIMELINE_WIDTH = 1000  # the SVG viewBox width the bars are drawn on
MIN_BAR_WIDTH = 3  # a step too short to see still gets a sliver
US_PER_MS = 1000
ONE_US = timedelta(microseconds=1)
EXPIRY_DEPTH = 1  # "expires in 29 days", not "29 days, 23 hours"
ONE_MINUTE = timedelta(minutes=1)  # under it, `timeuntil` reads "0 minutes"
SHORT_ID_CHARS = 6  # the trace id's start, as the breadcrumb shows it
BAR_DECIMALS = 1  # a bar's place and width on the timeline, in viewBox units
STATUS_EXPIRED = 404
STATUS_REMOVED = 410
TOOL_STEP = "tool"  # a tool call's span (F04-T04)
CACHED = "cached"  # the outcome of an answer served from the answer cache (F02-T52)

VERDICTS = {
    "supported": pgettext_lazy("verdict", "supported"),
    "partial": pgettext_lazy("verdict", "partly supported"),
    "unsupported": pgettext_lazy("verdict", "removed: not supported by the sources"),
    "gap": pgettext_lazy("verdict", "not covered by the sources"),
}
UNDER_A_MINUTE = pgettext_lazy("time left to a trace's expiry", "less than a minute")
SERIES_LABELS = {series: OUTCOMES[series] for series in figures.SERIES}
# Date formats (Django's `date` filter) in the page language: a chart's day, a recent question's moment.
DAY_FORMAT = pgettext_lazy("date format of a chart's day", "m/d")
WHEN_FORMAT = pgettext_lazy("date format of a recent question", "m/d H:i")
# The window's day labels: every day of a week, every fifth (counted back from today) of a month; one step per
# window of `WINDOWS`, in its order.
DAY_LABEL_EVERY = dict(zip(figures.WINDOWS, (1, 5), strict=True))
ESTIMATE_SERIES = "estimated"  # the estimate's outlined column, on the same chart
SPEND_SERIES = "spent"  # the daily spending chart's one series: the day's `budget_daily.cost_usd`
SPEND_LABEL_EVERY = 3  # the daily spending's day labels: every third, counted back from today
FALLBACK_REASONS = {
    "cooling_down": _("skipped while cooling down"),
    "rate_limited": _("the earlier entry was rate limited"),
    "timeout": _("the earlier entry timed out"),
    "failed": _("the earlier entry failed"),
}
DEGRADED_REASONS = {
    "models_unavailable": _("the models were unavailable"),
    "budget_exhausted": _("the day's budget was spent"),
    "quota_exhausted": _("the free quota ran out"),
    "deadline": _("the time limit was reached"),
}
# The search-only reasons of the status panel, as the gateway state names them (F02-T07).
MODE_REASONS = {
    "models_unavailable": _("models unavailable"),
    "budget_exhausted": _("today's budget is spent"),
    "quota_exhausted": _("free quota exhausted"),
}
CLOCK_FORMAT = "H:i:s"  # a time of the status panel, always in UTC
STATUS_DAY_FORMAT = pgettext_lazy("date format of a status time not today's", "m/d")
NO_ESTIMATE = _("No estimate: the models file has no paid price for every stage.")
_EST = _("est. %(cost)s")
_PRICE_PAIR = _("%(input)s per million input tokens, %(output)s per million output tokens")
_ESTIMATE_NOTE = _(
    "Estimated cost: the stored tokens at the paid model's price in the models file now (%(prices)s). It "
    "assumes no free model answered, so it is not money spent."
)
NOTICES = {
    STATUS_EXPIRED: (
        _("Trace expired"),
        _("This trace expired"),
        _("Traces stay public for a limited time. This one is past it, or the link is wrong."),
    ),
    STATUS_REMOVED: (
        _("Trace removed"),
        _("This trace was removed"),
        _("The owner took this trace off the public pages on purpose."),
    ),
}


@dataclass
class _Row:
    step: str
    time: str = ""
    model: str = ""
    provider: str = ""
    tokens: str = NO_VALUE
    cost: str = NO_VALUE
    estimate: str = ""  # "est. US$ …" as safe HTML (the amount in a nowrap span), F02-T51; empty when none
    fallback: str = ""
    cut: bool = False
    start: str = ""  # ms after the first span's start, for the timeline's tooltip
    x: float = 0
    width: float = 0
    # A tool call (F04-T04): its tool ("refused call" when it named no tool the registry holds), its argument
    # ("—" for none), its status and whether the result was the request's memoized one.
    tool_label: str = ""
    argument_label: str = ""
    status: str = ""
    status_label: str = ""
    cache_hit: bool = False

    @property
    def is_tool(self) -> bool:
        return self.step == TOOL_STEP

    @property
    def detail(self) -> str:
        """A tool row's call, "<tool> · <argument>"; its status follows it in the row."""
        return f"{self.tool_label}{SEPARATOR}{self.argument_label}"

    @cached_property
    def started(self) -> str:
        return str(_("started at %(time)s") % {"time": self.start})

    @property
    def tip_lines(self) -> list[str]:
        """The tooltip's lines above the duration: the step or tool with the start, and a tool call's
        argument, status and cache hit."""
        if not self.is_tool:
            return [f"{self.step}{SEPARATOR}{self.started}"]
        outcome = [self.argument_label, self.status_label, *([str(_("cache hit"))] if self.cache_hit else [])]
        return [f"{self.tool_label}{SEPARATOR}{self.started}", SEPARATOR.join(outcome)]


@dataclass
class _Claim:
    text: str
    verdict: str
    verdict_label: str
    # "[2]" with the source's number, or "#<chunk id>" / the passage id when it isn't listed
    refs: list[tuple[str, int | None]]
    cites: list[int]  # the numbers of the sources it cites, which the highlight reads


def activity_page(request: HttpRequest) -> HttpResponse:
    lang = page_language(request)
    window = figures.page_window(request)
    now = datetime.now(UTC)  # one clock for the window, the step days, the budget and the "updated" time

    with translation.override(lang):
        context = _activity_context(figures.activity(window, now), lang, now)
        state = gateway_status.status()
        prices = estimate.paid_prices(state.stages)  # the stages the status read: one read of the file
        context |= _status_context(state)
        context.update(_steps_context(figures.step_times(now)))
        context.update(
            _budget_context(
                spending.budget(window, spending.budget_limits(), prices, now), _estimate_note(prices)
            )
        )
    return render_public(request, "pages/activity.html", context)


def trace_page(request: HttpRequest, trace_id: str) -> HttpResponse:
    now = datetime.now(UTC)  # one clock for the header's time left and the page's `max-age`
    trace = _find(trace_id)
    if trace is None or trace.removed_at is not None:
        status = STATUS_EXPIRED if trace is None else STATUS_REMOVED
        title, heading, body = NOTICES[status]
        notice = {"title": title, "heading": heading, "body": body}
        return render_public(request, "pages/notice.html", notice, status=status)
    max_age = min(settings.DASH_CACHE_TTL, _seconds_left(trace, now))
    with translation.override(page_language(request)):
        context = _trace_context(trace, now, estimate.read_paid_prices(settings.MODELS_FILE))
    return render_public(request, "pages/trace.html", context, max_age=max_age)


@dataclass
class _Figure:
    label: str
    value: fmt.Measure
    tone: str = ""


@dataclass
class _ChartDay:
    """One day's column of the questions per day: its outcome counts."""

    day: date
    labeled: bool  # its date shows under the chart; the days between labels show none
    column: charts.Column
    counts: list[int]
    total: int

    @property
    def by_series(self) -> list[tuple[str, int]]:
        """Each series' label and count, as the column's hover title shows them."""
        return [(str(SERIES_LABELS[s]), n) for s, n in zip(figures.SERIES, self.counts, strict=True)]


@dataclass
class _SpendDay:
    """One day's column of the daily spending: its cost, and its estimate when there is one (F02-T51)."""

    day: date
    labeled: bool  # as `_ChartDay.labeled`
    column: charts.Column
    cost: str
    estimated: str = ""
    outline: charts.Column | None = None  # the estimate's outlined column; None on a day without one


@dataclass
class _RecentRow:
    id: uuid.UUID
    created_at: datetime
    question: str
    outcome: str
    outcome_label: str
    time: fmt.Measure | str  # "—" with no latency


@dataclass
class _BarRow:
    label: str
    share: str
    count: str
    width: float
    kind: str = ""


def _activity_context(activity: figures.Activity, lang: str, rendered_at: datetime) -> dict[str, Any]:
    days = activity.days
    rows = [day.counts for day in days]
    top = charts.column_top(rows, figures.SERIES)
    columns = charts.stacked_columns(rows, figures.SERIES, top)
    labels = _labeled(len(days), DAY_LABEL_EVERY[activity.window])
    chart_days = [
        _ChartDay(
            day=day.day,
            labeled=labeled,
            column=column,
            counts=[day.counts[series] for series in figures.SERIES],
            total=day.total,
        )
        for day, column, labeled in zip(days, columns, labels, strict=True)
    ]
    ticks = charts.ticks(top)
    topic_bars = charts.bars([topic.questions for topic in activity.topics])
    cited_bars = charts.bars([source.answers for source in activity.cited])
    return {
        "active_tab": "overview",
        "day_format": str(DAY_FORMAT),
        "when_format": str(WHEN_FORMAT),
        "page_query": urlencode({"window": activity.window}),
        "window": activity.window,
        "windows": figures.WINDOWS,
        "chart_frame": charts.ActivityFrame(),
        "rendered_at": rendered_at,
        "cache_ttl": settings.DASH_CACHE_TTL,
        "headline": _headline(activity.headline),
        "series": [(series, SERIES_LABELS[series]) for series in figures.SERIES],
        "days": chart_days,
        "has_questions": activity.headline.questions > 0,
        "ticks": [fmt.count(tick) for tick in reversed(ticks)],  # top to bottom
        "gridlines": [charts.tick_y(tick, top) for tick in ticks],
        "topics": [
            _BarRow(topic.intent, str(fmt.percent(topic.share)), fmt.count(topic.questions), bar.width)
            for topic, bar in zip(activity.topics, topic_bars, strict=True)
        ],
        "cited": [
            _BarRow(source.title, "", fmt.count(source.answers), bar.width, source.kind)
            for source, bar in zip(activity.cited, cited_bars, strict=True)
        ],
        "source_count": activity.source_count,
        "recent": [
            _RecentRow(
                id=row.id,
                created_at=row.created_at,
                question=row.question,
                outcome=row.outcome,
                outcome_label=label(OUTCOMES, row.outcome),
                time=fmt.seconds(row.latency_ms) if row.latency_ms is not None else NO_VALUE,
            )
            for row in activity.recent
        ],
        "lang": lang,
    }


def _steps_context(times: figures.StepTimes) -> dict[str, Any]:
    """The time per step and day: a table, one row per UTC day and one column per step, which the 3D chart
    replaces when it can draw. Each cell is its step (a phone card's label), its figure as shown ("—" with no
    span that day) and the whole ms the chart reads."""
    return {
        "step_days": figures.STEP_DAYS,
        "steps": times.steps,
        "step_rows": [
            (
                day.day,
                [
                    (step, fmt.milliseconds(ms) if ms is not None else NO_VALUE, ms)
                    for step, ms in zip(times.steps, day.ms, strict=True)
                ],
            )
            for day in times.days
        ],
    }


@dataclass
class _Cooling:
    entry: str  # "<stage> · <model>"
    until: str
    status: str


@dataclass
class _Provider:
    name: str
    label: str  # "available" or "unknown"; empty while its entries cool
    tone: str  # the state's dot and color: ok or unknown
    cooling: list[_Cooling]


@dataclass
class _ChainEntry:
    name: str  # provider/model, as the file writes them
    paid: bool
    paused: bool
    title: str


@dataclass
class _ChainStage:
    name: str
    entries: list[_ChainEntry]


def _clock(moment: datetime) -> str:
    """A time of the status panel in UTC, with the date when it isn't today's."""
    shown = format_date(moment, CLOCK_FORMAT)
    if moment.astimezone(UTC).date() == datetime.now(UTC).date():
        return shown
    return f"{format_date(moment, str(STATUS_DAY_FORMAT))} {shown}"


def _mode_line(status: gateway_status.Status) -> str:
    """The mode with its reason and time, or why the state is unknown."""
    state = status.state
    if state is not None:
        mode = [str(_("normal mode")) if state.mode == "normal" else str(_("search-only mode"))]
        if state.reason is not None:
            mode.append(label(MODE_REASONS, state.reason))
        mode.append(str(_("as of %(time)s UTC") % {"time": _clock(state.taken_at)}))
        return SEPARATOR.join(mode)
    if status.last_taken_at is not None:
        last = str(_("last state at %(time)s UTC") % {"time": _clock(status.last_taken_at)})
        return SEPARATOR.join([str(_("state unknown")), last])
    if status.missing:
        return SEPARATOR.join([str(_("state unknown")), str(_("no state yet"))])
    return str(_("state unknown"))


def _status_context(status: gateway_status.Status) -> dict[str, Any]:
    state = status.state
    cooling = {(c.stage, c.provider, c.model): c for c in (state.cooldowns if state is not None else [])}
    uptime = status.uptime
    return {
        "mode_line": _mode_line(status),
        "mode_tone": "unknown" if state is None else "ok" if state.mode == "normal" else "wait",
        "uptime": None
        if uptime is None
        else {"days": uptime.days, "value": fmt.uptime(uptime.percent), "taken_at": _clock(uptime.taken_at)},
        "providers": _providers(status, list(cooling.values())),
        "chain": status.chain,
        "chain_stages": [
            _ChainStage(
                stage.name,
                [_chain_entry(e, cooling.get((stage.name, e.provider, e.model))) for e in stage.entries],
            )
            for stage in status.stages
        ],
    }


def _chain_entry(entry: Entry, cooling: gateway_status.Cooling | None) -> _ChainEntry:
    name = f"{entry.provider}/{entry.model}"
    title = (
        str(
            _("paused until %(time)s UTC (%(status)s)")
            % {"time": _clock(cooling.until), "status": cooling.status}
        )
        if cooling is not None
        else ""
    )
    return _ChainEntry(name, entry.paid, cooling is not None, title)


def _providers(status: gateway_status.Status, cooldowns: list[gateway_status.Cooling]) -> list[_Provider]:
    """Each provider with its state: those of the chain shown, in order of first appearance, then any other a
    cooldown names. When the chain isn't shown (its file isn't the API's, or can't be read), only those the
    cooldowns name: the page doesn't trust the file to say which providers run."""
    shown = status.stages if status.chain == "shown" else []
    names = dict.fromkeys(
        [*(e.provider for stage in shown for e in stage.entries), *(c.provider for c in cooldowns)]
    )
    if status.state is None:
        return [_Provider(name, str(_("unknown")), "unknown", []) for name in names]
    lines: dict[str, list[_Cooling]] = defaultdict(list)
    for c in cooldowns:
        lines[c.provider].append(_Cooling(f"{c.stage}{SEPARATOR}{c.model}", _clock(c.until), c.status))
    return [_Provider(name, "" if lines[name] else str(_("available")), "ok", lines[name]) for name in names]


def _budget_context(budget: spending.Budget, note: str) -> dict[str, Any]:
    """The budget panels: today's spending on the gauge, and the daily spending's columns against the cap,
    with the estimated cost beside the real one (the gauge stays the real spending); `note` is the line
    under the estimate."""
    estimate_ = budget.estimate
    real = [float(day.cost_usd) for day in budget.days]
    guessed = [float(cost) for cost in estimate_.days] if estimate_ is not None else []
    limits = budget.limits
    cap = float(limits.cap)
    # One scale: the axis covers the highest real column, the highest estimate and the cap.
    top = charts.nice_max(max([*real, *guessed, cap]))
    columns = charts.stacked_columns([{SPEND_SERIES: value} for value in real], (SPEND_SERIES,), top)
    outlined = charts.stacked_columns(
        [{ESTIMATE_SERIES: value} for value in guessed], (ESTIMATE_SERIES,), top
    )
    outlines = [outline if outline.segments else None for outline in outlined] or [None] * len(columns)
    costs = estimate_.days if estimate_ is not None else [None] * len(columns)
    labels = _labeled(len(budget.days), SPEND_LABEL_EVERY)
    days = [
        _SpendDay(
            day.day,
            labeled,
            column,
            fmt.cost(day.cost_usd),
            fmt.cost(cost) if cost is not None else "",
            outline,
        )
        for day, column, labeled, cost, outline in zip(
            budget.days, columns, labels, costs, outlines, strict=True
        )
    ]
    ticks = charts.ticks(top)
    return {
        "budget": {
            "gauge": charts.gauge(budget.fraction, limits.cutoff),
            "today": fmt.cost(budget.today),
            "cap": fmt.cost(limits.cap),
            "cutoff": fmt.percent(limits.cutoff),
            "per_answer": fmt.cost(budget.per_answer) if budget.per_answer is not None else NO_VALUE,
            "estimated_per_answer": (
                fmt.cost(estimate_.per_answer) if estimate_ and estimate_.per_answer is not None else NO_VALUE
            ),
            "has_estimate": estimate_ is not None,
            "estimate_note": note,
            "days": days,
            "span": len(days),
            "ticks": [_cost_tick(tick) for tick in reversed(ticks)],  # top to bottom
            "gridlines": [charts.tick_y(tick, top) for tick in ticks],
            "cap_y": charts.tick_y(cap, top),
        }
    }


def _labeled(count: int, every: int) -> list[bool]:
    """Which of a chart's `count` days show their date: every `every`-th, counted back from today, the
    last."""
    return [(count - 1 - index) % every == 0 for index in range(count)]


def _cost_tick(value: float) -> str:
    return fmt.cost(fmt.half_up(Decimal(repr(value)), fmt.COST_STEP))


def _headline(headline: figures.Headline) -> list[_Figure]:
    def measure(value: Any, show: Any) -> fmt.Measure:
        return fmt.Measure(NO_VALUE) if value is None else show(value)

    return [
        _Figure(str(_("Conversations")), fmt.Measure(fmt.count(headline.conversations))),
        _Figure(str(_("Questions")), fmt.Measure(fmt.count(headline.questions))),
        _Figure(str(_("Median time")), measure(headline.median_ms, fmt.seconds)),
        _Figure(str(_("p95 time")), measure(headline.p95_ms, fmt.seconds)),
        _Figure(str(_("Success")), measure(headline.success, fmt.percent)),
        _Figure(str(_("Fallback")), measure(headline.fallback, fmt.percent), "lilac"),
        _Figure(str(_("Input tokens")), measure(headline.tokens_in, fmt.tokens), "lilac"),
        _Figure(str(_("Output tokens")), measure(headline.tokens_out, fmt.tokens), "lilac"),
    ]


def _find(trace_id: str) -> PublicTrace | None:
    """The trace, or None when the id isn't a UUID, has no row or is past `expires_at` (all "expired"); a
    removed row is returned, so it can answer "removed" while it hasn't expired."""
    try:
        key = uuid.UUID(trace_id)
    except ValueError:
        return None
    return PublicTrace.objects.filter(id=key, expires_at__gt=Now()).first()


def _seconds_left(trace: PublicTrace, now: datetime) -> int:
    """The whole seconds left to the trace's `expires_at`, rounded down and at least 0."""
    return max(0, int((trace.expires_at - now).total_seconds()))


def _expires_in(expires_at: datetime, now: datetime) -> str:
    """The time left, as the header reads it: "less than a minute" where `timeuntil` would say "0 minutes"."""
    if expires_at - now < ONE_MINUTE:
        return str(UNDER_A_MINUTE)
    return timeuntil(expires_at, now, depth=EXPIRY_DEPTH)


def _timeline_order(span: TraceSpan) -> tuple[datetime, bool, int]:
    """By start; at the same instant a step's span before a tool span, which the recorder writes first (the
    lower id) though it runs inside its `tools` step (LLD "Tool calls on the trace", *Timeline*)."""
    return span.started_at, span.step == TOOL_STEP, span.id


def _trace_context(trace: PublicTrace, now: datetime, prices: estimate.PaidPrices | None) -> dict[str, Any]:
    payload: dict[str, Any] = trace.payload
    events: defaultdict[str, list[dict[str, Any]]] = defaultdict(list)
    for event in payload.get("events", []):
        events[event["kind"]].append(event)
    hits = events["retrieval"][-1]["hits"] if events["retrieval"] else []  # the passages the claims cite
    spans = sorted(trace.tracespan_set.all(), key=_timeline_order)
    rows = _timeline(spans, trace.latency_ms, prices)
    # A cut call gets its own row, drawn from the `tool` events below: the `tool` entry of `cut` adds none.
    rows += [_Row(step=step, cut=True) for step in payload.get("cut", []) if step != TOOL_STEP]
    rows += [
        _Row(step=TOOL_STEP, cut=True, tool_label=tool, argument_label=argument)
        for tool, argument in (
            _tool_labels(c.tool, c.argument) for c in trace_tools.cut_calls(events["tool"])
        )
    ]
    reused = trace.outcome == CACHED
    if reused:  # no retrieval and no tool events: the sources are what the stored claims cite
        sources = _sources([], events["claim"], trace_tools.reused_passages(events["claim"]), {})
    else:
        passages, marks = trace_tools.tool_passages(events["tool"], hits, events["claim"])
        sources = _sources(hits, events["claim"], passages, marks)
    claims = _claims(events["claim"], sources)
    tool_count = sum(1 for row in rows if row.is_tool)
    blocked = events["blocked"][0] if events["blocked"] else None
    degraded = events["degraded"][0] if events["degraded"] else None
    guards = [g["action"] for g in events["guard"]]
    total_time = fmt.milliseconds(trace.latency_ms) if trace.latency_ms is not None else NO_VALUE
    return {
        "trace": trace,
        "short_id": str(trace.id)[:SHORT_ID_CHARS],
        "outcome_label": label(OUTCOMES, trace.outcome),
        "question": payload.get("question", "") if trace.public_ok else None,
        "total_time": total_time,
        "total_cost": fmt.cost(Decimal(trace.cost_usd)),
        "estimated_cost": _estimated_total(spans, prices),
        "estimate_note": _estimate_note(prices),
        "expires_in": _expires_in(trace.expires_at, now),
        "rows": rows,
        "step_count": len(rows) - tool_count,
        "tool_count": tool_count,
        "fallback_count": sum(1 for row in rows if row.fallback),
        "sources": sources,
        "reused": reused,
        "reused_trace": _reused_trace(payload) if reused else None,
        "has_marks": not reused and any(source.marks for source in sources),
        # A trace stored before F02-T12 has no excerpt: it keeps the single score table. A reused answer's
        # sources always list the excerpt, with no scores.
        "detailed_sources": bool(sources) and (reused or all(hit.get("excerpt") is not None for hit in hits)),
        "claims": claims,
        "supported_count": sum(1 for claim in claims if claim.verdict == "supported"),
        "blocked": blocked,
        "block_category": category_label(blocked["category"]) if blocked else "",
        "degraded_reason": label(DEGRADED_REASONS, degraded["reason"]) if degraded else None,
        "guard_passed": bool(guards) and all(action == "pass" for action in guards),
        "guard_failed": "error" in guards,
    }


def _reused_trace(payload: dict[str, Any]) -> uuid.UUID | None:
    """The trace a cached trace reused, when the page may link it: its `reused_from` is an id and that trace
    is public (`public_ok`), not removed and not expired, on the database's clock as `_find`. None in every
    other case (no key, null, not an id, no row, hidden, removed, expired), which the page doesn't tell
    apart, so a removal or a hidden question isn't disclosed."""
    try:
        key = uuid.UUID(str(payload.get("reused_from")))
    except ValueError:
        return None
    public = PublicTrace.objects.filter(
        id=key, public_ok=True, removed_at__isnull=True, expires_at__gt=Now()
    ).exists()
    return key if public else None


def _sources(
    hits: list[dict[str, Any]],
    claims: list[dict[str, Any]],
    tool_passages: list[trace_tools.Source],
    marks: dict[int, list[str]],
) -> list[trace_tools.Source]:
    """The hits, each marked by the tool calls that also returned it, and the tool passages (F04-T04),
    numbered as the site numbers them and listed in number order (LLD "Dashboard pages", "Citation numbers on
    the trace"). `Source.key` is what a claim cites."""
    found = [
        trace_tools.Source(
            hit["id"],
            hit["title"],
            hit.get("excerpt"),
            marks.get(hit["id"], []),
            score=fmt.score(hit["score"]),
            similarity=fmt.score(hit["similarity"]) if hit.get("similarity") is not None else None,
        )
        for hit in hits
    ]
    numbers = _citation_numbers(claims)
    cited = set(numbers)  # every claim's sources
    listed = [*found, *tool_passages]
    for source in listed:
        source.cited = source.key in cited
        source.number = numbers.setdefault(source.key, len(numbers) + 1)
    return sorted(listed, key=lambda source: source.number)


def _cited(claim: dict[str, Any]) -> list[int | str]:
    """What a claim cites: its chunks, then its tool sources (none before F04-T02)."""
    return [*claim["sources"], *(source["id"] for source in claim.get("tool_sources", []))]


def _citation_numbers(claims: list[dict[str, Any]]) -> dict[int | str, int]:
    """The site's number of each cited source: by first use among the published claims, then among the
    `unsupported` ones, which the site shows with no number."""
    published = [claim for claim in claims if claim["verdict"] != "unsupported"]
    removed = [claim for claim in claims if claim["verdict"] == "unsupported"]
    order = dict.fromkeys(key for claim in [*published, *removed] for key in _cited(claim))
    return {key: n for n, key in enumerate(order, 1)}


def _claims(claims: list[dict[str, Any]], sources: list[trace_tools.Source]) -> list[_Claim]:
    """Each claim with its verdict and the numbers of its sources, its chunks first, then its tool sources; a
    source not listed (a tool source whose call isn't in the trace) shows as its chunk id ("#<id>") or its
    passage id. A cached answer lists every source it cites, so none shows so."""
    numbers = {source.key: source.number for source in sources}
    shown = []
    for claim in claims:
        keys: list[tuple[int | str, str]] = [(s, f"#{s}") for s in claim["sources"]]
        keys += [(s["id"], s["id"]) for s in claim.get("tool_sources", [])]  # none before F04-T02
        numbered = [(numbers.get(key), unlisted) for key, unlisted in keys]
        shown.append(
            _Claim(
                text=claim["text"],
                verdict=claim["verdict"],
                verdict_label=label(VERDICTS, claim["verdict"]),
                refs=[(f"[{n}]", n) if n is not None else (unlisted, None) for n, unlisted in numbered],
                cites=[n for n, _unlisted in numbered if n is not None],
            )
        )
    return shown


def _tool_labels(tool: str | None, argument: str | None) -> tuple[str, str]:
    """A tool call's tool and argument as its row shows them."""
    return (
        tool if tool is not None else str(_("refused call")),
        argument if argument is not None else NO_VALUE,
    )


def _estimated_total(spans: list[TraceSpan], prices: estimate.PaidPrices | None) -> str:
    """The header's estimated cost: the exact sum of the model spans' estimates, rounded once; "—" when the
    estimate is unavailable."""
    if prices is None:
        return NO_VALUE
    exact = prices.total(
        (span.step, span.tokens_in, span.tokens_out) for span in spans if span.model is not None
    )
    return fmt.cost(fmt.half_up(exact, fmt.COST_STEP))


def _estimate_note(prices: estimate.PaidPrices | None) -> str:
    """The line under an estimate: its prices and that it is not money spent, or why there is none."""
    if prices is None:
        return str(NO_ESTIMATE)
    shared = prices.shared()
    if shared is not None:
        priced = str(_PRICE_PAIR) % _pair(shared)
    else:
        priced = "; ".join(
            f"{stage} {str(_PRICE_PAIR) % _pair(prices.by_stage[stage])}" for stage in estimate.PRICED_STAGES
        )
    return str(_ESTIMATE_NOTE) % {"prices": priced}


def _pair(price: Price) -> dict[str, str]:
    return {"input": fmt.cost(price.input_per_mtok), "output": fmt.cost(price.output_per_mtok)}


def _timeline(
    spans: list[TraceSpan], latency_ms: int | None, prices: estimate.PaidPrices | None
) -> list[_Row]:
    """One row per span, its bar placed at its start after the first span's and as wide as its time, on a
    scale of the request's time (F02-T01, "The timeline")."""
    if not spans:
        return []
    origin = spans[0].started_at
    starts = [Decimal((span.started_at - origin) // ONE_US) / US_PER_MS for span in spans]  # in ms
    ends = [start + span.latency_ms for start, span in zip(starts, spans, strict=True)]
    scale = float(max([Decimal(latency_ms or 0), *ends])) or 1
    return [_row(span, start, scale, prices) for start, span in zip(starts, spans, strict=True)]


def _row(span: TraceSpan, start_ms: Decimal, scale: float, prices: estimate.PaidPrices | None) -> _Row:
    start = float(start_ms)
    x = min(start / scale * TIMELINE_WIDTH, TIMELINE_WIDTH - MIN_BAR_WIDTH)
    width = max(span.latency_ms / scale * TIMELINE_WIDTH, MIN_BAR_WIDTH)
    row = _Row(
        step=span.step,
        time=fmt.milliseconds(span.latency_ms),
        start=fmt.milliseconds(fmt.whole_ms(start_ms)),
        fallback=label(FALLBACK_REASONS, span.fallback_reason),
        x=round(x, BAR_DECIMALS),
        width=round(min(width, TIMELINE_WIDTH - x), BAR_DECIMALS),
    )
    if span.step == TOOL_STEP:  # a tool call: no model; `fetched_at` is reserved and never read
        row.tool_label, row.argument_label = _tool_labels(span.tool, span.argument)
        row.status, row.status_label = span.status or "", label(trace_tools.TOOL_STATUSES, span.status)
        row.cache_hit = bool(span.cache_hit)
    if span.model is not None:  # a step with a model call: who answered, its tokens and cost
        row.model, row.provider = span.model, span.provider or ""
        row.tokens = f"{fmt.count(span.tokens_in or 0)} / {fmt.count(span.tokens_out or 0)}"
        row.cost = fmt.cost(Decimal(span.cost_usd))
        exact = prices.span(span.step, span.tokens_in, span.tokens_out) if prices is not None else None
        if exact is not None:
            # The amount stays in one piece (`.nw`): only "est." may sit above it at a narrow width.
            amount = format_html('<span class="nw">{}</span>', fmt.cost(fmt.half_up(exact, fmt.COST_STEP)))
            # The catalog's text is escaped too: only the amount's span is markup.
            row.estimate = mark_safe(conditional_escape(str(_EST)) % {"cost": amount})
    return row
