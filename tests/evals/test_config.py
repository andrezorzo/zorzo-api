"""The eval judge's call params in the eval config (F02-T43, LLD 3 "Configuration", "Eval config")."""

import pytest
import yaml
from pydantic import ValidationError
from rag_core.evals.config import EvalConfig, load_eval_config
from rag_core.models_config import EntryParams, Provider, load_models

from tests.conftest import ROOT

EVAL_CONFIG = ROOT / "tests" / "fixtures" / "evals.test.yaml"
MODELS = ROOT / "tests" / "fixtures" / "models.test.yaml"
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
    assert tuned.name == "openrouter/test/eval-judge (reasoning_effort=low, sort=throughput)"
    assert _config(params={"reasoning_effort": "none"}).judge.name != tuned.name


def test_a_judge_whose_params_hold_only_defaults_keeps_its_plain_name() -> None:
    assert _config(params={}).judge.name == "openrouter/test/eval-judge"
    assert _config(params={"reasoning_effort": None}).judge.name == "openrouter/test/eval-judge"
