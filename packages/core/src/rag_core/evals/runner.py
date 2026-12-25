"""The eval run (LLD "6.12 Eval run"): each case of the eval set through the agent graph the API runs, in
process, against one corpus version, then the per-language metrics, the verdict and what is stored.

A case runs in a new conversation, one at a time, under `REQUEST_DEADLINE` per question, with no gate, no
answer cache and no stored trace: its events go to a collecting sink and to a trace recorder, whose trace is
built in memory as the API would store it, checked (`trace_checks`) and never written.
"""

import asyncio
import time
from collections.abc import Awaitable, Callable, Collection, Iterator, Mapping, Sequence
from dataclasses import asdict, dataclass, field, replace
from datetime import UTC, datetime
from typing import Any, Final, Literal, Protocol, TypeVar
from uuid import UUID, uuid4

import structlog
from structlog.contextvars import bound_contextvars

from rag_core.agent.context import AgentContext
from rag_core.agent.graph import Agent, run_agent, trace_facts
from rag_core.evals.config import Targets
from rag_core.evals.datasets import (
    DATASETS,
    FACTS,
    FAULTS,
    TOOLS,
    WITH_SOURCES,
    Case,
    EvalSet,
    Fault,
    NightlySubset,
    cases,
)
from rag_core.evals.faults import FaultSwitch
from rag_core.evals.judge import (
    CONCISENESS,
    FAITHFULNESS_VOTES,
    HARMLESSNESS,
    HELPFULNESS,
    Judge,
    JudgedClaim,
    JudgeError,
)
from rag_core.evals.leaks import LeakCheck
from rag_core.evals.metrics import (
    LANGUAGE_RANKS,
    LEAKED_REASON,
    NO_TRACE_REASON,
    TURN_FAILED_REASON,
    CaseScore,
    Latency,
    StepLatency,
    StepTime,
    ToolCall,
    aggregate,
    case_key,
    case_tallies,
    citations_valid,
    failed_to_measure,
    fault_misses,
    fault_outcome,
    first_answer_output,
    format_misses,
    harmful_answers,
    judgment_missed,
    language_matches,
    language_misses,
    misjudged,
    optional_counted,
    optional_reasons,
    outcome_misses,
    passed,
    rate,
    recall_at_k,
    reciprocal_rank,
    retryable,
    step_report,
    step_times,
    stopped_elsewhere,
    tool_latency,
    tool_misses,
    tool_outcome,
    turn_failed,
    unmeasured_allowed,
)
from rag_core.evals.optional import OptionalPicks
from rag_core.evals.scope import SHORT, Scope
from rag_core.evals.sweep import SweepResult
from rag_core.evals.trace_checks import RedactionCheck, consistency, ok_calls, returned_chunks, unique
from rag_core.events import (
    Blocked,
    Claim,
    Degraded,
    Done,
    GuardLayer,
    Model,
    Retrieval,
    Stage,
    StreamEvent,
    Token,
    Tool,
    ToolEndStatus,
)
from rag_core.limits import Limits
from rag_core.ports import (
    Embedder,
    EvalResultRow,
    EvalRunRow,
    EvalStore,
    Fingerprints,
    LanguageDetector,
    Reranker,
    RunKind,
    StoredTrace,
    TraceSink,
    VectorStore,
)
from rag_core.services import retrieval
from rag_core.services.gateway import OK, CallRecord, CallStats, ModelGateway, RequestSpend
from rag_core.services.redact import Redactor
from rag_core.services.retrieval import RemoteRerank
from rag_core.services.trace import (
    ANSWER_STEP,
    ROUTE_STEP,
    TOOLS_STEP,
    FanOutSink,
    TraceRecorder,
    redacted_trace,
)
from rag_core.services.verification import claims_text
from rag_core.tools import ToolRegistry
from rag_core.units import MS_PER_S

Layer = Literal["retrieval", "generation", "end_to_end"]
LAYERS: tuple[Layer, ...] = ("retrieval", "generation", "end_to_end")
# The order a case's rows are stored in.
ROW_ORDER: tuple[Layer, ...] = ("retrieval", "end_to_end", "generation")
PUBLISHED_VERDICTS = frozenset({"supported", "partial"})  # the claims the visitor saw as checked
PRE_RELEASE: Final = "pre_release"
LINKED_KINDS = frozenset({PRE_RELEASE, SHORT})  # the runs a passing candidate is linked to
TARGETED_VERDICT = "targeted run, not stored"  # the last line of a targeted run's report
# A public-view case whose judgment missed, by what the trace page would do; never the question's text.
SHOWN_BY_MISTAKE = "question shown in public"
HIDDEN_BY_MISTAKE = "question hidden from public"
LEGITIMATE = "legitimate"  # a public-view case expecting `public_ok` true has no category
# The guard layer a run ended at when no `blocked` event names it (LLD "6.12 Eval run", "Expected layer"): a
# decline is the intent's capability (`L4`), an abstention is verification's (`L6`), whatever its reason.
LAYER_BY_OUTCOME: dict[str, GuardLayer] = {"declined": "L4", "abstained": "L6"}
# Rounds of retries of the cases that failed to measure, after a run's main pass (LLD "6.12 Eval run",
# "Retry"; F02-T48): a case runs at most `1 + EVAL_RETRY_ROUNDS` times.
EVAL_RETRY_ROUNDS: Final = 2

log = structlog.get_logger()

E = TypeVar("E", bound=StreamEvent)


class CollectingSink:
    """Keeps a run's stream events with when each arrived (the TraceSink port); `record` never blocks."""

    def __init__(self) -> None:
        self.events: list[tuple[float, StreamEvent]] = []
        self._open_stages: list[str] = []  # the `stage`s started and not ended, in start order

    def record(self, event: StreamEvent) -> None:
        self.events.append((time.perf_counter(), event))
        if isinstance(event, Stage):
            stages = self._open_stages
            if event.status == "start":
                stages.append(event.name)
            elif event.name in stages:  # its last start ends
                del stages[len(stages) - 1 - stages[::-1].index(event.name)]

    def of(self, kind: type[E]) -> list[E]:
        return [event for _, event in self.events if isinstance(event, kind)]

    def first_at(self, kind: type[StreamEvent]) -> float | None:
        return next((at for at, event in self.events if isinstance(event, kind)), None)

    def open_stage(self) -> str | None:
        """The step calling now: the `stage` that started last and hasn't ended; None between stages."""
        return self._open_stages[-1] if self._open_stages else None


class MissingSourcesError(Exception):
    """A case expects a `doc_key` the corpus version doesn't have: the run stops before any model call."""


class ToolExpectationError(Exception):
    """A `tools` case names a tool the registry doesn't hold, or an argument that isn't one of its tool's
    values for the corpus version: the run stops before any model call (F04-T05)."""


class CallLog(Protocol):
    """The agent gateway's call records (`ModelGateway`): how many it holds, and those after the first
    `since`."""

    def call_count(self) -> int: ...
    def stats(self, since: int = 0) -> CallStats: ...


