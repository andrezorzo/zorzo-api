"""The tool registry (LLD "6.5 Tools"): the `Tool` protocol the domain implements, the argument values of each
tool per corpus version, and the calls of one request (argument check, memo, timeout, retry, `tool` events).

The core never names a tool: the domain builds its tools at startup (`rag_core.domain.load_tools`).
"""

import asyncio
import time
from collections.abc import Collection, Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any, Literal, Protocol

import structlog
from pydantic import BaseModel, ConfigDict, ValidationError, create_model
from tenacity import (
    AsyncRetrying,
    RetryCallState,
    retry_if_exception_type,
    stop_after_attempt,
    wait_random,
)
from tenacity.stop import stop_base

from rag_core.events import Tool as ToolEvent
from rag_core.events import ToolStatus
from rag_core.limits import Limits
from rag_core.ports import SearchHit, TraceSink, VectorStore
from rag_core.units import MS_PER_S

# The random wait before a tool's one retry (LLD "9. Values and configuration"): a small share of a tool's
# timeout, so the retry still fits the step.
TOOL_RETRY_JITTER_S = 0.2
TOOL_ATTEMPTS = 2  # the call and its one retry (LLD "6.3 Agent run", "Retries")

log = structlog.get_logger()

EndStatus = Literal["ok", "empty", "unavailable", "refused"]


class ToolUnavailableError(Exception):
    """A tool's transient failure (its store or service failed): retried once, then `unavailable`."""


@dataclass(frozen=True)
class Choice:
    """One allowed argument value, with the label the tool step's prompt shows."""

    value: str
    label: str


@dataclass(frozen=True)
class ToolResult:
    passages: Sequence[SearchHit]


@dataclass(frozen=True)
class ToolPorts:
    """What a domain's tools read through, handed to them at startup."""

    store: VectorStore
    limits: Limits


class Tool(Protocol):
    """A read-only tool: at most one argument, whose allowed values depend on the corpus version."""

    @property
    def name(self) -> str: ...

    @property
    def description(self) -> str:
        """What the tool step's prompt says the tool does."""

    @property
    def argument(self) -> str | None:
        """The argument's name; None for a tool with no argument."""

    @property
    def timeout(self) -> float:
        """Seconds per attempt."""

    async def choices(self, corpus_version: int) -> list[Choice]:
        """The allowed argument values of the version; none for a tool with no argument."""

    async def run(self, argument: str | None, corpus_version: int) -> ToolResult:
        """The tool's passages for a validated argument; raises `ToolUnavailableError` on a transient
        failure."""


@dataclass(frozen=True)
class MenuItem:
    """A tool a turn of the tool step may call, with its values and its argument model."""

    tool: Tool
    choices: tuple[Choice, ...]
    model: type[BaseModel] | None  # validates the argument; None for a tool with no argument


@dataclass(frozen=True)
class Menu:
    """The tools one turn offers, by name, in the intent's order."""

    items: Mapping[str, MenuItem]
    corpus_version: int

    def __bool__(self) -> bool:
        return bool(self.items)


@dataclass(frozen=True)
class CallOutcome:
    status: EndStatus
    passages: Sequence[SearchHit] = ()
    cached: bool = False
    name: str | None = None  # the registry's name, None when the model named no registered tool
    argument: str | None = None  # the validated argument


def argument_model(choices: Sequence[Choice]) -> type[BaseModel]:
    """The argument model of one version's values: a `Literal` of them, nothing else allowed."""
    value: Any = Literal[tuple(c.value for c in choices)] if choices else Literal[None]
    return create_model("ToolArgument", __config__=ConfigDict(extra="forbid"), value=(value, ...))


class ToolRegistry:
    """The domain's tools, the argument values each one has per corpus version, and the sessions of the
    requests (`session`)."""

    def __init__(self, tools: Sequence[Tool]) -> None:
        self._tools = {tool.name: tool for tool in tools}
        if len(self._tools) != len(tools):
            raise ValueError("two tools share a name")
        self._values: dict[tuple[str, int], MenuItem] = {}

    @property
    def names(self) -> frozenset[str]:
        return frozenset(self._tools)

    async def _item(self, tool: Tool, corpus_version: int, deadline_at: float) -> MenuItem:
        key = (tool.name, corpus_version)
        if (item := self._values.get(key)) is not None:
            return item
        if tool.argument is None:
            item = MenuItem(tool, (), None)
        else:
            left = deadline_at - asyncio.get_running_loop().time()
            async with asyncio.timeout(min(tool.timeout, left)):
                choices = tuple(await tool.choices(corpus_version))
            item = MenuItem(tool, choices, argument_model(choices))
        self._values[key] = item
        return item

    async def menu(self, names: Collection[str], corpus_version: int, deadline_at: float) -> Menu:
        """The tools of `names` with their values for the version; a tool whose values can't be read before
        `deadline_at` is left out (logged at `warning`)."""
        items: dict[str, MenuItem] = {}
        for name in names:
            tool = self._tools.get(name)
            if tool is None:
                continue
            try:
                items[name] = await self._item(tool, corpus_version, deadline_at)
            except Exception as exc:  # a timeout or a failing store: the turn goes on without the tool
                log.warning("tool_values_unavailable", tool=name, error=type(exc).__name__)
        return Menu(items, corpus_version)

    async def warm(self, corpus_version: int, deadline_at: float) -> None:
        """Read every tool's values for the version, at startup; raises on the first failure."""
        for tool in self._tools.values():
            await self._item(tool, corpus_version, deadline_at)

    def session(self, sink: TraceSink) -> "ToolSession":
        """The calls of one request, sending their `tool` events to `sink`."""
        return ToolSession(self.names, sink)


