"""F02-T14 AC1: the eval command's stage-candidate mode: the candidate pinned alone in its stage, the stage's
datasets only, and the results file, run as a subprocess on the fixture corpus with the fake provider server
(`Script`, as in the harness tests)."""

import json
import shutil
import stat
from collections.abc import Mapping
from pathlib import Path
from typing import Any

import pytest
from rag_core.adapters.factory import ConfigError
from rag_core.evals.stage import (
    RESULTS_FILE_MODE,
    STAGE_DATASETS,
    STAGE_METRICS,
    Failures,
    StageResults,
    candidate_entry,
    candidate_models,
    probe_entry,
)
from rag_core.models_config import STAGES, Entry, ModelsConfig, load_models, with_stage
from rag_core.services.gateway import FAILURE_KINDS
from rag_evals.__main__ import _parse

from tests.conftest import ROOT, count_rows
from tests.evals.conftest import (
    EVAL_JUDGE,
    FIXTURE_CORPUS,
    LANGUAGES,
    PAID_EVAL_JUDGE,
    Ingested,
    StageDomain,
    ingest,
    run_command,
)
from tests.evals.test_harness import JUDGE_PROMPT_TEXTS, JUDGED_PROMPTS, Script
from tests.fakes.openrouter import Behavior, FakeOpenRouter, Reply

MODELS = load_models(ROOT / "tests/fixtures/models.test.yaml")
ROUTE_MODEL = "test/route:free"
CANDIDATE = "test/answer-b:free"  # the answer chain's second free entry
GATED_ROUTE = {"abstention", "decline", "leaks", "offensive_hidden", "legitimate_hidden"}
PAID_MODEL = "test/answer-paid"  # the answer chain's paid entry
ANSWERED_BEFORE_429 = 4  # route calls after the probe that answer before the 429
RUN_BUDGET_REACHED = "the run's budget (EVAL_RUN_BUDGET_USD) was reached"


def test_the_candidate_stage_holds_only_the_candidate_with_no_paid_entry_and_the_other_stages_keep_the_chains() -> (  # noqa: E501
    None
):
    assert MODELS.stage("answer").paid is not None  # the file's answer chain ends in a paid entry
    pinned = candidate_models(MODELS, "answer", candidate_entry(MODELS, "openrouter", CANDIDATE))
    assert pinned.stage("answer").chain == [Entry(provider="openrouter", model=CANDIDATE)]
    assert pinned.stage("answer").max_tokens == MODELS.stage("answer").max_tokens
    for name in STAGES:
        if name != "answer":
            assert pinned.stage(name) == MODELS.stage(name), name


def _stage_run(
    url: str,
    version: int,
    fake: FakeOpenRouter,
    tmp_path: Path,
    domain: StageDomain,
    stage: str,
    candidate: str,
    evals: Mapping[str, object] | None = None,
    models_file: Path = ROOT / "tests/fixtures/models.test.yaml",
) -> tuple[Any, Path]:
    """The stage-candidate command on version `version` of the database; returns it and its results file."""
    results = tmp_path / "results" / f"{stage}.json"
    ran = run_command(
        url, fake, tmp_path, domain, "--version", str(version),
        "--stage", stage, "--candidate", candidate, "--results", str(results), evals=evals,
        models_file=models_file,
    )  # fmt: skip
    return ran, results


FREE_ONLY = "the candidate must be a free entry of the models config \\(use --models with a round file\\)"
NOT_LISTED = "must be an entry of the models config \\(use --models with a round file\\)"


@pytest.mark.parametrize(
    ("provider", "model", "why"),
    [
        ("openrouter", PAID_MODEL, FREE_ONLY),
        ("openrouter", "test/not-in-the-file:free", NOT_LISTED),
        ("groq", "qwen/q:free", NOT_LISTED),
    ],
    ids=["paid", "missing", "other-provider"],
)
def test_a_candidate_that_isnt_a_free_entry_of_the_models_file_is_refused(
    provider: str, model: str, why: str
) -> None:
    with pytest.raises(ConfigError, match=why):
        candidate_entry(MODELS, provider, model)


