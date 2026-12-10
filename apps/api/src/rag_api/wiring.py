"""What the app wires from its state: the domain's tool registry, built the same way by `create_app` and by
the tests' app builder (which passes the test limits)."""

from typing import Any

from rag_core.domain import build_registry, tool_ports
from rag_core.limits import Limits
from rag_core.tools import ToolRegistry


def wire_tools(state: Any, domain: str, limits: Limits) -> ToolRegistry:
    """The registry of `domain`'s tools, read through the app state's store, embedder and local rerankers, and
    checked against the intents' tools (an intent naming a tool it lacks stops the app)."""
    return build_registry(
        domain,
        state.intents,
        tool_ports(state.domain, state.vector_store, state.embedder, state.local_rerankers, limits),
    )
