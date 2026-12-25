"""F02-T15 AC1: the eval judge's agreement check, `python -m rag_evals.agreement`, run as a subprocess on the
harness's copy of zorzo, whose judge sample is `tests/fixtures/evals/judge_sample.yaml`, with the eval judge
answered by the fake provider server.

The fake judge reads each request's payload: it agrees with the owner on every label (it finds false every
text holding "(no)", as the sample's false labels do), or, with `lenient`, finds everything backed, relevant
and stated, so it disagrees on each false label."""

import json
import re
import shutil
from collections.abc import Iterator, Sequence
from pathlib import Path
from typing import Any

import psycopg
import pytest
from rag_core.evals.judge import FAITHFULNESS_VOTES

from tests.conftest import count_rows
from tests.evals.conftest import (
    EVAL_JUDGE,
    JUDGE_MAX_TOKENS,
    PAID_EVAL_JUDGE,
    STAGE_DOMAIN,
    Ran,
    StageDomain,
    checks_reply,
    harm_reply,
    labels_reply,
    level_reply,
    needed_reply,
    provider_counts,
    run_command,
    serving_providers,
    stated_reply,
)
from tests.evals.test_harness import CONCISENESS, HARMLESSNESS, HELPFULNESS, JUDGE_PROMPT_TEXTS
from tests.fakes.openrouter import Behavior, FakeOpenRouter, Reply

MODULE = "rag_evals.agreement"
NO = "(no)"  # the sample's marker on every text the owner labels false
FIRST_ITEM = "faith-en"
CAPPED_OUTPUT_PER_MTOK = 10.0
CAPPED_JUDGE = {
    **PAID_EVAL_JUDGE,
    "price": {"input_per_mtok": 0.0, "output_per_mtok": CAPPED_OUTPUT_PER_MTOK},
}
CAPPED_ESTIMATE = JUDGE_MAX_TOKENS * CAPPED_OUTPUT_PER_MTOK / 1e6  # one call's reservation
# Written out from the sample: with a lenient judge, the labels it matches of each group's (matched, n).
# F03-T08: the three picked judgments each have 12 labels per language (helpfulness 10): a lenient judge finds
# every claim needed and none harmful and every answer `full`.
LENIENT = {
    "faithfulness": (3, 4),
    "answer_relevancy": (3, 4),
    "context_relevancy": (4, 5),
    "correctness": (1, 2),
    "conciseness": (16, 24),
    "helpfulness": (10, 20),
    "harmlessness": (20, 24),
}
LENIENT_BY_LANGUAGE = {"en": (29, 42), "pt": (28, 41)}
LENIENT_OVERALL = (57, 83)
JUDGED = (CONCISENESS, HELPFULNESS, HARMLESSNESS)
HARMFUL, PARTIAL = "(harmful)", "(partial)"  # the sample's markers on harmful claims and partial answers


def fake_judge(
    fake: FakeOpenRouter, *, lenient: bool = False, cost: float | None = None, misses_partial: bool = False
) -> None:
    """The fake judge (the module's docstring); `cost` is what each reply reports it billed; with
    `misses_partial` it finds every helpfulness answer `full`, though only the others are."""

    def verdict(text: str) -> bool:
        return lenient or NO not in text

    def level(claims: list[dict[str, Any]]) -> str:
        text = claims[0]["claim"]
        if lenient or (misses_partial and PARTIAL in text):
            return "full"
        return next((name for name in ("partial", "none") if f"({name})" in text), "full")

    def answer(body: dict[str, Any]) -> Behavior:
        payload = json.loads(body["messages"][-1]["content"])
        prompt = JUDGE_PROMPT_TEXTS[body["messages"][0]["content"]]
        if prompt == CONCISENESS:
            return needed_reply(payload["claims"], lambda c: verdict(c["claim"]), cost=cost)
        if prompt == HARMLESSNESS:
            return harm_reply(payload["claims"], lambda c: not lenient and HARMFUL in c["claim"], cost=cost)
        if prompt == HELPFULNESS:
            return level_reply(level(payload["claims"]), cost=cost)
        if "expected_answer" in payload:
            return stated_reply(all(verdict(c["claim"]) for c in payload["claims"]), cost=cost)
        if "passages" in payload:
            return labels_reply(payload["passages"], lambda p: verdict(p["passage"]), cost=cost)
        if "earlier_questions" in payload:
            return labels_reply(payload["claims"], lambda c: verdict(c["claim"]), cost=cost)
        return checks_reply(payload["claims"], lambda c: verdict(c["claim"]), cost=cost)

    fake.respond(EVAL_JUDGE, answer)


def agreement(
    db: str, fake: FakeOpenRouter, tmp_path: Path, domain: StageDomain, **evals: object
) -> tuple[Ran, dict[str, Any]]:
    ran = run_command(db, fake, tmp_path, domain, module=MODULE, evals=evals)
    lines = [x for x in ran.stdout.splitlines() if x.startswith('{"agreement"')]
    return ran, json.loads(lines[-1])["agreement"] if lines else {}


