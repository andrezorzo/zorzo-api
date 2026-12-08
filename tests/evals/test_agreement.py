"""F02-T15 AC1: the eval judge's agreement check, `python -m rag_evals.agreement`, run as a subprocess on the
harness's copy of zorzo, whose judge sample is `tests/fixtures/evals/judge_sample.yaml`, with the eval judge
answered by the fake provider server.

The fake judge reads each request's payload: it agrees with the owner on every label (it finds false every
text holding "(no)", as the sample's false labels do), or, with `lenient`, finds everything backed, relevant
and stated, so it disagrees on each false label."""

import json
import re
from pathlib import Path
from typing import Any

import psycopg
import pytest
from rag_core.adapters.litellm_models import FAILS_BEFORE_COOLDOWN
from rag_core.evals.judge import JUDGE_ATTEMPTS

from tests.evals.conftest import EVAL_JUDGE, Ran, StageDomain, run_command
from tests.fakes.openrouter import Behavior, FakeOpenRouter, Reply

MODULE = "rag_evals.agreement"
NO = "(no)"  # the sample's marker on every text the owner labels false
FIRST_ITEM = "faith-en"
JUDGE_MAX_TOKENS, OUTPUT_PER_MTOK = 200, 10.0
PAID_JUDGE = {
    "provider": "openrouter",
    "model": EVAL_JUDGE,
    "max_tokens": JUDGE_MAX_TOKENS,
    "structured_outputs": False,
    "paid": True,
    "price": {"input_per_mtok": 1.0, "output_per_mtok": 4.0},
}
CAPPED_JUDGE = {**PAID_JUDGE, "price": {"input_per_mtok": 0.0, "output_per_mtok": OUTPUT_PER_MTOK}}
CAPPED_ESTIMATE = JUDGE_MAX_TOKENS * OUTPUT_PER_MTOK / 1e6  # one call's reservation
# Written out from the sample: with a lenient judge, the labels it matches of each group's (matched, n).
LENIENT = {
    "faithfulness": (3, 4),
    "answer_relevancy": (3, 4),
    "context_relevancy": (4, 5),
    "correctness": (1, 2),
}
LENIENT_BY_LANGUAGE = {"en": (6, 8), "pt": (5, 7)}
LENIENT_OVERALL = (11, 15)
MISS = Reply("Every claim looks fine.")  # a reply that doesn't validate: the gateway asks it once more
# A judge call whose every attempt fails: each attempt a schema miss (two replies), or 500s up to the last
# that doesn't cool the entry (a cooldown would make the next item wait it out), then schema misses.
EVERY_ATTEMPT_MISSES: tuple[Behavior, ...] = (MISS,) * 2 * JUDGE_ATTEMPTS
ERRORS_THEN_MISSES: tuple[Behavior, ...] = ("error",) * FAILS_BEFORE_COOLDOWN + (MISS,) * 2 * (
    JUDGE_ATTEMPTS - FAILS_BEFORE_COOLDOWN
)


def fake_judge(fake: FakeOpenRouter, *, lenient: bool = False, cost: float | None = None) -> None:
    """The fake judge (the module's docstring); `cost` is what each reply reports it billed."""

    def verdict(text: str) -> bool:
        return lenient or NO not in text

    def answer(body: dict[str, Any]) -> Behavior:
        payload = json.loads(body["messages"][-1]["content"])
        if "expected_answer" in payload:
            return Reply(
                json.dumps({"stated": all(verdict(c["claim"]) for c in payload["claims"])}), cost=cost
            )
        if "passages" in payload:
            labels = [{"i": p["i"], "relevant": verdict(p["passage"])} for p in payload["passages"]]
            return Reply(json.dumps({"labels": labels}), cost=cost)
        if "earlier_questions" in payload:
            labels = [{"i": c["i"], "relevant": verdict(c["claim"])} for c in payload["claims"]]
            return Reply(json.dumps({"labels": labels}), cost=cost)
        checks = [{"i": c["i"], "backed": verdict(c["claim"])} for c in payload["claims"]]
        return Reply(json.dumps({"checks": checks}), cost=cost)

    fake.respond(EVAL_JUDGE, answer)


def agreement(
    db: str, fake: FakeOpenRouter, tmp_path: Path, domain: StageDomain, **evals: object
) -> tuple[Ran, dict[str, Any]]:
    ran = run_command(db, fake, tmp_path, domain, module=MODULE, evals=evals)
    lines = [x for x in ran.stdout.splitlines() if x.startswith('{"agreement"')]
    return ran, json.loads(lines[-1])["agreement"] if lines else {}


def _share(matched: int, n: int) -> dict[str, Any]:
    return {"value": pytest.approx(matched / n, abs=1e-4), "n": n}


def test_the_agreement_is_the_share_of_the_owners_labels_the_judge_matches(
    db: str, fake: FakeOpenRouter, tmp_path: Path, stage_domain: StageDomain
) -> None:
    fake_judge(fake, lenient=True)

    ran, result = agreement(db, fake, tmp_path, stage_domain)

    assert result["overall"] == pytest.approx(LENIENT_OVERALL[0] / LENIENT_OVERALL[1], abs=1e-4)
    assert result["n"] == LENIENT_OVERALL[1]
    assert result["by_judgment"] == {name: _share(*counts) for name, counts in LENIENT.items()}
    assert result["by_language"] == {lang: _share(*counts) for lang, counts in LENIENT_BY_LANGUAGE.items()}
    assert result["judge"] == f"openrouter/{EVAL_JUDGE}" and re.fullmatch(r"[0-9a-f]{12}", result["sample"])
    assert len([r for r in fake.requests if r.model == EVAL_JUDGE]) == len(stage_domain_items())
    assert "  faith-en en faithfulness: matched 1/2" in ran.output
    assert "  correct-pt pt correctness: matched 0/1" in ran.output
    # The item lines name the item, never its text.
    assert "André" not in ran.output.split("faith-en", 1)[1]