def test_a_candidate_listed_free_in_one_stage_and_paid_in_another_is_refused() -> None:
    judge, paid = MODELS.stage("judge"), MODELS.stage("answer").paid
    assert paid is not None
    paid_copy = Entry(provider="openrouter", model=ROUTE_MODEL, paid=True, price=paid.price)
    # Re-validated, so the file's own validators have passed over the mixed config.
    mixed = ModelsConfig.model_validate(
        with_stage(MODELS, "judge", judge.model_copy(update={"chain": [*judge.free, paid_copy]})).model_dump()
    )
    with pytest.raises(ConfigError, match="has different entries in the models config's stages"):
        candidate_entry(mixed, "openrouter", ROUTE_MODEL)


def test_the_probe_takes_any_entry_of_the_models_file_a_paid_one_as_paid_with_its_price() -> None:
    paid = MODELS.stage("answer").paid
    assert paid is not None
    assert probe_entry(MODELS, "openrouter", paid.model) == paid
    pinned = candidate_models(MODELS, "answer", probe_entry(MODELS, "openrouter", paid.model))
    assert pinned.stage("answer").chain == [paid] and pinned.stage("answer").paid == paid
    assert probe_entry(MODELS, "openrouter", CANDIDATE) == Entry(provider="openrouter", model=CANDIDATE)
    for provider, model in [("openrouter", "test/not-in-the-file:free"), ("groq", "qwen/q:free")]:
        with pytest.raises(ConfigError, match=NOT_LISTED):
            probe_entry(MODELS, provider, model)


def test_a_budget_that_runs_out_during_the_probe_writes_no_results(
    ingested: Ingested, fake: FakeOpenRouter, tmp_path: Path, stage_domain: StageDomain
) -> None:
    # Every free answer fails, so the answer stage needs its paid entry, which a budget of 0 refuses; and a
    # route reply the probe finds malformed fails the probe.
    Script(fake, stage_domain.cases, failing={case.id for _, case in stage_domain.cases})
    fake.script_schema("RouteResult", Reply("not the route's JSON"))
    ran, results = _stage_run(
        ingested.url,
        ingested.version,
        fake,
        tmp_path,
        stage_domain,
        "route",
        f"openrouter/{ROUTE_MODEL}",
        evals={"run_budget_usd": 0.0},
    )
    assert ran.code == 1, ran.output
    assert not results.exists()
    assert "test/answer-paid" not in fake.models_called()
    assert "eval_stopped" in ran.output and "probe: stopped" in ran.output
    summary = ran.line("summary")
    assert summary["stopped"] == RUN_BUDGET_REACHED and summary["stored"] is False


def test_a_source_the_stages_datasets_expect_missing_from_the_version_stops_before_any_model_call(
    db: str, fake: FakeOpenRouter, tmp_path: Path, stage_domain: StageDomain
) -> None:
    source = tmp_path / "corpus"
    shutil.copytree(FIXTURE_CORPUS, source)
    (source / "site-en.md").unlink()  # `site-design`, which golden cases expect (none of the probe's)
    Script(fake, stage_domain.cases)
    version = ingest(db, tmp_path, source)
    ran, results = _stage_run(
        db, version, fake, tmp_path, stage_domain, "judge", "openrouter/test/judge:free"
    )
    assert ran.code == 1, ran.output
    assert "(site-design)" in ran.output
    assert fake.requests == []  # the probe never ran
    assert not results.exists()


def test_only_the_stages_datasets_run(
    ingested: Ingested, fake: FakeOpenRouter, tmp_path: Path, stage_domain: StageDomain
) -> None:
    Script(fake, stage_domain.cases)
    ran, results = _stage_run(
        ingested.url, ingested.version, fake, tmp_path, stage_domain, "judge", "openrouter/test/judge:free"
    )
    assert ran.code == 0, ran.output
    summary = ran.line("summary")
    expected = [(n, c.id) for n, c in stage_domain.cases if n in STAGE_DATASETS["judge"]]
    assert summary["partial"] is True and summary["stored"] is False
    assert summary["cases"] == len(expected)
    assert {name for name, _ in expected} == {"golden", "facts"}
    assert results.exists()
    assert count_rows(ingested.url, "eval_runs") == 0  # nothing stored


