"""A fake tool for the registry, the eval runner and the fault tests: it returns the passages and records it
is given, counts its runs and keeps the scopes it was run with."""

from dataclasses import dataclass, field

from rag_core.ports import SearchHit
from rag_core.tools import Choice, ToolRecord, ToolResult, ToolScope

TIMEOUT_S = 1.0  # the default timeout of one attempt


@dataclass
class FakeTool:
    """A tool with one value, `doc`, returning the given passages and counting its runs."""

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
