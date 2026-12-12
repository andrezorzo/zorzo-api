"""The tool step's loop (LLD "6.3 Agent run", "Tool step"): each turn asks the model which tools to call, the
registry runs them, and their passages join the set `assess`, `answer` and `verify` read."""

import asyncio
import copy
import functools
from collections.abc import Awaitable, Callable, Sequence
from dataclasses import dataclass
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict

from rag_core.limits import Limits
from rag_core.ports import Passage, SearchHit
from rag_core.services.prompts import fit_passages, passages_text, tool_messages
from rag_core.tools import CallOutcome, Menu, ToolSession

# Why the step ended, for its log line.
Ending = Literal[
    "no_tools", "done", "max_tool_calls", "max_model_calls", "refused", "no_new_passage", "model", "deadline"
]
Ask = Callable[[list[dict[str, str]], type[BaseModel], float], Awaitable[BaseModel | None]]
# The tool calls' schemas kept, one per menu (its tools and their values): a version's menus are few, and an
# ingest that changes the values adds one.
TOOL_SCHEMAS_KEPT = 64


class ToolCallRequest(BaseModel):
    """One call a turn asks for, read loosely: any name, any argument; the registry refuses what isn't the
    turn's (`tool_calls_schema` narrows what the provider is asked for)."""

    model_config = ConfigDict(extra="forbid", frozen=True)
    tool: str
    argument: str | None


class ToolCalls(BaseModel):
    """A turn's calls; none is the `done` choice."""

    model_config = ConfigDict(extra="forbid", frozen=True)
    calls: list[ToolCallRequest]


@dataclass(frozen=True)
class ToolStep:
    passages: list[Passage]  # the tools' passages, in call order, one copy per id
    calls: list[CallOutcome]
    ended: Ending


def tool_calls_schema(menu: Menu) -> type[ToolCalls]:
    """`ToolCalls` whose JSON Schema names only the menu's tools and their argument values (one flat union);
    its validation stays loose, so a call outside them reaches the registry and is refused there. Built once
    per menu."""
    values = dict.fromkeys(c.value for item in menu.items.values() for c in item.choices)
    return _tool_calls_schema(tuple(menu.items), tuple(values))


@functools.lru_cache(maxsize=TOOL_SCHEMAS_KEPT)
def _tool_calls_schema(names: tuple[str, ...], values: tuple[str, ...]) -> type[ToolCalls]:
    argument: dict[str, Any] = {"type": "null"}
    if values:
        argument = {"anyOf": [{"type": "string", "enum": list(values)}, {"type": "null"}]}
    item = {
        "type": "object",
        "properties": {"tool": {"type": "string", "enum": list(names)}, "argument": argument},
        "required": ["tool", "argument"],
        "additionalProperties": False,
    }

    def narrow(schema: dict[str, Any]) -> None:
        schema["properties"]["calls"]["items"] = copy.deepcopy(item)  # the class is shared: never its dict

    config = ConfigDict(extra="forbid", frozen=True, json_schema_extra=narrow)
    return type("ToolCalls", (ToolCalls,), {"model_config": config, "__module__": __name__})


def tools_text(menu: Menu) -> str:
    """The `$tools` slot: each tool's name and description, and its argument values with their labels."""
    lines: list[str] = []
    for name, item in menu.items.items():
        lines.append(f"- `{name}`: {item.tool.description}")
        if item.tool.argument is None:
            lines.append("  No argument (null).")
            continue
        optional = ", optional (or null)" if item.tool.argument_optional else ""
        lines.append(f"  Argument `{item.tool.argument}`{optional}, one of:")
        lines += [f"  - `{c.value}`: {c.label}" for c in item.choices]
    return "\n".join(lines)


def merge_passages(
    tool_passages: Sequence[Passage], retrieved: Sequence[SearchHit], max_tokens: int
) -> list[Passage]:
    """The tools' passages ahead of the retrieved ones, one copy per id, fitted to `max_tokens` (the last
    whole passages give way)."""
    return fit_passages(_unique([*tool_passages, *retrieved]), max_tokens)


def _unique(hits: Sequence[Passage]) -> list[Passage]:
    """The passages in order, the first of each id only (a chunk id or a tool passage id)."""
    seen: set[int | str] = set()
    kept: list[Passage] = []
    for hit in hits:
        if hit.id not in seen:
            seen.add(hit.id)
            kept.append(hit)
    return kept


async def run_tool_step(
    question: str,
    retrieved: Sequence[SearchHit],
    *,
    template: str,
    menu: Menu,
    session: ToolSession,
    ask: Ask,
    limits: Limits,
    deadline_at: float,
) -> ToolStep:
    """The loop, under `deadline_at`; it never raises but for a cancellation, and what it ends with is the
    tools' passages so far."""
    found: list[Passage] = []
    calls: list[CallOutcome] = []

    async def turns() -> Ending:
        nonlocal found
        schema = tool_calls_schema(menu)
        tools = tools_text(menu)
        for _ in range(limits.max_loop_model_calls):
            merged = merge_passages(found, retrieved, limits.context_max_tokens)
            made = [{"tool": c.name, "argument": c.argument, "status": c.status} for c in calls]
            prompt = tool_messages(template, question, made, tools=tools, passages=passages_text(merged))
            reply = await ask(prompt, schema, deadline_at)
            if reply is None:
                return "model"
            requested = reply.calls if isinstance(reply, ToolCalls) else []
            if not requested:
                return "done"
            # The calls past `max_tool_calls` are dropped, not refused.
            for request in requested[: limits.max_tool_calls - len(calls)]:
                before = {hit.id for hit in merged}
                outcome = await session.call(menu, request.tool, request.argument, deadline_at)
                calls.append(outcome)
                if outcome.status == "refused":
                    return "refused"
                found = _unique([*found, *outcome.passages])
                merged = merge_passages(found, retrieved, limits.context_max_tokens)
                if {hit.id for hit in merged} == before:
                    return "no_new_passage"
            if len(calls) >= limits.max_tool_calls:
                return "max_tool_calls"
        return "max_model_calls"

    if not menu:
        return ToolStep(found, calls, "no_tools")
    try:
        async with asyncio.timeout_at(deadline_at):
            ended = await turns()
    except TimeoutError:
        ended = "deadline"
    return ToolStep(found, calls, ended)
