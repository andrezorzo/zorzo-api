"""What the app wires from its parts: the domain's tool registry, built the same way at startup and by the
tests' app builder (which passes the test limits)."""

from collections.abc import Mapping, Sequence

from rag_core.domain import DomainConfig, Intent, build_registry, tool_ports
from rag_core.limits import Limits
from rag_core.ports import Embedder, Reranker, VectorStore
from rag_core.tools import ToolRegistry


def wire_tools(
    name: str,
    domain: DomainConfig,
    intents: Mapping[str, Intent],
    store: VectorStore,
    embedder: Embedder,
    local_rerankers: Sequence[Reranker],
    limits: Limits,
) -> ToolRegistry:
    """The registry of the domain `name`'s tools, read through the store, the embedder and the local rerank
    levels, and checked against the intents' tools (an intent naming a tool it lacks stops the app)."""
    return build_registry(name, intents, tool_ports(domain, store, embedder, local_rerankers, limits))
