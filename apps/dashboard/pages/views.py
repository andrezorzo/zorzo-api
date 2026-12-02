"""The trace page, `/dash/t/<id>` (LLD "Dashboard pages"): one stored trace, read from the database only.

Every response, the expired and removed pages included, carries the language it was rendered in and the
edge cache's `max-age` (`DASH_CACHE_TTL`).
"""

import uuid
from collections import defaultdict
from dataclasses import dataclass
from decimal import Decimal
from typing import Any

from data.models import PublicTrace, TraceSpan
from django.conf import settings
from django.db.models.functions import Now
from django.http import HttpRequest, HttpResponse
from django.shortcuts import render
from django.utils import translation
from django.utils.cache import patch_cache_control
from django.utils.timesince import timeuntil
from django.utils.translation import gettext_lazy as _
from django.utils.translation import pgettext_lazy

from pages import format as fmt
from pages.language import page_language

TIMELINE_WIDTH = 1000  # the SVG viewBox width the bars are drawn on
MIN_BAR_WIDTH = 3  # a step too short to see still gets a sliver
MS_PER_S = 1000
EXPIRY_DEPTH = 1  # "expires in 29 days", not "29 days, 23 hours"
SHORT_ID_CHARS = 6  # the trace id's start, as the breadcrumb shows it
BAR_DECIMALS = 1  # a bar's place and width on the timeline, in viewBox units
STATUS_EXPIRED = 404
STATUS_REMOVED = 410
NO_VALUE = "—"

OUTCOMES = {
    "answered": pgettext_lazy("outcome", "answered"),
    "abstained": pgettext_lazy("outcome", "not in my sources"),
    "declined": pgettext_lazy("outcome", "declined"),
    "blocked": pgettext_lazy("outcome", "blocked"),
    "degraded": pgettext_lazy("outcome", "search only"),
    "cached": pgettext_lazy("outcome", "reused answer"),
    "error": pgettext_lazy("outcome", "error"),
}
VERDICTS = {
    "supported": pgettext_lazy("verdict", "supported"),
    "partial": pgettext_lazy("verdict", "partly supported"),
    "unsupported": pgettext_lazy("verdict", "removed: not supported by the sources"),
    "gap": pgettext_lazy("verdict", "not covered by the sources"),
}
FALLBACK_REASONS = {
    "cooling_down": _("skipped while cooling down"),
    "rate_limited": _("the earlier entry was rate limited"),
    "timeout": _("the earlier entry timed out"),
    "failed": _("the earlier entry failed"),
}
BLOCK_CATEGORIES = {"injection": _("prompt injection"), "prompt_leak": _("prompt leak")}
DEGRADED_REASONS = {
    "models_unavailable": _("the models were unavailable"),
    "budget_exhausted": _("the day's budget was spent"),
    "quota_exhausted": _("the free quota ran out"),
    "deadline": _("the time limit was reached"),
}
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


def _label(labels: dict[str, Any], key: str | None) -> str:
    """The translated label of a stored value; a value the page doesn't know shows as stored."""
    return str(labels.get(key, key)) if key is not None else ""


@dataclass
class _Row:
    step: str
    time: str = ""
    model: str = ""
    provider: str = ""
    tokens: str = NO_VALUE
    cost: str = NO_VALUE
    fallback: str = ""
    cut: bool = False
    x: float = 0
    width: float = 0


@dataclass
class _Source:
    number: int
    title: str
    score: str
    cited: bool
    excerpt: str | None = None  # None in a trace stored before F02-T12
    similarity: str = NO_VALUE  # "—" when only the full-text search found the passage


@dataclass
class _Claim:
    text: str
    verdict: str
    verdict_label: str
    refs: list[str]


def trace_page(request: HttpRequest, trace_id: str) -> HttpResponse:
    lang = page_language(request)
    with translation.override(lang):
        trace = _find(trace_id)
        if trace is None or trace.removed_at is not None:
            status = STATUS_EXPIRED if trace is None else STATUS_REMOVED
            title, heading, body = NOTICES[status]
            context = {"title": title, "heading": heading, "body": body}
            response = render(request, "pages/notice.html", context, status=status)
        else:
            response = render(request, "pages/trace.html", _trace_context(trace))
    response["Content-Language"] = lang
    patch_cache_control(response, public=True, max_age=settings.DASH_CACHE_TTL)
    return response


def _find(trace_id: str) -> PublicTrace | None:
    """The trace, or None when the id isn't a UUID, has no row or is past `expires_at` (all "expired"); a
    removed row is returned, so it can answer "removed" while it hasn't expired."""
    try:
        key = uuid.UUID(trace_id)
    except ValueError:
        return None
    return PublicTrace.objects.filter(id=key, expires_at__gt=Now()).first()


