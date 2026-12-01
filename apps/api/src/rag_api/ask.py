"""`POST /api/v1/ask` (LLD "HTTP routes"): checks run before the stream opens, then the stream events."""

import asyncio
from collections.abc import AsyncIterator, Sequence
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import UUID

import structlog
from fastapi import APIRouter, Request
from pydantic import UUID4, BaseModel, Field
from rag_core.agent.context import AgentContext, AgentServices, answer_language
from rag_core.agent.graph import RunResult, load_conversation, remember_degraded_turn, run_agent
from rag_core.errors import ApiError, ErrorCode
from rag_core.events import Claim, Done, StreamEvent
from rag_core.ports import StoredTrace, StoreUnavailableError, TraceFacts, TraceSink
from rag_core.services import corpus as corpus_service
from rag_core.services.client_ip import VIEWER_HEADER
from rag_core.services.conversation import Conversation
from rag_core.services.gate import Asker
from rag_core.services.redact import Redactor
from rag_core.services.search_only import run_degraded
from rag_core.services.stream import end_with_error
from rag_core.services.trace import FanOutSink, TraceRecorder
from sse_starlette import EventSourceResponse, ServerSentEvent

log = structlog.get_logger()
router = APIRouter()

TURNSTILE_TOKEN_MAX_CHARS = 2048  # Cloudflare's maximum token length
DEGRADED_TURN_WRITE_S = 3.0  # the background write of a degraded turn's checkpoint, after the ending


class AskRequest(BaseModel):
    q: str  # bounded by the body cap; max_question_chars applies after trimming
    session: UUID4  # random, as the front's crypto.randomUUID(): a nil or time-based id could be shared
    turnstile: str = Field(min_length=1, max_length=TURNSTILE_TOKEN_MAX_CHARS)


class QueueSink:
    """Feeds the stream: `record` never blocks."""

    def __init__(self) -> None:
        self.queue: asyncio.Queue[StreamEvent] = asyncio.Queue()

    def record(self, event: StreamEvent) -> None:
        self.queue.put_nowait(event)


def _agent_context(
    state: Any, sink: TraceSink, corpus_version: int, deadline_at: float, trace_id: UUID
) -> AgentContext:
    """The graph's services and this request's limits, from what the app wired at startup."""
    services = AgentServices(
        gateway=state.gateway,
        embedder=state.embedder,
        store=state.vector_store,
        rerankers=state.rerankers,
        limits=state.limits,
        prompts=state.prompts,
        intents=state.intents,
        languages=tuple(state.domain.languages),
        classifier=state.classifier,
        defenses=state.defenses,
        suggestions=state.suggestions,
        cache=state.answer_cache,
        canary=state.canary_watch,
        redactor=state.redactor,
        contact=state.domain.contact,
        link_hosts=state.domain.link_hosts,
    )
    return services.context(sink, corpus_version, deadline_at, trace_id, now=state.clock())


async def _load(state: Any, session: UUID, deadline_at: float) -> Conversation | None:
    """The session's live conversation in a degraded mode (LLD "6.9 Answer cache"); None when it can't be
    read: that counts as a follow-up (search-only, never a hit served without its context) and nothing is
    written to it."""
    try:
        async with asyncio.timeout_at(deadline_at):
            return await load_conversation(state.agent, session, state.clock(), state.limits)
    except Exception as exc:
        log.warning("conversation_load_failed", error=type(exc).__name__)
        return None


async def _remember_degraded(
    state: Any, session: UUID, conversation: Conversation, question: str, hit: Sequence[Claim] | None
) -> None:
    """Best effort, after the ending was sent: a failure or a timeout is logged with the error type only and
    never changes what the visitor got."""
    try:
        async with asyncio.timeout(DEGRADED_TURN_WRITE_S):
            await remember_degraded_turn(
                state.agent,
                session,
                conversation,
                question,
                hit,
                now=state.clock(),
                limits=state.limits,
                redact=state.redactor.text,
            )
    except Exception as exc:
        log.warning("conversation_write_failed", error=type(exc).__name__)


def _redacted_trace(
    redactor: Redactor, sink: FanOutSink, recorder: TraceRecorder, facts: TraceFacts
) -> StoredTrace | None:
    """The request's trace, redacted; CPU-bound (phone numbers, patterns), so it runs off the event loop.

    The question is redacted once, here; the sinks (LangSmith) and the recorder take it as it is."""
    facts = replace(facts, question=redactor.text(facts.question))
    sink.finish(facts)  # a sink that fails is logged and skipped
    return recorder.build(facts, redactor)


async def _store_trace(state: Any, sink: FanOutSink, recorder: TraceRecorder, facts: TraceFacts) -> None:
    """After `done`, in the background: the stored trace and LangSmith's run tree. A failure is logged, never
    raised: the visitor already has the answer."""
    try:
        trace = await asyncio.to_thread(_redacted_trace, state.redactor, sink, recorder, facts)
        if trace is not None:
            await state.trace_store.write(trace)
    except Exception as exc:
        log.error("trace_write_failed", error=type(exc).__name__)  # by type: its text may quote SQL


def _answer_language(state: Any, result: RunResult | None) -> str | None:
    """The stored trace's `lang`: the language the run answers in, which is the route's normalized to a code
    the domain declares (the route's text is free, and an injected question can put anything there). None
    when `route` didn't answer."""
    if result is None or result.language is None:
        return None
    return answer_language(result.language, tuple(state.domain.languages))


