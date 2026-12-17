"""The conversation of a session (LLD "6.3 Agent run", conversation): what is kept of earlier turns, and what
`route` reads of it. No I/O: the graph's checkpointer stores it as plain types.

A turn is the standalone question and the text of the claims published for it. The last `HISTORY_TURNS`
turns are kept whole; older ones leave only their standalone question, in `earlier`, the oldest dropped first
past `HISTORY_SUMMARY_TOKENS`. `route` reads them as JSON within `HISTORY_MAX_TOKENS`.
"""

import json
from collections.abc import Callable, Sequence
from typing import Protocol

from pydantic import BaseModel, ConfigDict

from rag_core.limits import Limits
from rag_core.services.gateway import estimate_tokens
from rag_core.services.verification import HasText

# The verdicts whose text a remembered turn keeps: what the visitor was shown as checked.
REMEMBERED_VERDICTS = frozenset({"supported", "partial"})


class Turn(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    question: str  # the standalone question, redacted
    claims: list[str] = []  # the published claims' text (`supported`, `partial`), redacted


class Conversation(BaseModel):
    """The only value of the graph's state that is stored; `model_dump()` gives it as plain types."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    turns: list[Turn] = []  # oldest first, at most `HISTORY_TURNS`
    earlier: list[str] = []  # the standalone questions of older turns, oldest first
    updated_at: float = 0.0  # when the last turn began, in seconds since the epoch (UTC)


class _Shown(HasText, Protocol):
    @property
    def verdict(self) -> str: ...


def remembered_text(claims: Sequence[_Shown], redact: Callable[[str], str]) -> list[str]:
    """The text of the claims a turn remembers, redacted: one rule for a fresh answer, a cache hit and a
    degraded hit."""
    return [redact(c.text) for c in claims if c.verdict in REMEMBERED_VERDICTS]


def _size(text: str) -> int:
    return estimate_tokens(len(text))


def _tokens(texts: Sequence[str]) -> int:
    return sum(map(_size, texts))


def _fitting(sizes: Sequence[int], budget: int) -> int:
    """How many of the last items fit within `budget` tokens, given each item's size: the first go first."""
    used = 0
    for kept, size in enumerate(reversed(sizes)):
        used += size
        if used > budget:
            return kept
    return len(sizes)


def _last(items: Sequence[str], budget: int) -> list[str]:
    """The last texts of `items` within `budget` tokens."""
    return list(items[len(items) - _fitting([_size(item) for item in items], budget) :])


def live(conversation: Conversation, now: float, ttl: float) -> Conversation:
    """The conversation, or an empty one when its last turn is older than `ttl` seconds."""
    return conversation if now - conversation.updated_at <= ttl else Conversation()


def begin_turn(conversation: Conversation, question: str, now: float, limits: Limits) -> Conversation:
    """The conversation with a new turn for `question`: turns past `HISTORY_TURNS` join the summary."""
    turns = [*conversation.turns, Turn(question=question)]
    cut = max(0, len(turns) - limits.history_turns)
    earlier = _last(
        [*conversation.earlier, *(turn.question for turn in turns[:cut])], limits.history_summary_tokens
    )
    return Conversation(turns=turns[cut:], earlier=earlier, updated_at=now)


def with_claims(conversation: Conversation, claims: Sequence[str]) -> Conversation:
    """The conversation with the claims published for its last turn."""
    if not conversation.turns:
        return conversation
    last = conversation.turns[-1].model_copy(update={"claims": list(claims)})
    return conversation.model_copy(update={"turns": [*conversation.turns[:-1], last]})


def route_input(question: str, conversation: Conversation, limits: Limits) -> str:
    """`route`'s user message: the question and the history as JSON strings, which keep them data. Over
    `HISTORY_MAX_TOKENS` the summary goes first, then the oldest turn, then the last turn's claims from the
    end; the last turn's question always stays."""
    budget = limits.history_max_tokens
    turns = [(turn.question, turn.claims) for turn in conversation.turns]
    sizes = [_tokens([q, *claims]) for q, claims in turns]
    earlier = _last(conversation.earlier, budget - sum(sizes))
    # Once the summary is gone; within the budget already otherwise, so these keep everything.
    turns = turns[len(turns) - max(1, _fitting(sizes, budget)) :]
    if turns:
        last_question, claims = turns[-1]
        kept = _fitting([_size(c) for c in reversed(claims)], budget - _size(last_question))
        turns[-1] = (last_question, claims[:kept])
    history = [{"question": q, "answer": " ".join(claims)} for q, claims in turns]
    return json.dumps({"question": question, "history": history, "earlier": earlier}, ensure_ascii=False)
