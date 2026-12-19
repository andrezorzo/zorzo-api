"""The recorder keeps what the stored trace needs; the steps a request left open are named once."""

from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

import pytest
from rag_core.events import Done, Model, Stage, Tool
from rag_core.ports import SpanRow, TraceFacts
from rag_core.services.redact import Redactor
from rag_core.services.trace import TraceRecorder


def test_a_step_cut_twice_is_named_once() -> None:
    recorder = TraceRecorder(datetime.now(UTC))
    for _ in range(2):  # started again with no end in between, and never ended
        recorder.record(Stage(name="route", status="start", ms=None))
    recorder.record(Stage(name="retrieve", status="start", ms=None))
    recorder.record(Done(trace_id=uuid4(), outcome="abstained", cached=False, suggestion=None))
    facts = TraceFacts(uuid4(), "q", None, None, None, 1, "v", timedelta(days=1))
    trace = recorder.build(facts, Redactor())
    assert trace is not None
    assert trace.payload["cut"] == ["route", "retrieve"]


def test_a_tool_calls_end_becomes_its_span_and_a_cut_call_none() -> None:
    """F04-T01 AC5: a tool span with the call's name, argument, status and cache hit, no model and no cost."""
    started = datetime.now(UTC)
    recorder = TraceRecorder(started, clock=lambda: started)
    recorder.record(Stage(name="tools", status="start", ms=None))
    for i, status in ((0, "start"), (0, "ok"), (1, "start")):  # call 1 never ends: the deadline cut it
        ms, cached = (None, None) if status == "start" else (12, True)
        recorder.record(Tool(i=i, name="t", argument="a", status=status, ms=ms, cached=cached, chunks=[]))  # type: ignore[arg-type]
    recorder.record(Done(trace_id=uuid4(), outcome="abstained", cached=False, suggestion=None))
    trace = recorder.build(TraceFacts(uuid4(), "q", None, None, None, 1, "v", timedelta(days=1)), Redactor())
    assert trace is not None
    assert trace.spans == [
        SpanRow("tool", started, 12, None, None, None, None, None, 0.0, "t", "a", "ok", True, None)
    ]
    assert [e["status"] for e in trace.payload["events"]] == ["start", "ok", "start"]


def test_an_unended_tool_call_is_listed_in_cut_as_tool() -> None:
    """F02-T24 AC4: a call the deadline cut (a `start` with no end) puts `tool` in `cut`, once however many
    calls were cut; a call that ended adds nothing."""
    recorder = TraceRecorder(datetime.now(UTC))
    recorder.record(Stage(name="tools", status="start", ms=None))
    for i, status in ((0, "start"), (0, "ok"), (1, "start"), (2, "start")):  # calls 1 and 2 never end
        ms = None if status == "start" else 5
        recorder.record(Tool(i=i, name="t", argument="a", status=status, ms=ms, cached=False, chunks=[]))  # type: ignore[arg-type]
    recorder.record(Done(trace_id=uuid4(), outcome="abstained", cached=False, suggestion=None))
    trace = recorder.build(TraceFacts(uuid4(), "q", None, None, None, 1, "v", timedelta(days=1)), Redactor())
    assert trace is not None
    assert trace.payload["cut"] == ["tools", "tool"]


def test_ended_tool_calls_leave_cut_empty() -> None:
    recorder = TraceRecorder(datetime.now(UTC))
    for status in ("start", "ok"):
        recorder.record(Tool(i=0, name="t", argument="a", status=status, ms=5, cached=False, chunks=[]))
    recorder.record(Done(trace_id=uuid4(), outcome="abstained", cached=False, suggestion=None))
    trace = recorder.build(TraceFacts(uuid4(), "q", None, None, None, 1, "v", timedelta(days=1)), Redactor())
    assert trace is not None
    assert trace.payload["cut"] == []


REUSED = UUID("3f2b8c1e-9a4d-4c55-8e0a-6d1b7c2f9a10")


@pytest.mark.parametrize(
    ("cached", "reused_from", "stored"),
    [(True, REUSED, str(REUSED)), (True, None, None), (False, REUSED, "absent")],
)
def test_reused_from_is_kept_only_on_a_cached_trace_and_never_redacted(
    cached: bool, reused_from: UUID | None, stored: str | None
) -> None:
    """F02-T52 AC2: the reused trace's id is stored as it is (a UUID that a number detector could rewrite), on
    a cached trace only."""
    recorder = TraceRecorder(datetime.now(UTC))
    recorder.record(Done(trace_id=uuid4(), outcome="answered", cached=cached, suggestion=None))
    facts = TraceFacts(uuid4(), "q", None, None, None, 1, "v", timedelta(days=1), reused_from=reused_from)
    trace = recorder.build(facts, Redactor())
    assert trace is not None
    if stored == "absent":
        assert "reused_from" not in trace.payload
    else:
        assert trace.payload["reused_from"] == stored
    assert set(trace.payload) - {"reused_from"} == {"question", "events", "cut", "done"}


@pytest.mark.parametrize(
    ("reasons", "reason", "last_model", "provider", "tokens_in", "tokens_out", "cost"),
    [
        (["rate_limited", None, None], "rate_limited", "m2", "p2", 6, 60, 0.75),
        (["timeout", "failed"], "timeout", "m1", "p1", 3, 30, 0.5),
        ([None, "cooling_down"], "cooling_down", "m1", "p1", 3, 30, 0.5),
        ([None, None], None, "m1", "p1", 3, 30, 0.5),
        (["failed"], "failed", "m0", "p0", 1, 10, 0.25),
    ],
)
def test_a_steps_span_keeps_its_first_fallback_reason_and_its_last_model(
    reasons: list[str | None],
    reason: str | None,
    last_model: str,
    provider: str,
    tokens_in: int,
    tokens_out: int,
    cost: float,
) -> None:
    """F02-T50 AC1: the first non-null reason among the step's calls, whatever its later calls did; the model
    and provider of the call that answered last; the calls' tokens and cost summed."""
    started = datetime.now(UTC)
    recorder = TraceRecorder(started, clock=lambda: started)
    recorder.record(Stage(name="tools", status="start", ms=None))
    for i, fallback in enumerate(reasons):
        recorder.record(
            Model(
                stage="tools",
                model=f"m{i}",
                provider=f"p{i}",
                tokens_in=i + 1,
                tokens_out=10 * (i + 1),
                cost_usd=0.25,
                fallback_reason=fallback,
            )
        )
    recorder.record(Stage(name="tools", status="end", ms=40))
    recorder.record(Done(trace_id=uuid4(), outcome="abstained", cached=False, suggestion=None))
    trace = recorder.build(TraceFacts(uuid4(), "q", None, None, None, 1, "v", timedelta(days=1)), Redactor())
    assert trace is not None
    assert trace.spans == [
        SpanRow("tools", started, 40, last_model, provider, reason, tokens_in, tokens_out, cost)
    ]