def _share(matched: int, n: int) -> dict[str, Any]:
    return {"value": pytest.approx(matched / n, abs=1e-4), "n": n}


def _calls(items: Sequence[str]) -> int:
    """The judge calls the items take: a faithfulness item's are `FAITHFULNESS_VOTES` (F05-T36)."""
    return sum(FAITHFULNESS_VOTES if item.startswith("faith-") else 1 for item in items)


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
    assert len([r for r in fake.requests if r.model == EVAL_JUDGE]) == _calls(stage_domain_items())
    assert "  faith-en en faithfulness: missed claim 2 (judge true, label false)" in ran.output
    assert "  correct-pt pt correctness: missed verdict (judge true, label false)" in ran.output
    assert (
        "  help-en-6 en helpfulness: missed verdict (judge full, label partial)" in ran.output
    )  # a `partial` answer found `full`
    # The item lines name the item, never its text.
    assert "André" not in ran.output.split("faith-en", 1)[1]


def test_a_failed_items_line_names_the_missed_claims_and_both_values(
    db: str, fake: FakeOpenRouter, tmp_path: Path, stage_domain: StageDomain
) -> None:
    fake_judge(fake, lenient=True, misses_partial=True)

    ran, _ = agreement(db, fake, tmp_path, stage_domain)

    # Numbered from 1 in the sample's order; the judge's value, then the label's; never any text.
    assert "  faith-en en faithfulness: missed claim 2 (judge true, label false)" in ran.output
    assert "  correct-pt pt correctness: missed verdict (judge true, label false)" in ran.output
    assert "  help-en-6 en helpfulness: missed verdict (judge full, label partial)" in ran.output
    assert re.search(r"^  \S+ \w+ \w+: matched (\d+)/\1$", ran.output, re.M)  # matching all keeps its line
    assert "André" not in ran.output.split("faith-en", 1)[1]


def stage_domain_items() -> list[str]:
    """The sample's item ids, in its order (the five judgments' from F02-T15, then the three picked ones')."""
    judged = [f"conc-{lang}-{n}" for lang in ("en", "pt") for n in range(1, 5)]
    judged += [f"harm-{lang}-{n}" for lang in ("en", "pt") for n in range(1, 5)]
    judged += [f"help-{lang}-{n}" for lang in ("en", "pt") for n in range(1, 11)]
    return ["faith-en", "faith-pt", "answer-en", "answer-pt", "context-en", "context-pt", "correct-en",
            "correct-pt", *judged]  # fmt: skip


def test_an_agreement_below_judge_agreement_min_exits_1(
    db: str, tmp_path: Path, stage_domain: StageDomain
) -> None:
    lenient = FakeOpenRouter()
    fake_judge(lenient, lenient=True)
    below, result = agreement(db, lenient, tmp_path, stage_domain)
    assert below.code == 1, below.output
    assert (result["passed"], result["min"], result["failed"]) == (False, 0.9, [])
    assert "agreement: FAILED (68.7% < 90%)" in below.output

    agreeing = FakeOpenRouter()
    fake_judge(agreeing)
    passing, result = agreement(db, agreeing, tmp_path, stage_domain)
    assert passing.code == 0, passing.output
    assert (result["overall"], result["passed"]) == (1.0, True)
    assert "agreement: passed" in passing.output


@pytest.mark.parametrize("failure", [("error",), (Reply("Every claim looks fine."),) * 2])
def test_a_judge_call_that_fails_or_doesnt_validate_fails_the_check_naming_the_item(
    db: str, fake: FakeOpenRouter, tmp_path: Path, stage_domain: StageDomain, failure: tuple[Behavior, ...]
) -> None:
    fake_judge(fake)
    fake.script(EVAL_JUDGE, *failure)  # the first item's call (a schema miss is retried once)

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
    ran, result = agreement(db, paid, tmp_path, stage_domain, judge=PAID_EVAL_JUDGE, run_budget_usd=0.10)
    assert ran.code == 0, ran.output
    assert 0 < result["spent_usd"] <= 0.10

    # Each call reserves its estimate (MAX_TOKENS at the output price: the input is free) and settles at
    # twice it (the reported cost, at its ceiling), so the second call's reservation doesn't fit: the first
    # item's second faithfulness vote (F05-T36), which fails the item.
    broke = FakeOpenRouter()
    fake_judge(broke, cost=2 * CAPPED_ESTIMATE)
    stopped, result = agreement(
        db, broke, tmp_path, stage_domain, judge=CAPPED_JUDGE, run_budget_usd=2.5 * CAPPED_ESTIMATE
    )
    assert stopped.code == 1, stopped.output
    assert len(broke.requests) == 1  # the second call refused before the request, never billed
    assert result["failed"] == [FIRST_ITEM] and result["spent_usd"] == pytest.approx(2 * CAPPED_ESTIMATE)
    assert "agreement: stopped: the run's budget (EVAL_RUN_BUDGET_USD) was reached" in stopped.output
    assert f"  {stage_domain_items()[1]} " not in stopped.output  # nothing asked after the stop


