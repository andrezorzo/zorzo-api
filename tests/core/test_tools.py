"""F04-T01 and F04-T02 (unit): the tool registry's refusal of a registered tool the intent doesn't declare
and of a null argument to a tool that has no values, the menu leaving out a tool with no values, the `empty`
result, the core naming no tool, records turned into tool passages, the optional argument and the scope
handed to `run`."""

import asyncio
from dataclasses import dataclass, field

from rag_core.domain import load_domain, load_intents
from rag_core.events import Tool as ToolEvent
from rag_core.events import ToolSource
from rag_core.ports import SearchHit, ToolPassage
from rag_core.tools import (
    Choice,
    Menu,
    MenuItem,
    ToolRecord,
    ToolRegistry,
    ToolResult,
    ToolScope,
    argument_model,
)

from tests.conftest import named_in_core
from tests.fakes.agent import Recorder

TIMEOUT_S = 1.0
DEADLINE_S = 5.0
VERSION = 1
SCOPE = ToolScope(corpus_version=VERSION, question="What has he built?", language="en", kinds=("faq",))


@dataclass
class FakeTool:
    """A tool returning the given passages and records, counting its runs and recording its scopes. Its
    `values` are one by default (`doc`); an empty tuple makes a tool with an argument and no value to call it
    with."""

    name: str
    passages: list[SearchHit] = field(default_factory=list)
    records: list[ToolRecord] = field(default_factory=list)
    description: str = "A fake tool."
    argument: str | None = "key"
    argument_optional: bool = False
    timeout: float = TIMEOUT_S
    runs: int = 0
    values: tuple[Choice, ...] = (Choice("doc", "A document"),)
    scopes: list[ToolScope] = field(default_factory=list)

    async def choices(self, corpus_version: int) -> list[Choice]:
        return list(self.values)

    async def run(self, argument: str | None, scope: ToolScope) -> ToolResult:
        self.runs += 1
        self.scopes.append(scope)
        return ToolResult(self.passages, self.records)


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
    menu = await registry.menu(["declared"], SCOPE, deadline_at)
    outcome = await registry.session(sink).call(menu, "other", "doc", deadline_at)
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
    menu = await registry.menu(["declared"], SCOPE, deadline_at)
    outcome = await registry.session(sink).call(menu, "declared", None, deadline_at)
    assert outcome.status == "refused" and tool.runs == 0
    assert [(e["name"], e["argument"], e["status"]) for e in tool_events(sink)] == [
        ("declared", None, "start"),
        ("declared", None, "refused"),
    ]


async def test_a_null_argument_to_a_menu_item_with_no_values_is_refused_by_the_validation() -> None:
    tool = FakeTool("declared", values=())
    item = MenuItem(tool, (), argument_model(()))
    registry, sink = ToolRegistry([tool]), Recorder()
    deadline_at = asyncio.get_running_loop().time() + DEADLINE_S
    outcome = await registry.session(sink).call(
        Menu({"declared": item}, SCOPE), "declared", None, deadline_at
    )
    assert outcome.status == "refused" and tool.runs == 0
    assert [e["status"] for e in tool_events(sink)] == ["start", "refused"]


async def test_a_tool_with_no_values_this_version_is_left_out_of_the_menu() -> None:
    registry = ToolRegistry([FakeTool("declared", values=()), FakeTool("other")])
    menu = await registry.menu(["declared", "other"], SCOPE, asyncio.get_running_loop().time() + DEADLINE_S)
    assert set(menu.items) == {"other"}


async def test_a_menu_whose_only_tool_has_no_values_is_empty() -> None:
    registry = ToolRegistry([FakeTool("declared", values=())])
    menu = await registry.menu(["declared"], SCOPE, asyncio.get_running_loop().time() + DEADLINE_S)
    assert not menu and dict(menu.items) == {}


async def test_a_call_that_returns_no_passage_ends_empty() -> None:
    tool, sink = FakeTool("declared"), Recorder()
    registry = ToolRegistry([tool])
    deadline_at = asyncio.get_running_loop().time() + DEADLINE_S
    menu = await registry.menu(["declared"], SCOPE, deadline_at)
    outcome = await registry.session(sink).call(menu, "declared", "doc", deadline_at)
    assert (outcome.status, list(outcome.passages), tool.runs) == ("empty", [], 1)
    end = tool_events(sink)[-1]
    assert (end["status"], end["chunks"], end["cached"]) == ("empty", [], False)


# -- F04-T02: records, the optional argument and the scope ---------------------------------------------------


async def test_records_become_passages_with_tool_ids_one_per_record_numbered_when_there_are_several() -> None:
    one = FakeTool("single", argument=None, values=(), records=[ToolRecord("Only.", "https://example.org/a")])
    two = FakeTool("pair", records=[ToolRecord("First."), ToolRecord("Second.", "https://example.org/b")])
    registry, sink = ToolRegistry([one, two]), Recorder()
    deadline_at = asyncio.get_running_loop().time() + DEADLINE_S
    menu = await registry.menu(["single", "pair"], SCOPE, deadline_at)
    session = registry.session(sink)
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
    menu = await registry.menu(["search"], SCOPE, deadline_at)
    outcome = await registry.session(sink).call(menu, "search", None, deadline_at)
    assert outcome.status == "ok" and tool.scopes == [SCOPE]
    refused = await registry.session(sink).call(menu, "search", "other", deadline_at)
    assert refused.status == "refused" and tool.runs == 1
