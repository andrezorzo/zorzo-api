"""The tool registry (LLD "6.5 Tools"): the `Tool` protocol the domain implements, the argument values of each
tool per corpus version, and the calls of one request (argument check, memo, timeout, retry, `tool` events,
and the ids and sources of the passages that aren't chunks).

The core never names a tool: the domain builds its tools at startup (`rag_core.domain.load_tools`).
"""

import asyncio
import time
from collections.abc import Collection, Mapping, MutableMapping, Sequence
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

from rag_core.events import ContactOption, ToolEndStatus, ToolSource, ToolStatus
from rag_core.events import Tool as ToolEvent
from rag_core.limits import Limits
from rag_core.ports import Passage, SearchHit, ToolPassage, TraceSink, VectorStore, chunks_of
from rag_core.units import elapsed_ms

# The random wait before a tool's one retry (LLD "9. Values and configuration"): a small share of a tool's
# timeout, so the retry still fits the step.
TOOL_RETRY_JITTER_S = 0.2
TOOL_ATTEMPTS = 2  # the call and its one retry (LLD "6.3 Agent run", "Retries")
TOOL_PASSAGE_AUTHORITY = 1  # a tool passage's authority: the lowest, which allows no superlative

log = structlog.get_logger()


class ToolUnavailableError(Exception):
    """A tool's transient failure (its store or service failed): retried once, then `unavailable`."""


@dataclass(frozen=True)
class Choice:
    """One allowed argument value, with the label the tool step's prompt shows."""

    value: str
    label: str


@dataclass(frozen=True)
class ToolScope:
    """What a call knows of its request: the corpus version, the standalone question, the answer language,
    the intent's document kinds (empty means every kind), the texts the request embedded so far, by text
    (a search reuses the question's embedding; None: nothing kept), and the hits the request's retrieval
    ranked for the question in those kinds and that language (None: nothing to reuse)."""

    corpus_version: int
    question: str
    language: str
    kinds: tuple[str, ...] = ()
    vectors: MutableMapping[str, list[float]] | None = field(default=None, compare=False)
    retrieved: tuple[SearchHit, ...] | None = field(default=None, compare=False)


@dataclass(frozen=True)
class ToolRecord:
    """A result that isn't a chunk: its text, and the link it stands for (the tool's own data)."""

    text: str
    url: str | None = None


@dataclass(frozen=True)
class ToolResult:
    passages: Sequence[SearchHit] = ()  # chunks of the version
    records: Sequence[ToolRecord] = ()  # the registry makes each one a `ToolPassage`


class Search(Protocol):
    """The core's retrieval pipeline as a tool reads it: the search and rerank (local levels only) of a
    question over one version, with `kinds` (None: every kind) and the question's language, sending no stream
    event; `vectors`, when given, holds the texts embedded so far (the question's is read or added)."""

    async def __call__(
        self,
        question: str,
        corpus_version: int,
        kinds: Sequence[str] | None,
        lang: str | None,
        vectors: MutableMapping[str, list[float]] | None = None,
    ) -> list[SearchHit]: ...


@dataclass(frozen=True)
class ToolPorts:
    """What a domain's tools read through, handed to them at startup."""

    store: VectorStore
    limits: Limits
    search: Search  # with the local rerank levels only: a tool's timeout can't cover a remote call
    document_kinds: Sequence[str]  # the domain's
    contact: Sequence[ContactOption]  # the domain's contact options, in order


class Tool(Protocol):
    """A read-only tool: at most one argument, whose allowed values depend on the corpus version, and may be
    optional."""

    @property
    def name(self) -> str: ...

    @property
    def description(self) -> str:
        """What the tool step's prompt says the tool does."""

    @property
    def argument(self) -> str | None:
        """The argument's name; None for a tool with no argument."""

    @property
    def argument_optional(self) -> bool:
        """True when a null argument is also a valid call; False for a tool with no argument."""

    @property
    def timeout(self) -> float:
        """Seconds per attempt."""

    async def choices(self, corpus_version: int) -> list[Choice]:
        """The allowed argument values of the version; none for a tool with no argument."""

    async def run(self, argument: str | None, scope: ToolScope) -> ToolResult:
        """The tool's result for a validated argument in the request's scope; raises `ToolUnavailableError` on
        a transient failure."""


@dataclass(frozen=True)
class MenuItem:
    """A tool a turn of the tool step may call, with its values and its argument model."""

    tool: Tool
    choices: tuple[Choice, ...]
    model: type[BaseModel] | None  # validates the argument; None for a tool with no argument or no values


@dataclass(frozen=True)
class Menu:
    """The tools one turn offers, by name, in the intent's order."""

    items: Mapping[str, MenuItem]

    def __bool__(self) -> bool:
        return bool(self.items)


@dataclass(frozen=True)
class CallOutcome:
    status: ToolEndStatus
    passages: Sequence[Passage] = ()
    name: str | None = None  # the registry's name, None when the model named no registered tool
    argument: str | None = None  # the validated argument