@dataclass
class ToolSession:
    """One request's tool calls: numbered from 0, memoized by tool and validated argument."""

    registered: frozenset[str]
    sink: TraceSink
    _count: int = 0
    _memo: dict[tuple[str, str | None], tuple[EndStatus, Sequence[SearchHit]]] = field(default_factory=dict)

    async def call(self, menu: Menu, tool: str, argument: str | None, deadline_at: float) -> CallOutcome:
        """Validates the call against the turn's `menu`, then runs it (or returns its memoized result), with
        a `tool` event at its start and at its end. Never raises but for a cancellation."""
        i = self._count
        self._count += 1
        item = menu.items.get(tool)
        valid = item is not None and _valid(item, argument)
        if item is None or not valid:
            # What the model wrote never reaches the stream: the name only when the registry holds it.
            name = tool if tool in self.registered else None
            self._send(i, name, None, "start")
            self._send(i, name, None, "refused", ms=0, cached=False)
            return CallOutcome("refused", name=name)
        self._send(i, tool, argument, "start")
        key = (tool, argument)
        if key in self._memo:
            status, passages = self._memo[key]
            self._send(i, tool, argument, status, ms=0, cached=True, passages=passages)
            return CallOutcome(status, passages, True, tool, argument)
        started = time.perf_counter()
        status, passages = await _run(item.tool, argument, menu.corpus_version, deadline_at)
        self._memo[key] = (status, passages)
        ms = round((time.perf_counter() - started) * MS_PER_S)
        self._send(i, tool, argument, status, ms=ms, cached=False, passages=passages)
        return CallOutcome(status, passages, False, tool, argument)

    def _send(
        self,
        i: int,
        name: str | None,
        argument: str | None,
        status: ToolStatus,
        *,
        ms: int | None = None,
        cached: bool | None = None,
        passages: Sequence[SearchHit] = (),
    ) -> None:
        self.sink.record(
            ToolEvent(
                i=i,
                name=name,
                argument=argument,
                status=status,
                ms=ms,
                cached=cached,
                chunks=[p.id for p in passages],
            )
        )


def _valid(item: MenuItem, argument: str | None) -> bool:
    if item.model is None:
        return argument is None
    try:
        item.model.model_validate({"value": argument})
    except ValidationError:
        return False
    return True


async def _run(
    tool: Tool, argument: str | None, corpus_version: int, deadline_at: float
) -> tuple[EndStatus, Sequence[SearchHit]]:
    """The call, each attempt under `min(tool.timeout, time left)`; a timeout or a transient failure is
    retried once after a random wait, only when the time left still covers a whole attempt. `unavailable`
    after that, or at once on any other error (logged with its type only)."""
    loop = asyncio.get_running_loop()

    class NoTimeLeft(stop_base):
        """Stop when the time left, after the wait, can't cover a whole attempt."""

        def __call__(self, state: RetryCallState) -> bool:
            return deadline_at - loop.time() - (state.upcoming_sleep or 0.0) < tool.timeout

    try:
        async for attempt in AsyncRetrying(
            stop=stop_after_attempt(TOOL_ATTEMPTS) | NoTimeLeft(),
            wait=wait_random(0, TOOL_RETRY_JITTER_S),
            retry=retry_if_exception_type((TimeoutError, ToolUnavailableError)),
            reraise=True,
        ):
            with attempt:
                async with asyncio.timeout(min(tool.timeout, deadline_at - loop.time())):
                    result = await tool.run(argument, corpus_version)
    except (TimeoutError, ToolUnavailableError) as exc:
        log.warning("tool_unavailable", tool=tool.name, error=type(exc).__name__)
        return "unavailable", ()
    except Exception as exc:
        log.error("tool_failed", tool=tool.name, error=type(exc).__name__)  # the type only: it may quote data
        return "unavailable", ()
    passages = list(result.passages)
    return ("ok" if passages else "empty"), passages
