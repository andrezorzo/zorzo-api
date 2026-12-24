"""What the graph's steps use (LangGraph `Runtime` context): the services, the request's limits, and what
the request has spent so far."""

import asyncio
import time
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from uuid import UUID

from pydantic import BaseModel

from rag_core.domain import Intent, Prompts
from rag_core.events import ContactOption, DegradedReason, Model, Outcome, StageName
from rag_core.limits import Limits
from rag_core.models_config import StageName as ModelStage
from rag_core.ports import (
    DefenseLog,
    Embedder,
    InjectionClassifier,
    LanguageDetector,
    Reranker,
    SearchHit,
    TraceSink,
    VectorStore,
)
from rag_core.services.answer_cache import AnswerCaching
from rag_core.services.gateway import Completion, ModelGateway, ModelsUnavailableError, RequestSpend
from rag_core.services.guard import CanaryWatch
from rag_core.services.question_words import QuestionWords
from rag_core.services.redact import Redactor
from rag_core.services.retrieval import RemoteRerank
from rag_core.services.route import RouteResult, route_schema
from rag_core.services.suggestion import Suggestions
from rag_core.tools import ToolRegistry, ToolSession


@dataclass
class AgentContext:
    gateway: ModelGateway
    embedder: Embedder
    store: VectorStore
    rerankers: Sequence[Reranker]  # the local levels; the remote one is the gateway's (`remote_rerank`)
    limits: Limits
    prompts: Prompts
    intents: Mapping[str, Intent]  # the domain's intents: what each one retrieves and does
    languages: Sequence[str]  # the domain's answer languages; the first is the default
    language_names: Mapping[str, str]  # each language's name a model reads (the language retry's line)
    sink: TraceSink
    corpus_version: int
    deadline_at: float  # loop time
    spend: RequestSpend
    classifier: InjectionClassifier  # guard layer L2
    defenses: DefenseLog  # where a block is counted
    suggestions: Suggestions
    cache: AnswerCaching
    canary: CanaryWatch  # the marker in every system prompt: seeing it in an answer is a leak (`L5`)
    trace_id: UUID  # the request's, for the defense row of a block
    # What a remembered turn passes before it is stored: the stored trace's redactor, with the domain's
    # allowlist and the app's secrets (LLD "6.3 Agent run"). Required: a default would drop both silently.
    redactor: Redactor
    # The local language detector: the question's language over `route`'s, and the answer's check (LLD "6.3
    # Agent run", "Routing"; "6.4 Answer contract and verification", "Language check").
    detector: LanguageDetector
    tools: ToolRegistry  # the domain's tools, which an intent's tool step calls (LLD "6.5 Tools")
    contact: Sequence[ContactOption] = ()  # the domain's contact options, sent on every `done`
    link_hosts: Sequence[str] = ()  # the hosts a claim may link to; with none, no link is allowed
    # The question word check verify applies (LLD "6.4", "Question words"); with no language, none is checked.
    question_words: QuestionWords = field(default_factory=lambda: QuestionWords({}))
    # Wall clock at the request's start (seconds since the epoch): a conversation idle past `SESSION_TTL`
    # by then starts over.
    now: float = field(default_factory=time.time)
    tokens_in: int = 0
    tokens_out: int = 0
    cost_usd: float = 0.0
    # Read by the runner when the deadline cuts a step, outside the graph's state: whether a `token` reached
    # the visitor, and the passages last found (untrimmed), for a search-only end.
    drafted: bool = False
    found: list[SearchHit] = field(default_factory=list)
    vectors: dict[str, list[float]] = field(default_factory=dict)  # the texts embedded so far, by text
    settled: Outcome | None = None  # set once a step sent the stream's ending (claims, or search-only)
    # The request's tool calls, shared by the tool step and the `contact` step so they are numbered once per
    # request; the eval run reads the passages they returned (LLD "6.12 Eval run").
    tool_session: ToolSession = field(init=False)

    def __post_init__(self) -> None:
        self.tool_session = self.tools.session(self.sink)

    @property
    def route_schema(self) -> type[RouteResult]:
        """The route output narrowed to the domain's intents, so a routed intent is always one of them."""
        return route_schema(tuple(self.intents))

    def seconds_left(self) -> float:
        return self.deadline_at - asyncio.get_running_loop().time()

    @property
    def before_answer(self) -> float:
        """The deadline of the steps before `answer`, which keeps `ANSWER_RESERVE` (LLD "6.3 Agent run")."""
        return self.deadline_at - self.limits.answer_reserve

    @property
    def after_answer(self) -> float:
        """The deadline of the calls after the draft (repair, the contract fallback, the language retry),
        which keeps the judge `VERIFY_RESERVE` (LLD "6.3 Agent run", "Deadlines propagate")."""
        return self.deadline_at - self.limits.verify_reserve

    def unavailable(self) -> DegradedReason:
        """Why a step before `answer` went search-only: out of time for the answer, or the models failed."""
        return "deadline" if self.seconds_left() < self.limits.answer_reserve else "models_unavailable"

    def record(self, step: StageName, completion: Completion) -> None:
        """Add a model call's usage and cost, and tell the visitor which model answered."""
        self.record_model(
            Model(
                stage=step,
                model=completion.model,
                provider=completion.provider,
                tokens_in=completion.usage.tokens_in,
                tokens_out=completion.usage.tokens_out,
                cost_usd=completion.cost_usd,
                fallback_reason=completion.fallback_reason,
            )
        )

    def record_model(self, event: Model) -> None:
        """Add a `model` event's tokens and cost to the request's totals and send it (the rerank level's
        too: LLD "6.3 Agent run", "Rerank")."""
        self.tokens_in += event.tokens_in
        self.tokens_out += event.tokens_out
        self.cost_usd += event.cost_usd
        self.sink.record(event)

    def remote_rerank(self) -> RemoteRerank:
        """The remote rerank level for the steps before `answer`: the request's spend, their deadline."""
        return RemoteRerank(self.gateway, self.spend, self.before_answer)

    async def call(
        self,
        step: StageName,
        stage: ModelStage,
        messages: list[dict[str, str]],
        schema: type[BaseModel],
        deadline_at: float | None = None,
        call: str | None = None,
    ) -> BaseModel | None:
        """One schema-bound model call under the request's spend and the given deadline (the request's by
        default); None when the chain can't answer. `call` names it in the gateway's call record: the step's
        name by default."""
        try:
            completion = await self.gateway.complete(
                stage,
                messages,
                schema=schema,
                deadline_at=deadline_at if deadline_at is not None else self.deadline_at,
                spend=self.spend,
                call=call or step,
            )
        except ModelsUnavailableError:
            return None
        self.record(step, completion)
        return completion.parsed


