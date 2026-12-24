"""Trace sinks and the stored trace (LLD "Components and dependencies", TraceSink and TraceStore).

One step event goes to every sink: the visitor's stream, the recorder that becomes the stored trace, and
LangSmith.
"""

import hashlib
import hmac
from collections.abc import Callable
from dataclasses import dataclass, replace
from datetime import UTC, datetime
from typing import Any, Final
from uuid import UUID

import structlog

from rag_core.events import Done, Model, Stage, StageName, StreamEvent, Token, Usage
from rag_core.events import Tool as ToolEvent
from rag_core.ports import SpanRow, StoredTrace, TraceFacts, TraceSink
from rag_core.services.redact import Redactor
from rag_core.units import MS_PER_S

log = structlog.get_logger()

TOOL_STEP = "tool"  # the `step` of a tool call's span (LLD "4. Data", `trace_spans`)
# The steps the evals look up by name: `route`'s span holds the `end_to_end` row's model, the `tools` stage's
# `model` events count against `MAX_LOOP_MODEL_CALLS`, and the report times `answer`'s start.
ROUTE_STEP: Final[StageName] = "route"
TOOLS_STEP: Final[StageName] = "tools"
ANSWER_STEP: Final[StageName] = "answer"
# The step whose `model` event names the rerank level that ranked (F05-T33), which the step report counts.
RERANK_STEP: Final[StageName] = "rerank"


def hashed_session(session: UUID, key: bytes) -> str:
    """HMAC-SHA256(key, session) as lowercase hex, over the canonical UUID form (lowercase, with hyphens): the
    stored trace's `session_hash`, so `/dash/` counts conversations without the raw id (LLD "4. Data",
    `public_traces`). Not daily-salted, so a conversation that crosses midnight UTC counts once."""
    return hmac.new(key, str(session).encode(), hashlib.sha256).hexdigest()


class FanOutSink:
    """The first sink is the visitor's stream; a failing extra sink is logged and skipped, never fatal."""

    def __init__(self, sinks: list[TraceSink]) -> None:
        if not sinks:
            raise ValueError("FanOutSink needs the stream sink first")
        self._primary, *self._extra = sinks

    def record(self, event: StreamEvent) -> None:
        self._primary.record(event)
        for sink in self._extra:
            try:
                sink.record(event)
            except Exception:
                log.warning("trace_sink_failed", sink=type(sink).__name__, kind=event.kind, exc_info=True)

    def finish(self, facts: TraceFacts) -> None:
        """Tell every sink that has a `finish` the request is over; one failing doesn't stop the rest."""
        for sink in (self._primary, *self._extra):
            finish: Callable[[TraceFacts], None] | None = getattr(sink, "finish", None)
            if finish is None:
                continue
            try:
                finish(facts)
            except Exception:
                log.warning("trace_sink_failed", sink=type(sink).__name__, kind="finish", exc_info=True)


@dataclass
class _OpenStep:
    started_at: datetime
    models: list[Model]


