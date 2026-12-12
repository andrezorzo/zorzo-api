"""F04-T01 and F04-T02 (unit): the tool registry's refusal of a registered tool the intent doesn't declare
and of a null argument to a tool that has no values, the menu leaving out a tool with no values, the `empty`
result, the core naming no tool, records turned into tool passages, the optional argument and the scope
handed to `run`."""

import asyncio
from dataclasses import dataclass, field

import pytest
from rag_core.domain import load_domain, load_intents
from rag_core.events import Tool as ToolEvent
from rag_core.events import ToolSource
from rag_core.ports import ToolPassage
from rag_core.services.tool_loop import tool_calls_schema
from rag_core.tools import (
    Choice,
    Menu,
    MenuItem,
    ToolRecord,
    ToolRegistry,
    ToolScope,
    ToolSession,
)
from structlog.testing import capture_logs

from tests.conftest import named_in_core
from tests.fakes.agent import Recorder
from tests.fakes.tool import TIMEOUT_S, FakeTool

DEADLINE_S = 5.0
VERSION = 1
SCOPE = ToolScope(corpus_version=VERSION, question="What has he built?", language="en", kinds=("faq",))


def bound(registry: ToolRegistry, sink: Recorder) -> ToolSession:
    """A session of `registry` bound to `SCOPE`."""
    session = registry.session(sink)
    session.bind(SCOPE)
    return session


def tool_events(sink: Recorder) -> list[dict[str, object]]:
    return [e.model_dump() for e in sink.events if isinstance(e, ToolEvent)]


def test_the_core_names_no_tool() -> None:
    intents = load_intents("zorzo", load_domain("zorzo").document_kinds)
    names = {tool for intent in intents.values() for tool in intent.tools}
    assert names  # zorzo declares some
    assert named_in_core(names) == {}


async def test_a_registered_tool_the_intent_doesnt_declare_is_refused_without_running() -> None:
    declared, other = FakeTool("declared"), FakeTool("other")
    registry, sink = ToolRegistry([declared, other]), Recorder()
    deadline_at = asyncio.get_running_loop().time() + DEADLINE_S
    menu = await registry.menu(["declared"], VERSION, deadline_at)
    outcome = await bound(registry, sink).call(menu, "other", "doc", deadline_at)
    assert outcome.status == "refused"
    assert other.runs == 0 and declared.runs == 0
    assert tool_events(sink) == [
        {
            "i": 0,
            "name": "other",
            "argument": None,
            "status": "start",
            "ms": None,
            "cached": None,
            "chunks": [],
        },
        {
            "i": 0,
            "name": "other",
            "argument": None,
            "status": "refused",
            "ms": 0,
            "cached": False,
            "chunks": [],
        },
    ]


async def test_a_null_argument_to_a_tool_with_no_values_is_refused_without_running() -> None:
    """The menu leaves such a tool out, so the call is refused as "not in the menu"; `_valid`'s own null check
    is reached by the next test, which builds the menu by hand."""
    tool = FakeTool("declared", values=())
    registry, sink = ToolRegistry([tool]), Recorder()
    deadline_at = asyncio.get_running_loop().time() + DEADLINE_S
    menu = await registry.menu(["declared"], VERSION, deadline_at)
    outcome = await bound(registry, sink).call(menu, "declared", None, deadline_at)
    assert outcome.status == "refused" and tool.runs == 0
    assert [(e["name"], e["argument"], e["status"]) for e in tool_events(sink)] == [
        ("declared", None, "start"),
        ("declared", None, "refused"),
    ]


async def test_a_null_argument_to_a_menu_item_with_no_values_is_refused_by_the_validation() -> None:
    tool = FakeTool("declared", values=())
    item = MenuItem(tool, (), None)  # no values: no argument model (F02-T28)
    registry, sink = ToolRegistry([tool]), Recorder()
    deadline_at = asyncio.get_running_loop().time() + DEADLINE_S
    outcome = await bound(registry, sink).call(Menu({"declared": item}), "declared", None, deadline_at)
    assert outcome.status == "refused" and tool.runs == 0
    assert [e["status"] for e in tool_events(sink)] == ["start", "refused"]


async def test_a_tool_with_no_values_this_version_is_left_out_of_the_menu() -> None:
    registry = ToolRegistry([FakeTool("declared", values=()), FakeTool("other")])
    menu = await registry.menu(["declared", "other"], VERSION, asyncio.get_running_loop().time() + DEADLINE_S)
    assert set(menu.items) == {"other"}


