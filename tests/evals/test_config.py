"""The eval config: its judge's call params (F02-T43) and timeout (F02-T45), and the retries' wait and the
unmeasured share (F02-T48), LLD 3 "Configuration", "Eval config"."""

from types import SimpleNamespace
from typing import Any

import pytest
import yaml
from pydantic import ValidationError
from rag_core.adapters.factory import build_run_gateway
from rag_core.adapters.litellm_models import _params
from rag_core.adapters.run_budget import RunBudget
from rag_core.evals.config import EvalConfig, load_eval_config
from rag_core.limits import load_limits
from rag_core.models_config import EntryParams, Provider, load_models
from rag_evals.wiring import build_judge_gateway

from tests.conftest import ROOT

EVAL_CONFIG = ROOT / "tests" / "fixtures" / "evals.test.yaml"
MODELS = ROOT / "tests" / "fixtures" / "models.test.yaml"
LIMITS = ROOT / "config" / "limits.yaml"
PRICE = {"input_per_mtok": 0.05, "output_per_mtok": 0.08}


def _config(**judge: object) -> EvalConfig:
    """The test eval config with its judge's fields replaced by `judge`."""
    raw = yaml.safe_load(EVAL_CONFIG.read_text())
    raw["judge"] = {**raw["judge"], **judge}
    return EvalConfig.model_validate(raw)


def test_the_judges_params_reach_its_entry() -> None:
    judge = _config(
        structured_outputs=True,
        paid=True,
        price=PRICE,
        params={"reasoning_effort": "low", "sort": "throughput"},
    ).judge
    (entry,) = judge.models(load_models(MODELS)).stage("judge").chain
    assert entry.params == EntryParams(reasoning_effort="low", sort="throughput")


def test_a_judge_without_structured_outputs_keeps_its_params_and_asks_for_json_mode() -> None:
    judge = _config(structured_outputs=False, params={"reasoning_effort": "none"}).judge
    (entry,) = judge.stage().chain
    assert entry.params == EntryParams(reasoning_effort="none", json_mode=True)


def test_a_judge_without_params_keeps_its_entry_as_before() -> None:
    assert _config(structured_outputs=True).judge.stage().chain[0].params is None
    assert load_eval_config(EVAL_CONFIG).judge.stage().chain[0].params == EntryParams(json_mode=True)


def test_judge_params_that_ask_for_json_mode_are_refused() -> None:
    with pytest.raises(ValidationError, match="structured_outputs"):
        _config(params={"json_mode": True})


def test_judge_params_with_an_unknown_field_are_refused() -> None:
    with pytest.raises(ValidationError):
        _config(params={"reasoning_effort": "low", "top_p": 1})


def test_a_judge_that_sorts_its_providers_needs_a_price() -> None:
    with pytest.raises(ValidationError, match="price"):
        _config(params={"sort": "throughput"})


def test_a_judge_that_sorts_its_providers_needs_an_openrouter_provider() -> None:
    base = load_models(MODELS)
    ollama = Provider(base_url="http://localhost:11434/v1", kind="openai")
    models = base.model_copy(update={"providers": {**base.providers, "ollama": ollama}})
    judge = _config(provider="ollama", paid=True, price=PRICE, params={"sort": "throughput"}).judge
    with pytest.raises(ValueError, match="OpenRouter"):
        judge.models(models)


def test_the_judges_name_carries_its_params_so_a_change_of_params_is_a_change_of_judge() -> None:
    plain = _config(structured_outputs=True).judge
    assert plain.name == "openrouter/test/eval-judge"
    tuned = _config(paid=True, price=PRICE, params={"sort": "throughput", "reasoning_effort": "low"}).judge
    assert tuned.name == (
        "openrouter/test/eval-judge (max_price=0.05/0.08, reasoning_effort=low, sort=throughput)"
    )
    assert _config(params={"reasoning_effort": "none"}).judge.name != tuned.name


def test_a_judge_whose_params_hold_only_defaults_keeps_its_plain_name() -> None:
    assert _config(params={}).judge.name == "openrouter/test/eval-judge"
    assert _config(params={"reasoning_effort": None}).judge.name == "openrouter/test/eval-judge"