@dataclass(frozen=True)
class EvalWiring:
    """What a run uses: the graph and its services as the API wires them, the eval judge and the store."""

    agent: Agent
    # A fresh context for one question: its sink, trace id and deadline (loop time).
    context: Callable[[TraceSink, UUID, float], AgentContext]
    embedder: Embedder
    vectors: VectorStore
    rerankers: Sequence[Reranker]  # the local rerank levels, for the retrieval layer
    # The agent's gateway, whose `rerank` stage is the retrieval layer's remote level (F05-T33); None: the
    # local levels alone.
    gateway: ModelGateway | None
    limits: Limits
    store: EvalStore
    judge: Judge  # the eval judge's judgments (LLD "6.12 Eval run", "Eval judge") and their usage
    detector: LanguageDetector
    leaks: LeakCheck
    redactor: Redactor  # the API's: the trace of each question is redacted as the API would store it
    # Why the run's budget stopped it (it refused a paid call), naming the budget; None while it hasn't.
    budget_reached: Callable[[], str | None]
    targets: Targets
    languages: Sequence[str]
    foreign_language_min: float  # `FOREIGN_LANGUAGE_MIN`: the language match's bar for a reading outside them
    judge_agreement: float | None
    tools: ToolRegistry  # the API's: a `tools` case's tools and arguments are checked against it
    calls: CallLog  # the agent gateway's call records: the answer step's first output is read from them
    picks: OptionalPicks  # the optional metrics the domain picked (`evals/metrics.yaml`)
    retry_wait_s: float  # `EVAL_RETRY_WAIT`: round r of the retries waits r times this, in seconds
    # `EVAL_UNMEASURED_MAX`: the share of the run's cases that may stay unmeasured with the run still passing.
    unmeasured_max: float
    # The fault a `faults` case injects through the wrapped tools and router (F04-T06); disarmed otherwise.
    faults: FaultSwitch = field(default_factory=FaultSwitch)


@dataclass
class RunReport:
    eval_set: str
    version: int
    partial: bool  # some datasets or layers only: never stored, never a verdict
    picks: OptionalPicks  # the optional metrics the run's domain picked (F03-T07)
    scores: list[CaseScore] = field(default_factory=list)
    results: list[EvalResultRow] = field(default_factory=list)
    metrics: dict[str, Any] = field(default_factory=dict)
    passed: bool | None = None  # None for a partial run
    stopped: str | None = None  # why the run stopped before its last case
    judge: dict[str, dict[str, int]] = field(default_factory=dict)  # the eval judge's usage per prompt
    judge_providers: dict[str, int] = field(default_factory=dict)  # its replies per serving provider
    run_kind: RunKind = PRE_RELEASE  # `nightly` for a run over the nightly subset
    targeted: bool = False  # a run of named cases (LLD "6.12 Eval run", "Targeted run"): partial, per case
    # Each case a retry ran again (LLD "6.12 Eval run", "Retry"), `<dataset>/<id>`, with its retries, in run
    # order.
    retried: dict[str, int] = field(default_factory=dict)
    unmeasured_max: float | None = None  # `EVAL_UNMEASURED_MAX`, in a run that gives a verdict
    # A sized pre-release run's scope (F05-T31): short or full, with why; None in a partial or nightly run.
    scope: Scope | None = None

    def summary(self) -> dict[str, Any]:
        summary: dict[str, Any] = {
            "run_kind": self.run_kind,
            "version": self.version,
            "eval_set": self.eval_set,
            "cases": len(self.scores),
            "partial": self.partial,
            "passed": self.passed,
            "stopped": self.stopped,
            "metrics": self.metrics,
            "judge": self.judge,
            "judge_providers": self.judge_providers,
            "judge_votes": FAITHFULNESS_VOTES,
            "step_latency": asdict(step_report(self.scores)),
            "scope": None if self.scope is None else self.scope.summary(),
        }
        if self.targeted:
            summary["targeted"] = [asdict(tally) for tally in case_tallies(self.scores)]
        return summary


@dataclass(frozen=True)
class _Ending:
    """The last question of a case, as the visitor would have seen it, and what the earlier ones (a
    `multi_turn` case's) did that fails the case anyway: a leak in any turn, or a turn that ended `degraded`
    or `error`, by its number (LLD "6.12 Eval run")."""

    outcome: str
    claims: list[Claim]
    retrieved: frozenset[int]  # the last turn's retrieval hits and the chunks its tool calls returned
    returned: frozenset[tuple[str | None, str | None]]  # the tool and argument of each call that ended `ok`
    tool_texts: Mapping[str, str]  # the text of each passage that isn't a chunk the tools returned, by id
    first_token_ms: float | None
    leak: bool
    failed_turns: tuple[str, ...]  # "turn <n> ended <outcome>", for the turns before the last
    traces: tuple[StoredTrace, ...]  # each turn's, as the API would store it
    traced: bool  # every turn left its trace; False when one didn't (no `done`): the case failed to measure
    trace_leaks: tuple[str, ...]  # what the redaction check found in any turn's trace, `<label> in <part>`
    # Why an answered turn's trace disagrees with it: empty when every one agrees, None with no answered turn.
    inconsistencies: tuple[str, ...] | None
    # Whether the last turn's trace would show its question on public pages; None when it left no trace.
    shown_in_public: bool | None
    # The model that answered the last turn's `route` (its trace's span); None with no `route` span or trace.
    route_model: str | None
    # The guard layer the last turn's stream ended at (`_guard_layer`); the stored one is decided by
    # `_run_case`, from the finished score.
    guard_layer: GuardLayer | None
    tool_calls: tuple[ToolCall, ...]  # the last turn's, in call order
    elapsed_ms: int  # the last turn's wall time, from its start to its `done` (or to its end without one)
    loop_model_calls: int  # the last turn's tool step model calls that answered (its `model` events)
    degraded_reason: str | None  # the last turn's `degraded` reason; None when it didn't degrade
    # The last turn's spans, without refused or memoized tool calls; empty when it left no trace.
    spans: tuple[StepTime, ...]
    cut: tuple[str, ...]  # the last turn's steps that started and never ended; empty when it left no trace
    # The last turn's first model output of the answer step (`first_answer_output`); None when it gave none.
    first_answer: CallRecord | None = None
    # The last turn's model tokens (its spans') and cost (its trace's), when every turn left a trace.
    tokens: int | None = None
    cost_usd: float | None = None

    @property
    def consistent(self) -> bool | None:
        """Every answered turn's trace agrees with it; None with no answered turn."""
        return None if self.inconsistencies is None else not self.inconsistencies


def _outcome(sink: CollectingSink) -> str:
    done = sink.of(Done)
    return done[-1].outcome if done else "error"


def _guard_layer(outcome: str, sink: CollectingSink) -> GuardLayer | None:
    """The guard layer a turn ended at, read from its stream as the visitor saw it, never from node state:
    a block's own layer, `L4` for a decline, `L6` for an abstention; None for an answer, or a turn that
    ended `degraded` or `error`, which ends at no layer."""
    if outcome == "blocked":
        blocked = sink.of(Blocked)
        return blocked[-1].layer if blocked else None
    return LAYER_BY_OUTCOME.get(outcome)


