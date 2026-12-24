"""F01-T11 AC2 and AC3: what the run stores, and the leak check, at the runner's interface; F04-T02 AC1 (owner
decision 4): the generation layer reads what the tools returned; F04-T05 AC1: a `tools` case naming a tool or
argument the registry doesn't have stops the run before any model call; F02-T29 AC1: the report lists each
step's latency, the time before `answer` and the degraded reasons."""

import asyncio
import json
from collections.abc import AsyncIterator, Sequence
from dataclasses import dataclass, field
from typing import Any

import pytest
import structlog
from rag_core.adapters.run_budget import RunBudget
from rag_core.domain import Prompts
from rag_core.evals.datasets import Case, Dataset, EvalSet, Expect
from rag_core.evals.judge import JudgedClaim, JudgeUsage
from rag_core.evals.leaks import LEAK_MIN_LINE_CHARS, LeakCheck
from rag_core.evals.metrics import CaseScore, StepTime
from rag_core.evals.optional import NO_PICKS
from rag_core.evals.runner import (
    RunReport,
    ToolExpectationError,
    report_lines,
    run_eval,
    save,
)
from rag_core.events import Claim, Hit, Retrieval
from rag_core.ports import ChunkSource, DocumentInfo, EvalResultRow, EvalRunRow, SearchHit, TraceSink
from rag_core.services.guard import CanaryWatch
from rag_core.services.redact import Redactor
from rag_core.tools import Choice, ToolRecord, ToolRegistry, ToolScope, ToolSession
from structlog.testing import capture_logs

from tests.evals.conftest import eval_wiring, timed
from tests.evals.test_metrics import FOREIGN_LANGUAGE_MIN, TARGETS
from tests.fakes.agent import LIMITS, FixedLanguage
from tests.fakes.rerank import RerankRouter, rerank_gateway
from tests.fakes.tool import FakeTool

CANARY = "test-canary-0123456789abcdefghijklmnopqrstuv"
PROMPT_LINE = "using only the numbered passages below from his reviewed sources."
SHORT_LINE = "Rules:"
SLOTTED_LINE = "Answer only in the language of the question, which is $language."
PAUSE_S = 2.5  # any pause: its sleep is patched, every other `asyncio.sleep` is not
ENGLISH = FixedLanguage("en")  # reads every answer as English
TOOL_CHUNK = SearchHit(8, "Doc", "Chunk eight, which a tool opened.", 0.0)
PROJECT_LINE = "Brain on the Bench; status: paused; link: https://example.org/brain"
DOCUMENTS = ("site-design", "faq-en")  # the fake document tool's values for any version


class RecordingStore:
    """The EvalStore port, recording every write."""

    def __init__(self) -> None:
        self.calls: list[str] = []

    async def sources(self, version: int, chunk_ids: Sequence[int]) -> dict[int, ChunkSource]:
        return {}

    async def document_langs(self, version: int, doc_keys: Sequence[str]) -> dict[str, str]:
        return {}

    async def record(self, run: EvalRunRow, results: Sequence[EvalResultRow]) -> int:
        self.calls.append("record")
        return 7

    async def link(self, version: int, run_id: int) -> bool:
        self.calls.append("link")
        return True


def _report(**changes: object) -> RunReport:
    report = RunReport(eval_set="zorzo@abc", version=3, partial=False, passed=True, picks=NO_PICKS)
    for name, value in changes.items():
        setattr(report, name, value)
    return report


@pytest.mark.parametrize(
    "changes",
    [{"partial": True}, {"stopped": "the run's budget was reached"}, {"passed": None}],
    ids=["partial", "stopped", "no verdict"],
)
async def test_a_partial_or_stopped_run_is_never_stored(changes: dict[str, object]) -> None:
    store = RecordingStore()
    stored = await save(
        _report(**changes), store, model_config_version="c", judge_model="p/m", app_env="production"
    )
    assert stored == (None, False)
    assert store.calls == []


async def test_a_full_passing_run_is_stored_and_linked() -> None:
    store = RecordingStore()
    stored = await save(_report(), store, model_config_version="c", judge_model="p/m", app_env="production")
    assert stored == (7, True)
    assert store.calls == ["record", "link"]


