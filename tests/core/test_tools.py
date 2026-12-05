"""F04-T01 (unit): the tool registry's refusal of a registered tool the intent doesn't declare, the `empty`
result, and the core naming no tool."""

import asyncio
from dataclasses import dataclass, field

from rag_core.domain import load_domain, load_intents
from rag_core.events import Tool as ToolEvent
from rag_core.ports import SearchHit
from rag_core.tools import Choice, ToolRegistry, ToolResult

from tests.conftest import named_in_core
from tests.core.test_graph import Recorder

TIMEOUT_S = 1.0
DEADLINE_S = 5.0
VERSION = 1


@dataclass
class FakeTool:
    """A tool with one value, `doc`, returning the given passages and counting its runs."""

    name: str
    passages: list[SearchHit] = field(default_factory=list)
    description: str = "A fake tool."
    argument: str | None = "key"
    timeout: float = TIMEOUT_S
    runs: int = 0
    values: tuple[Choice, ...] = (Choice("doc", "A document"),)

    async def choices(self, corpus_version: int) -> list[Choice]:
        return list(self.values)

    async def run(self, argument: str | None, corpus_version: int) -> ToolResult:
        self.runs += 1
        return ToolResult(self.passages)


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
    tool = FakeTool("declared", values=())
    registry, sink = ToolRegistry([tool]), Recorder()
    deadline_at = asyncio.get_running_loop().time() + DEADLINE_S
    menu = await registry.menu(["declared"], VERSION, deadline_at)
    outcome = await registry.session(sink).call(menu, "declared", None, deadline_at)
    assert outcome.status == "refused" and tool.runs == 0


async def test_a_tool_with_no_values_this_version_is_left_out_of_the_menu() -> None:
    registry = ToolRegistry([FakeTool("declared", values=()), FakeTool("other")])
    menu = await registry.menu(["declared", "other"], VERSION, asyncio.get_running_loop().time() + DEADLINE_S)
    assert set(menu.items) == {"other"}


async def test_a_call_that_returns_no_passage_ends_empty() -> None:
    tool, sink = FakeTool("declared"), Recorder()
    registry = ToolRegistry([tool])
    deadline_at = asyncio.get_running_loop().time() + DEADLINE_S
    menu = await registry.menu(["declared"], VERSION, deadline_at)
    outcome = await registry.session(sink).call(menu, "declared", "doc", deadline_at)
    assert (outcome.status, list(outcome.passages), tool.runs) == ("empty", [], 1)
    end = tool_events(sink)[-1]
    assert (end["status"], end["chunks"], end["cached"]) == ("empty", [], False)