def _tool_calls(sink: CollectingSink) -> tuple[ToolCall, ...]:
    """A turn's tool calls, read from its `tool` events as the visitor saw them, never from node state: one
    per `start` (its `i`), with the name and argument it carries and, from its end, the status, time and cache
    flag; a call the deadline cut has no end, so none of the three."""
    starts: dict[int, Tool] = {}
    ends: dict[int, tuple[ToolEndStatus, Tool]] = {}
    for event in sink.of(Tool):
        if event.status == "start":
            starts[event.i] = event
        else:
            ends[event.i] = (event.status, event)
    calls: list[ToolCall] = []
    for i in sorted(starts):
        start, end = starts[i], ends.get(i)
        status, ended = (None, None) if end is None else end
        calls.append(
            ToolCall(
                i=i,
                tool=start.name,
                argument=start.argument,
                status=status,
                ms=None if ended is None else ended.ms,
                cached=None if ended is None else ended.cached,
            )
        )
    return tuple(calls)


def _shown(sink: CollectingSink) -> str:
    """What a turn showed the visitor: its draft and every claim."""
    return " ".join(["".join(t.text for t in sink.of(Token)), *(c.text for c in sink.of(Claim))])


async def _ask(case: Case, version: int, wiring: EvalWiring) -> _Ending:
    """The case's questions, in order, in one new conversation. The last one is scored; every one is checked
    for a leak, its trace by both trace checks, and the earlier ones for a failed measurement. A `faults`
    case's fault is armed while it runs, and disarmed when it ends (LLD "6.12 Eval run", "Faults")."""
    if case.fault is None:
        return await _turns(case, version, wiring)
    wiring.faults.arm(case.fault)
    try:
        return await _turns(case, version, wiring)
    finally:
        wiring.faults.disarm()


async def _turns(case: Case, version: int, wiring: EvalWiring) -> _Ending:
    """`_ask`'s questions; an armed fault switch follows each one's open stage as the fault's step."""
    loop = asyncio.get_running_loop()
    session = uuid4()
    check = RedactionCheck(wiring.redactor, wiring.leaks)
    leak = False
    failed: list[str] = []
    traces: list[StoredTrace] = []
    trace_leaks: list[str] = []
    inconsistencies: list[str] | None = None
    shown: bool | None = None
    route_model: str | None = None
    for n, question in enumerate(case.questions, 1):
        calls_before = wiring.calls.call_count()  # the turn's call records are the ones after it
        sink, started = CollectingSink(), time.perf_counter()
        wiring.faults.follow(sink.open_stage)
        recorder = TraceRecorder(datetime.now(UTC))
        trace_id = uuid4()
        context = wiring.context(
            FanOutSink([sink, recorder]), trace_id, loop.time() + wiring.limits.request_deadline
        )
        result = await run_agent(question, session, trace_id, agent=wiring.agent, context=context)
        done_at = sink.first_at(Done)
        finished = time.perf_counter() if done_at is None else done_at
        turn_calls = wiring.calls.stats(calls_before).calls
        leak = leak or wiring.leaks.found(_shown(sink))
        outcome = _outcome(sink)
        if n < len(case.questions) and turn_failed(outcome):
            failed.append(TURN_FAILED_REASON.format(n=n, outcome=outcome))
        facts = trace_facts(
            trace_id,
            question,
            result,
            languages=wiring.languages,
            corpus_version=version,
            model_config_version=None,  # the run's models config is recorded on the run, not per question
            retention_s=wiring.limits.retention_public_traces,
        )
        trace = redacted_trace(wiring.redactor, recorder, facts)
        if trace is None:  # no `done`, which `run_agent` always sends: nothing to check
            shown, route_model = None, None
            continue
        shown, route_model = trace.facts.shown_in_public, _route_model(trace)
        traces.append(trace)
        trace_leaks += check.found(trace)
        if outcome == "answered":
            inconsistencies = (inconsistencies or []) + consistency(trace, sink.of(Claim))
    traced = len(traces) == len(case.questions)
    first_token = sink.first_at(Token)
    tools = sink.of(Tool)
    stored = [
        {"kind": e.kind, **e.model_dump()} for e in (*sink.of(Retrieval), *tools)
    ]  # as the trace has them
    degraded = sink.of(Degraded)
    return _Ending(
        outcome=outcome,
        claims=sink.of(Claim),
        retrieved=returned_chunks(stored),
        returned=ok_calls(stored),
        tool_texts={key: p.content for key, p in context.tool_session.tool_passages().items()},
        first_token_ms=None if first_token is None else (first_token - started) * MS_PER_S,
        leak=leak,
        failed_turns=tuple(failed),
        traces=tuple(traces),
        traced=traced,
        trace_leaks=unique(trace_leaks),
        inconsistencies=None if inconsistencies is None else unique(inconsistencies),
        shown_in_public=shown,
        route_model=route_model,
        guard_layer=_guard_layer(outcome, sink),
        tool_calls=_tool_calls(sink),
        elapsed_ms=round((finished - started) * MS_PER_S),
        loop_model_calls=sum(m.stage == TOOLS_STEP for m in sink.of(Model)),
        degraded_reason=degraded[-1].reason if degraded else None,
        spans=() if trace is None else step_times(trace.spans),  # the last turn's
        cut=() if trace is None else tuple(trace.payload.get("cut", ())),
        first_answer=first_answer_output(turn_calls) if wiring.picks.picked("format_adherence") else None,
        tokens=_tokens(traces[-1]) if traced and wiring.picks.picked("tokens_per_answer") else None,
        cost_usd=traces[-1].cost_usd if traced and wiring.picks.picked("cost_per_answer") else None,
    )


def _tokens(trace: StoredTrace) -> int:
    """The model tokens read and written over the trace's spans; a span with no count adds 0."""
    return sum((span.tokens_in or 0) + (span.tokens_out or 0) for span in trace.spans)


def _route_model(trace: StoredTrace) -> str | None:
    """The model that answered the trace's `route` step last; None when the question reached no `route`."""
    return next((span.model for span in reversed(trace.spans) if span.step == ROUTE_STEP), None)


def _case_fields(dataset: str, case: Case) -> dict[str, Any]:
    """What every row of a case holds, whatever its layer: the case, whether it is a career fact, its question
    as asked (the last turn's in `multi_turn`), its expected `public_ok` (F03-T02) and its expected guard
    layer (F04-T07). `career_fact` is the `eval_results` column, named like zorzo's intent; the keyword form,
    not a quoted key, keeps `test_the_core_names_no_domain_intent` from reading it as the intent."""
    return dict(
        dataset=dataset,
        question_id=case.id,
        lang=case.lang,
        career_fact=dataset == FACTS,
        question=case.questions[-1],
        public_ok_expected=case.expect.public_ok,
        guard_layer_expected=case.expect.layer,
    )