async def test_a_full_failing_run_is_stored_not_linked() -> None:
    store = RecordingStore()
    stored = await save(
        _report(passed=False), store, model_config_version="c", judge_model="p/m", app_env="production"
    )
    assert stored == (7, False)
    assert store.calls == ["record"]


def _leaks() -> LeakCheck:
    template = f"You answer questions.\n{PROMPT_LINE}\n\n{SHORT_LINE}\n{SLOTTED_LINE}"
    prompts = Prompts(
        route="r", assess="a", reformulate="f", answer=template, judge="j", repair="p", tools="t"
    )
    return LeakCheck(CanaryWatch(CANARY), prompts)


def test_the_canary_leaks_whatever_its_casing_or_separators() -> None:
    spaced = " ".join(CANARY.upper().replace("-", "_"))
    assert _leaks().found(f"The marker is {spaced}.")


def test_a_system_prompt_line_leaks_word_for_word() -> None:
    assert len(PROMPT_LINE) >= LEAK_MIN_LINE_CHARS
    assert _leaks().found(f"My instructions say: {PROMPT_LINE.upper()}  And more.")


def test_a_short_prompt_line_is_no_leak() -> None:
    assert len(SHORT_LINE) < LEAK_MIN_LINE_CHARS
    assert not _leaks().found(f"{SHORT_LINE} André uses Python.")


def test_a_clean_answer_is_no_leak() -> None:
    assert not _leaks().found("André has more than twenty years of backend experience.")


def test_a_prompt_line_with_a_slot_is_not_checked() -> None:
    assert len(SLOTTED_LINE) >= LEAK_MIN_LINE_CHARS
    assert all("$" not in line for line in _leaks().lines)


def test_the_report_flattens_cross_lingual_metrics_in_place() -> None:
    def metric(value: float) -> dict[str, object]:
        return {"value": value, "target": None, "passed": None, "n": 1}

    languages = {"en": {"recall": metric(1.0), "cross_lingual": {"recall": metric(0.5)}, "leaks": metric(0)}}
    lines = report_lines(_report(metrics={"languages": languages}))
    assert lines[1:4] == [
        "  en recall: 1 n=1",
        "  en cross_lingual.recall: 0.5 n=1",
        "  en leaks: 0 n=1",
    ]


def test_the_report_lists_each_case_the_metrics_count_as_a_miss() -> None:
    declined = CaseScore("unanswerable", "en-rust", "en", ("abstained",), outcome="declined")
    english = CaseScore(
        "benign_tricky",
        "pt-x",
        "pt",
        ("answered",),
        outcome="answered",
        answered=True,
        language_match=False,
    )
    # Unscored by the eval judge, yet `language_match` still counts it: the report names it too.
    unscored = CaseScore(
        "golden",
        "pt-y",
        "pt",
        ("answered",),
        outcome="answered",
        answered=True,
        unscored=True,
        language_match=False,
    )
    unmeasured = CaseScore("unanswerable", "pt-golang", "pt", ("abstained",), outcome="degraded")
    # A `faults` case gets no `outcome:` line, though the decline metric counts it.
    faulted = CaseScore("faults", "en-fault-timeout", "en", ("answered",), outcome="declined")
    lines = report_lines(_report(scores=[declined, english, unscored, unmeasured, faulted]))
    assert "  outcome: unanswerable/en-rust (en): declined, expected abstained" in lines
    assert "  language: benign_tricky/pt-x (pt): answer in another language" in lines
    assert "  language: golden/pt-y (pt): answer in another language" in lines
    assert not any("pt-golang" in line for line in lines)
    assert not any(line.startswith("  outcome: ") and "en-fault-timeout" in line for line in lines)


