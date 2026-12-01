"""The trace page, `/dash/t/<id>` (LLD "Dashboard pages"): one stored trace, read from the database only.

Every response, the expired and removed pages included, carries the language it was rendered in and the
edge cache's `max-age` (`DASH_CACHE_TTL`).
"""

import uuid
from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any

from data.models import PublicTrace, TraceSpan
from django.conf import settings
from django.http import HttpRequest, HttpResponse
from django.shortcuts import render
from django.utils import timezone, translation
from django.utils.timesince import timeuntil
from django.utils.translation import gettext as _
from django.utils.translation import pgettext

from pages import format as fmt
from pages.language import page_language

TIMELINE_WIDTH = 1000  # the SVG viewBox width the bars are drawn on
MIN_BAR_WIDTH = 3  # a step too short to see still gets a sliver
MS_PER_S = 1000
EXPIRY_DEPTH = 1  # "expires in 29 days", not "29 days, 23 hours"
STATUS_EXPIRED = 404
STATUS_REMOVED = 410


def _outcome_labels() -> dict[str, str]:
    return {
        "answered": pgettext("outcome", "answered"),
        "abstained": pgettext("outcome", "not in my sources"),
        "declined": pgettext("outcome", "declined"),
        "blocked": pgettext("outcome", "blocked"),
        "degraded": pgettext("outcome", "search only"),
        "cached": pgettext("outcome", "reused answer"),
        "error": pgettext("outcome", "error"),
    }


def _verdict_labels() -> dict[str, str]:
    return {
        "supported": pgettext("verdict", "supported"),
        "partial": pgettext("verdict", "partly supported"),
        "unsupported": pgettext("verdict", "removed: not supported by the sources"),
        "gap": pgettext("verdict", "not covered by the sources"),
    }


def _fallback_reasons() -> dict[str, str]:
    return {
        "cooling_down": _("skipped while cooling down"),
        "rate_limited": _("the earlier entry was rate limited"),
        "timeout": _("the earlier entry timed out"),
        "failed": _("the earlier entry failed"),
    }


def _block_categories() -> dict[str, str]:
    return {"injection": _("prompt injection"), "prompt_leak": _("prompt leak")}


def _degraded_reasons() -> dict[str, str]:
    return {
        "models_unavailable": _("the models were unavailable"),
        "budget_exhausted": _("the day's budget was spent"),
        "quota_exhausted": _("the free quota ran out"),
        "deadline": _("the time limit was reached"),
    }


@dataclass
class _Row:
    step: str
    time: str = ""
    model: str = ""
    provider: str = ""
    tokens: str = "—"
    cost: str = "—"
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


@dataclass
class _Claim:
    text: str
    verdict: str
    verdict_label: str
    refs: list[str] = field(default_factory=list)


def trace_page(request: HttpRequest, trace_id: str) -> HttpResponse:
    lang = page_language(request)
    with translation.override(lang):
        trace = _find(trace_id)
        context: dict[str, Any] = {"lang": lang}
        if trace is None:
            response = render(request, "pages/expired.html", context, status=STATUS_EXPIRED)
        elif trace.removed_at is not None:
            response = render(request, "pages/removed.html", context, status=STATUS_REMOVED)
        else:
            response = render(request, "pages/trace.html", {**context, **_trace_context(trace)})
    response["Content-Language"] = lang
    response["Cache-Control"] = f"public, max-age={settings.DASH_CACHE_TTL}"
    return response


def _find(trace_id: str) -> PublicTrace | None:
    """The trace, or None when the id isn't a UUID, has no row or is past `expires_at` (all "expired")."""
    try:
        key = uuid.UUID(trace_id)
    except ValueError:
        return None
    trace = PublicTrace.objects.filter(id=key).first()
    if trace is None or trace.expires_at <= timezone.now():
        return None
    return trace