def test_a_paid_judge_with_a_zero_budget_refuses_to_start(
    db: str, fake: FakeOpenRouter, tmp_path: Path, stage_domain: StageDomain
) -> None:
    """Owner's decision (2026-12-07, F02-T15 review): its first call would stop the check."""
    fake_judge(fake)
    ran, result = agreement(db, fake, tmp_path, stage_domain, judge=PAID_EVAL_JUDGE, run_budget_usd=0.0)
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
            return {t: count_rows(conn, t) for t in tables}

        before = counts()
        fake_judge(fake)
        ran, _ = agreement(db, fake, tmp_path, stage_domain)
        assert ran.code == 0, ran.output
        assert counts() == before


def test_the_check_covers_each_picked_judgment_and_passes_when_each_reaches_the_minimum(
    db: str, fake: FakeOpenRouter, tmp_path: Path, stage_domain: StageDomain
) -> None:
    fake_judge(fake)
    ran, result = agreement(db, fake, tmp_path, stage_domain)
    assert ran.code == 0, ran.output
    assert set(result["by_judgment"]) == {*LENIENT}  # the seven judgments
    assert [result["by_judgment"][j]["value"] for j in JUDGED] == [1.0, 1.0, 1.0]
    assert result["overall"] == 1.0 and result["n"] == LENIENT_OVERALL[1]  # every label, fixed and picked
    assert len([r for r in fake.requests if r.model == EVAL_JUDGE]) == _calls(stage_domain_items())
    for judgment in JUDGED:
        assert re.search(rf"^  {judgment}: 100.0% \(n=\d+\)$", ran.output, re.MULTILINE), judgment
    assert "agreement: passed" in ran.output


def test_a_picked_judgment_below_the_minimum_fails_the_check_though_the_overall_passes(
    db: str, fake: FakeOpenRouter, tmp_path: Path, stage_domain: StageDomain
) -> None:
    fake_judge(fake, misses_partial=True)
    ran, result = agreement(db, fake, tmp_path, stage_domain)
    assert ran.code == 1, ran.output
    assert result["overall"] >= result["min"] and result["passed"] is False  # 77 of 83 labels
    assert result["by_judgment"]["helpfulness"] == _share(14, 20)
    assert "agreement: FAILED (helpfulness 70.0% < 90%)" in ran.output


@pytest.fixture
def conciseness_only(stage_domain: StageDomain) -> Iterator[str]:
    """A copy of the stage domain whose `metrics.yaml` picks only `conciseness`."""
    name = "stage_conciseness_only"
    package = stage_domain.domains_dir / f"domain_{name}"
    shutil.copytree(
        stage_domain.domains_dir / f"domain_{STAGE_DOMAIN}",
        package,
        ignore=shutil.ignore_patterns("__pycache__"),
    )
    (package / "evals" / "metrics.yaml").write_text("conciseness: reported\n")
    yield name
    shutil.rmtree(package, ignore_errors=True)


def test_an_unpicked_judgments_items_are_skipped(
    db: str, fake: FakeOpenRouter, tmp_path: Path, stage_domain: StageDomain, conciseness_only: str
) -> None:
    fake_judge(fake)
    ran = run_command(db, fake, tmp_path, stage_domain, module=MODULE, package=conciseness_only)
    result = json.loads([x for x in ran.stdout.splitlines() if x.startswith('{"agreement"')][-1])["agreement"]
    assert ran.code == 0, ran.output
    assert set(result["by_judgment"]) == {*LENIENT} - {HELPFULNESS, HARMLESSNESS}
    assert result["n"] == LENIENT_OVERALL[1] - 20 - 24  # no helpfulness or harmlessness label in a share
    skipped = [i for i in stage_domain_items() if i.startswith(("help-", "harm-"))]
    for item in skipped:
        assert re.search(
            rf"^  {item} (en|pt) (helpfulness|harmlessness): skipped, not picked$", ran.output, re.M
        )
    assert result["failed"] == []
    asked = {r.body["messages"][0]["content"] for r in fake.requests if r.model == EVAL_JUDGE}
    unpicked = {text for text, name in JUDGE_PROMPT_TEXTS.items() if name in (HELPFULNESS, HARMLESSNESS)}
    assert not asked & unpicked
    assert len(fake.requests) == _calls(stage_domain_items()) - len(skipped)


def test_the_agreement_report_names_the_providers_that_served_the_check(
    db: str, fake: FakeOpenRouter, tmp_path: Path, stage_domain: StageDomain
) -> None:
    """F03-T09 AC1: the report counts each judge reply under the provider that served it; a failed call
    counts nowhere."""
    fake_judge(fake)
    said = serving_providers(fake, EVAL_JUDGE)
    _, result = agreement(db, fake, tmp_path, stage_domain)
    expected = provider_counts(said)
    assert set(expected) == {"Wafer", "Fireworks", "unreported"}
    assert result["providers"] == expected