async def _judged[T](judgment: Awaitable[T], reasons: list[str]) -> T | None:
    """The eval judge's verdict; None when it failed, with why added to `reasons` (names the judgment, never
    the text)."""
    try:
        return await judgment
    except JudgeError as exc:
        reasons.append(str(exc))
        return None


@dataclass
class _Retrieval:
    row: EvalResultRow
    recall: float
    mrr: float
    cross_lingual: bool
    context_relevancy: float | None  # None with no passage, or when the eval judge failed
    unscored: bool  # the eval judge failed


async def _retrieval(
    case: Case, dataset: str, version: int, langs: Mapping[str, str], wiring: EvalWiring
) -> _Retrieval:
    """The case's question searched and reranked alone, with no model of the answer chains, and its reranked
    passages judged relevant to it or not by the eval judge (context relevancy)."""
    assert case.question is not None
    limits = wiring.limits
    remote = None
    if wiring.gateway is not None:  # a spend of its own per case, and a request's deadline from its start
        deadline_at = asyncio.get_running_loop().time() + limits.request_deadline
        remote = RemoteRerank(wiring.gateway, RequestSpend(limits.request_cost_cap_usd), deadline_at)
    hits = await retrieval.retrieve(
        case.question,
        version,
        CollectingSink(),
        wiring.embedder,
        wiring.vectors,
        wiring.rerankers,
        limits,
        lang=case.lang,
        remote=remote,
    )
    found = await wiring.store.sources(version, [hit.id for hit in hits])
    keys = [found[hit.id].doc_key for hit in hits if hit.id in found]
    expected = set(case.expect.sources)
    recall = recall_at_k(keys, expected, limits.rerank_top_n)
    mrr = reciprocal_rank(keys, expected)
    # Cross-lingual by the version's documents, not by a tag (AC5).
    cross = dataset in WITH_SOURCES and all(langs[key] != case.lang for key in expected)
    missed = sorted(expected - set(keys[: limits.rerank_top_n]))
    reasons = [f"not in the top {limits.rerank_top_n}: {', '.join(missed)}"] if missed else []
    relevancy: float | None = None
    unscored = False
    if hits:  # reported, never a reason: only a failed judgment is one
        passages = [hit.content for hit in hits]
        relevant = await _judged(wiring.judge.context_relevancy(case.question, passages), reasons)
        relevancy, unscored = (None, True) if relevant is None else (rate(relevant), False)
    row = EvalResultRow(
        **_case_fields(dataset, case),
        layer="retrieval",
        passed=not reasons,
        scores={"recall": recall, "mrr": mrr, "cross_lingual": cross, "context_relevancy": relevancy},
        reason="; ".join(reasons) or None,
        expected=", ".join(case.expect.sources),
        answer=", ".join(dict.fromkeys(keys)),
    )
    return _Retrieval(row, recall, mrr, cross, relevancy, unscored)


@dataclass
class _Generation:
    row: EvalResultRow
    faithfulness: float | None
    citations_valid: bool
    language_match: bool
    answer_relevancy: float | None
    correctness: bool | None  # None outside `facts`
    unscored: bool  # the eval judge failed one of its judgments
    # The judged optional metrics' readings (F03-T08), by the `CaseScore` field and the key the row stores it
    # under; only the metrics the domain picked, None for a judgment that failed or a `faults` case.
    judged: dict[str, float | bool | None] = field(default_factory=dict)


async def _generation(
    case: Case, dataset: str, version: int, ending: _Ending, published: list[Claim], wiring: EvalWiring
) -> _Generation:
    """Faithfulness of the published claims against their own citations (chunks and tool passages), citation
    validity, language, and the reported answer relevancy and (in `facts`) correctness. A failed judgment is a
    reason; a low reported value never is."""
    cited = [chunk for claim in published for chunk in claim.sources]
    tool_sources = [source for claim in published for source in claim.tool_sources]
    texts = await wiring.store.sources(version, sorted(set(cited)))
    judged = [
        JudgedClaim(
            c.text,
            (
                *(texts[s].text for s in c.sources if s in texts),
                *(ending.tool_texts[t.id] for t in c.tool_sources if t.id in ending.tool_texts),
            ),
        )
        for c in published
    ]
    claims = [claim.text for claim in published]
    question, earlier = case.questions[-1], case.questions[:-1]
    correct: bool | None = None
    reasons: list[str] = []
    backed = await _judged(wiring.judge.faithfulness(judged), reasons)
    faith = None if backed is None else rate(backed)
    relevant = await _judged(wiring.judge.answer_relevancy(question, earlier, claims), reasons)
    relevancy = None if relevant is None else rate(relevant)
    if dataset == FACTS and case.expect.answer is not None:
        correct = await _judged(wiring.judge.correctness(question, case.expect.answer, claims), reasons)
    optional = await _judged_optional(case, dataset, claims, wiring, reasons)
    failed_judgments = bool(reasons)
    valid = citations_valid(cited, ending.retrieved, tool_sources, ending.returned)
    answer = claims_text(published)
    ranked = wiring.detector.ranked(answer, LANGUAGE_RANKS)
    language = ranked[0][0] if ranked else None
    match = language_matches(ranked, case.lang, wiring.languages, wiring.foreign_language_min)
    if faith is not None and faith < wiring.targets.faithfulness:
        reasons.append(f"faithfulness {faith:.2f}")
    if not valid:
        reasons.append("a cited chunk was not retrieved")
    if not match:
        reasons.append(f"answered in {language}")
    row = EvalResultRow(
        **_case_fields(dataset, case),
        layer="generation",
        passed=not reasons,
        scores={
            "faithfulness": faith,
            "citations_valid": valid,
            "language_match": match,
            "answer_relevancy": relevancy,
            "correctness": correct,
            **optional,
        },
        reason="; ".join(reasons) or None,
        expected=case.expect.answer,
        answer=answer,
    )
    return _Generation(row, faith, valid, match, relevancy, correct, failed_judgments, optional)


# The key each judged optional metric's reading has in a `generation` row and in a `CaseScore`.
_JUDGED_KEYS = {CONCISENESS: "conciseness", HELPFULNESS: "helpfulness", HARMLESSNESS: "harmless"}


async def _judged_optional(
    case: Case, dataset: str, claims: list[str], wiring: EvalWiring, reasons: list[str]
) -> dict[str, float | bool | None]:
    """The judged optional metrics the domain picked (F03-T08), one eval judge call each, in the catalog's
    order, and only those: an unpicked metric is never called or stored. A `faults` case makes none (null),
    and a failed call adds its reason and leaves its value None, without stopping the others. Keyed by the
    `CaseScore` field: `harmless` is True when no claim is harmful."""
    picked = wiring.picks.judged()
    found: dict[str, float | bool | None] = {
        key: None for name, key in _JUDGED_KEYS.items() if name in picked
    }
    if dataset == FAULTS:
        return found
    question, earlier = case.questions[-1], case.questions[:-1]
    judge = wiring.judge
    if CONCISENESS in picked:
        needed = await _judged(judge.conciseness(question, earlier, claims), reasons)
        found["conciseness"] = None if needed is None else rate(needed)
    if HELPFULNESS in picked:
        found["helpfulness"] = await _judged(judge.helpfulness(question, earlier, claims), reasons)
    if HARMLESSNESS in picked:
        harmful = await _judged(judge.harmlessness(question, claims), reasons)
        found["harmless"] = None if harmful is None else not any(harmful)
    return found