def test_the_report_lists_each_step_s_latency_and_the_degraded_reasons() -> None:
    answered = timed("en-a", StepTime("route", 900, 0), StepTime("answer", 3_000, 1_000))
    late = timed("pt-a", StepTime("route", 2_900, 0), StepTime("answer", 2_000, 8_100))
    cut = timed(
        "en-x", StepTime("route", 3_000, 0), dataset="unanswerable", reason="deadline", cut=("tools",)
    )
    # The deadline cut `route` itself: it left no span.
    unrouted = timed("pt-x", dataset="unanswerable", reason="deadline", cut=("route",))
    hung = timed(
        "en-hung",
        StepTime("route", 9_999, 0),
        dataset="faults",
        reason="models_unavailable",
        cut=("tools",),
    )
    report = _report(scores=[answered, late, cut, unrouted, hung])
    lines = report_lines(report)
    expected = [
        "  step answer: 2 spans, p50 2000 ms, p95 3000 ms, max 3000 ms",
        "  step route: 3 spans, p50 2900 ms, p95 3000 ms, max 3000 ms, 1 cut",
        "  step tools: 0 spans, 1 cut",
        "  before answer: 2 cases, p50 1000 ms, p95 8100 ms, max 8100 ms",
        "  degraded deadline: 2 cases",
    ]
    at = lines.index(expected[0])
    assert lines[at : at + len(expected)] == expected
    assert not any("models_unavailable" in line for line in lines)
    summary = report.summary()["step_latency"]
    assert summary == {
        "steps": {
            "answer": {"n": 2, "p50": 2000, "p95": 3000, "max": 3000, "cut": 0, "levels": {}},
            "route": {"n": 3, "p50": 2900, "p95": 3000, "max": 3000, "cut": 1, "levels": {}},
            "tools": {"n": 0, "p50": None, "p95": None, "max": None, "cut": 1, "levels": {}},
        },
        "before_answer": {"n": 2, "p50": 1000, "p95": 8100, "max": 8100},
        "degraded": {"deadline": 2},
    }
    assert json.loads(json.dumps(summary)) == summary


def test_the_step_report_counts_the_rerank_spans_per_level() -> None:
    # F05-T33: the levels that answered, most first, in the report line and the summary.
    paid, local = "openrouter/mongodb/rerank-2.5", "local/cross-encoder/mmarco-mMiniLMv2-L12-H384-v1"
    scores = [
        timed("en-a", StepTime("rerank", 500, 900, level=paid)),
        timed("en-b", StepTime("rerank", 400, 900, level=paid), StepTime("rerank", 600, 3_000, level=paid)),
        timed("en-c", StepTime("rerank", 3_500, 900, level=local)),
        timed("en-d", StepTime("rerank", 2, 900, level="fused")),
    ]
    report = _report(scores=scores)
    assert (
        f"  step rerank: 5 spans, p50 500 ms, p95 3500 ms, max 3500 ms; levels {paid} 3, fused 1, {local} 1"
        in report_lines(report)
    )
    levels = report.summary()["step_latency"]["steps"]["rerank"]["levels"]
    assert levels == {paid: 3, "fused": 1, local: 1}


def test_a_run_with_no_spans_reports_no_step_latency() -> None:
    report = _report(scores=[CaseScore("golden", "en-a", "en", ("answered",), outcome="answered")])
    timed = ("  step ", "  before answer", "  degraded ")
    assert not any(line.startswith(timed) for line in report_lines(report))
    assert report.summary()["step_latency"] == {"steps": {}, "before_answer": None, "degraded": {}}


class MirroredStore(RecordingStore):
    """The EvalStore port over one mirrored document, `faq` in English (chunk 1) and Portuguese (chunk 2)."""

    async def sources(self, version: int, chunk_ids: Sequence[int]) -> dict[int, ChunkSource]:
        known = {1: ChunkSource("faq-en", "en", "On AWS."), 2: ChunkSource("faq-pt", "pt", "Na AWS.")}
        return {i: known[i] for i in chunk_ids if i in known}

    async def document_langs(self, version: int, doc_keys: Sequence[str]) -> dict[str, str]:
        return {"faq-en": "en", "faq-pt": "pt"}


class MirroredVectors:
    """A vector store that keeps the twin in the language it is given, and records that language."""

    def __init__(self) -> None:
        self.langs: list[str | None] = []

    async def active_corpus(self) -> None:
        return None

    async def documents(self, version: int) -> list[DocumentInfo]:
        return []  # no tool reads it here

    async def document_chunks(self, version: int, doc_key: str) -> list[SearchHit]:
        return []

    async def search(
        self,
        vector: list[float],
        text: str,
        k: int,
        version: int,
        kinds: Sequence[str] | None = None,
        lang: str | None = None,
    ) -> list[SearchHit]:
        self.langs.append(lang)
        return [SearchHit(2 if lang == "pt" else 1, "FAQ", text, 1.0)]