def argument_model(choices: Sequence[Choice]) -> type[BaseModel]:
    """The argument model of one version's values, one at least: a `Literal` of them, nothing else."""
    value: Any = Literal[tuple(c.value for c in choices)]
    return create_model("ToolArgument", __config__=ConfigDict(extra="forbid"), value=(value, ...))


class ToolRegistry:
    """The domain's tools, the argument values each one has per corpus version, and the sessions of the
    requests (`session`)."""

    def __init__(self, tools: Sequence[Tool]) -> None:
        self._tools = {tool.name: tool for tool in tools}
        if len(self._tools) != len(tools):
            names = [tool.name for tool in tools]
            raise ValueError(f"two tools share a name: {sorted({n for n in names if names.count(n) > 1})}")
        self._values: dict[str, tuple[int, MenuItem]] = {}  # each tool's latest version read, with its item
        # One read of a tool's values at a time: a caller that waited finds the item the read before cached.
        self._reading = {name: asyncio.Lock() for name in self._tools}

    @property
    def names(self) -> frozenset[str]:
        return frozenset(self._tools)

    def _cached(self, tool: Tool, corpus_version: int) -> MenuItem | None:
        cached = self._values.get(tool.name)
        return cached[1] if cached is not None and cached[0] == corpus_version else None

    async def _item(self, tool: Tool, corpus_version: int, deadline_at: float) -> MenuItem:
        """The tool's item for the version, read once even when several callers miss it together; the wait
        for another caller's read counts against this caller's `min(tool.timeout, time left)`."""
        item = self._cached(tool, corpus_version)
        if item is not None:
            return item
        if tool.argument is None:
            item = MenuItem(tool, (), None)
        else:
            left = deadline_at - asyncio.get_running_loop().time()
            async with asyncio.timeout(min(tool.timeout, left)), self._reading[tool.name]:
                item = self._cached(tool, corpus_version)
                if item is not None:
                    return item
                choices = tuple(await tool.choices(corpus_version))
            item = MenuItem(tool, choices, argument_model(choices) if choices else None)
        self._values[tool.name] = (corpus_version, item)
        return item

    async def menu(self, names: Collection[str], corpus_version: int, deadline_at: float) -> Menu:
        """The tools of `names` with their values for the version; a tool whose values can't be read
        before `deadline_at` is left out (logged at `warning`), and so is a tool that takes a required
        argument with no values this version (nothing it could be called with; logged at `info`). The tools'
        values are read together."""
        tools = [tool for name in names if (tool := self._tools.get(name)) is not None]
        read = await asyncio.gather(
            *(self._item(tool, corpus_version, deadline_at) for tool in tools), return_exceptions=True
        )
        items: dict[str, MenuItem] = {}
        for tool, item in zip(tools, read, strict=True):
            if isinstance(item, Exception):  # a timeout or a failing store: the turn goes on without the tool
                log.warning("tool_values_unavailable", tool=tool.name, error=type(item).__name__)
            elif isinstance(item, BaseException):  # a cancellation
                raise item
            elif tool.argument is None or item.choices or tool.argument_optional:
                items[tool.name] = item
            else:
                log.info("tool_without_values", tool=tool.name, corpus_version=corpus_version)
        return Menu(items)

    async def argument_values(
        self, name: str, corpus_version: int, deadline_at: float
    ) -> tuple[str, ...] | None:
        """The values of tool `name`'s argument for the version; None for a tool with no argument. Raises
        `KeyError` for a name the registry doesn't hold."""
        item = await self._item(self._tools[name], corpus_version, deadline_at)
        return None if item.tool.argument is None else tuple(c.value for c in item.choices)

    async def warm(self, corpus_version: int, deadline_at: float) -> None:
        """Read every tool's values for the version, together, at startup (best effort): every read runs to
        its end, so the healthy tools stay cached and none outlives the warm-up (and the pool it reads from);
        then the first failure is raised. Cancelling `warm` cancels its reads."""
        read = await asyncio.gather(
            *(self._item(tool, corpus_version, deadline_at) for tool in self._tools.values()),
            return_exceptions=True,
        )
        failures = [item for item in read if isinstance(item, BaseException)]
        for failure in failures:
            if not isinstance(failure, Exception):  # a cancellation
                raise failure
        if failures:
            raise failures[0]

    def session(self, sink: TraceSink) -> "ToolSession":
        """The calls of one request, sending their `tool` events to `sink`; `ToolSession.bind` gives it the
        request's scope before its first call."""
        return ToolSession(self, sink)


