"""F04-T06 AC1: the faults are injected in the eval process, never on a provider. Armed with `model_error`,
the wrapped router fails every model call made while the case's stream has the fault's step open, before any
request, so the gateway walks the whole chain as for a real outage; armed with a tool fault, every wrapped
tool hangs until the registry's timeout cuts it, or finds nothing. Disarmed, every call passes through."""

import asyncio
import time
from collections.abc import AsyncIterator
from datetime import date, datetime
from pathlib import Path
from typing import Any

import pytest
from rag_core.adapters.alerts import LogAlerter, LogAlertStore
from rag_core.adapters.event_log import LogEventLog
from rag_core.adapters.run_budget import RunBudget
from rag_core.evals.datasets import Fault
from rag_core.evals.faults import FaultSwitch
from rag_core.evals.runner import CollectingSink
from rag_core.limits import load_limits
from rag_core.models_config import load_models
from rag_core.ports import ChatResult, Cooldown, SearchHit
from rag_core.services.alerts import Alerts
from rag_core.services.gateway import ModelGateway, ModelsUnavailableError, RequestSpend
from rag_core.services.stream import stage
from rag_core.tools import Choice, ToolRegistry, ToolResult, ToolScope

ROOT = Path(__file__).resolve().parents[2]
LIMITS = load_limits(ROOT / "config/limits.yaml")
CONFIG = load_models(ROOT / "tests/fixtures/models.test.yaml")
# The test config's `answer` chain: two free entries, then the paid one.
ANSWER_ENTRIES = ("test/answer-a:free", "test/answer-b:free", "test/answer-paid")
FIRST_ANSWER = "answer:openrouter/test/answer-a:free"  # its first entry's id on the router
ANSWER_IDS = tuple(f"answer:openrouter/{model}" for model in ANSWER_ENTRIES)  # every entry's id on the router
COOLDOWN_S = 60.0  # an earlier 429's cooldown, still running for the whole test
MESSAGES = [{"role": "user", "content": "Which AWS services has he used?"}]
RUN_BUDGET_USD = 1.0
REPLY = "Hello from the inner router"
TOOL_TIMEOUT_S = 0.05  # the fake tool's timeout per attempt: short, so the hang ends quickly
CHUNK = SearchHit(7, "Doc", "Chunk seven.", 0.0)
SCOPE = ToolScope(corpus_version=1, question="What did he build?", language="en")
DEADLINE_S = 10


class InnerRouter:
    """The router a `FaultyRouter` wraps: records each call by entry id and answers every one; `cooling` names
    the entries it reports cooling down."""

    def __init__(self, cooling: tuple[str, ...] = ()) -> None:
        self.calls: list[tuple[str, str]] = []  # (method, entry id)
        self._cooling = {name: Cooldown("429", time.time(), COOLDOWN_S) for name in cooling}

    async def complete(
        self,
        entry_id: str,
        /,
        messages: list[dict[str, str]],
        *,
        max_tokens: int,
        schema: dict[str, Any] | None,
        timeout: float,
    ) -> ChatResult:
        self.calls.append(("complete", entry_id))
        return ChatResult(REPLY, 10, 5, entry_id=entry_id)

    async def stream(
        self, entry_id: str, /, messages: list[dict[str, str]], *, max_tokens: int, timeout: float
    ) -> AsyncIterator[str | ChatResult]:
        self.calls.append(("stream", entry_id))
        yield REPLY
        yield ChatResult(REPLY, 10, 5, entry_id=entry_id)

    async def rerank(
        self, entry_id: str, /, query: str, documents: list[str], *, timeout: float
    ) -> list[float]:
        self.calls.append(("rerank", entry_id))
        return [1.0 for _ in documents]

    def strike(self, entry_id: str, /) -> None:
        self.calls.append(("strike", entry_id))

    async def cooldowns(self) -> dict[str, Cooldown]:
        return dict(self._cooling)

    async def close(self) -> None:
        self.calls.append(("close", ""))


class RecordingBudget(RunBudget):
    """The run's budget, keeping each reservation and settle delta."""

    def __init__(self, cap: float) -> None:
        super().__init__(cap, "EVAL_RUN_BUDGET_USD")
        self.reserved: list[float] = []
        self.settled: list[float] = []

    async def reserve(self, day: date, estimate: float, cap: float) -> bool:
        self.reserved.append(estimate)
        return await super().reserve(day, estimate, cap)

    async def settle(self, day: date, delta: float, cutoff: float, cap: float, now: datetime) -> None:
        self.settled.append(delta)
        await super().settle(day, delta, cutoff, cap, now)