class TraceRecorder:
    """A TraceSink that keeps what the stored trace needs, each step with the moment it started (`record` is
    synchronous, so that is when it was sent). `build` turns it into the `StoredTrace`."""

    def __init__(
        self, started_at: datetime, clock: Callable[[], datetime] = lambda: datetime.now(UTC)
    ) -> None:
        self._started_at = started_at
        self._clock = clock
        self._open: dict[str, _OpenStep] = {}
        self._calls: dict[int, datetime] = {}  # tool calls that started, by `i`
        self._spans: list[SpanRow] = []
        self._cut: list[str] = []  # steps that started and never ended
        self._events: list[StreamEvent] = []
        self._cost = 0.0
        self._done: Done | None = None
        self._done_at = started_at

    def record(self, event: StreamEvent) -> None:
        if isinstance(event, Token | Usage):  # the draft and the totals aren't stored
            return
        if isinstance(event, Stage):
            self._stage(event)
        elif isinstance(event, Model):
            self._cost += event.cost_usd
            if (step := self._open.get(event.stage)) is not None:
                step.models.append(event)
        elif isinstance(event, Done):
            self._done, self._done_at = event, self._clock()
        else:
            if isinstance(event, ToolEvent):
                self._tool(event)
            self._events.append(event)

    def _tool(self, event: ToolEvent) -> None:
        """A tool call's `start` opens it; its end becomes its span, with no model and no cost."""
        if event.status == "start":
            self._calls[event.i] = self._clock()
            return
        started_at = self._calls.pop(event.i, None)
        if started_at is None:  # an end with no start: not a call the stream knows
            return
        self._spans.append(
            SpanRow(
                step=TOOL_STEP,
                started_at=started_at,
                latency_ms=event.ms or 0,
                model=None,
                provider=None,
                fallback_reason=None,
                tokens_in=None,
                tokens_out=None,
                cost_usd=0.0,
                tool=event.name,
                argument=event.argument,
                status=event.status,
                cache_hit=event.cached,
            )
        )

    def _stage(self, event: Stage) -> None:
        if event.status == "start":
            if event.name in self._open:  # started again with no end in between
                self._cut.append(event.name)
            self._open[event.name] = _OpenStep(self._clock(), [])
        elif (step := self._open.pop(event.name, None)) is not None:
            self._spans.append(_span(event.name, step, event.ms or 0))

    def build(self, facts: TraceFacts, redactor: Redactor) -> StoredTrace | None:
        """The trace of a request that reached `done`, its events redacted (`facts.question` already is);
        None without `done` (no outcome is known)."""
        if self._done is None:
            return None
        events: dict[str, Any] = {
            "events": [{"kind": e.kind, **e.model_dump(mode="json")} for e in self._events],
            # A tool call the deadline cut (a `start` with no end) adds `tool` once, however many were cut.
            "cut": list(dict.fromkeys([*self._cut, *self._open, *([TOOL_STEP] if self._calls else [])])),
            # `trace_id` and `outcome` have columns of their own.
            "done": self._done.model_dump(mode="json", exclude={"trace_id", "outcome"}),
        }
        payload: dict[str, Any] = {"question": facts.question, **redactor.walk(events)}
        if self._done.cached:
            # An id from the database, never visitor text: outside the redactor, whose number detectors could
            # rewrite a UUID.
            payload["reused_from"] = None if facts.reused_from is None else str(facts.reused_from)
        return StoredTrace(
            facts=facts,
            outcome=self._done.stored_outcome,
            latency_ms=round((self._done_at - self._started_at).total_seconds() * MS_PER_S),
            cost_usd=self._cost,
            expires_at=self._clock() + facts.retention,
            payload=payload,
            spans=self._spans,
        )


def _span(step: str, opened: _OpenStep, ms: int) -> SpanRow:
    """A step's span: its model calls summed, the last one naming the model and provider, and the first
    non-null fallback reason among them, so a step counts as fallen back whatever its later calls did."""
    if not opened.models:
        return SpanRow(step, opened.started_at, ms, None, None, None, None, None, 0.0)
    last = opened.models[-1]
    return SpanRow(
        step=step,
        started_at=opened.started_at,
        latency_ms=ms,
        model=last.model,
        provider=last.provider,
        fallback_reason=next(
            (m.fallback_reason for m in opened.models if m.fallback_reason is not None), None
        ),
        tokens_in=sum(m.tokens_in for m in opened.models),
        tokens_out=sum(m.tokens_out for m in opened.models),
        cost_usd=sum(m.cost_usd for m in opened.models),
    )


def redacted_trace(
    redactor: Redactor, recorder: TraceRecorder, facts: TraceFacts, sink: FanOutSink | None = None
) -> StoredTrace | None:
    """The request's trace, redacted, as the API stores it and the eval run checks it (LLD "6.12 Eval run");
    CPU-bound (phone numbers, patterns), so the API runs it off the event loop.

    The question is redacted once, here; the sinks (LangSmith), told the request is over when `sink` is
    given, and the recorder take it as it is."""
    facts = replace(facts, question=redactor.text(facts.question))
    if sink is not None:
        sink.finish(facts)  # a sink that fails is logged and skipped
    return recorder.build(facts, redactor)