def test_the_judges_limits_carry_its_timeout_and_leave_the_base_ones_unchanged() -> None:
    base = load_limits(LIMITS).model_copy(update={"timeout_judge": 5.0, "request_deadline": 20.0})
    judge_limits = _config(timeout=15).judge.limits(base)
    assert judge_limits.timeout_judge == 15
    assert judge_limits.request_deadline == 20  # the rest is the base's
    assert base.timeout_judge == 5  # production's judge stage keeps its own


@pytest.mark.parametrize("timeout", [0, -1])
def test_a_judge_without_a_positive_timeout_is_refused(timeout: float) -> None:
    with pytest.raises(ValidationError, match="timeout"):
        _config(timeout=timeout)


def test_a_judge_without_a_timeout_is_refused() -> None:
    raw = yaml.safe_load(EVAL_CONFIG.read_text())
    del raw["judge"]["timeout"]
    with pytest.raises(ValidationError, match="timeout"):
        EvalConfig.model_validate(raw)


@pytest.mark.parametrize("timeout", [20, 25])
def test_a_judge_timeout_not_shorter_than_the_request_deadline_is_refused(timeout: float) -> None:
    base = load_limits(LIMITS).model_copy(update={"request_deadline": 20.0})
    with pytest.raises(ValueError, match="request_deadline"):
        _config(timeout=timeout).judge.limits(base)


async def test_the_eval_judges_gateway_times_out_at_the_judges_timeout_the_runs_at_timeout_judge() -> None:
    # The gateway's per-stage timeouts come from its limits (`TIMEOUT_<STAGE>`): the judge's gateway gets the
    # judge's; the run's (the agent's, whose `judge` stage is production's verification) keeps timeout_judge.
    limits = load_limits(LIMITS).model_copy(update={"timeout_judge": 5.0, "request_deadline": 20.0})
    models = load_models(MODELS)
    judge = _config(timeout=15).judge
    config: Any = SimpleNamespace(judge_models=judge.models(models), judge_limits=judge.limits(limits))
    budget = RunBudget(0.0, "EVAL_RUN_BUDGET_USD")
    keys = {"openrouter": "test-key"}
    judge_gateway = build_judge_gateway(config, keys, budget)
    run_gateway = build_run_gateway(models, keys, limits, budget)
    try:
        assert judge_gateway.limits.timeout_judge == 15
        assert run_gateway.limits.timeout_judge == 5
    finally:
        await judge_gateway.close()
        await run_gateway.close()


@pytest.mark.parametrize(
    "changes",
    [{"retry_wait_s": -1}, {"unmeasured_max": -0.01}, {"unmeasured_max": 1}, {"unmeasured_max": 1.5}],
    ids=["negative-wait", "negative-share", "whole-run", "over-one"],
)
def test_the_eval_config_refuses_a_negative_retry_wait_and_an_unmeasured_share_outside_0_to_1(
    changes: dict[str, float],
) -> None:
    """F02-T48: `EVAL_RETRY_WAIT` and `EVAL_UNMEASURED_MAX` (LLD "9. Values and configuration")."""
    raw = {**yaml.safe_load(EVAL_CONFIG.read_text()), **changes}
    with pytest.raises(ValidationError, match=next(iter(changes))):
        EvalConfig.model_validate(raw)


@pytest.mark.parametrize("key", ["retry_wait_s", "unmeasured_max"])
def test_the_eval_config_needs_a_retry_wait_and_an_unmeasured_share(key: str) -> None:
    raw = yaml.safe_load(EVAL_CONFIG.read_text())
    del raw[key]
    with pytest.raises(ValidationError, match=key):
        EvalConfig.model_validate(raw)


FILTERS = {"quantizations": ["int8", "fp8"], "only": ["Hyperbolic", "wafer"]}