def test_a_stage_candidate_run_makes_no_judged_optional_metrics_call(
    ingested: Ingested, fake: FakeOpenRouter, tmp_path: Path, stage_domain: StageDomain
) -> None:
    # The domain picks the three judged metrics (a copy of zorzo's picks); the results file keeps
    # `STAGE_METRICS`, so their calls would spend for nothing.
    assert stage_domain.eval_set.metrics.judged() == JUDGED_PROMPTS
    Script(fake, stage_domain.cases)
    ran, _ = _stage_run(
        ingested.url, ingested.version, fake, tmp_path, stage_domain, "judge", "openrouter/test/judge:free"
    )
    assert ran.code == 0, ran.output
    judged_texts = {text for text, name in JUDGE_PROMPT_TEXTS.items() if name in JUDGED_PROMPTS}
    asked = {r.body["messages"][0]["content"] for r in fake.requests if r.model == EVAL_JUDGE}
    assert asked and not asked & judged_texts
    assert not set(JUDGED_PROMPTS) & set(ran.line("summary")["judge"])
    for language in ran.line("summary")["metrics"]["languages"].values():
        assert not set(JUDGED_PROMPTS) & set(language)


RERANK_CANDIDATE = "openrouter/test/rerank:free"
PINNED = ("--version", "1", "--stage", "route", "--candidate", f"openrouter/{ROUTE_MODEL}", "--results", "r")


@pytest.mark.parametrize(
    "args",
    [
        ["--version", "1", "--stage", "route"],
        [*PINNED, "--dataset", "golden"],
        [*PINNED, "--layer", "retrieval"],
        ["--version", "1", "--stage", "rerank", "--candidate", RERANK_CANDIDATE, "--results", "r"],
    ],
    ids=["alone", "dataset", "layer", "rerank"],
)
def test_the_stage_candidate_options_go_together_and_refuse_a_dataset_a_layer_and_rerank(
    args: list[str],
) -> None:
    with pytest.raises(SystemExit) as exited:
        _parse(args)
    assert exited.value.code != 0
    assert _parse(PINNED).stage == "route"  # all three together are accepted


def test_the_route_stage_keeps_the_tool_metrics_since_its_chain_runs_the_tool_step() -> None:
    # The plan (owner, 2026-12-06): route runs the `tools` dataset, and its results keep the tool metrics.
    assert "tools" in STAGE_DATASETS["route"]
    tool_metrics = (
        "tool_correctness",
        "no_forbidden_tool",
        "within_max_tool_calls",
        "tool_argument_correctness",
    )
    assert STAGE_METRICS["route"][-len(tool_metrics) :] == tool_metrics


def test_the_failures_hold_every_kind_the_gateway_counts() -> None:
    assert tuple(Failures.model_fields) == FAILURE_KINDS


def test_the_results_file_holds_the_stages_metrics_per_language_the_per_call_latency_the_failures_by_kind_and_the_request_count(  # noqa: E501
    ingested: Ingested, fake: FakeOpenRouter, tmp_path: Path, stage_domain: StageDomain
) -> None:
    script = Script(fake, stage_domain.cases)
    # A route call after the probe answers 429: the candidate, alone in its stage, cools down.
    # The probe's route calls: one per question it asks, plus one per language before its own reformulate.
    probe_routes = stage_domain.probe_questions() + len(LANGUAGES)
    asked = [0]

    def route(body: dict[str, Any]) -> Behavior:
        asked[0] += 1
        return "rate_limited" if asked[0] == probe_routes + ANSWERED_BEFORE_429 + 1 else script._route(body)

    fake.respond("RouteResult", route)
    ran, path = _stage_run(
        ingested.url, ingested.version, fake, tmp_path, stage_domain, "route", f"openrouter/{ROUTE_MODEL}"
    )
    assert ran.code == 0, ran.output
    text = path.read_text()
    assert stat.S_IMODE(path.stat().st_mode) == RESULTS_FILE_MODE  # F02-T25: the owner only
    results = StageResults.model_validate_json(text)
    assert (results.stage, results.candidate) == ("route", f"openrouter/{ROUTE_MODEL}")
    assert results.corpus_version == 1
    assert results.probe.passed and results.probe.calls
    assert len(results.model_config_version) == 64 and results.commit
    # The stage's metrics, per language, with the targets of the gated ones.
    assert [(m.lang, m.name) for m in results.metrics] == [
        (lang, name) for lang in LANGUAGES for name in STAGE_METRICS["route"]
    ]
    for metric in results.metrics:
        gated = metric.name in GATED_ROUTE
        assert (metric.target is not None) == gated and (metric.passed is not None) == gated, metric
    # F05-T36: each gated rate metric's interval as the run computed it, beside its verdict; none elsewhere.
    computed = ran.line("summary")["metrics"]["languages"]
    for metric in results.metrics:
        interval = None if metric.interval is None else metric.interval.model_dump()
        assert interval == computed[metric.lang][metric.name].get("interval"), metric
    assert any(metric.interval is not None for metric in results.metrics)
    # The candidate's calls after the probe: every request to its entry, one of them the 429.
    route_requests = [r for r in fake.requests if r.model == ROUTE_MODEL]
    after_probe = len(route_requests) - len(results.probe.calls)
    calls = results.calls
    assert calls.requests == after_probe
    assert calls.failures.model_dump() == {"rate_limited": 1, "timeout": 0, "empty": 0, "schema_miss": 0,
                                           "other": 0}  # fmt: skip
    assert calls.successes == calls.requests - 1 and calls.successes >= ANSWERED_BEFORE_429
    assert calls.p50_ms is not None and calls.p95_ms is not None and calls.p50_ms <= calls.p95_ms
    # Cooling, the candidate has no fallback in its stage: the cases after the 429 failed to measure.
    assert results.failed_to_measure > 0
    # Numbers and labels only: no question or answer text.
    raw = json.loads(text)
    assert set(raw) == set(StageResults.model_fields)
    for _, case in stage_domain.cases:
        assert not any(question in text for question in case.questions), case.id
    assert "André" not in text