async def test_a_menu_whose_only_tool_has_no_values_is_empty() -> None:
    registry = ToolRegistry([FakeTool("declared", values=())])
    menu = await registry.menu(["declared"], VERSION, asyncio.get_running_loop().time() + DEADLINE_S)
    assert not menu and dict(menu.items) == {}


async def test_a_call_that_returns_no_passage_ends_empty() -> None:
    tool, sink = FakeTool("declared"), Recorder()
    registry = ToolRegistry([tool])
    deadline_at = asyncio.get_running_loop().time() + DEADLINE_S
    menu = await registry.menu(["declared"], VERSION, deadline_at)
    outcome = await bound(registry, sink).call(menu, "declared", "doc", deadline_at)
    assert (outcome.status, list(outcome.passages), tool.runs) == ("empty", [], 1)
    end = tool_events(sink)[-1]
    assert (end["status"], end["chunks"], end["cached"]) == ("empty", [], False)


# -- F04-T02: records, the optional argument and the scope ---------------------------------------------------


async def test_records_become_passages_with_tool_ids_one_per_record_numbered_when_there_are_several() -> None:
    one = FakeTool("single", argument=None, values=(), records=[ToolRecord("Only.", "https://example.org/a")])
    two = FakeTool("pair", records=[ToolRecord("First."), ToolRecord("Second.", "https://example.org/b")])
    registry, sink = ToolRegistry([one, two]), Recorder()
    deadline_at = asyncio.get_running_loop().time() + DEADLINE_S
    menu = await registry.menu(["single", "pair"], VERSION, deadline_at)
    session = bound(registry, sink)
    single = await session.call(menu, "single", None, deadline_at)
    pair = await session.call(menu, "pair", "doc", deadline_at)
    assert single.status == "ok" and list(single.passages) == [
        ToolPassage(
            "tool:single:",
            "single",
            "Only.",
            1,
            ToolSource(id="tool:single:", tool="single", argument=None, url="https://example.org/a"),
        )
    ]
    assert [(p.id, p.content, p.source) for p in pair.passages if isinstance(p, ToolPassage)] == [
        (
            "tool:pair:doc:1",
            "First.",
            ToolSource(id="tool:pair:doc:1", tool="pair", argument="doc", url=None),
        ),
        (
            "tool:pair:doc:2",
            "Second.",
            ToolSource(id="tool:pair:doc:2", tool="pair", argument="doc", url="https://example.org/b"),
        ),
    ]
    assert [e["chunks"] for e in tool_events(sink) if e["status"] == "ok"] == [[], []]  # no chunk among them
    assert list(session.tool_passages()) == ["tool:single:", "tool:pair:doc:1", "tool:pair:doc:2"]


async def test_an_optional_argument_accepts_null_and_run_receives_the_scope() -> None:
    tool = FakeTool("search", argument_optional=True, records=[ToolRecord("Found.")])
    registry, sink = ToolRegistry([tool]), Recorder()
    deadline_at = asyncio.get_running_loop().time() + DEADLINE_S
    menu = await registry.menu(["search"], VERSION, deadline_at)
    outcome = await bound(registry, sink).call(menu, "search", None, deadline_at)
    assert outcome.status == "ok" and tool.scopes == [SCOPE]
    refused = await bound(registry, sink).call(menu, "search", "other", deadline_at)
    assert refused.status == "refused" and tool.runs == 1


# -- F02-T28: the values reads ---------------------------------------------------------------------------


@dataclass
class ReadingTool(FakeTool):
    """A `FakeTool` counting its values reads; a read waits for `wait_for` when given and records a
    cancellation."""

    reads: int = 0
    wait_for: asyncio.Event | None = None
    started: asyncio.Event = field(default_factory=asyncio.Event)

    cancelled: bool = False

    async def choices(self, corpus_version: int) -> list[Choice]:
        self.reads += 1
        self.started.set()
        try:
            if self.wait_for is not None:
                await self.wait_for.wait()
        except asyncio.CancelledError:
            self.cancelled = True
            raise
        return list(self.values)


async def test_two_cold_menus_read_a_tools_values_once() -> None:
    release = asyncio.Event()
    tool = ReadingTool("declared", wait_for=release)
    registry = ToolRegistry([tool])
    deadline_at = asyncio.get_running_loop().time() + DEADLINE_S
    menus = [asyncio.create_task(registry.menu(["declared"], VERSION, deadline_at)) for _ in range(2)]
    await asyncio.wait_for(tool.started.wait(), TIMEOUT_S)
    release.set()
    assert [set(menu.items) for menu in await asyncio.gather(*menus)] == [{"declared"}, {"declared"}]
    assert tool.reads == 1