def test_the_judges_provider_filters_reach_the_calls_provider_object() -> None:
    judge = _config(
        structured_outputs=True, paid=True, price=PRICE, params={"sort": "throughput", **FILTERS}
    ).judge
    (entry,) = judge.models(load_models(MODELS)).stage("judge").chain
    assert entry.params == EntryParams.model_validate({"sort": "throughput", **FILTERS})
    call = _params("judge", entry, load_models(MODELS).providers["openrouter"], "key")
    assert call["extra_body"]["provider"] == {
        "sort": "throughput",
        "max_price": {"prompt": 0.05, "completion": 0.08},
        "require_parameters": True,
        **FILTERS,
    }


def test_provider_filters_are_refused_off_an_openrouter_entry() -> None:
    base = load_models(MODELS)
    ollama = Provider(base_url="http://localhost:11434/v1", kind="openai")
    models = base.model_copy(update={"providers": {**base.providers, "ollama": ollama}})
    for params in ({"quantizations": ["int8"]}, {"only": ["wafer"]}):
        with pytest.raises(ValueError, match="OpenRouter"):
            _config(provider="ollama", params=params).judge.models(models)


def test_an_empty_provider_filter_is_refused_through_the_judges_load() -> None:
    """The refusal list is `test_models_config`'s; this proves the judge's config forwards it."""
    with pytest.raises(ValidationError):
        _config(params={"only": []})


def test_the_judges_name_carries_its_provider_filters_and_its_price_ceiling() -> None:
    name = _config(paid=True, price=PRICE, params={"sort": "latency", **FILTERS}).judge.name
    assert name == (
        "openrouter/test/eval-judge (max_price=0.05/0.08, only=[Hyperbolic,wafer], "
        "quantizations=[int8,fp8], sort=latency)"
    )
    # A change of filter, of order, or of ceiling is a change of judge.
    other = {"sort": "latency", **FILTERS, "quantizations": ["fp8", "int8"]}
    assert _config(paid=True, price=PRICE, params=other).judge.name != name
    dearer = {"input_per_mtok": 0.1, "output_per_mtok": 0.5}
    assert _config(paid=True, price=dearer, params={"sort": "latency", **FILTERS}).judge.name.startswith(
        "openrouter/test/eval-judge (max_price=0.1/0.5, only"
    )


@pytest.mark.parametrize(
    "changes",
    [
        {"short_run_max_documents": -1},
        {"short_run_max_documents": 1.5},
        {"sweep_mrr_drop_max": -0.01},
        {"sweep_mrr_drop_max": 1.01},
    ],
    ids=["negative-documents", "fractional-documents", "negative-drop", "over-one-drop"],
)
def test_the_eval_config_refuses_a_short_run_limit_out_of_range(changes: dict[str, float]) -> None:
    """F05-T31: `SHORT_RUN_MAX_DOCUMENTS` is a whole number from 0, `SWEEP_MRR_DROP_MAX` from 0 to 1."""
    raw = {**yaml.safe_load(EVAL_CONFIG.read_text()), **changes}
    with pytest.raises(ValidationError, match=next(iter(changes))):
        EvalConfig.model_validate(raw)


@pytest.mark.parametrize("key", ["short_run_max_documents", "sweep_mrr_drop_max"])
def test_the_eval_config_needs_the_short_run_limits(key: str) -> None:
    raw = yaml.safe_load(EVAL_CONFIG.read_text())
    del raw[key]
    with pytest.raises(ValidationError, match=key):
        EvalConfig.model_validate(raw)


def test_a_weekly_full_run_reserves_against_the_pre_release_budget() -> None:
    """F05-T31: the nightly subset keeps `NIGHTLY_RUN_BUDGET_USD`; a short run and the weekly full run reserve
    against `EVAL_RUN_BUDGET_USD`."""
    config = EvalConfig.model_validate(
        {**yaml.safe_load(EVAL_CONFIG.read_text()), "run_budget_usd": 0.5, "nightly_run_budget_usd": 0.05}
    )
    assert config.budget("nightly") == (0.05, "NIGHTLY_RUN_BUDGET_USD")
    assert config.budget("nightly", whole_set=True) == (0.5, "EVAL_RUN_BUDGET_USD")
    assert config.budget("short") == (0.5, "EVAL_RUN_BUDGET_USD")
