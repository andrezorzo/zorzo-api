"""Stream events (LLD "Stream events"): one Pydantic model per event, the source of the SSE contract.

Producers emit these models through the TraceSink; the SSE route writes each as `event: <kind>` and
`data: <payload JSON>`. `python -m rag_core.events` writes `contracts/sse-v1.schema.json` from them, and a
test fails when the committed file drifts.
"""

import functools
import json
import operator
import sys
from typing import Annotated, Any, ClassVar, Literal, cast
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, TypeAdapter, create_model

StageName = Literal[
    "guard",
    "route",
    "cache",
    "retrieve",
    "rerank",
    "tools",
    "assess",
    "reformulate",
    "answer",
    "verify",
    "repair",
    "finish",
]
# The guard layers of LLD "Security": L0 bot check, L1 rate limit, L2 input classifier, L3 untrusted-content
# marking, L4 prompt rules, L5 output checks, L6 verification.
GuardLayer = Literal["L0", "L1", "L2", "L3", "L4", "L5", "L6"]
BlockCategory = Literal["injection", "prompt_leak"]
DegradedReason = Literal["models_unavailable", "budget_exhausted", "quota_exhausted", "deadline"]
# The result of a request, named as the stored outcomes are (`questions_log.outcome`); `error` (a bug) is
# this stream's only (the stored trace keeps it as it is, LLD "4. Data").
Outcome = Literal["answered", "abstained", "declined", "blocked", "degraded", "error"]
# An edge question the front explains in a fixed line (LLD "6.3 Agent run", edge questions): a follow-up with
# no history, or a question in a language the domain doesn't declare.
Notice = Literal["no_context", "other_language"]
# A tool call's `start`, then one of its endings (LLD "6.5 Tools").
ToolEndStatus = Literal["ok", "empty", "unavailable", "refused"]
ToolStatus = Literal["start", ToolEndStatus]
# Outcomes whose stream sends no `usage`: a search-only run ends with its passages, a block with `done`.
NO_USAGE_OUTCOMES: frozenset[Outcome] = frozenset({"degraded", "blocked"})


class StreamEvent(BaseModel):
    """Base of every event; `kind` is the SSE event name."""

    model_config = ConfigDict(extra="forbid", frozen=True)
    kind: ClassVar[str]

    def payload(self) -> str:
        return self.model_dump_json()


class Stage(StreamEvent):
    kind = "stage"
    name: StageName
    status: Literal["start", "end"]
    ms: int | None = Field(description="Set on `end`, null on `start`")


class Guard(StreamEvent):
    kind = "guard"
    layer: GuardLayer
    label: str = Field(description="English, for the trace")
    action: Literal["pass", "block", "error"]