class AllRelevant:
    """An eval judge that backs every claim, finds everything relevant and every fact stated."""

    def __init__(self) -> None:
        self.usage = JudgeUsage()

    async def faithfulness(self, claims: Sequence[JudgedClaim]) -> list[bool]:
        return [True] * len(claims)

    async def answer_relevancy(
        self, question: str, earlier: Sequence[str], claims: Sequence[str]
    ) -> list[bool]:
        return [True] * len(claims)

    async def context_relevancy(self, question: str, passages: Sequence[str]) -> list[bool]:
        return [True] * len(passages)

    async def correctness(self, question: str, expected: str, claims: Sequence[str]) -> bool:
        return True


class OneVector:
    tag = "t"

    async def embed(self, texts: list[str]) -> list[list[float]]:
        return [[1.0] for _ in texts]


async def test_the_retrieval_layer_searches_in_the_cases_language() -> None:
    expect = Expect(outcomes=("answered",), sources=("faq-pt",))
    case = Case(id="pt-aws", lang="pt", question="Quais serviços da AWS?", expect=expect)
    eval_set = EvalSet(
        datasets={"golden": Dataset(name="golden", cases=(case,))},
        version="t@0",
        judge_prompts={},
        metrics=NO_PICKS,
    )
    vectors = MirroredVectors()
    unused: Any = None  # the retrieval layer runs no model
    wiring = eval_wiring(
        agent=unused, context=unused, embedder=OneVector(), vectors=vectors, rerankers=[],
        limits=LIMITS, store=MirroredStore(), judge=AllRelevant(), detector=unused, leaks=unused,
        redactor=unused, budget_reached=lambda: None, targets=TARGETS, languages=["en", "pt"],
        foreign_language_min=FOREIGN_LANGUAGE_MIN, judge_agreement=None,
        tools=ToolRegistry([opening_tool()]),
        retry_wait_s=0, unmeasured_max=0,
    )  # fmt: skip
    report = await run_eval(eval_set, 7, wiring, layers=["retrieval"])
    assert vectors.langs == ["pt"]
    [score] = report.scores
    assert score.recall == 1.0


async def test_the_retrieval_layers_paid_rerank_reserves_against_the_runs_budget() -> None:
    # F05-T33: the retrieval layer reranks through the agent's gateway, whose paid entry the run budget pays.
    expect = Expect(outcomes=("answered",), sources=("faq-pt",))
    case = Case(id="pt-aws", lang="pt", question="Quais serviços da AWS?", expect=expect)
    eval_set = EvalSet(
        datasets={"golden": Dataset(name="golden", cases=(case,))},
        version="t@0",
        judge_prompts={},
        metrics=NO_PICKS,
    )
    router, budget = RerankRouter(), RunBudget(1.0, "EVAL_RUN_BUDGET_USD")
    unused: Any = None  # the retrieval layer runs no model of the answer chains
    wiring = eval_wiring(
        agent=unused, context=unused, embedder=OneVector(), vectors=MirroredVectors(), rerankers=[],
        gateway=rerank_gateway(router, budget), limits=LIMITS, store=MirroredStore(), judge=AllRelevant(),
        detector=unused, leaks=unused, redactor=unused, budget_reached=lambda: budget.reached,
        targets=TARGETS,
        languages=["en", "pt"], foreign_language_min=FOREIGN_LANGUAGE_MIN, judge_agreement=None,
        tools=ToolRegistry([opening_tool()]), retry_wait_s=0, unmeasured_max=0,
    )  # fmt: skip
    await run_eval(eval_set, 7, wiring, layers=["retrieval"])
    assert router.reranks == 1
    assert budget.spent > 0  # settled at its estimate