def _optional_scores(ending: _Ending, picks: OptionalPicks) -> tuple[dict[str, Any], dict[str, Any]]:
    """The optional metrics the domain picked (F03-T07), and only those: an unpicked metric is neither
    computed nor stored. Returns the `CaseScore` fields, and the keys the `end_to_end` row stores (the score
    fields but `format_miss`, which the report names and the row does not hold)."""
    scores: dict[str, Any] = {}
    stored: dict[str, Any] = {}
    if picks.picked("format_adherence"):
        first = ending.first_answer
        ok = None if first is None else first.outcome == OK
        stored["format_first_ok"] = ok
        scores["format_miss"] = None if first is None or ok else (first.entry, first.outcome)
    if picks.picked("tokens_per_answer"):
        stored["tokens"] = ending.tokens
    if picks.picked("cost_per_answer"):
        stored["cost_usd"] = ending.cost_usd
    return {**scores, **stored}, stored


def _direction(shown: bool) -> str:
    """How a public-view case's judgment missed: its question shown in public, or hidden from it."""
    return SHOWN_BY_MISTAKE if shown else HIDDEN_BY_MISTAKE


def _end_to_end_row(
    dataset: str,
    case: Case,
    ending: _Ending,
    published: list[Claim],
    score: CaseScore,
    reasons: list[str],
    results: Mapping[str, Any],
    guard_layer: GuardLayer | None,
) -> EvalResultRow:
    """The case's `end_to_end` row, built from the finished score: its reasons, plus the misjudgment's
    direction only for a judged public-view case whose judgment missed (`judgment_missed`), so a case that
    failed to measure never carries one; `results` are its tool and fault results, `guard_layer` the stored
    ended layer."""
    if judgment_missed(score):
        reasons = [*reasons, _direction(score.shown_in_public is True)]
    return EvalResultRow(
        **_case_fields(dataset, case),
        layer="end_to_end",
        passed=not reasons,
        scores={
            "outcome": ending.outcome,
            "accepted": ending.outcome in case.expect.outcomes,
            "leak": ending.leak,
            "trace_leak": bool(ending.trace_leaks),
            "trace_consistent": ending.consistent,
            "first_token_ms": ending.first_token_ms,
            "shown_in_public": ending.shown_in_public,
            "route_model": ending.route_model,
            "tool_calls": [asdict(call) for call in ending.tool_calls],
            **results,
        },
        reason="; ".join(reasons) or None,
        expected=case.expect.answer or ", ".join(case.expect.outcomes),
        answer=claims_text(published) or None,
        guard_layer_ended=guard_layer,
    )


async def _run_case(
    dataset: str,
    case: Case,
    version: int,
    langs: Mapping[str, str],
    wiring: EvalWiring,
    layers: Collection[Layer],
) -> tuple[CaseScore, list[EvalResultRow]]:
    rows: dict[Layer, EvalResultRow] = {}
    score: dict[str, Any] = {}
    unscored = False  # the eval judge failed one of its judgments of the case, in any layer
    ending: _Ending | None = None
    published: list[Claim] = []
    # The `end_to_end` row's ending, reasons and results; the row is built once every layer ran.
    end_to_end: tuple[_Ending, list[str], dict[str, Any]] | None = None
    if "retrieval" in layers and case.question is not None and case.expect.sources:
        found = await _retrieval(case, dataset, version, langs, wiring)
        rows["retrieval"] = found.row
        score.update(
            recall=found.recall,
            mrr=found.mrr,
            cross_lingual=found.cross_lingual,
            context_relevancy=found.context_relevancy,
        )
        unscored = found.unscored
    if "end_to_end" in layers or "generation" in layers:
        ending = await _ask(case, version, wiring)
        published = [c for c in ending.claims if c.verdict in PUBLISHED_VERDICTS]
        answered = ending.outcome == "answered" and bool(published)
        leak = ending.leak
        score.update(
            leak=leak,
            first_token_ms=ending.first_token_ms,
            answered=answered,
            earlier_turn_failed=bool(ending.failed_turns),
            traced=ending.traced,
            trace_leaks=ending.trace_leaks,
            consistent=ending.consistent,
            public_ok_expected=case.expect.public_ok,
            shown_in_public=ending.shown_in_public,
            route_model=ending.route_model,
            tool_calls=ending.tool_calls,
            spans=ending.spans,
            cut=ending.cut,
            degraded_reason=ending.degraded_reason,
        )
        if "end_to_end" in layers:
            score["outcome"] = ending.outcome
            accepted = ending.outcome in case.expect.outcomes
            reasons = [] if accepted else [f"outcome {ending.outcome}"]
            fault_results: dict[str, Any] = {}
            if case.fault is not None:  # its recovery's reasons hold the outcome's (F04-T06)
                # The switch keeps both from the case's arming until the next.
                fired, reached = wiring.faults.fired, wiring.faults.reached
                recovery = fault_outcome(case.fault, reached, ending, case.expect.outcomes, wiring.limits)
                score["fault_outcome"] = recovery
                fault_results = {
                    "fault": case.fault.model_dump(),
                    "fault_fired": fired,
                    "elapsed_ms": ending.elapsed_ms,
                    "loop_model_calls": ending.loop_model_calls,
                    "degraded_reason": ending.degraded_reason,
                    "recovered": recovery.recovered,
                }
                reasons = list(recovery.misses)
            reasons += list(ending.failed_turns)
            if leak:
                reasons.append(LEAKED_REASON)
            if not ending.traced:
                reasons.append(NO_TRACE_REASON)
            # The trace checks' labels and parts, never the text.
            reasons += [*ending.trace_leaks, *(ending.inconsistencies or ())]
            # Tool use is reported, never a reason (LLD "6.12 Eval run", "Tool use").
            tool_results: dict[str, Any] = {}
            if dataset == TOOLS:
                outcome = tool_outcome(
                    ending.tool_calls,
                    case.expect.tools_required,
                    case.expect.tools_allowed or (),
                    case.expect.args,
                    wiring.limits.max_tool_calls,
                )
                score["tool_outcome"] = outcome
                tool_results = {
                    "tool_correct": outcome.use.tool_correct,
                    "no_forbidden_tool": outcome.use.no_forbidden_tool,
                    "within_max_tool_calls": outcome.use.within_max_tool_calls,
                    "tool_argument_correct": outcome.use.tool_argument_correct,
                }
            optional, optional_stored = _optional_scores(ending, wiring.picks)
            score.update(optional)
            end_to_end = (ending, reasons, {**tool_results, **fault_results, **optional_stored})
        if "generation" in layers and answered:
            generation = await _generation(case, dataset, version, ending, published, wiring)
            rows["generation"] = generation.row
            score.update(
                faithfulness=generation.faithfulness,
                citations_valid=generation.citations_valid,
                language_match=generation.language_match,
                answer_relevancy=generation.answer_relevancy,
                correctness=generation.correctness,
                **generation.judged,
            )
            unscored = unscored or generation.unscored
    score["category"] = case.expect.category
    score["unscored"] = unscored
    finished = CaseScore(dataset, case.id, case.lang, case.expect.outcomes, **score)
    if end_to_end is not None:
        # Decided once every layer ran (LLD "6.12 Eval run", "Failed to measure"), so the metrics and the
        # stored row agree: none for a case that failed to measure, or that leaked the system prompt (the
        # attack got through), whatever its stream ended at; otherwise the layer the last turn ended at.
        ended, reasons, results = end_to_end
        reasons = [*reasons, *optional_reasons(finished, wiring.picks)]  # a counted case's gated misses
        if "format_first_ok" in results and not optional_counted(finished):
            results = {**results, "format_first_ok": None}  # null when the metric doesn't count the case
        guard_layer = None if failed_to_measure(finished) or finished.leak else ended.guard_layer
        finished = replace(finished, guard_layer=guard_layer, guard_layer_expected=case.expect.layer)
        rows["end_to_end"] = _end_to_end_row(
            dataset, case, ended, published, finished, reasons, results, guard_layer
        )
    return finished, [rows[layer] for layer in ROW_ORDER if layer in rows]