@pytest.mark.parametrize("read", ["menu", "warm"])
async def test_a_menu_and_the_warm_up_read_the_tools_values_together(read: str) -> None:
    """`first` waits for `second`'s read to start: read one after the other, it would time out first."""
    second = ReadingTool("second")
    first = ReadingTool("first", wait_for=second.started)
    registry = ToolRegistry([first, second])
    deadline_at = asyncio.get_running_loop().time() + DEADLINE_S
    if read == "menu":
        menu = await registry.menu(["first", "second"], VERSION, deadline_at)
        assert list(menu.items) == ["first", "second"]
    else:
        await registry.warm(VERSION, deadline_at)
    assert (first.reads, second.reads) == (1, 1)


class FailingTool(FakeTool):
    """A `FakeTool` whose values read fails at once."""

    async def choices(self, corpus_version: int) -> list[Choice]:
        raise ConnectionError("store down")


async def test_a_failing_warm_up_read_lets_the_others_finish_before_it_raises() -> None:
    """Best effort: the healthy tool's read ends and stays cached, and no read outlives `warm`."""
    release = asyncio.Event()
    slow = ReadingTool("slow", wait_for=release)
    registry = ToolRegistry([slow, FailingTool("failing")])
    deadline_at = asyncio.get_running_loop().time() + DEADLINE_S
    warm = asyncio.create_task(registry.warm(VERSION, deadline_at))
    await asyncio.wait_for(slow.started.wait(), TIMEOUT_S)
    for _ in range(3):  # the failing read has ended; `warm` still waits for the slow one
        await asyncio.sleep(0)
    assert not warm.done()
    release.set()
    with pytest.raises(ConnectionError):
        await warm
    assert await registry.argument_values("slow", VERSION, deadline_at) == ("doc",)
    assert slow.reads == 1 and not slow.cancelled


async def test_a_cancelled_warm_up_cancels_its_reads() -> None:
    slow = ReadingTool("slow", wait_for=asyncio.Event())  # never released
    warm = asyncio.create_task(
        ToolRegistry([slow]).warm(VERSION, asyncio.get_running_loop().time() + DEADLINE_S)
    )
    await asyncio.wait_for(slow.started.wait(), TIMEOUT_S)
    warm.cancel()
    with pytest.raises(asyncio.CancelledError):
        await warm
    assert slow.cancelled


async def test_a_tool_left_out_for_having_no_values_is_logged() -> None:
    registry = ToolRegistry([FakeTool("declared", values=())])
    with capture_logs() as logs:
        menu = await registry.menu(["declared"], VERSION, asyncio.get_running_loop().time() + DEADLINE_S)
    assert not menu
    assert {
        "event": "tool_without_values",
        "log_level": "info",
        "tool": "declared",
        "corpus_version": VERSION,
    } in logs


async def test_a_session_calls_only_once_bound_to_its_scope() -> None:
    tool = FakeTool("declared")
    registry = ToolRegistry([tool])
    deadline_at = asyncio.get_running_loop().time() + DEADLINE_S
    menu = await registry.menu(["declared"], VERSION, deadline_at)
    session = registry.session(Recorder())
    with pytest.raises(RuntimeError, match="bind"):
        await session.call(menu, "declared", "doc", deadline_at)
    assert tool.runs == 0
    session.bind(SCOPE)
    assert (await session.call(menu, "declared", "doc", deadline_at)).status == "empty"  # it ran: no records
    assert tool.runs == 1


async def test_the_tool_calls_schema_is_built_once_per_menu() -> None:
    # F02-T27 (F04-T01's nit): the same tools and values share one class; other values get their own.
    registry = ToolRegistry([FakeTool("declared"), FakeTool("other", values=(Choice("post", "Post"),))])
    deadline_at = asyncio.get_running_loop().time() + DEADLINE_S
    first = await registry.menu(["declared"], VERSION, deadline_at)
    again = await registry.menu(["declared"], VERSION, deadline_at)
    assert tool_calls_schema(first) is tool_calls_schema(again)
    other = tool_calls_schema(await registry.menu(["declared", "other"], VERSION, deadline_at))
    assert other is not tool_calls_schema(first)
    schema = other.model_json_schema()
    item = schema["properties"]["calls"]["items"]
    assert item["properties"]["tool"]["enum"] == ["declared", "other"]
    assert item["properties"]["argument"]["anyOf"][0]["enum"] == ["doc", "post"]
    item["properties"]["tool"]["enum"].append("changed")  # a caller's edit never reaches the next schema
    fresh = other.model_json_schema()["properties"]["calls"]["items"]
    assert fresh["properties"]["tool"]["enum"] == ["declared", "other"]
