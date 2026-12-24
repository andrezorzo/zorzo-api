"""F02-T47 AC4: the targeted run (LLD "6.12 Eval run", "Targeted run"): only the named cases, each a number of
times, stored nowhere, with each case's language match and outcomes in the report and the summary."""

import json
from collections.abc import AsyncIterator, Sequence
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest
from rag_core.evals.datasets import Case, Dataset, EvalSet, Expect, named_cases
from rag_core.evals.metrics import CaseScore, StepTime
from rag_core.evals.optional import NO_PICKS
from rag_core.evals.runner import EvalWiring, RunReport, report_lines, run_eval, save
from rag_core.events import Claim, Hit, Retrieval
from rag_core.ports import TraceSink
from rag_core.services.redact import Redactor
from rag_core.tools import ToolRegistry
from rag_evals.__main__ import _parse, _run_options

from tests.conftest import count_rows
from tests.evals.conftest import Ingested, StageDomain, eval_wiring, run_command
from tests.evals.test_harness import Script
from tests.evals.test_metrics import FOREIGN_LANGUAGE_MIN, TARGETS
from tests.evals.test_runner import (
    ENGLISH,
    AllRelevant,
    ChunkStore,
    OneVector,
    RecordingStore,
    ToolContext,
    _leaks,
)
from tests.fakes.agent import LIMITS
from tests.fakes.openrouter import FakeOpenRouter

REPEAT = 2
REPEATED = 5  # a `--repeat` the command line gives
ROUTE = "RouteResult"  # the `route` call's output schema
ARGPARSE_ERROR = 2  # argparse's exit code for a refused command line


def _case(case_id: str, lang: str = "en") -> Case:
    return Case(
        id=case_id,
        lang=lang,
        question=f"What has he built? ({case_id})",
        expect=Expect(outcomes=("answered",)),
    )


EVAL_SET = EvalSet(
    datasets={
        "golden": Dataset(name="golden", cases=(_case("en-a"), _case("en-b"), _case("en-c"))),
        "facts": Dataset(name="facts", cases=(_case("en-d"),)),
    },
    version="t@0",
    judge_prompts={},
    metrics=NO_PICKS,
)


def test_named_cases_keep_each_dataset_s_ids() -> None:
    assert named_cases(EVAL_SET, [("facts", "en-d"), ("golden", "en-c"), ("golden", "en-a")]) == {
        "facts": frozenset({"en-d"}),
        "golden": frozenset({"en-a", "en-c"}),
    }


def test_named_cases_refuse_an_unknown_id_and_a_repeat_naming_each() -> None:
    refs = [("golden", "en-a"), ("golden", "en-x"), ("facts", "en-a"), ("golden", "en-a")]
    with pytest.raises(ValueError) as refused:
        named_cases(EVAL_SET, refs)
    message = str(refused.value)
    assert "golden/en-x" in message and "facts/en-a" in message  # not in their datasets
    assert "golden/en-a named twice" in message


class AskedAgent:
    """A graph that retrieves chunk 1 and answers with one supported claim, recording each question."""

    def __init__(self) -> None:
        self.asked: list[str] = []

    async def astream(
        self, given: dict[str, Any], *, context: Any, **__: Any
    ) -> AsyncIterator[dict[str, Any]]:
        self.asked.append(given["question"])
        context.sink.record(Retrieval(hits=[Hit(id=1, title="FAQ", score=1.0)], corpus_version=7))
        context.sink.record(Claim(i=0, text="He built it.", sources=[1], verdict="supported"))
        yield {**given, "outcome": "answered"}


def _wiring(agent: AskedAgent, store: RecordingStore) -> EvalWiring:
    registry = ToolRegistry([])

    def context(sink: TraceSink, trace_id: Any, deadline_at: float) -> Any:
        return ToolContext(sink, deadline_at, registry.session(sink))

    unused: Any = None
    graph: Any = agent  # what `run_agent` reads of a graph: `astream`
    return eval_wiring(
        agent=graph, context=context, embedder=OneVector(), vectors=unused, rerankers=[],
        limits=LIMITS, store=store, judge=AllRelevant(), detector=ENGLISH, leaks=_leaks(),
        redactor=Redactor(), budget_reached=lambda: None, targets=TARGETS, languages=["en", "pt"],
        foreign_language_min=FOREIGN_LANGUAGE_MIN, judge_agreement=None, tools=registry,
        retry_wait_s=0, unmeasured_max=0,
    )  # fmt: skip