def _trace_context(trace: PublicTrace) -> dict[str, Any]:
    payload: dict[str, Any] = trace.payload
    events: defaultdict[str, list[dict[str, Any]]] = defaultdict(list)
    for event in payload.get("events", []):
        events[event["kind"]].append(event)
    hits = events["retrieval"][-1]["hits"] if events["retrieval"] else []  # the passages the claims cite
    rows = _timeline(list(trace.tracespan_set.order_by("started_at", "id")), trace.latency_ms)
    rows += [_Row(step=step, cut=True) for step in payload.get("cut", [])]
    claims = _claims(events["claim"], hits)
    blocked = events["blocked"][0] if events["blocked"] else None
    degraded = events["degraded"][0] if events["degraded"] else None
    guards = [g["action"] for g in events["guard"]]
    total_time = fmt.milliseconds(trace.latency_ms) if trace.latency_ms is not None else NO_VALUE
    return {
        "trace": trace,
        "short_id": str(trace.id)[:SHORT_ID_CHARS],
        "outcome_label": _label(OUTCOMES, trace.outcome),
        "question": payload.get("question", "") if trace.public_ok else None,
        "total_time": total_time,
        "total_cost": fmt.cost(Decimal(trace.cost_usd)),
        "expires_in": timeuntil(trace.expires_at, depth=EXPIRY_DEPTH),
        "rows": rows,
        "fallback_count": sum(1 for row in rows if row.fallback),
        "sources": _sources(hits, events["claim"]),
        # A trace stored before F02-T12 has no excerpt: it keeps the single score table.
        "detailed_sources": bool(hits) and all(hit.get("excerpt") is not None for hit in hits),
        "claims": claims,
        "supported_count": sum(1 for claim in claims if claim.verdict == "supported"),
        "blocked": blocked,
        "block_category": _label(BLOCK_CATEGORIES, blocked["category"]) if blocked else "",
        "degraded_reason": _label(DEGRADED_REASONS, degraded["reason"]) if degraded else None,
        "guard_passed": bool(guards) and all(action == "pass" for action in guards),
        "guard_failed": "error" in guards,
    }


def _sources(hits: list[dict[str, Any]], claims: list[dict[str, Any]]) -> list[_Source]:
    """The hits numbered in their order, so "[2]" in a claim is the second; a cited hit carries its number."""
    cited = {source for claim in claims for source in claim["sources"]}
    return [
        _Source(
            n,
            hit["title"],
            fmt.score(hit["score"]),
            hit["id"] in cited,
            excerpt=hit.get("excerpt"),
            similarity=fmt.score(hit["similarity"]) if hit.get("similarity") is not None else NO_VALUE,
        )
        for n, hit in enumerate(hits, 1)
    ]


def _claims(claims: list[dict[str, Any]], hits: list[dict[str, Any]]) -> list[_Claim]:
    """Each claim with its verdict and the numbers of its sources; a source missing from the hits (a cached
    answer has none) shows as its chunk id."""
    numbers = {hit["id"]: n for n, hit in enumerate(hits, 1)}
    return [
        _Claim(
            text=claim["text"],
            verdict=claim["verdict"],
            verdict_label=_label(VERDICTS, claim["verdict"]),
            refs=[f"[{numbers[s]}]" if s in numbers else f"#{s}" for s in claim["sources"]],
        )
        for claim in claims
    ]


def _timeline(spans: list[TraceSpan], latency_ms: int | None) -> list[_Row]:
    """One row per span, its bar placed at its start after the first span's and as wide as its time, on a
    scale of the request's time (F02-T01, "The timeline")."""
    if not spans:
        return []
    origin = spans[0].started_at
    starts = [(span.started_at - origin).total_seconds() * MS_PER_S for span in spans]
    scale = max([latency_ms or 0, *(s + span.latency_ms for s, span in zip(starts, spans, strict=True))]) or 1
    return [_row(span, start, scale) for start, span in zip(starts, spans, strict=True)]


def _row(span: TraceSpan, start: float, scale: float) -> _Row:
    x = min(start / scale * TIMELINE_WIDTH, TIMELINE_WIDTH - MIN_BAR_WIDTH)
    width = max(span.latency_ms / scale * TIMELINE_WIDTH, MIN_BAR_WIDTH)
    row = _Row(
        step=span.step,
        time=fmt.milliseconds(span.latency_ms),
        fallback=_label(FALLBACK_REASONS, span.fallback_reason),
        x=round(x, BAR_DECIMALS),
        width=round(min(width, TIMELINE_WIDTH - x), BAR_DECIMALS),
    )
    if span.model is not None:  # a step with a model call: who answered, its tokens and cost
        row.model, row.provider = span.model, span.provider or ""
        row.tokens = f"{fmt.count(span.tokens_in or 0)} / {fmt.count(span.tokens_out or 0)}"
        row.cost = fmt.cost(Decimal(span.cost_usd))
    return row
