"""F01-T07: only `conversation` is stored by the checkpointer; every other key of the graph's state lives
for one run (LLD "6.3 Agent run", conversation)."""

from typing import Annotated, get_args, get_origin, get_type_hints

from langgraph.channels.untracked_value import UntrackedValue
from rag_core.agent.state import AgentState

STORED = {"conversation"}


def test_every_key_but_the_conversation_is_untracked() -> None:
    hints = get_type_hints(AgentState, include_extras=True)
    assert hints.keys() >= STORED
    for key, hint in hints.items():
        untracked = get_origin(hint) is Annotated and UntrackedValue in get_args(hint)[1:]
        assert untracked == (key not in STORED), key