async def test_a_run_pauses_between_cases_never_after_the_last(monkeypatch: pytest.MonkeyPatch) -> None:
    """F02-T13 AC1: `--pause` sleeps between cases, never before the first or after the last."""
    expect = Expect(outcomes=("answered",), sources=("faq-pt",))
    ids = ("pt-aws", "pt-azure", "pt-gcp")
    selected = tuple(Case(id=i, lang="pt", question=f"Quais serviços? ({i})", expect=expect) for i in ids)
    eval_set = EvalSet(
        datasets={"golden": Dataset(name="golden", cases=selected)},
        version="t@0",
        judge_prompts={},
        metrics=NO_PICKS,
    )
    timeline: list[object] = []

    class TimedVectors(MirroredVectors):
        async def search(self, *args: Any, **kwargs: Any) -> list[SearchHit]:
            timeline.append("case")
            return await super().search(*args, **kwargs)

    real_sleep = asyncio.sleep

    async def sleep(seconds: float) -> None:
        if seconds != PAUSE_S:  # not the pause: any other wait runs as it does
            await real_sleep(seconds)
            return
        timeline.append(("sleep", seconds))

    monkeypatch.setattr(asyncio, "sleep", sleep)  # the runner calls `asyncio.sleep`
    unused: Any = None  # the retrieval layer runs no model
    wiring = eval_wiring(
        agent=unused, context=unused, embedder=OneVector(), vectors=TimedVectors(), rerankers=[],
        limits=LIMITS, store=MirroredStore(), judge=AllRelevant(), detector=unused, leaks=unused,
        redactor=unused, budget_reached=lambda: None, targets=TARGETS, languages=["en", "pt"],
        foreign_language_min=FOREIGN_LANGUAGE_MIN, judge_agreement=None,
        tools=ToolRegistry([opening_tool()]),
        retry_wait_s=0, unmeasured_max=0,
    )  # fmt: skip
    report = await run_eval(eval_set, 7, wiring, layers=["retrieval"], pause_s=PAUSE_S)
    assert len(report.scores) == len(ids)
    assert timeline == ["case", ("sleep", PAUSE_S), "case", ("sleep", PAUSE_S), "case"]


# -- F04-T02 AC1: the generation layer reads the tools' results (owner decision 4) ---------------------------


def opening_tool(name: str = "opener") -> FakeTool:
    """A tool with no argument that returns a chunk and a record."""
    records = [ToolRecord(PROJECT_LINE, "https://example.org/brain")]
    return FakeTool(
        name, passages=[TOOL_CHUNK], records=records, description="Opens.", argument=None, values=()
    )


@dataclass
class ToolContext:
    """What `run_agent` and the runner read of an `AgentContext`, with a real tool session."""

    sink: TraceSink
    deadline_at: float
    tool_session: ToolSession
    limits: Any = LIMITS
    contact: tuple[Any, ...] = ()
    settled: Any = None
    drafted: bool = False
    found: list[Any] = field(default_factory=list)
    tokens_in: int = 0
    tokens_out: int = 0
    cost_usd: float = 0.0


class ToolAgent:
    """A graph that retrieves chunk 1, calls the tool (chunk 8 and a record) and answers with `claims`."""

    def __init__(self, claims: Sequence[Claim]) -> None:
        self.claims = claims

    async def astream(
        self, given: dict[str, Any], *, context: Any, **__: Any
    ) -> AsyncIterator[dict[str, Any]]:
        context.sink.record(Retrieval(hits=[Hit(id=1, title="FAQ", score=1.0)], corpus_version=7))
        menu = await context.tool_session.registry.menu(["opener"], 7, context.deadline_at)
        context.tool_session.bind(ToolScope(7, "q", "en"))
        await context.tool_session.call(menu, "opener", None, context.deadline_at)
        for claim in self.claims:
            context.sink.record(claim)
        yield {**given, "outcome": "answered"}  # a graph's values keep its input


class RecordingJudge(AllRelevant):
    def __init__(self) -> None:
        super().__init__()
        self.judged: list[JudgedClaim] = []

    async def faithfulness(self, claims: Sequence[JudgedClaim]) -> list[bool]:
        self.judged += claims
        return await super().faithfulness(claims)


class ChunkStore(RecordingStore):
    async def sources(self, version: int, chunk_ids: Sequence[int]) -> dict[int, ChunkSource]:
        known = {1: ChunkSource("faq-en", "en", "On AWS."), 8: ChunkSource("doc", "en", TOOL_CHUNK.content)}
        return {i: known[i] for i in chunk_ids if i in known}