@dataclass
class ToolSession:
    """One request's tool calls, in the scope `bind` gave it: numbered from 0, memoized by tool and validated
    argument."""

    registry: ToolRegistry
    sink: TraceSink
    _count: int = 0
    _memo: dict[tuple[str, str | None], tuple[ToolEndStatus, Sequence[Passage]]] = field(default_factory=dict)
    _scope: ToolScope | None = None

    def bind(self, scope: ToolScope) -> None:
        """What the request's calls know of it (`ToolScope`); a call before it raises."""
        self._scope = scope

    def tool_passages(self) -> Mapping[str, ToolPassage]:
        """The passages that aren't chunks the request's calls returned, by id, in call order."""
        return {
            p.id: p for _, passages in self._memo.values() for p in passages if isinstance(p, ToolPassage)
        }

    async def call(self, menu: Menu, tool: str, argument: str | None, deadline_at: float) -> CallOutcome:
        """Validates the call against the turn's `menu`, then runs it (or returns its memoized result), with
        a `tool` event at its start and at its end. Never raises but for a cancellation, or `RuntimeError`
        before `bind`."""
        scope = self._scope
        if scope is None:
            raise RuntimeError("a tool session calls in the scope bound to it: call `bind` first")
        i = self._count
        self._count += 1
        item = menu.items.get(tool)
        if item is None or not _valid(item, argument):
            # What the model wrote never reaches the stream: the name only when the registry holds it.
            name = tool if tool in self.registry.names else None
            self._send(i, name, None, "start")
            self._send(i, name, None, "refused", ms=0, cached=False)
            return CallOutcome("refused", name=name)
        self._send(i, tool, argument, "start")
        key = (tool, argument)
        if key in self._memo:
            status, passages = self._memo[key]
            self._send(i, tool, argument, status, ms=0, cached=True, passages=passages)
            return CallOutcome(status, passages, tool, argument)
        started = time.perf_counter()
        status, passages = await _run(item.tool, argument, scope, deadline_at)
        self._memo[key] = (status, passages)
        self._send(i, tool, argument, status, ms=elapsed_ms(started), cached=False, passages=passages)
        return CallOutcome(status, passages, tool, argument)

    def _send(
        self,
        i: int,
        name: str | None,
        argument: str | None,
        status: ToolStatus,
        *,
        ms: int | None = None,
        cached: bool | None = None,
        passages: Sequence[Passage] = (),
    ) -> None:
        self.sink.record(
            ToolEvent(
                i=i,
                name=name,
                argument=argument,
                status=status,
                ms=ms,
                cached=cached,
                chunks=[p.id for p in chunks_of(passages)],
            )
        )


class _NoTimeLeft(stop_base):
    """Stop when the time left, after the wait, can't cover a whole attempt."""

    def __init__(self, deadline_at: float, attempt_s: float) -> None:
        self._deadline_at = deadline_at
        self._attempt_s = attempt_s

    def __call__(self, state: RetryCallState) -> bool:
        left = self._deadline_at - asyncio.get_running_loop().time()
        return left - (state.upcoming_sleep or 0.0) < self._attempt_s


def _valid(item: MenuItem, argument: str | None) -> bool:
    if argument is None:  # a tool with no argument, or an optional one: a required one has nothing to call
        return item.tool.argument is None or item.tool.argument_optional
    if item.model is None:  # a tool with no argument, or no values this version
        return False
    try:
        item.model.model_validate({"value": argument})
    except ValidationError:
        return False
    return True


def records_as_passages(tool: str, argument: str | None, records: Sequence[ToolRecord]) -> list[ToolPassage]:
    """The records of one call as passages: id `tool:<name>:<argument>` (empty for no argument), plus `:<n>`
    from 1 when there are several; the source carries the tool, the argument and the record's link."""
    base = f"tool:{tool}:{'' if argument is None else argument}"
    numbered = len(records) > 1
    passages: list[ToolPassage] = []
    for n, record in enumerate(records, 1):
        passage_id = f"{base}:{n}" if numbered else base
        source = ToolSource(id=passage_id, tool=tool, argument=argument, url=record.url)
        passages.append(ToolPassage(passage_id, tool, record.text, TOOL_PASSAGE_AUTHORITY, source))
    return passages


async def _run(
    tool: Tool, argument: str | None, scope: ToolScope, deadline_at: float
) -> tuple[ToolEndStatus, Sequence[Passage]]:
    """The call, each attempt under `min(tool.timeout, time left)`; a timeout or a transient failure is
    retried once after a random wait, only when the time left still covers a whole attempt. `unavailable`
    after that, or at once on any other error (logged with its type only)."""
    loop = asyncio.get_running_loop()
    try:
        async for attempt in AsyncRetrying(
            stop=stop_after_attempt(TOOL_ATTEMPTS) | _NoTimeLeft(deadline_at, tool.timeout),
            wait=wait_random(0, TOOL_RETRY_JITTER_S),
            retry=retry_if_exception_type((TimeoutError, ToolUnavailableError)),
            reraise=True,
        ):
            with attempt:
                async with asyncio.timeout(min(tool.timeout, deadline_at - loop.time())):
                    result = await tool.run(argument, scope)
    except (TimeoutError, ToolUnavailableError) as exc:
        log.warning("tool_unavailable", tool=tool.name, error=type(exc).__name__)
        return "unavailable", ()
    except Exception as exc:
        log.error("tool_failed", tool=tool.name, error=type(exc).__name__)  # the type only: it may quote data
        return "unavailable", ()
    passages: list[Passage] = [*result.passages, *records_as_passages(tool.name, argument, result.records)]
    return ("ok" if passages else "empty"), passages