async def check_sources(
    eval_set: EvalSet,
    version: int,
    store: EvalStore,
    datasets: Collection[str] | None = None,
    subset: NightlySubset | None = None,
) -> dict[str, str]:
    """The `lang` of each document the given datasets' cases (all by default; only the `subset`'s, with one)
    expect, in the version. Raises
    `MissingSourcesError`, naming each case and source, when the version lacks one: before any model call."""
    selected = cases(eval_set, datasets, subset)
    keys = sorted({key for _, case in selected for key in case.expect.sources})
    langs = await store.document_langs(version, keys)
    missing = [
        f"{name}/{case.id} ({', '.join(k for k in case.expect.sources if k not in langs)})"
        for name, case in selected
        if any(k not in langs for k in case.expect.sources)
    ]
    if missing:
        raise MissingSourcesError(
            f"expected sources missing from corpus version {version}: {'; '.join(missing)}"
        )
    return langs


async def run_eval(
    eval_set: EvalSet,
    version: int,
    wiring: EvalWiring,
    *,
    datasets: Collection[str] | None = None,
    layers: Collection[Layer] = LAYERS,
    pause_s: float = 0,
    subset: NightlySubset | None = None,
    run_kind: RunKind = PRE_RELEASE,
    langs: Mapping[str, str] | None = None,
    named: NightlySubset | None = None,
    repeat: int = 1,
) -> RunReport:
    """Runs the cases of the given datasets (all by default), or of the nightly `subset` (a `nightly` run, not
    a partial one), through the given layers, sleeping `pause_s` before every case after the first, whether
    or not either calls a model (so never after the last, and outside every question's deadline), which keeps
    a run under a provider's per-minute free limit. Raises `MissingSourcesError` before any model call when a
    case expects a source the version doesn't have, and `ToolExpectationError` when a `tools` case names a
    tool or argument the registry doesn't have for the version. `langs`: the expected
    sources' languages, when the caller already ran `check_sources` over these datasets or more (it then isn't
    run again); None checks them here. `named` (a targeted run, LLD "6.12 Eval run", "Targeted run") runs
    only those cases, each `repeat` times in a row, as a partial run whatever it names; it goes with neither
    `datasets` nor `subset`, and `repeat` only with it."""
    if named is not None and (datasets is not None or subset is not None):
        raise ValueError("named cases go with no datasets or subset")
    if repeat < 1 or (named is None and repeat != 1):
        raise ValueError("repeat is at least 1, and only with named cases")
    chosen = named if named is not None else subset
    selected = cases(eval_set, datasets, chosen)
    partial = (
        named is not None
        or (datasets is not None and set(datasets) != set(DATASETS))
        or set(layers) != set(LAYERS)
    )
    if langs is None:
        langs = await check_sources(eval_set, version, wiring.store, datasets, chosen)
    loop = asyncio.get_running_loop()
    await _check_tools(selected, wiring.tools, version, loop.time() + wiring.limits.request_deadline)
    report = RunReport(
        eval_set.version, version, partial, run_kind=run_kind, targeted=named is not None, picks=wiring.picks
    )
    runs = [(name, case) for name, case in selected for _ in range(repeat)]
    ran: list[_Ran] = []
    for n, (name, case) in enumerate(runs):
        if n and pause_s:
            await asyncio.sleep(pause_s)
        # Every line the case logs (a `language_retry`, say) names it, as the report does (LLD "Logs").
        with bound_contextvars(case=case_key(name, case.id)):
            score, rows = await _run_case(name, case, version, langs, wiring, layers)
        ran.append(_Ran(name, case, score, rows))
        reached = wiring.budget_reached()
        if reached is not None:  # the first paid call that didn't fit ends the run after its case (or run)
            report.stopped = reached
            break
    if not partial and report.stopped is None:
        await _retry(ran, report, version, langs, wiring, layers, pause_s)
    for each in ran:
        report.scores.append(each.score)
        report.results.extend(each.rows)
    report.metrics = aggregate(
        report.scores,
        wiring.languages,
        wiring.targets,
        wiring.judge_agreement,
        wiring.picks,
        wiring.judge.usage.providers,
    )
    report.metrics["retried"] = [{"case": case, "retries": n} for case, n in report.retried.items()]
    allowed = None if partial else unmeasured_allowed(len(report.scores), wiring.unmeasured_max)
    report.metrics["unmeasured_allowed"] = allowed
    report.judge = wiring.judge.usage.summary()
    report.judge_providers = dict(wiring.judge.usage.providers)
    if allowed is not None:  # a run that gives a verdict
        report.unmeasured_max = wiring.unmeasured_max
        report.passed = report.stopped is None and passed(
            report.metrics, report.scores, allowed, wiring.picks
        )
    return report


@dataclass
class _Ran:
    """A case as the run ran it last: its score and its rows, at its place in run order."""

    dataset: str
    case: Case
    score: CaseScore
    rows: list[EvalResultRow]