def _trace_context(trace: PublicTrace) -> dict[str, Any]:
    payload: dict[str, Any] = trace.payload if isinstance(trace.payload, dict) else {}
    events: list[dict[str, Any]] = [e for e in payload.get("events", []) if isinstance(e, dict)]
    retrievals = [e for e in events if e.get("kind") == "retrieval"]
    hits: list[dict[str, Any]] = retrievals[-1].get("hits", []) if retrievals else []
    claims = [e for e in events if e.get("kind") == "claim"]
    numbers = {hit["id"]: n for n, hit in enumerate(hits, start=1)}
    cited = {source for claim in claims for source in claim.get("sources", [])}
    spans = list(trace.tracespan_set.order_by("started_at", "id"))
    rows = _timeline(spans, trace.latency_ms)
    rows += [_Row(step=str(step), cut=True) for step in payload.get("cut", [])]
    blocked = next((e for e in events if e.get("kind") == "blocked"), None)
    degraded = next((e for e in events if e.get("kind") == "degraded"), None)
    guards = [e for e in events if e.get("kind") == "guard"]
    verdicts = _verdict_labels()
    return {
        "trace": trace,
        "short_id": str(trace.id)[:6],
        "outcome_label": _outcome_labels().get(trace.outcome, trace.outcome),
        "question": payload.get("question", "") if trace.public_ok else None,
        "total_time": fmt.milliseconds(trace.latency_ms) if trace.latency_ms is not None else "—",
        "total_cost": fmt.cost(Decimal(trace.cost_usd)),
        "expires_in": timeuntil(trace.expires_at, depth=EXPIRY_DEPTH),
        "rows": rows,
        "step_count": len(rows),
        "fallback_count": sum(1 for row in rows if row.fallback),
        "sources": [
            _Source(n, str(hit.get("title", "")), fmt.score(float(hit.get("score", 0))), hit["id"] in cited)
            for n, hit in enumerate(hits, start=1)
        ],
        "claims": [
            _Claim(
                text=str(claim.get("text", "")),
                verdict=str(claim.get("verdict", "")),
                verdict_label=verdicts.get(str(claim.get("verdict")), str(claim.get("verdict", ""))),
                refs=[f"[{numbers[s]}]" if s in numbers else f"#{s}" for s in claim.get("sources", [])],
            )
            for claim in claims
        ],
        "supported_count": sum(1 for claim in claims if claim.get("verdict") == "supported"),
        "blocked": blocked,
        "block_category": _block_categories().get(str((blocked or {}).get("category")), ""),
        "degraded_reason": _degraded_reasons().get(str((degraded or {}).get("reason")), "")
        if degraded
        else None,
        "guard_passed": bool(guards) and all(g.get("action") == "pass" for g in guards),
        "guard_failed": any(g.get("action") == "error" for g in guards),
    }


def _timeline(spans: list[TraceSpan], latency_ms: int | None) -> list[_Row]:
    """One row per span, its bar placed at its start after the first span's and as wide as its time, on a
    scale of the request's time (F02-T01, "The timeline")."""
    if not spans:
        return []
    origin = spans[0].started_at
    starts = [(span.started_at - origin).total_seconds() * MS_PER_S for span in spans]
    scale = max([latency_ms or 0, *(s + span.latency_ms for s, span in zip(starts, spans, strict=True))]) or 1
    reasons = _fallback_reasons()
    rows = []
    for start, span in zip(starts, spans, strict=True):
        x = min(start / scale * TIMELINE_WIDTH, TIMELINE_WIDTH - MIN_BAR_WIDTH)
        width = max(span.latency_ms / scale * TIMELINE_WIDTH, MIN_BAR_WIDTH)
        called = span.model is not None
        rows.append(
            _Row(
                step=span.step,
                time=fmt.milliseconds(span.latency_ms),
                model=span.model or "",
                provider=span.provider or "",
                tokens=f"{fmt.count(span.tokens_in or 0)} / {fmt.count(span.tokens_out or 0)}"
                if called
                else "—",
                cost=fmt.cost(Decimal(span.cost_usd)) if called else "—",
                fallback=reasons.get(span.fallback_reason, span.fallback_reason)
                if span.fallback_reason
                else "",
                x=round(x, 1),
                width=round(min(width, TIMELINE_WIDTH - x), 1),
            )
        )
    return rows