async def test_a_targeted_run_runs_the_named_cases_each_in_a_row_in_the_eval_sets_order() -> None:
    agent = AskedAgent()
    named = named_cases(EVAL_SET, [("facts", "en-d"), ("golden", "en-a")])
    report = await run_eval(EVAL_SET, 7, _wiring(agent, ChunkStore()), named=named, repeat=REPEAT)
    a, d = _case("en-a").questions[0], _case("en-d").questions[0]
    assert agent.asked == [a, a, d, d]
    ran = [(s.dataset, s.case_id) for s in report.scores]
    assert ran == [("golden", "en-a"), ("golden", "en-a"), ("facts", "en-d"), ("facts", "en-d")]
    assert report.partial and report.targeted and report.passed is None


async def test_a_targeted_run_is_never_stored_even_naming_every_case() -> None:
    every = [(name, case.id) for name, dataset in EVAL_SET.datasets.items() for case in dataset.cases]
    store = ChunkStore()
    whole = await run_eval(EVAL_SET, 7, _wiring(AskedAgent(), store))
    run_id, _ = await save(whole, store, model_config_version="c", judge_model="p/m", app_env="local")
    assert run_id is not None  # the same cases as a full run are stored
    store = ChunkStore()
    named = await run_eval(EVAL_SET, 7, _wiring(AskedAgent(), store), named=named_cases(EVAL_SET, every))
    stored = await save(named, store, model_config_version="c", judge_model="p/m", app_env="local")
    assert stored == (None, False)
    assert store.calls == []


@pytest.mark.parametrize(
    "options",
    [{"datasets": ["golden"]}, {"subset": {"golden": frozenset({"en-a"})}}, {"repeat": REPEAT}],
    ids=["datasets", "subset", "repeat-alone"],
)
async def test_named_cases_go_with_no_datasets_or_subset_and_repeat_only_with_them(
    options: dict[str, Any],
) -> None:
    named = named_cases(EVAL_SET, [("golden", "en-a")]) if "repeat" not in options else None
    with pytest.raises(ValueError):
        await run_eval(EVAL_SET, 7, _wiring(AskedAgent(), ChunkStore()), named=named, **options)


def _score(case_id: str, outcome: str, match: bool | None, lang: str = "pt") -> CaseScore:
    """One run of a case: answered with its language match, or another outcome, never measured."""
    return CaseScore(
        "golden",
        case_id,
        lang,
        ("answered",),
        outcome=outcome,
        answered=match is not None,
        language_match=match,
    )


TARGETED_SCORES = [
    _score("pt-a", "answered", True),
    _score("pt-a", "answered", False),
    _score("pt-a", "abstained", None),
    _score("en-b", "answered", True, lang="en"),
]


def test_the_targeted_report_gives_each_cases_language_match_and_outcomes() -> None:
    report = RunReport("t@0", 7, partial=True, scores=TARGETED_SCORES, targeted=True, picks=NO_PICKS)
    metric = {"value": 0.5, "target": 1.0, "n": 2, "passed": False}
    report.metrics = {
        "languages": {"pt": {"language_match": metric}},
        "failed_to_measure": ["golden/pt-c (degraded)"],
    }
    report.stopped = "the run's budget (EVAL_RUN_BUDGET_USD) was reached"
    assert report_lines(report) == [
        "eval set t@0 on corpus version 7: 4 cases",
        "  case golden/pt-a (pt): 3 runs; language match 1, missed 1, not measured 1;"
        " outcomes answered 2, abstained 1",
        "    run 1: answered; no step; no answer step",
        "    run 2: answered; no step; no answer step",
        "    run 3: abstained; no step; no answer step",
        "  case golden/en-b (en): 1 runs; language match 1, missed 0, not measured 0; outcomes answered 1",
        "    run 1: answered; no step; no answer step",
        "  failed to measure: golden/pt-c (degraded)",
        "stopped: the run's budget (EVAL_RUN_BUDGET_USD) was reached",
        "verdict: targeted run, not stored",
    ]  # no metric line: a gated metric of a few cases has no value in most languages
    assert report.summary()["partial"] is True
    assert report.summary()["targeted"] == [
        {"case": "golden/pt-a", "lang": "pt", "runs": 3, "language_match": 1, "language_missed": 1,
         "language_unmeasured": 1, "outcomes": {"answered": 2, "abstained": 1}},
        {"case": "golden/en-b", "lang": "en", "runs": 1, "language_match": 1, "language_missed": 0,
         "language_unmeasured": 0, "outcomes": {"answered": 1}},
    ]  # fmt: skip