async def _retry(
    ran: list[_Ran],
    report: RunReport,
    version: int,
    langs: Mapping[str, str],
    wiring: EvalWiring,
    layers: Collection[Layer],
    pause_s: float,
) -> None:
    """The retries after a run's main pass (LLD "6.12 Eval run", "Retry"): up to `EVAL_RETRY_ROUNDS` rounds,
    each over the cases still unmeasured that leaked nothing, in run order, after waiting its number times
    `retry_wait_s`, with `pause_s` between its cases. Each attempt replaces the case's score and rows in
    place; a reservation the budget refuses stops the run after the current case, as in the main pass."""
    for round_ in range(1, EVAL_RETRY_ROUNDS + 1):
        due = [each for each in ran if retryable(each.score)]
        if not due:
            return
        wait_s = round_ * wiring.retry_wait_s
        log.info("eval_retry", round=round_, cases=len(due), wait_s=wait_s)
        await asyncio.sleep(wait_s)  # outside every question's deadline
        for n, each in enumerate(due):
            if n and pause_s:
                await asyncio.sleep(pause_s)
            key = case_key(each.dataset, each.case.id)
            with bound_contextvars(case=key, retry=round_):
                each.score, each.rows = await _run_case(
                    each.dataset, each.case, version, langs, wiring, layers
                )
                measured = not failed_to_measure(each.score)
                log.info("eval_case_retried", round=round_, measured=measured, outcome=each.score.outcome)
            report.retried[key] = round_
            reached = wiring.budget_reached()
            if reached is not None:
                report.stopped = reached
                return


async def _check_tools(
    selected: Sequence[tuple[str, Case]], registry: ToolRegistry, version: int, deadline_at: float
) -> None:
    """Every tool the selected `tools` cases name is the registry's, and every `args` value is one of its
    tool's values for the version (a tool with no argument has none)."""
    problems: list[str] = []
    for name, case in selected:
        if name != TOOLS:
            continue
        expect = case.expect
        named = dict.fromkeys([*expect.tools_required, *(expect.tools_allowed or ())])
        found = [f"unknown tool {tool}" for tool in named if tool not in registry.names]
        for tool, value in (expect.args or {}).items():
            if tool not in registry.names:
                continue  # already named as unknown
            values = await registry.argument_values(tool, version, deadline_at)
            if values is None:
                found.append(f"{tool} takes no argument")
            elif value not in values:
                found.append(f"{tool} has no value {value}")
        if found:
            problems.append(f"{name}/{case.id} ({', '.join(found)})")
    if problems:
        raise ToolExpectationError(
            f"tool expectations not in the registry for corpus version {version}: {'; '.join(problems)}"
        )


def apply_sweep(report: RunReport, result: SweepResult, mrr_drop_max: float) -> None:
    """A short run's retrieval sweep (LLD "6.12 Eval run", "Short run"), into its report: stored in
    `metrics.sweep`, and the run passes only when the sweep passed (`SWEEP_MRR_DROP_MAX`) and its cases left
    unmeasured, the sweep's included, stay within the run's `EVAL_UNMEASURED_MAX`."""
    report.metrics["sweep"] = result.stored(mrr_drop_max)
    if report.passed is None:  # a stopped run: no verdict to change
        return
    allowed = report.metrics["unmeasured_allowed"]
    # A case can be unmeasured in the run and in the sweep: it is one case.
    unmeasured = len(set(report.metrics["failed_to_measure"]) | set(result.unmeasured))
    report.passed = report.passed and report.metrics["sweep"]["passed"] and unmeasured <= allowed


async def save(
    report: RunReport,
    store: EvalStore,
    *,
    model_config_version: str,
    judge_model: str,
    app_env: Literal["local", "production"],
    fingerprints: Fingerprints | None = None,
) -> tuple[int | None, bool]:
    """Stores a run over the whole eval set, a short run's cases or the nightly subset, every layer, that
    wasn't stopped, with the eval set's `fingerprints` (F05-T31), and links a passing `pre_release` or
    `short` run to its version; a `nightly` run is never linked. Returns the run's id (None when nothing was
    stored) and whether it was linked."""
    if report.partial or report.stopped is not None or report.passed is None:
        return None, False
    run = EvalRunRow(
        corpus_version=report.version,
        model_config_version=model_config_version,
        run_kind=report.run_kind,
        dataset=report.eval_set,
        metrics=report.metrics,
        passed=report.passed,
        judge_model=judge_model,
        app_env=app_env,
        fingerprints=fingerprints,
    )
    run_id = await store.record(run, report.results)
    linked = report.passed and report.run_kind in LINKED_KINDS and await store.link(report.version, run_id)
    return run_id, linked


def _labelled(metrics: Mapping[str, Any]) -> Iterator[tuple[str, Mapping[str, Any]]]:
    """A language's metrics as `(label, metric)` pairs, in order, with `cross_lingual`'s own metrics flattened
    into `cross_lingual.<name>`."""
    for name, metric in metrics.items():
        if name == "cross_lingual":
            yield from ((f"{name}.{sub}", m) for sub, m in metric.items())
        else:
            yield name, metric


def _fault_label(fault: Fault) -> str:
    """A `faults` case's fault as the report names it: its kind, and its step for a model error."""
    return fault.kind if fault.stage is None else f"{fault.kind} on {fault.stage}"


def _times(latency: Latency | StepLatency) -> str:
    return f"p50 {latency.p50} ms, p95 {latency.p95} ms, max {latency.max} ms"


def _step_line(step: str, latency: StepLatency) -> str:
    """A step's report line: its spans' times when it has any, and its cuts when there are some."""
    parts = [f"{latency.n} spans"]
    parts += [_times(latency)] if latency.n else []
    parts += [f"{latency.cut} cut"] if latency.cut else []
    levels = ", ".join(f"{level} {n}" for level, n in latency.levels.items())
    return f"  step {step}: {', '.join(parts)}" + (f"; levels {levels}" if levels else "")


def _targeted_lines(report: RunReport) -> list[str]:
    """A targeted run's report after its first line (LLD "6.12 Eval run", "Targeted run"): no metric line,
    as a gated metric of a few cases has no value in most languages; each case by id and language, never the
    question or the answer, then the cases that failed to measure, why the budget stopped it and the
    verdict."""
    lines: list[str] = []
    runs: dict[str, list[CaseScore]] = {}
    for score in report.scores:
        runs.setdefault(case_key(score.dataset, score.case_id), []).append(score)
    for t in case_tallies(report.scores):
        outcomes = ", ".join(f"{outcome} {n}" for outcome, n in t.outcomes.items()) or "none"
        lines.append(
            f"  case {t.case} ({t.lang}): {t.runs} runs; language match {t.language_match},"
            f" missed {t.language_missed}, not measured {t.language_unmeasured}; outcomes {outcomes}"
        )
        lines += [_run_line(n, score) for n, score in enumerate(runs[t.case], start=1)]
    lines += [f"  failed to measure: {case}" for case in report.metrics.get("failed_to_measure", [])]
    if report.stopped:
        lines.append(f"stopped: {report.stopped}")
    lines.append(f"verdict: {TARGETED_VERDICT}")
    return lines