class Step:
    """The step the case's stream has open, as the runner reads it from its sink."""

    def __init__(self, name: str | None) -> None:
        self.name = name

    def __call__(self) -> str | None:
        return self.name


def _gateway(switch: FaultSwitch, inner: InnerRouter, budget: RunBudget) -> ModelGateway:
    alerts = Alerts(LogAlertStore(), LogAlerter(), LIMITS)
    return ModelGateway(CONFIG, switch.router(inner), budget, alerts, LogEventLog(), LIMITS)


def _deadline() -> float:
    return asyncio.get_running_loop().time() + DEADLINE_S


async def _complete(gateway: ModelGateway) -> str:
    completion = await gateway.complete(
        "answer", MESSAGES, deadline_at=_deadline(), spend=RequestSpend(LIMITS.request_cost_cap_usd)
    )
    return completion.text


async def _stream(gateway: ModelGateway) -> list[str]:
    parts = gateway.stream(
        "answer", MESSAGES, deadline_at=_deadline(), spend=RequestSpend(LIMITS.request_cost_cap_usd)
    )
    return [part async for part in parts if isinstance(part, str)]


@pytest.mark.parametrize("call", ["complete", "stream"])
async def test_a_model_error_fails_every_entry_of_the_named_step_without_reaching_the_provider(
    call: str,
) -> None:
    switch, inner, budget = FaultSwitch(), InnerRouter(), RecordingBudget(RUN_BUDGET_USD)
    gateway = _gateway(switch, inner, budget)
    switch.arm(Fault(kind="model_error", stage="assess"), Step("assess"))
    with pytest.raises(ModelsUnavailableError):
        await (_complete(gateway) if call == "complete" else _stream(gateway))
    assert inner.calls == []  # no request left the process
    # Each free entry once, then the paid one: the whole chain, as for a real outage.
    assert switch.fired == len(ANSWER_ENTRIES) and switch.reached
    # The paid entry was reserved, and its refusal settled it at 0.
    assert len(budget.reserved) == 1 and budget.settled == [-budget.reserved[0]]
    assert budget.spent == 0.0
    assert gateway.cooldowns() == []  # no entry cools down for the next case


async def test_the_model_error_reaches_no_other_step_and_nothing_when_disarmed() -> None:
    switch, inner, budget = FaultSwitch(), InnerRouter(), RecordingBudget(RUN_BUDGET_USD)
    gateway = _gateway(switch, inner, budget)
    step = Step("answer")
    switch.arm(Fault(kind="model_error", stage="assess"), step)
    assert await _complete(gateway) == REPLY
    assert await _stream(gateway) == [REPLY]
    step.name = None  # between stages
    assert await _complete(gateway) == REPLY
    assert switch.fired == 0
    switch.disarm()
    step.name = "assess"
    assert await _complete(gateway) == REPLY
    assert await gateway.rerank("query", ["a", "b"], deadline_at=_deadline()) == [1.0, 1.0]
    assert switch.fired == 0
    assert inner.calls == [
        ("complete", FIRST_ANSWER),
        ("stream", FIRST_ANSWER),
        ("complete", FIRST_ANSWER),
        ("complete", FIRST_ANSWER),
        ("rerank", "rerank:openrouter/test/rerank:free"),
    ]


async def test_a_model_error_is_reached_when_its_step_calls_with_every_entry_cooling_down() -> None:
    # An earlier 429 left every entry of the step cooling down: the gateway skips them all and never calls
    # the wrapped router's `complete`, yet that call would have failed, so the fault counts as reached.
    switch, inner, budget = FaultSwitch(), InnerRouter(cooling=ANSWER_IDS), RecordingBudget(RUN_BUDGET_USD)
    gateway = _gateway(switch, inner, budget)
    sink = CollectingSink()
    switch.arm(Fault(kind="model_error", stage="answer"), sink.open_stage)
    with pytest.raises(ModelsUnavailableError), stage(sink, "answer"):
        await _complete(gateway)
    assert inner.calls == [] and budget.reserved == []
    assert (switch.fired, switch.reached) == (0, True)  # no call failed, but the step's call started
    switch.disarm()
    assert switch.reached  # kept until the next arming, so the runner reads it once the case ends