def test_a_targeted_run_prints_each_runs_steps_and_rerank_level() -> None:
    # F05-T33: per run of a case, its outcome, `degraded` reason, steps in order with their times, the rerank
    # level and when `answer` started; ids only, never the question or the answer.
    paid, local = "openrouter/mongodb/rerank-2.5", "local/fake"
    answered = CaseScore(
        "golden", "pt-a", "pt", ("answered",), outcome="answered",
        spans=(
            StepTime("guard", 1_700, 0), StepTime("route", 700, 1_710), StepTime("retrieve", 40, 2_420),
            StepTime("rerank", 500, 2_470, level=paid), StepTime("answer", 3_000, 3_000),
        ),
    )  # fmt: skip
    cut = CaseScore(
        "golden", "pt-a", "pt", ("answered",), outcome="degraded", degraded_reason="deadline",
        spans=(StepTime("guard", 1_700, 0), StepTime("rerank", 5_800, 2_400, level=local)),
    )  # fmt: skip
    report = RunReport("t@0", 7, partial=True, scores=[answered, cut], targeted=True, picks=NO_PICKS)
    lines = report_lines(report)
    at = lines.index(
        "  case golden/pt-a (pt): 2 runs; language match 0, missed 0, not measured 2; outcomes answered 1,"
        " degraded 1"
    )
    assert lines[at + 1 : at + 3] == [
        f"    run 1: answered; guard 1700 ms, route 700 ms, retrieve 40 ms, rerank 500 ms ({paid}),"
        " answer 3000 ms; answer starts at 3000 ms",
        f"    run 2: degraded (deadline); guard 1700 ms, rerank 5800 ms ({local}); no answer step",
    ]


def test_a_run_that_isnt_targeted_has_no_targeted_summary() -> None:
    assert (
        "targeted" not in RunReport("t@0", 7, partial=True, scores=TARGETED_SCORES, picks=NO_PICKS).summary()
    )


TARGETED = ("--version", "1", "--case", "golden/pt-a", "--case", "facts/en-d")
STAGE = ("--stage", "route", "--candidate", "openrouter/test/route:free", "--results", "r")


@pytest.mark.parametrize(
    "args",
    [
        [*TARGETED, "--dataset", "golden"],
        ["--nightly", "--case", "golden/pt-a"],
        ["--nightly", "--repeat", "2"],
        [*TARGETED, *STAGE],
        ["--version", "1", "--repeat", "2"],
        [*TARGETED, "--repeat", "0"],
        ["--version", "1", "--case", "goldn/pt-a"],
        ["--version", "1", "--case", "golden/"],
        ["--version", "1", "--case", "golden"],
    ],
    ids=["dataset", "nightly-case", "nightly-repeat", "stage", "repeat-alone", "repeat-0", "unknown-dataset",
         "no-id", "no-slash"],
)  # fmt: skip
def test_the_targeted_options_refuse_what_they_dont_go_with(args: list[str]) -> None:
    with pytest.raises(SystemExit) as exited:
        _parse(args)
    assert exited.value.code == ARGPARSE_ERROR


