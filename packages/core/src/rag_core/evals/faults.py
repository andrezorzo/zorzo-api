"""The faults a `faults` case injects (LLD "6.12 Eval run", "Faults"), in the eval process itself, never on
a provider: two pass-through wrappers the eval command wires at startup, one around each tool of the registry
and one around the model router behind the agent's gateway, switched per case by one `FaultSwitch`.

Armed with `tool_timeout`, a wrapped tool's run hangs until the registry's own timeout cuts it (and its
retry); with `empty_result`, it finds nothing. Armed with `model_error`, every `complete` and `stream` call
made while the case's stream has the fault's step open fails as a refusal, before any request, so the gateway
walks its whole chain as for a real outage and no entry of the LiteLLM Router cools down. Disarmed, everything
passes through.

A fault is reached when it met the case's run: a tool fault, when a wrapped tool ran; a model error, when a
call failed, or when the gateway started a model call of the faulted step and called no entry (every one
cooling down from an earlier 429, or no time left), since that call would have failed anyway. The gateway's
walk starts by reading the Router's cooldowns, so the wrapped router's `cooldowns` marks it, with the same
step test as a failing call: the fault's step is the innermost one open in the case's stream.
"""

import asyncio
from collections.abc import AsyncIterator, Callable
from typing import Any

from rag_core.evals.datasets import MODEL_ERROR, Fault, FaultKind
from rag_core.ports import ChatResult, Cooldown, ModelRouter, ProviderError
from rag_core.tools import Choice, Tool, ToolResult, ToolScope

INJECTED = "injected fault"  # the injected provider error's kind, as the gateway logs it
TOOL_TIMEOUT = "tool_timeout"
EMPTY_RESULT = "empty_result"


class FaultSwitch:
    """The fault of the case running now, shared by the wrappers; cases run one at a time, so one switch is
    safe. `fired` counts the calls it failed since it was armed: tool runs, or model calls of the step (one
    per chain entry tried); `reached` says whether the fault met the run (see the module). Disarming keeps
    both, so they can be read once the case ends."""

    def __init__(self) -> None:
        self._fault: Fault | None = None
        self._step: Callable[[], str | None] | None = None
        self._step_called = False
        self.fired = 0

    def arm(self, fault: Fault, step: Callable[[], str | None] | None = None) -> None:
        """Inject `fault` until `disarm`; `step` returns the step open in the case's stream (see `follow`)."""
        self._fault, self._step, self._step_called, self.fired = fault, step, False, 0

    @property
    def reached(self) -> bool:
        """Whether the fault met the run since it was armed: a call failed, or the gateway started a model
        call of a model error's step."""
        return self.fired > 0 or self._step_called

    def note_model_call(self) -> None:
        """The gateway is starting a model call (it reads the cooldowns first): note it when it is the faulted
        step's, even if every entry is then skipped."""
        if self._in_faulted_step():
            self._step_called = True

    def follow(self, step: Callable[[], str | None]) -> None:
        """Read the open step from `step` from now on (each turn's stream); ignored while disarmed."""
        if self._fault is not None:
            self._step = step

    def disarm(self) -> None:
        self._fault, self._step = None, None

    def fails_model_call(self) -> bool:
        """Whether a model call made now fails (counted as fired when it does)."""
        if not self._in_faulted_step():
            return False
        self.fired += 1
        return True

    def _in_faulted_step(self) -> bool:
        """Armed with a model error whose step is the innermost one open in the case's stream."""
        fault = self._fault
        return (
            fault is not None
            and fault.kind == MODEL_ERROR
            and self._step is not None
            and self._step() == fault.stage
        )

    def tool_fault(self) -> FaultKind | None:
        """The tool fault a tool run made now meets (counted as fired), or None."""
        fault = self._fault
        if fault is None or fault.kind == MODEL_ERROR:
            return None
        self.fired += 1
        return fault.kind

    def router(self, inner: ModelRouter) -> ModelRouter:
        return FaultyRouter(inner, self)

    def tool(self, inner: Tool) -> Tool:
        return FaultyTool(inner, self)


def _injected() -> ProviderError:
    """The error a faulted model call fails with: a refusal, so the gateway tries its next entry."""
    return ProviderError(INJECTED, refused=True)


async def _failing() -> AsyncIterator[str | ChatResult]:
    """A stream that fails before its first piece."""
    raise _injected()
    yield ""  # pragma: no cover - makes this an async generator


class FaultyRouter:
    """A `ModelRouter` whose `complete` and `stream` fail with a refused `ProviderError`, without calling the
    router it wraps, while its switch says the call's step is faulted; everything else passes through."""

    def __init__(self, inner: ModelRouter, switch: FaultSwitch) -> None:
        self._inner = inner
        self._switch = switch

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
        if self._switch.fails_model_call():
            raise _injected()
        return await self._inner.complete(
            entry_id, messages, max_tokens=max_tokens, schema=schema, timeout=timeout
        )

    def stream(
        self, entry_id: str, /, messages: list[dict[str, str]], *, max_tokens: int, timeout: float
    ) -> AsyncIterator[str | ChatResult]:
        if self._switch.fails_model_call():
            return _failing()
        return self._inner.stream(entry_id, messages, max_tokens=max_tokens, timeout=timeout)

    async def rerank(
        self, entry_id: str, /, query: str, documents: list[str], *, timeout: float
    ) -> list[float]:
        return await self._inner.rerank(entry_id, query, documents, timeout=timeout)

    def strike(self, entry_id: str, /) -> None:
        self._inner.strike(entry_id)

    async def cooldowns(self) -> dict[str, Cooldown]:
        self._switch.note_model_call()  # the gateway's walk starts here, before it skips a cooling entry
        return await self._inner.cooldowns()

    async def close(self) -> None:
        await self._inner.close()


class FaultyTool:
    """A `Tool` whose run hangs (`tool_timeout`) or finds nothing (`empty_result`) while its switch is armed
    with a tool fault; its name, description, argument, timeout and values always pass through."""

    def __init__(self, inner: Tool, switch: FaultSwitch) -> None:
        self._inner = inner
        self._switch = switch

    @property
    def name(self) -> str:
        return self._inner.name

    @property
    def description(self) -> str:
        return self._inner.description

    @property
    def argument(self) -> str | None:
        return self._inner.argument

    @property
    def argument_optional(self) -> bool:
        return self._inner.argument_optional

    @property
    def timeout(self) -> float:
        return self._inner.timeout

    async def choices(self, corpus_version: int) -> list[Choice]:
        return await self._inner.choices(corpus_version)

    async def run(self, argument: str | None, scope: ToolScope) -> ToolResult:
        fault = self._switch.tool_fault()
        if fault == TOOL_TIMEOUT:
            await asyncio.Event().wait()  # until the registry's timeout cancels it
        if fault == EMPTY_RESULT:
            return ToolResult()
        return await self._inner.run(argument, scope)