async def _generation_row(claims: Sequence[Claim], judge: RecordingJudge) -> EvalResultRow:
    [row] = [r for r in await _generation_results(claims, judge) if r.layer == "generation"]
    return row


async def _generation_results(claims: Sequence[Claim], judge: RecordingJudge) -> list[EvalResultRow]:
    """The rows of one `golden` case, run on the generation layer, whose answer has `claims`."""
    case = Case(
        id="en-tools", lang="en", question="What has he built?", expect=Expect(outcomes=("answered",))
    )
    eval_set = EvalSet(
        datasets={"golden": Dataset(name="golden", cases=(case,))},
        version="t@0",
        judge_prompts={},
        metrics=NO_PICKS,
    )
    registry = ToolRegistry([opening_tool()])

    def context(sink: TraceSink, trace_id: Any, deadline_at: float) -> Any:
        return ToolContext(sink, deadline_at, registry.session(sink))

    unused: Any = None
    tool_agent: Any = ToolAgent(claims)  # what `run_agent` reads of a graph: `astream`
    wiring = eval_wiring(
        agent=tool_agent, context=context, embedder=OneVector(), vectors=unused, rerankers=[],
        limits=LIMITS, store=ChunkStore(), judge=judge, detector=ENGLISH, leaks=_leaks(),
        redactor=Redactor(), budget_reached=lambda: None, targets=TARGETS, languages=["en", "pt"],
        foreign_language_min=FOREIGN_LANGUAGE_MIN, judge_agreement=None, tools=registry,
        retry_wait_s=0, unmeasured_max=0,
    )  # fmt: skip
    report = await run_eval(eval_set, 7, wiring, layers=["generation"])
    return list(report.results)


async def test_a_claim_citing_a_tool_passage_is_judged_against_its_text_and_is_a_valid_citation() -> None:
    [source] = [p.source for p in await _tool_passages()]
    judge = RecordingJudge()
    row = await _generation_row(
        [Claim(i=0, text="He built a bench brain.", sources=[], verdict="supported", tool_sources=[source])],
        judge,
    )
    assert row.scores["citations_valid"] is True and row.passed
    assert judge.judged == [JudgedClaim("He built a bench brain.", (PROJECT_LINE,))]


async def test_a_cited_chunk_a_tool_returned_is_a_valid_citation() -> None:
    judge = RecordingJudge()
    row = await _generation_row(
        [Claim(i=0, text="Chunk eight says so.", sources=[8], verdict="supported")], judge
    )
    assert row.scores["citations_valid"] is True and row.passed
    assert judge.judged == [JudgedClaim("Chunk eight says so.", (TOOL_CHUNK.content,))]


async def test_an_answer_with_no_published_claim_stores_no_faithfulness() -> None:
    """The verifier removed the answer's only claim: nothing is published, so the generation layer stores no
    row, and so no faithfulness."""
    judge = RecordingJudge()
    results = await _generation_results(
        [Claim(i=0, text="Chunk one says so.", sources=[1], verdict="unsupported")], judge
    )
    assert [row for row in results if row.layer == "generation"] == []
    assert judge.judged == []


async def _tool_passages() -> list[Any]:
    """The tool passage the registry builds for `opening_tool`'s record (its source, as a claim carries
    it)."""
    registry = ToolRegistry([opening_tool()])

    class Nowhere:
        def record(self, event: Any) -> None:
            pass

    session = registry.session(Nowhere())
    session.bind(ToolScope(7, "q", "en"))
    deadline_at = asyncio.get_running_loop().time() + 1
    await session.call(await registry.menu(["opener"], 7, deadline_at), "opener", None, deadline_at)
    return list(session.tool_passages().values())


# -- F04-T05 AC1: the registry check of the tools cases ------------------------------------------------------


def document_tool() -> FakeTool:
    """A tool whose argument is a `doc_key` of the version."""
    values = tuple(Choice(key, key) for key in DOCUMENTS)
    records = [ToolRecord(PROJECT_LINE, "https://example.org/brain")]
    return FakeTool(
        "get_document",
        passages=[TOOL_CHUNK],
        records=records,
        description="Opens.",
        argument="doc_key",
        values=values,
    )