def _repeat(args: Sequence[str]) -> int:
    """The runs of each case the command passes `run_eval` for `args`."""
    config: Any = SimpleNamespace(nightly=None, run_kind="pre_release")
    return _run_options(_parse(args), config).repeat


def test_the_targeted_options_parse_each_case_and_default_to_one_run() -> None:
    parsed = _parse(TARGETED)
    assert parsed.case == [("golden", "pt-a"), ("facts", "en-d")] and _repeat(TARGETED) == 1
    assert (
        _repeat([*TARGETED, "--repeat", str(REPEATED), "--layer", "generation", "--pause", "10"]) == REPEATED
    )
    split = _parse(["--version", "1", "--case", "golden/pt/a"]).case
    assert split == [("golden", "pt/a")]  # at the first `/`
    plain = _parse(["--version", "1"])
    assert plain.case is None and _repeat(["--version", "1"]) == 1
    assert _repeat(["--nightly"]) == 1


# -- Through the command, on the stage domain with the fake provider ----------------------------------------

EN_AWS, PT_INICIO = ("golden", "en-aws"), ("golden", "pt-inicio")


def _route_questions(fake: FakeOpenRouter) -> list[str]:
    """The question of each `route` call, in order: one per run of a single-question case."""
    return [
        json.loads(r.body["messages"][-1]["content"])["question"]
        for r in fake.requests
        if r.body.get("response_format", {}).get("json_schema", {}).get("schema", {}).get("title") == ROUTE
    ]


def test_a_targeted_run_runs_only_the_named_cases_each_the_given_number_of_times_and_stores_nothing(
    ingested: Ingested, fake: FakeOpenRouter, tmp_path: Path, stage_domain: StageDomain
) -> None:
    Script(fake, stage_domain.cases)
    ran = run_command(
        ingested.url, fake, tmp_path, stage_domain, "--version", str(ingested.version),
        "--case", "golden/pt-inicio", "--case", "golden/en-aws", "--repeat", str(REPEAT),
    )  # fmt: skip
    assert ran.code == 0, ran.output
    by_id = {(name, case.id): case for name, case in stage_domain.cases}
    en, pt = by_id[EN_AWS].questions[0], by_id[PT_INICIO].questions[0]
    assert _route_questions(fake) == [en, en, pt, pt]  # in the eval set's order, each twice in a row
    lines = ran.output.splitlines()
    for case, lang in ((EN_AWS, "en"), (PT_INICIO, "pt")):
        name = "/".join(case)
        tally = (
            f"  case {name} ({lang}): 2 runs; language match 2, missed 0, not measured 0; outcomes answered 2"
        )
        assert tally in lines
    assert "verdict: targeted run, not stored" in lines
    assert not [line for line in lines if " language_match: " in line]  # no metric line
    summary = ran.line("summary")
    assert summary["partial"] is True and summary["stored"] is False and summary["linked"] is False
    assert summary["cases"] == 2 * REPEAT
    assert summary["targeted"] == [
        {"case": "golden/en-aws", "lang": "en", "runs": 2, "language_match": 2, "language_missed": 0,
         "language_unmeasured": 0, "outcomes": {"answered": 2}},
        {"case": "golden/pt-inicio", "lang": "pt", "runs": 2, "language_match": 2, "language_missed": 0,
         "language_unmeasured": 0, "outcomes": {"answered": 2}},
    ]  # fmt: skip
    assert count_rows(ingested.url, "eval_runs") == 0  # nothing stored


def test_an_unknown_case_refuses_to_start_before_the_database_or_any_model_call(
    db: str, fake: FakeOpenRouter, tmp_path: Path, stage_domain: StageDomain
) -> None:
    ran = run_command(
        db, fake, tmp_path, stage_domain, "--version", "999",
        "--case", "golden/en-nowhere", "--case", "golden/en-aws", "--case", "golden/en-aws",
    )  # fmt: skip
    assert ran.code == 1, ran.output
    assert "refusing to start: no case golden/en-nowhere; golden/en-aws named twice" in ran.output
    assert "does not exist" not in ran.output  # the version was never looked up
    assert fake.requests == []