@router.post("/api/v1/ask")
async def ask(body: AskRequest, request: Request) -> EventSourceResponse:
    state = request.app.state
    started_at = datetime.now(UTC)
    peer = request.client.host if request.client else None
    asker = Asker(body.session, request.headers.get(VIEWER_HEADER), peer)
    # One deadline for the whole request: the gate, the corpus check and the stream share it.
    loop = asyncio.get_running_loop()
    deadline_at = loop.time() + state.limits.request_deadline
    trace_id: str = request.state.trace_id  # as the log context binds it
    trace_uuid = UUID(trace_id)
    question = await state.gate.check(body.q, body.turnstile, asker, deadline_at, trace_uuid)
    if deadline_at - loop.time() <= 0:  # the gate finished on the deadline: nothing left for the answer
        log.warning("deadline_exceeded", stage="after_gate")
        raise ApiError(ErrorCode.UNAVAILABLE)
    # Whether the models can answer now (LLD "6.2 Daily budget", "6.6 Circuit breaker", "6.8 Free quota").
    try:
        async with asyncio.timeout_at(deadline_at):
            reason = await state.gateway.mode()
    except StoreUnavailableError as exc:
        log.error("mode_check_failed", error=type(exc).__name__)
        raise ApiError(ErrorCode.UNAVAILABLE) from exc
    except TimeoutError as exc:
        log.warning("deadline_exceeded", stage="mode")
        raise ApiError(ErrorCode.UNAVAILABLE) from exc
    # In a degraded mode the question makes no model call: the rerank chain is the local level only.
    rerankers = state.rerankers if reason is None else state.local_rerankers
    left = deadline_at - loop.time()
    if left <= 0:
        log.warning("deadline_exceeded", stage="mode")
        raise ApiError(ErrorCode.UNAVAILABLE)
    corpus = await corpus_service.servable(state.vector_store, state.embedder.tag, left)
    stream = QueueSink()
    recorder = TraceRecorder(started_at)
    # In order: the visitor's stream, the stored trace, LangSmith (a no-op without a key), the tests' extras.
    langsmith = state.tracer.sink(trace_uuid, started_at, state.redactor)
    sink = FanOutSink([stream, recorder, langsmith, *state.trace_sinks])

    async def run() -> None:
        # The stream outlives the middleware's log context, so the trace id is bound again here.
        with structlog.contextvars.bound_contextvars(trace_id=trace_id):
            result: RunResult | None = None
            cancelled = False
            degraded_turn: tuple[Conversation, list[Claim] | None] | None = None
            try:
                try:
                    if reason is not None:  # a degraded mode: the cache or search-only, with no model call
                        conversation = await _load(state, body.session, deadline_at)
                        hit = await run_degraded(
                            question,
                            corpus,
                            trace_uuid,
                            cache=state.answer_cache,
                            detector=state.language_detector,
                            first_question=conversation is not None and not conversation.turns,
                            sink=sink,
                            embedder=state.embedder,
                            store=state.vector_store,
                            rerankers=rerankers,
                            limits=state.limits,
                            reason=reason,
                            deadline_at=deadline_at,
                            link_hosts=state.domain.link_hosts,
                            canary=state.canary_watch,
                            contact=state.domain.contact,
                            languages=tuple(state.domain.languages),
                        )
                        if conversation is not None:  # unreadable: the turns are unknown, nothing is written
                            degraded_turn = (conversation, hit)  # written after the trace, in the background
                    else:
                        context = _agent_context(state, sink, corpus.version, deadline_at, trace_uuid)
                        result = await run_agent(
                            question, body.session, trace_uuid, agent=state.agent, context=context
                        )
                except asyncio.CancelledError:
                    # The visitor left or the server stopped: no `done`, so no `public_traces` row.
                    cancelled = True
                    raise
                except Exception:
                    # Whatever escaped the service, the visitor's stream still ends with `done`.
                    log.exception("stream_failed")
                    # Every sink, so a stored trace ends too.
                    end_with_error(sink, trace_uuid, state.domain.contact)
            finally:
                # However the run ended (a visitor who left included), LangSmith's root run is ended. A
                # task of the app's own, so a visitor who leaves doesn't cancel it and shutdown drains it;
                # spawned with no `await` since `done` was sent, so nothing can cancel the run before it.
                facts = TraceFacts(
                    trace_id=trace_uuid,
                    question=question,
                    intent=result.intent if result else None,
                    lang=_answer_language(state, result),
                    public_ok=result.public_ok if result else None,
                    corpus_version=corpus.version,
                    model_config_version=state.model_config_version,
                    retention=timedelta(seconds=state.limits.retention_public_traces),
                    cancelled=cancelled,
                )
                write = state.trace_writes.spawn(_store_trace(state, sink, recorder, facts))
                if degraded_turn is not None:  # after the trace: the visitor leaving never cancels it
                    state.trace_writes.spawn(
                        _remember_degraded(state, body.session, degraded_turn[0], question, degraded_turn[1])
                    )
            # The stream closes once the trace exists (the trace `done` names is there when the visitor
            # follows it); never while events are still being sent. Shielded: a visitor who leaves now
            # doesn't cancel the write. Not reached when the run was cancelled.
            await asyncio.shield(write)

    async def events() -> AsyncIterator[ServerSentEvent]:
        task = asyncio.create_task(run())
        try:
            while True:
                event = await stream.queue.get()
                yield ServerSentEvent(event=event.kind, data=event.payload())
                if isinstance(event, Done):
                    break
            await task
        finally:
            task.cancel()  # the visitor left: stop the work

    return EventSourceResponse(
        events(),
        ping=state.limits.ping_interval,
        ping_message_factory=lambda: ServerSentEvent(comment="ping"),
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
