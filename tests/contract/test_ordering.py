"""AC6: the ordering checker every stream test runs rejects each broken rule of LLD "Stream events"."""

from typing import Any

import pytest

from tests.contract.sse import Event, check_ordering

DONE: dict[str, Any] = {"trace_id": "t", "outcome": "answered", "cached": False, "suggestion": None}


def _events(
    *names: str, done: dict[str, Any] | None = None, cost: float = 0.0, models: tuple[str, ...] = ()
) -> list[Event]:
    """`models` names the stage of each `model` event, in the order the `model` entries appear in `names`."""
    stages = iter(models)
    out = []
    for name in names:
        if name == "model":
            out.append(Event("model", {"stage": next(stages)}))
        elif name == "done":
            out.append(Event("done", done or DONE))
        elif name == "usage":
            out.append(Event("usage", {"cost_usd": cost}))
        else:
            out.append(Event(name, {}))
    return out


def test_accepts_a_search_only_stream() -> None:
    check_ordering(_events("stage", "stage", "degraded", "retrieval", "done"))


def test_accepts_a_block_of_the_output_check_after_the_draft() -> None:
    check_ordering(_events("stage", "stage", "token", "token", "blocked", "done"))


def test_accepts_a_block_of_the_input_check() -> None:
    check_ordering(_events("stage", "guard", "stage", "blocked", "done", done={**DONE, "outcome": "blocked"}))


def test_accepts_a_done_carrying_the_contact_options() -> None:
    contact = [{"label": "GitHub", "url": "https://github.com/andrezorzo"}]
    check_ordering(_events("stage", "claim", "usage", "done", done={**DONE, "contact": contact}))


def test_accepts_a_verified_answer() -> None:
    check_ordering(_events("stage", "retrieval", "token", "token", "claim", "claim", "usage", "done"))


@pytest.mark.parametrize(
    ("names", "rule"),
    [
        (("stage", "retrieval"), "exactly once"),
        (("stage", "done", "done"), "exactly once"),
        (("done", "stage"), "last"),
        (("blocked", "stage", "done"), "followed only by done"),
        (("error", "retrieval", "done"), "followed only by done"),
        (("degraded", "stage", "done"), "followed only by retrieval"),
        (("token", "claim", "token", "done"), "no token after the first claim"),
    ],
)
def test_rejects_a_broken_rule(names: tuple[str, ...], rule: str) -> None:
    with pytest.raises(AssertionError, match=rule):
        check_ordering(_events(*names))


def test_rejects_a_cached_answer_with_tokens_or_answer_models() -> None:
    cached = {**DONE, "cached": True}
    with pytest.raises(AssertionError, match="no token"):
        check_ordering(_events("stage", "token", "claim", "usage", "done", done=cached))
    for stage in ("answer", "verify"):
        with pytest.raises(AssertionError, match="besides route"):
            check_ordering(
                _events("model", "model", "claim", "usage", "done", done=cached, models=("route", stage))
            )
    check_ordering(_events("stage", "model", "claim", "usage", "done", done=cached, models=("route",)))
    # `route` on the paid entry: the request has a cost, and the answer is still a cached one.
    check_ordering(_events("model", "claim", "usage", "done", done=cached, cost=0.001, models=("route",)))


def _tool(i: int, status: str) -> Event:
    return Event("tool", {"i": i, "status": status})


def _stream(*middle: Event) -> list[Event]:
    return [Event("stage", {}), *middle, *_events("token", "claim", "usage", "done")]


def test_accepts_a_stream_with_tool_calls() -> None:
    # Two calls, a refused one, and a third the deadline cut (a start with no end).
    check_ordering(
        _stream(_tool(0, "start"), _tool(0, "ok"), _tool(1, "start"), _tool(1, "refused"), _tool(2, "start"))
    )


@pytest.mark.parametrize(
    ("events", "rule"),
    [
        ([_tool(0, "ok")], "ended with no start"),
        ([_tool(0, "start"), _tool(0, "ok"), _tool(0, "ok")], "ended twice"),
    ],
    ids=["end with no start", "two ends of one call"],
)
def test_rejects_a_broken_tool_call(events: list[Event], rule: str) -> None:
    with pytest.raises(AssertionError, match=rule):
        check_ordering(_stream(*events))


def test_rejects_a_tool_event_after_a_token() -> None:
    events = [Event("stage", {}), Event("token", {}), _tool(0, "start"), *_events("claim", "usage", "done")]
    with pytest.raises(AssertionError, match="tool after a token"):
        check_ordering(events)