@dataclass(frozen=True)
class AgentServices:
    """What every run of an app shares, wired once by the app; `context` adds a request's own. Every field is
    required, so an app that misses one (a fail-closed default like `link_hosts` included) fails its type
    check instead of running without it."""

    gateway: ModelGateway
    embedder: Embedder
    store: VectorStore
    rerankers: Sequence[Reranker]
    limits: Limits
    prompts: Prompts
    intents: Mapping[str, Intent]
    languages: Sequence[str]
    language_names: Mapping[str, str]
    classifier: InjectionClassifier
    defenses: DefenseLog
    suggestions: Suggestions
    cache: AnswerCaching
    canary: CanaryWatch
    redactor: Redactor
    detector: LanguageDetector
    tools: ToolRegistry
    contact: Sequence[ContactOption]
    link_hosts: Sequence[str]
    question_words: QuestionWords

    def context(
        self, sink: TraceSink, corpus_version: int, deadline_at: float, trace_id: UUID, now: float
    ) -> AgentContext:
        """One run's context: these services, the request's sink, deadline and trace id, its wall clock
        `now`, and a fresh spend under the request's cost cap."""
        return AgentContext(
            gateway=self.gateway,
            embedder=self.embedder,
            store=self.store,
            rerankers=self.rerankers,
            limits=self.limits,
            prompts=self.prompts,
            intents=self.intents,
            languages=self.languages,
            language_names=self.language_names,
            sink=sink,
            corpus_version=corpus_version,
            deadline_at=deadline_at,
            spend=RequestSpend(self.limits.request_cost_cap_usd),
            classifier=self.classifier,
            defenses=self.defenses,
            suggestions=self.suggestions,
            cache=self.cache,
            canary=self.canary,
            trace_id=trace_id,
            redactor=self.redactor,
            detector=self.detector,
            tools=self.tools,
            contact=self.contact,
            link_hosts=self.link_hosts,
            question_words=self.question_words,
            now=now,
        )
