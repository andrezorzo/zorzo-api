"""F02-T48 AC1 and AC3, at the runner's interface: a run that gives a verdict runs again each case that failed
to measure, after a wait, and a retry that measures takes the case's place (LLD "6.12 Eval run", "Retry")."""

import asyncio
from collections.abc import AsyncIterator
from dataclasses import replace
from typing import Any

import pytest
from rag_core.evals.metrics import CaseScore
from rag_core.evals.optional import NO_PICKS
from rag_core.evals.runner import EvalWiring, RunReport, report_lines, run_eval
from rag_core.events import Claim, Hit, Retrieval

from tests.evals.test_runner import ChunkStore
from tests.evals.test_targeted_run import EVAL_SET, AskedAgent, _case, _wiring

A, B, C, D = (_case(case_id).questions[0] for case_id in ("en-a", "en-b", "en-c", "en-d"))
ALWAYS = 99  # more asks than a run makes: the case never measures
RETRY_WAIT_S = 7.0  # any wait: the sleeps are recorded, never slept
PAUSE_S = 2.5


class FlakyAgent(AskedAgent):
    """A graph that answers each question with one supported claim, except the first asks of the questions in
    `failing` (question: how many), which end `degraded`; records each question asked."""

    def __init__(self, failing: dict[str, int]) -> None:
        super().__init__()
        self.failing = dict(failing)

    async def astream(
        self, given: dict[str, Any], *, context: Any, **__: Any
    ) -> AsyncIterator[dict[str, Any]]:
        question = given["question"]
        self.asked.append(question)
        if self.failing.get(question, 0) > 0:
            self.failing[question] -= 1
            yield {**given, "outcome": "degraded"}
            return
        context.sink.record(Retrieval(hits=[Hit(id=1, title="FAQ", score=1.0)], corpus_version=7))
        context.sink.record(Claim(i=0, text="He built it.", sources=[1], verdict="supported"))
        yield {**given, "outcome": "answered"}


def _flaky(failing: dict[str, int], **changes: Any) -> tuple[FlakyAgent, EvalWiring]:
    agent = FlakyAgent(failing)
    return agent, replace(_wiring(agent, ChunkStore()), **{"retry_wait_s": 0, "unmeasured_max": 0, **changes})


async def test_a_retry_replaces_the_cases_score_and_rows_in_place_in_run_order() -> None:
    agent, wiring = _flaky({B: 1})
    report = await run_eval(EVAL_SET, 7, wiring)
    assert agent.asked == [A, B, C, D, B]  # the main pass, then the retry
    ids = ["en-a", "en-b", "en-c", "en-d"]
    assert [s.case_id for s in report.scores] == ids
    assert report.scores[1].outcome == "answered"
    assert [r.question_id for r in report.results if r.layer == "end_to_end"] == ids
    rows = [r for r in report.results if r.question_id == "en-b"]
    assert [r.layer for r in rows] == ["end_to_end", "generation"]  # the retry's, one per layer
    assert rows[0].scores["outcome"] == "answered"
    assert report.metrics["failed_to_measure"] == []
    assert report.retried == {"golden/en-b": 1}


async def test_each_retry_round_waits_its_number_times_the_retry_wait(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    timeline: list[Any] = []  # the questions asked and the sleeps, in order

    async def sleep(seconds: float) -> None:
        timeline.append(seconds)

    monkeypatch.setattr(asyncio, "sleep", sleep)  # the runner calls `asyncio.sleep`
    agent, wiring = _flaky({B: ALWAYS, C: ALWAYS}, retry_wait_s=RETRY_WAIT_S)
    agent.asked = timeline
    report = await run_eval(EVAL_SET, 7, wiring, pause_s=PAUSE_S)
    assert timeline == [
        A, PAUSE_S, B, PAUSE_S, C, PAUSE_S, D,  # the main pass
        RETRY_WAIT_S, B, PAUSE_S, C,  # round 1
        2 * RETRY_WAIT_S, B, PAUSE_S, C,  # round 2, and no third
    ]  # fmt: skip
    assert report.retried == {"golden/en-b": 2, "golden/en-c": 2}
    assert report.metrics["failed_to_measure"] == ["golden/en-b", "golden/en-c"]
    assert report.metrics["retried"] == [
        {"case": "golden/en-b", "retries": 2},
        {"case": "golden/en-c", "retries": 2},
    ]


@pytest.mark.parametrize(
    ("options", "asked"),
    [
        ({"datasets": ["golden"]}, 1),
        ({"layers": ["end_to_end"]}, 1),
        ({"named": {"golden": frozenset({"en-b"})}}, 1),
        ({"subset": {"golden": frozenset({"en-b"})}, "run_kind": "nightly"}, 2),
    ],
    ids=["datasets", "one-layer", "named-cases", "nightly-subset"],
)
async def test_only_a_run_that_gives_a_verdict_retries(options: dict[str, Any], asked: int) -> None:
    agent, wiring = _flaky({B: 1})
    report = await run_eval(EVAL_SET, 7, wiring, **options)
    assert agent.asked.count(B) == asked
    retried = asked > 1
    assert report.retried == ({"golden/en-b": 1} if retried else {})
    assert report.metrics["retried"] == ([{"case": "golden/en-b", "retries": 1}] if retried else [])


async def test_a_reservation_refused_in_a_retry_stops_the_run_after_that_case() -> None:
    agent = FlakyAgent({B: ALWAYS, C: ALWAYS})
    reason = "the run's budget (EVAL_RUN_BUDGET_USD) was reached"

    def reached() -> str | None:
        return reason if agent.asked.count(B) > 1 else None  # the first retry's paid call didn't fit

    wiring = replace(_wiring(agent, ChunkStore()), budget_reached=reached)
    report = await run_eval(EVAL_SET, 7, wiring)
    assert agent.asked == [A, B, C, D, B]  # en-c is never retried
    assert report.stopped == reason and report.passed is False
    assert report.retried == {"golden/en-b": 1}
    assert [s.case_id for s in report.scores] == ["en-a", "en-b", "en-c", "en-d"]


def test_the_report_lists_each_retried_case_and_the_unmeasured_count() -> None:
    measured = CaseScore("golden", "pt-migracao", "pt", ("answered",), outcome="answered", answered=True)
    unmeasured = CaseScore("unanswerable", "en-rust", "en", ("abstained",), outcome="degraded")
    report = RunReport(
        "t@0",
        7,
        partial=False,
        scores=[measured, unmeasured],
        passed=False,
        unmeasured_max=0.02,
        picks=NO_PICKS,
    )
    report.retried = {"golden/pt-migracao": 1, "unanswerable/en-rust": 2}
    report.metrics = {"languages": {}, "failed_to_measure": ["unanswerable/en-rust"], "unmeasured_allowed": 0}
    lines = report_lines(report)
    at = lines.index("  failed to measure: unanswerable/en-rust")
    assert lines[at + 1 : at + 3] == [
        "  retried: golden/pt-migracao (pt): 1 retries, measured",
        "  retried: unanswerable/en-rust (en): 2 retries, not measured",
    ]
    assert lines[-2:] == [
        "  unmeasured: 1 of 2 cases, 0 allowed (EVAL_UNMEASURED_MAX 0.02)",
        "verdict: failed",
    ]