class Hit(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    id: int = Field(description="Chunk id, as in corpus.json of the same version")
    title: str
    score: float = Field(
        description="The rerank score of the level that answered, or the fused (RRF) score when no rerank "
        "level answered"
    )
    # Optional in the schema, so streams recorded before they existed stay valid; the API always sends them.
    similarity: float | None = Field(
        default=None,
        description="Cosine similarity between the question's vector and the passage's, when the vector "
        "side of the fusion matched the passage (at `SEARCH_MIN_SIMILARITY` or above, among the nearest); "
        "null when only the full-text search found it",
    )
    excerpt: str | None = Field(
        default=None,
        description="The start of the passage's stored text (Markdown marks included), whitespace runs as "
        "one space, at most `EXCERPT_CHARS` characters; a longer text is cut at its last space within "
        "`EXCERPT_CHARS` - 3 characters, or inside its first word when that alone is longer, and ends with "
        "`...` (three ASCII dots). The API always sends a string; null only in streams recorded before the "
        "field",
    )


class Retrieval(StreamEvent):
    kind = "retrieval"
    hits: list[Hit]
    corpus_version: int


class Tool(StreamEvent):
    kind = "tool"
    i: int = Field(description="The call's number in the request, from 0; a call's `start` and end share it")
    name: str | None = Field(
        description="The tool's name; null only on a refused call whose name is not a tool the registry holds"
    )
    argument: str | None = Field(
        description="The validated argument; null for a tool with no argument and on every refused call"
    )
    status: ToolStatus = Field(description="`start` when the call starts; one of the others when it ends")
    ms: int | None = Field(
        description="On the end: the call's time (0 when refused or memoized); null on `start`"
    )
    cached: bool | None = Field(
        description="On the end: the result was the request's memoized one, or a tool's own cache; null on "
        "`start`"
    )
    chunks: list[int] = Field(
        description="On the end: the chunk ids the call returned, in order; empty on `start` and when it "
        "returned none"
    )


class Model(StreamEvent):
    kind = "model"
    stage: str
    model: str
    provider: str
    # The usage and cost of the call this event names, as `usage` sums them. Optional in the schema, so
    # streams recorded before they existed stay valid; the API always sends them.
    tokens_in: int = 0
    tokens_out: int = 0
    cost_usd: float = 0.0
    fallback_reason: str | None = Field(
        default=None,
        description="Why an earlier entry of the stage's chain didn't answer: `cooling_down`, "
        "`rate_limited`, `timeout` or `failed`; null when the first entry tried answered",
    )


class Token(StreamEvent):
    kind = "token"
    text: str


class ToolSource(BaseModel):
    """A passage a claim cites that isn't a chunk: what a tool returned (LLD "6.5 Tools")."""

    model_config = ConfigDict(extra="forbid", frozen=True)
    id: str = Field(
        description="The passage's id: `tool:<name>:<argument>` (the argument empty for a call with none), "
        "plus `:<n>` from 1 when one call returned several such passages"
    )
    tool: str = Field(description="The registry's name of the tool that returned it")
    argument: str | None = Field(description="The call's validated argument; null for a call with none")
    url: str | None = Field(
        description="The link the passage stands for, from the tool's own data, never model text; null when "
        "it has none"
    )


class Claim(StreamEvent):
    kind = "claim"
    i: int
    text: str
    sources: list[int] = Field(
        description="Chunk ids; empty for the `gap` sentence and for a claim that cites only tool passages"
    )
    tool_sources: list[ToolSource] = Field(
        default_factory=list,
        description="The passages the claim cites that aren't chunks, in citation order, each once; empty "
        "for most claims and for the `gap` sentence",
    )
    verdict: Literal["supported", "partial", "unsupported", "gap"] = Field(
        description="`gap`: the sentence naming the part of the question the sources don't cover"
    )


class Usage(StreamEvent):
    kind = "usage"
    tokens_in: int
    tokens_out: int
    cost_usd: float
    latency_ms: int


class Blocked(StreamEvent):
    kind = "blocked"
    layer: GuardLayer
    category: BlockCategory
    message: str = Field(description="English, for the trace; the front words it from `layer` and `category`")


class Degraded(StreamEvent):
    kind = "degraded"
    mode: Literal["search_only"]
    reason: DegradedReason


class Error(StreamEvent):
    kind = "error"
    code: str
    message: str


class ContactOption(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    label: str
    url: str


class Done(StreamEvent):
    kind = "done"
    trace_id: UUID
    outcome: Outcome
    cached: bool
    suggestion: str | None = Field(
        default=None, description="Id of the closest example question, on an abstention or decline"
    )
    contact: list[ContactOption] | None = Field(
        default=None, description="The domain's contact options, in their order"
    )
    notice: Notice | None = Field(
        default=None,
        description="An edge question the front explains in a fixed line: `no_context` (a follow-up with no "
        "earlier turn), `other_language` (answered in the domain's first language); null otherwise",
    )

    @property
    def stored_outcome(self) -> str:
        """The outcome the stored trace and the questions log keep: `cached` when the answer came from the
        cache (LLD "Stream events")."""
        return "cached" if self.cached else self.outcome


EVENTS: tuple[type[StreamEvent], ...] = (
    Stage,
    Guard,
    Retrieval,
    Tool,
    Model,
    Token,
    Claim,
    Usage,
    Blocked,
    Degraded,
    Error,
    Done,
)

ORDERING = (
    "SSE frames `event: <name>` and `data: <JSON>`; `: ping` comments keep the connection alive. "
    "Ordering: `done` is always last, sent exactly once unless the connection drops; `blocked` and `error` "
    "are followed only by `done` (an output check's `blocked` may come after `token`s); `degraded` is "
    "followed only by its `retrieval` hits, then `done`; every "
    "`token` comes before the first `claim`; a `tool` end (any status but `start`) follows the `start` "
    "with its `i`, at most one end per call (a `start` with no end is a call the deadline cut), and every "
    "`tool` event comes before the first `token` and `claim`; a cached answer sends `stage`, the cached "
    "`claim` events, `usage` and `done {cached: true}`, with no `token` and no `model` event besides "
    "`route`'s. v1 freezes at launch."
)


def sse_schema() -> dict[str, Any]:
    """The JSON Schema of one stream event as `{event, data}`."""
    wrappers: list[Any] = [
        create_model(
            f"{cls.__name__}Event",
            __config__=ConfigDict(extra="forbid"),
            event=(cast(Any, Literal[cls.kind]), ...),
            data=(cls, ...),
        )
        for cls in EVENTS
    ]
    union: Any = Annotated[functools.reduce(operator.or_, wrappers), Field(discriminator="event")]
    schema: dict[str, Any] = TypeAdapter[Any](union).json_schema()
    return {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "$id": "https://zorzo.dev.br/contracts/sse-v1.schema.json",
        "title": "zorzo.dev.br stream events, v1",
        "description": ORDERING,
        **schema,
    }


if __name__ == "__main__":
    sys.stdout.write(json.dumps(sse_schema(), indent=2, ensure_ascii=False) + "\n")