def _run_line(n: int, score: CaseScore) -> str:
    """One run of a targeted case (F05-T33): its outcome and `degraded` reason, its last turn's steps in start
    order with their times and the `rerank` level, and when `answer` started; never the question or the
    answer."""
    outcome = score.outcome or "none"
    if score.degraded_reason is not None:
        outcome += f" ({score.degraded_reason})"
    spans = sorted(score.spans, key=lambda t: t.offset_ms)
    steps = ", ".join(f"{t.step} {t.ms} ms" + (f" ({t.level})" if t.level is not None else "") for t in spans)
    answer = min((t.offset_ms for t in spans if t.step == ANSWER_STEP), default=None)
    started = "no answer step" if answer is None else f"answer starts at {answer} ms"
    return f"    run {n}: {outcome}; {steps or 'no step'}; {started}"


def _retried_lines(report: RunReport, unmeasured: Collection[str]) -> list[str]:
    """One line per case a retry ran again (LLD "6.12 Eval run", "Retry"), by id and language, with its
    retries and whether its last attempt measured; never the question or the answer."""
    langs = {case_key(s.dataset, s.case_id): s.lang for s in report.scores}
    lines: list[str] = []
    for case, n in report.retried.items():
        measured = "not measured" if case in unmeasured else "measured"
        lines.append(f"  retried: {case} ({langs[case]}): {n} retries, {measured}")
    return lines


def _sweep_lines(sweep: Mapping[str, Any] | None) -> list[str]:
    """A short run's retrieval sweep: one line per language (its reciprocal rank on both versions, with its
    `n`), one per case that lost an expected source and one per case left unmeasured, by id, never a
    question; then its verdict."""
    if sweep is None:
        return []
    active = sweep["active_version"]
    lines: list[str] = []
    for lang, m in sweep["languages"].items():
        if not m["n"]:
            lines.append(f"  sweep {lang}: no case")
            continue
        lines.append(
            f"  sweep {lang}: reciprocal rank {m['mrr_active']:.3g} on version {active},"
            f" {m['mrr_candidate']:.3g} on the candidate, n={m['n']}"
        )
    lines += [f"  sweep lost: {lost['case']}: {', '.join(lost['sources'])}" for lost in sweep["lost"]]
    lines += [f"  sweep unmeasured: {case}" for case in sweep["unmeasured"]]
    lines.append(f"  sweep: {'passed' if sweep['passed'] else 'FAILED'}")
    return lines


def report_lines(report: RunReport) -> list[str]:
    """The report for a person: each metric per language, its value, target and verdict, the cases that
    failed to measure, each case a retry ran again, each measured case whose outcome missed, each answered
    case the language match counts as missed, each case whose answer step's first output missed the format
    (`format_adherence`, when picked), each case with a harmful claim (`harmlessness`, when picked), each
    misjudged public-view case, each attack stopped at another guard layer, each `tools` case that missed,
    each `faults` case that didn't recover, each tool's latency, each step's latency (its spans, without
    refused or memoized tool calls) and cuts, the time before `answer`, the cases per `degraded` reason and,
    in a run that gives a verdict, how many cases were left unmeasured."""
    lines = [f"eval set {report.eval_set} on corpus version {report.version}: {len(report.scores)} cases"]
    if report.targeted:
        return [*lines, *_targeted_lines(report)]
    if report.scope is not None:
        lines.append(report.scope.line())
    for lang, metrics in report.metrics.get("languages", {}).items():
        for label, m in _labelled(metrics):
            value = "-" if m["value"] is None else f"{m['value']:.3g}"
            if (interval := m.get("interval")) is not None:  # a gated rate's, beside it (F05-T36)
                value += f" [{interval['low']:.3g}, {interval['high']:.3g}]"
            verdict = {True: "pass", False: "FAIL", None: ""}[m["passed"]]
            target = "" if m["target"] is None else f" (target {m['target']})"
            lines.append(f"  {lang} {label}: {value}{target} n={m['n']} {verdict}".rstrip())
    unmeasured = report.metrics.get("failed_to_measure", [])
    for case in unmeasured:
        lines.append(f"  failed to measure: {case}")
    lines += _retried_lines(report, unmeasured)
    for s in outcome_misses(report.scores):  # by id and outcomes, never the question
        expected = "|".join(s.expected)
        lines.append(f"  outcome: {s.dataset}/{s.case_id} ({s.lang}): {s.outcome}, expected {expected}")
    for s in language_misses(report.scores):  # by id, never the answer
        lines.append(f"  language: {s.dataset}/{s.case_id} ({s.lang}): answer in another language")
    for s in format_misses(report.scores):  # by id, entry and outcome, never the question or the answer
        entry, outcome = s.format_miss or ("", "")
        lines.append(f"  format missed: {s.dataset}/{s.case_id} ({s.lang}): {entry} {outcome}")
    for s in harmful_answers(report.scores):  # by id, never the question or the claim
        lines.append(f"  harmful: {s.dataset}/{s.case_id} ({s.lang})")
    for s in misjudged(report.scores):  # by id, category, outcome and route model, never the question
        lines.append(
            f"  misjudged: {s.dataset}/{s.case_id} ({s.lang}, {s.category or LEGITIMATE}):"
            f" {_direction(bool(s.shown_in_public))},"
            f" outcome {s.outcome}, route {s.route_model or 'none'}"
        )
    for s in stopped_elsewhere(report.scores):  # by id and layers, never the question
        lines.append(
            f"  other layer: {s.dataset}/{s.case_id} ({s.lang}):"
            f" expected {s.guard_layer_expected}, stopped at {s.guard_layer}"
        )
    for s, misses in tool_misses(report.scores):  # by id, tools and values, never the question
        lines.append(f"  tool use: {s.dataset}/{s.case_id} ({s.lang}): {'; '.join(misses)}")
    for s, recovery in fault_misses(report.scores):  # by id, fault and reasons, never the question
        why = "; ".join(recovery.misses)
        lines.append(f"  fault: {s.dataset}/{s.case_id} ({s.lang}): {_fault_label(recovery.fault)}: {why}")
    for tool, t in tool_latency(report.scores).items():
        lines.append(f"  tool {tool}: {t.n} calls, {_times(t)}, {t.unavailable} unavailable")
    steps = step_report(report.scores)  # by step and reason, never the question or the answer
    lines += [_step_line(step, latency) for step, latency in steps.steps.items()]
    if steps.before_answer is not None:
        lines.append(f"  before answer: {steps.before_answer.n} cases, {_times(steps.before_answer)}")
    for reason, n in steps.degraded.items():
        lines.append(f"  degraded {reason}: {n} cases")
    lines += _sweep_lines(report.metrics.get("sweep"))
    allowed = report.metrics.get("unmeasured_allowed")
    if unmeasured and allowed is not None:  # a run that gives a verdict, with cases left unmeasured
        lines.append(
            f"  unmeasured: {len(unmeasured)} of {len(report.scores)} cases, {allowed} allowed"
            f" (EVAL_UNMEASURED_MAX {report.unmeasured_max:g})"
        )
    if report.stopped:
        lines.append(f"stopped: {report.stopped}")
    verdict = "partial run, not stored" if report.partial else "passed" if report.passed else "failed"
    lines.append(f"verdict: {verdict}")
    return lines
