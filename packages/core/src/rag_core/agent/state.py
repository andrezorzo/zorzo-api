"""What the graph's steps pass to each other (LLD "6.3 Agent run").

Only `conversation` is stored by the checkpointer: every other key is an `UntrackedValue`, which lives for one
run (absent at the start of the next) and is never written to Postgres. A key another step adds follows the
same rule unless it is meant to persist.
"""

from typing import Annotated, Any, TypedDict
from uuid import UUID

from langgraph.channels.untracked_value import UntrackedValue

from rag_core.events import Claim, ContactOption, DegradedReason, Notice, Outcome
from rag_core.ports import Passage
from rag_core.services.route import RouteResult
from rag_core.services.verification import AnswerContract, CheckedClaim


class AgentState(TypedDict, total=False):
    question: Annotated[str, UntrackedValue]  # the normalized question
    route: Annotated[RouteResult, UntrackedValue]
    # What retrieval searches: the standalone question, or the reformulated query. Read by retrieval, `assess`
    # and `reformulate`, never by `answer` or `repair`, which read the route's standalone question.
    query: Annotated[str, UntrackedValue]
    # In rerank order, trimmed to the prompt's budget; cited by number.
    passages: Annotated[list[Passage], UntrackedValue]
    # A tool intent: set by `route`, so the first retrieval's edge goes to the tool step, which clears it (LLD
    # "6.3 Agent run", "Tool step").
    tools_due: Annotated[bool, UntrackedValue]
    # The tool step's passages, kept apart so a retrieval after `reformulate` keeps them ahead of its own.
    tool_passages: Annotated[list[Passage], UntrackedValue]
    # A `contact` intent: set by `route`, so its edge goes to the `contact` step.
    contact_due: Annotated[bool, UntrackedValue]
    # The options `done` carries: the domain's, seeded by `run_agent`; the `contact` step's tool's records
    # when its call ended `ok`.
    contact_reply: Annotated[list[ContactOption], UntrackedValue]
    skip_assess: Annotated[bool, UntrackedValue]  # the best passage scored past `ASSESS_SKIP_SCORE`
    # `assess` found the evidence weak and a rewrite is still allowed.
    reformulate: Annotated[bool, UntrackedValue]
    reformulated: Annotated[int, UntrackedValue]
    answer: Annotated[AnswerContract, UntrackedValue]
    claims: Annotated[list[CheckedClaim], UntrackedValue]
    repairs: Annotated[int, UntrackedValue]
    outcome: Annotated[Outcome, UntrackedValue]  # set when the run ends
    degraded: Annotated[DegradedReason, UntrackedValue]  # set when the run goes search-only
    # The standalone question's embedding, kept by a cache miss for the row it may store. The key says the
    # lookup ran and missed.
    query_vector: Annotated[list[float], UntrackedValue]
    # The run is a cache hit: `run_agent` sends its claims (`end_with_hit`).
    cached: Annotated[bool, UntrackedValue]
    # What the hit found, already held to the publish checks.
    hit_claims: Annotated[list[Claim], UntrackedValue]
    # The trace the hit's row came from (None when it had none); `run_agent` hands it to the stored trace.
    reused_from: Annotated[UUID | None, UntrackedValue]
    notice: Annotated[Notice, UntrackedValue]  # an edge question, sent in `done`
    # The session's conversation (`rag_core.services.conversation.Conversation` as plain types): stored.
    conversation: dict[str, Any]
