"""F01-T06 AC2: reaching LangGraph's recursion backstop is a bug; the run abstains and logs it. F01-T07: the
session's thread is written once at the run's end, even when the deadline cuts it; a failed write is an
`error` unless an ending was already sent."""

import asyncio
from typing import Any
from uuid import UUID, uuid4

from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.runtime import Runtime
from rag_core.agent import memory
from rag_core.agent.context import AgentContext
from rag_core.agent.graph import Agent, run_agent
from rag_core.agent.state import AgentState
from rag_core.events import Claim
from structlog.testing import capture_logs

from tests.fakes.agent import FixedLanguage, Recorder, agent_context


def looping() -> Agent:
    async def again(state: AgentState) -> dict[str, Any]:
        return {"reformulated": state.get("reformulated", 0) + 1}

    graph = StateGraph(AgentState, context_schema=AgentContext)
    graph.add_node("again", again)
    graph.add_edge(START, "again")
    graph.add_edge("again", "again")
    agent: Agent = graph.compile(checkpointer=memory.in_memory())
    return agent


TURN = {"turns": [{"question": "Who is he?", "claims": []}], "earlier": [], "updated_at": 1.0}
DEADLINE_S = 0.2  # a run's deadline in these tests
STALL_S = 10  # a step far past it


class FailingSaver(InMemorySaver):
    """A saver whose writes fail, like a checkpoint table that can't be reached at the run's end."""

    async def aput(self, *args: Any, **kwargs: Any) -> Any:
        raise OSError("checkpoint write failed")


def run_context(sink: Recorder, deadline_s: float = STALL_S) -> AgentContext:
    return agent_context(
        sink=sink,
        languages=["en"],
        language_names={"en": "English"},
        deadline_at=asyncio.get_running_loop().time() + deadline_s,
        detector=FixedLanguage(None),
    )


def one_step(step: Any, saver: BaseCheckpointSaver[Any], then: Any = None) -> Agent:
    """A graph of `step`, and of `then` after it when given."""
    graph = StateGraph(AgentState, context_schema=AgentContext)
    graph.add_node("step", step)
    graph.add_edge(START, "step")
    if then is None:
        graph.add_edge("step", END)
    else:
        graph.add_node("then", then)
        graph.add_edge("step", "then")
        graph.add_edge("then", END)
    agent: Agent = graph.compile(checkpointer=saver)
    return agent


async def stored_conversation(agent: Agent, session: UUID) -> Any:
    snapshot = await agent.aget_state({"configurable": {"thread_id": str(session)}})
    return snapshot.values.get("conversation")


async def test_the_recursion_backstop_abstains_and_logs() -> None:
    sink = Recorder()
    with capture_logs() as logs:
        result = await run_agent("q", uuid4(), uuid4(), agent=looping(), context=run_context(sink))
    assert result.outcome == "abstained"
    assert [e.kind for e in sink.events] == ["usage", "done"]
    assert sink.events[-1].model_dump()["outcome"] == "abstained"
    assert {"event": "recursion_limit", "log_level": "error"}.items() <= logs[0].items()


async def test_a_run_cut_by_the_deadline_keeps_its_turn() -> None:
    async def begin(state: AgentState) -> dict[str, Any]:
        return {"conversation": TURN}

    async def stall(state: AgentState) -> dict[str, Any]:
        await asyncio.sleep(STALL_S)
        return {}

    sink, session = Recorder(), uuid4()
    agent = one_step(begin, InMemorySaver(), then=stall)
    result = await run_agent("q", session, uuid4(), agent=agent, context=run_context(sink, DEADLINE_S))
    assert result.outcome == "error"  # nothing found in time
    assert await stored_conversation(agent, session) == TURN


async def test_a_failed_checkpoint_write_with_no_ending_sent_is_an_error() -> None:
    async def abstain(state: AgentState) -> dict[str, Any]:
        return {"outcome": "abstained", "conversation": TURN}

    sink = Recorder()
    agent = one_step(abstain, FailingSaver())
    with capture_logs() as logs:
        result = await run_agent("q", uuid4(), uuid4(), agent=agent, context=run_context(sink))
    assert any(log["event"] == "agent_failed" for log in logs)
    assert result.outcome == "error"
    assert [e.kind for e in sink.events] == ["error", "done"]
    assert sink.events[-1].model_dump()["outcome"] == "error"


async def test_a_failed_checkpoint_write_after_the_claims_keeps_their_ending() -> None:
    async def publish(state: AgentState, runtime: Runtime[AgentContext]) -> dict[str, Any]:
        ctx = runtime.context
        ctx.settled = "answered"
        ctx.sink.record(Claim(i=0, text="He builds RAG systems.", sources=[1], verdict="supported"))
        return {"outcome": "answered", "conversation": TURN}

    sink = Recorder()
    agent = one_step(publish, FailingSaver())
    with capture_logs() as logs:
        result = await run_agent("q", uuid4(), uuid4(), agent=agent, context=run_context(sink))
    assert any(log["event"] == "agent_failed" for log in logs)
    assert result.outcome == "answered"
    assert [e.kind for e in sink.events] == ["claim", "usage", "done"]
    assert sink.events[-1].model_dump()["outcome"] == "answered"