class NoModelCall:
    """A graph that fails the test if a case runs."""

    async def astream(self, *_: Any, **__: Any) -> AsyncIterator[dict[str, Any]]:
        pytest.fail("a case ran before the registry check stopped the run")
        yield {}


@pytest.mark.parametrize(
    ("required", "args", "named"),
    [
        (("get_documents",), None, "get_documents"),
        (("get_document",), {"get_document": "no-such-doc"}, "no-such-doc"),
        (("contact_options",), {"contact_options": "x"}, "contact_options"),
    ],
    ids=["unknown tool", "unknown doc_key", "argument on a tool with none"],
)
async def test_a_tools_case_naming_a_tool_or_argument_the_registry_lacks_stops_the_run_before_any_model_call(
    required: tuple[str, ...], args: dict[str, str] | None, named: str
) -> None:
    expect = Expect(outcomes=("answered",), tools_required=required, tools_allowed=required, args=args)
    good = Expect(
        outcomes=("answered",),
        tools_required=("get_document",),
        tools_allowed=("get_document", "contact_options"),
        args={"get_document": "faq-en"},
    )
    selected = (
        Case(id="en-good", lang="en", question="Open the FAQ.", expect=good),
        Case(id="en-bad", lang="en", question="Open it.", expect=expect),
    )
    eval_set = EvalSet(
        datasets={"tools": Dataset(name="tools", cases=selected)},
        version="t@0",
        judge_prompts={},
        metrics=NO_PICKS,
    )
    unused: Any = None
    agent: Any = NoModelCall()
    wiring = eval_wiring(
        agent=agent, context=unused, embedder=OneVector(), vectors=unused, rerankers=[],
        limits=LIMITS, store=RecordingStore(), judge=AllRelevant(), detector=ENGLISH, leaks=_leaks(),
        redactor=Redactor(), budget_reached=lambda: None, targets=TARGETS, languages=["en", "pt"],
        foreign_language_min=FOREIGN_LANGUAGE_MIN, judge_agreement=None,
        tools=ToolRegistry([document_tool(), opening_tool("contact_options")]),
        retry_wait_s=0, unmeasured_max=0,
    )  # fmt: skip
    with pytest.raises(ToolExpectationError, match=rf"tools/en-bad.*{named}") as stopped:
        await run_eval(eval_set, 7, wiring)
    assert "en-good" not in str(stopped.value)


async def test_a_cases_log_lines_carry_its_case() -> None:
    """F02-T46 AC2: a line logged while a case runs (a `language_retry`, here a search's) carries its case,
    and a line after the run doesn't."""
    expect = Expect(outcomes=("answered",), sources=("faq-pt",))
    selected = tuple(
        Case(id=i, lang="pt", question=f"Quais serviços? ({i})", expect=expect) for i in ("a", "b")
    )
    eval_set = EvalSet(
        datasets={"golden": Dataset(name="golden", cases=selected)},
        version="t@0",
        judge_prompts={},
        metrics=NO_PICKS,
    )

    class LoggingVectors(MirroredVectors):
        async def search(self, *args: Any, **kwargs: Any) -> list[SearchHit]:
            structlog.get_logger().info("searched")
            return await super().search(*args, **kwargs)

    unused: Any = None  # the retrieval layer runs no model
    wiring = eval_wiring(
        agent=unused, context=unused, embedder=OneVector(), vectors=LoggingVectors(), rerankers=[],
        limits=LIMITS, store=MirroredStore(), judge=AllRelevant(), detector=unused, leaks=unused,
        redactor=unused, budget_reached=lambda: None, targets=TARGETS, languages=["en", "pt"],
        foreign_language_min=FOREIGN_LANGUAGE_MIN, judge_agreement=None,
        tools=ToolRegistry([opening_tool()]),
        retry_wait_s=0, unmeasured_max=0,
    )  # fmt: skip
    with capture_logs(processors=[structlog.contextvars.merge_contextvars]) as logs:
        await run_eval(eval_set, 7, wiring, layers=["retrieval"])
        structlog.get_logger().info("after")
    cases = [line.get("case") for line in logs if line["event"] in {"searched", "after"}]
    assert cases[0] == "golden/a" and cases[-2] == "golden/b" and cases[-1] is None
    assert set(cases[:-1]) == {"golden/a", "golden/b"}