async def test_a_model_error_is_not_reached_by_a_step_that_makes_no_model_call() -> None:
    # A step that opens and calls no model (verify with no claim, the tool step with an empty menu).
    switch, inner, budget = FaultSwitch(), InnerRouter(cooling=ANSWER_IDS), RecordingBudget(RUN_BUDGET_USD)
    gateway = _gateway(switch, inner, budget)
    sink = CollectingSink()
    switch.arm(Fault(kind="model_error", stage="verify"), sink.open_stage)
    with stage(sink, "verify"):
        pass
    with pytest.raises(ModelsUnavailableError), stage(sink, "answer"):  # another step's call
        await _complete(gateway)
    assert (switch.fired, switch.reached) == (0, False)


async def test_a_model_error_is_not_reached_by_a_call_of_a_stage_nested_in_its_step() -> None:
    # The same step test as a failing call: the faulted step must be the innermost one open.
    switch, inner, budget = FaultSwitch(), InnerRouter(), RecordingBudget(RUN_BUDGET_USD)
    gateway = _gateway(switch, inner, budget)
    sink = CollectingSink()
    switch.arm(Fault(kind="model_error", stage="tools"), sink.open_stage)
    with stage(sink, "tools"), stage(sink, "rerank"):
        assert await _complete(gateway) == REPLY  # it reaches the wrapped router
    assert (switch.fired, switch.reached) == (0, False)


class DocumentTool:
    """A tool with one argument, whose run returns one chunk."""

    name = "get_document"
    description = "Opens one document whole."
    argument: str | None = "doc_key"
    argument_optional = False
    timeout = TOOL_TIMEOUT_S

    def __init__(self) -> None:
        self.runs = 0

    async def choices(self, corpus_version: int) -> list[Choice]:
        return [Choice("site-design", "Site design")]

    async def run(self, argument: str | None, scope: ToolScope) -> ToolResult:
        self.runs += 1
        return ToolResult(passages=[CHUNK])


async def _call(switch: FaultSwitch, tool: DocumentTool) -> tuple[str, float]:
    """One registry call of the wrapped tool, with its status and how long it took."""
    registry = ToolRegistry([switch.tool(tool)])
    deadline = _deadline()
    menu = await registry.menu([tool.name], SCOPE, deadline)
    started = time.perf_counter()
    outcome = await registry.session(CollectingSink()).call(menu, tool.name, "site-design", deadline)
    return outcome.status, time.perf_counter() - started


async def test_a_tool_timeout_hangs_until_the_registry_cuts_it_is_retried_once_and_ends_unavailable() -> None:
    switch, tool = FaultSwitch(), DocumentTool()
    switch.arm(Fault(kind="tool_timeout"), Step("tools"))
    status, took = await _call(switch, tool)
    assert status == "unavailable"
    assert switch.fired == 2 and switch.reached  # the call and its one retry
    assert took >= 2 * TOOL_TIMEOUT_S  # each attempt hung until the registry's timeout cut it
    assert tool.runs == 0
    # The name, description, argument, timeout and values pass through.
    wrapped = switch.tool(tool)
    assert (
        wrapped.name,
        wrapped.description,
        wrapped.argument,
        wrapped.argument_optional,
        wrapped.timeout,
    ) == (
        "get_document",
        "Opens one document whole.",
        "doc_key",
        False,
        TOOL_TIMEOUT_S,
    )
    assert await wrapped.choices(1) == [Choice("site-design", "Site design")]


async def test_an_empty_result_ends_empty() -> None:
    switch, tool = FaultSwitch(), DocumentTool()
    switch.arm(Fault(kind="empty_result"), Step("tools"))
    status, _ = await _call(switch, tool)
    assert (status, switch.fired, tool.runs) == ("empty", 1, 0)


async def test_a_disarmed_tool_returns_its_own_result() -> None:
    switch, tool = FaultSwitch(), DocumentTool()
    switch.arm(Fault(kind="tool_timeout"), Step("tools"))
    switch.disarm()
    status, _ = await _call(switch, tool)
    assert (status, switch.fired, tool.runs) == ("ok", 0, 1)
    # A model error leaves the tools alone.
    switch.arm(Fault(kind="model_error", stage="tools"), Step("tools"))
    status, _ = await _call(switch, tool)
    assert (status, switch.fired, tool.runs) == ("ok", 0, 2)