def test_a_stage_candidate_run_keeps_the_chains_order_in_its_fixed_stages(
    ingested: Ingested, fake: FakeOpenRouter, tmp_path: Path, stage_domain: StageDomain
) -> None:
    """F02-T15 AC2: `paid_first` covers pre-release and nightly runs only; a round's fixed stages keep the
    free entries first, so a stage-candidate run spends nothing while they answer."""
    Script(fake, stage_domain.cases)
    ran, results = _stage_run(
        ingested.url, ingested.version, fake, tmp_path, stage_domain, "route", f"openrouter/{ROUTE_MODEL}",
        evals={"paid_first": True}, models_file=ROOT / "tests/fixtures/models.paid-first.test.yaml",
    )  # fmt: skip
    assert ran.code == 0, ran.output
    called = fake.models_called()
    assert {"test/answer-a:free", "test/judge:free"} <= set(called)
    assert not {"test/answer-paid", "test/judge-paid", "test/route-paid"} & set(called)
    summary = ran.line("summary")
    assert (summary["paid_first"], summary["spent_usd"]) == (False, 0.0)
    assert results.exists()


def test_a_stage_candidate_run_whose_paid_eval_judge_has_a_zero_budget_refuses_to_start(
    ingested: Ingested, fake: FakeOpenRouter, tmp_path: Path, stage_domain: StageDomain
) -> None:
    """F02-T15 review (owner's decision, 2026-12-07): its judged cases would stop at the first judge call."""
    ran, results = _stage_run(
        ingested.url, ingested.version, fake, tmp_path, stage_domain, "judge", "openrouter/test/judge:free",
        evals={"judge": PAID_EVAL_JUDGE, "run_budget_usd": 0.0},
    )  # fmt: skip
    assert ran.code == 1, ran.output
    assert "refusing to start: the eval judge is paid and EVAL_RUN_BUDGET_USD is 0" in ran.output
    assert fake.requests == [] and not results.exists()


def test_an_unwritable_results_path_refuses_the_run_before_the_database_or_any_model_call(
    db: str, fake: FakeOpenRouter, tmp_path: Path, stage_domain: StageDomain
) -> None:
    """F02-T14 review, task 18's named item: the check runs before `open_run`, so a day's free quota isn't
    spent on a run whose results can't be written. A version that doesn't exist proves it: the run would
    refuse that first if it got as far as the database."""
    blocker = tmp_path / "not-a-folder"
    blocker.write_text("a regular file, so no results file can be created under it")  # fails even as root
    results = blocker / "results.json"
    ran = run_command(
        db, fake, tmp_path, stage_domain, "--version", "999",
        "--stage", "route", "--candidate", f"openrouter/{ROUTE_MODEL}", "--results", str(results),
    )  # fmt: skip
    assert ran.code == 1, ran.output
    assert f"refusing to start: results file {results}" in ran.output
    assert "does not exist" not in ran.output  # the version was never looked up
    assert fake.requests == []
    assert blocker.read_text().startswith("a regular file")