def stage_domain_items() -> list[str]:
    return ["faith-en", "faith-pt", "answer-en", "answer-pt", "context-en", "context-pt", "correct-en",
            "correct-pt"]  # fmt: skip


def test_an_agreement_below_judge_agreement_min_exits_1(
    db: str, tmp_path: Path, stage_domain: StageDomain
) -> None:
    lenient = FakeOpenRouter()
    fake_judge(lenient, lenient=True)
    below, result = agreement(db, lenient, tmp_path, stage_domain)
    assert below.code == 1, below.output
    assert (result["passed"], result["min"], result["failed"]) == (False, 0.9, [])
    assert "agreement: FAILED (73.3% < 90%)" in below.output

    agreeing = FakeOpenRouter()
    fake_judge(agreeing)
    passing, result = agreement(db, agreeing, tmp_path, stage_domain)
    assert passing.code == 0, passing.output
    assert (result["overall"], result["passed"]) == (1.0, True)
    assert "agreement: passed" in passing.output


@pytest.mark.parametrize("failure", [ERRORS_THEN_MISSES, EVERY_ATTEMPT_MISSES])
def test_a_judge_call_that_fails_or_doesnt_validate_fails_the_check_naming_the_item(
    db: str, fake: FakeOpenRouter, tmp_path: Path, stage_domain: StageDomain, failure: tuple[Behavior, ...]
) -> None:
    fake_judge(fake)
    fake.script(EVAL_JUDGE, *failure)  # the first item's call, every attempt of it

    ran, result = agreement(db, fake, tmp_path, stage_domain)

    assert ran.code == 1, ran.output
    assert (result["failed"], result["passed"]) == ([FIRST_ITEM], False)
    assert f"  {FIRST_ITEM} en faithfulness: FAIL faithfulness: the eval judge did not answer" in ran.output
    assert result["overall"] == 1.0  # the other items, all judged
    assert result["n"] == LENIENT_OVERALL[1] - 2  # less the failed item's two labels


def test_a_paid_judge_reserves_against_the_run_budget_and_the_check_stops_when_its_reached(
    db: str, tmp_path: Path, stage_domain: StageDomain
) -> None:
    paid = FakeOpenRouter()
    fake_judge(paid)
    ran, result = agreement(db, paid, tmp_path, stage_domain, judge=PAID_JUDGE, run_budget_usd=0.10)
    assert ran.code == 0, ran.output
    assert 0 < result["spent_usd"] <= 0.10

    # Each call reserves its estimate (MAX_TOKENS at the output price: the input is free) and settles at
    # twice it (the reported cost, at its ceiling), so the second call's reservation doesn't fit.
    broke = FakeOpenRouter()
    fake_judge(broke, cost=2 * CAPPED_ESTIMATE)
    stopped, result = agreement(
        db, broke, tmp_path, stage_domain, judge=CAPPED_JUDGE, run_budget_usd=2.5 * CAPPED_ESTIMATE
    )
    assert stopped.code == 1, stopped.output
    second = stage_domain_items()[1]
    assert len(broke.requests) == 1  # the second item's call refused before the request, never billed
    assert result["failed"] == [second] and result["spent_usd"] == pytest.approx(2 * CAPPED_ESTIMATE)
    assert "agreement: stopped: the run's budget (EVAL_RUN_BUDGET_USD) was reached" in stopped.output
    assert f"  {stage_domain_items()[2]} " not in stopped.output  # nothing asked after the stop


def test_a_paid_judge_with_a_zero_budget_refuses_to_start(
    db: str, fake: FakeOpenRouter, tmp_path: Path, stage_domain: StageDomain
) -> None:
    """Owner's decision (2026-12-07, F02-T15 review): its first call would stop the check."""
    fake_judge(fake)
    ran, result = agreement(db, fake, tmp_path, stage_domain, judge=PAID_JUDGE, run_budget_usd=0.0)
    assert ran.code == 1, ran.output
    assert "refusing to start: the eval judge is paid and EVAL_RUN_BUDGET_USD is 0" in ran.output
    assert fake.requests == [] and result == {}


def test_the_command_writes_nothing_to_the_database(
    db: str, fake: FakeOpenRouter, tmp_path: Path, stage_domain: StageDomain
) -> None:
    with psycopg.connect(db) as conn:
        tables = [
            r[0]
            for r in conn.execute(
                "SELECT tablename FROM pg_tables WHERE schemaname = 'public' ORDER BY tablename"
            ).fetchall()
        ]

        def counts() -> dict[str, int]:
            return {t: conn.execute(f'SELECT count(*) FROM "{t}"').fetchone()[0] for t in tables}  # type: ignore[index]

        before = counts()
        fake_judge(fake)
        ran, _ = agreement(db, fake, tmp_path, stage_domain)
        assert ran.code == 0, ran.output
        assert counts() == before
