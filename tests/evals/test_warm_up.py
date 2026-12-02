"""The eval command loads only the models its layers use (a retrieval-only run runs no guard and detects no
language); its `--pause` takes a number of seconds, at least 0 (F02-T13)."""

import argparse
import sys
from types import SimpleNamespace
from typing import Any, cast

import pytest
from rag_core.adapters.factory import NVIDIA_KEY_ENV, provider_keys
from rag_core.evals.config import EvalConfig, load_eval_config
from rag_core.evals.runner import LAYERS, Layer, RunReport
from rag_core.models_config import ModelsConfig, Provider, load_models
from rag_evals import __main__ as command
from rag_evals.__main__ import _seconds, _warm_models

from tests.conftest import ROOT

VERSION = 7
PAUSE_S = 2.5
NVIDIA = "nvidia"  # a mirror file's provider for the eval judge
NVIDIA_URL = "https://integrate.api.nvidia.com/v1"
NVIDIA_REFUSAL = "NVIDIA's hosted endpoints can't serve production (ADR 0017)"
KEY_ENVS = ("OPENROUTER_API_KEY", "GROQ_API_KEY", "NVIDIA_API_KEY", "GOOGLE_AI_API_KEY")  # `provider_keys()`


class Model:
    def __init__(self) -> None:
        self.warmed = False

    def warm(self) -> None:
        self.warmed = True


@pytest.mark.parametrize(
    ("layers", "guard_models"),
    [(("retrieval",), False), (("generation",), True), (("end_to_end",), True), (LAYERS, True)],
)
async def test_only_the_models_the_layers_use_are_warmed(
    layers: tuple[Layer, ...], guard_models: bool
) -> None:
    classifier, detector, reranker = Model(), Model(), Model()
    await _warm_models(layers, cast(Any, classifier), cast(Any, detector), [cast(Any, reranker)])
    assert reranker.warmed
    assert (classifier.warmed, detector.warmed) == (guard_models, guard_models)


@pytest.mark.parametrize(("text", "seconds"), [("0", 0.0), ("2.5", 2.5)])
def test_a_pause_is_a_number_of_seconds(text: str, seconds: float) -> None:
    assert _seconds(text) == seconds


@pytest.mark.parametrize("text", ["-1", "nan", "inf", "x"])
def test_a_pause_below_zero_or_not_a_finite_number_is_refused(text: str) -> None:
    with pytest.raises(argparse.ArgumentTypeError):
        _seconds(text)


class _Closing:
    """A database or gateway stand-in: the command only closes it."""

    async def close(self) -> None:
        return None


async def _no_op(*args: Any, **kwargs: Any) -> None:
    return None


def _stub_command(
    monkeypatch: pytest.MonkeyPatch, config: Any, settings: Any, **stubs: Any
) -> dict[str, Any]:
    """Every database and model seam of the command stubbed (`stubs` replace more); returns the keyword
    arguments `run_eval` got, empty when it was never called."""
    passed: dict[str, Any] = {}

    async def run_eval(*args: Any, **kwargs: Any) -> RunReport:
        passed.update(kwargs)
        return RunReport(eval_set="t@0", version=VERSION, partial=False, passed=True)

    async def save(*args: Any, **kwargs: Any) -> tuple[None, bool]:
        return None, False

    seams = {
        "EvalSettings": lambda: settings,
        "configure_logging": lambda *args: None,
        "_read_config": lambda *args: config,
        "Database": lambda url: _Closing(),
        "check_text_search": _no_op,
        "build_embedder": lambda s: SimpleNamespace(tag="t"),
        "_version_problem": _no_op,
        "provider_keys": lambda *args: {},
        "build_run_gateway": lambda *args: _Closing(),
        "_wiring": _no_op,
        "run_eval": run_eval,
        "PgEvalStore": lambda db: None,
        "save": save,
    }
    for name, value in {**seams, **stubs}.items():
        monkeypatch.setattr(command, name, value)
    return passed


def _exit_code(monkeypatch: pytest.MonkeyPatch, *args: str) -> object:
    monkeypatch.setattr(sys, "argv", ["rag_evals", "--version", str(VERSION), *args])
    with pytest.raises(SystemExit) as exited:
        command.main()
    return exited.value.code


def test_the_command_passes_its_pause_to_the_run(monkeypatch: pytest.MonkeyPatch) -> None:
    """F02-T13: `--pause` reaches `run_eval` as `pause_s`; every database and model seam is stubbed."""
    config: Any = SimpleNamespace(
        domain=SimpleNamespace(languages={"en": "english"}), judge_models=None, limits=None,
        models=SimpleNamespace(providers={"p": SimpleNamespace(key_env=None)}),  # a keyless judge provider
        evals=SimpleNamespace(run_budget_usd=0, judge=SimpleNamespace(
            name="p/m", provider="p", json_object_entries=lambda: ())),
        eval_set=None, model_config_version="c",
    )  # fmt: skip
    settings: Any = SimpleNamespace(app_env="local", log_level="INFO", database_url="", provider_keys=dict)
    passed = _stub_command(monkeypatch, config, settings)
    assert _exit_code(monkeypatch, "--pause", str(PAUSE_S)) == 0
    assert passed["pause_s"] == PAUSE_S


def _keys(models: ModelsConfig, missing: str | None = None) -> dict[str, str | None]:
    """A key for every provider of the models file, but `missing`'s variable."""
    keys: dict[str, str | None] = dict.fromkeys(KEY_ENVS)
    for provider in models.providers.values():
        if provider.key_env is not None:
            keys[provider.key_env] = "test-key"
    if missing is not None:
        keys[missing] = None
    return keys


def _stub_run(
    monkeypatch: pytest.MonkeyPatch, models: ModelsConfig, evals: EvalConfig, keys: dict[str, str | None],
    app_env: str,
) -> tuple[list[object], dict[str, Any]]:  # fmt: skip
    """The command with the real `provider_keys` over `models` and `evals`; returns the gateways built and
    what `run_eval` got."""
    config: Any = SimpleNamespace(
        domain=SimpleNamespace(languages={"en": "english"}), models=models,
        judge_models=evals.judge.models(models), limits=None, evals=evals, eval_set=None,
        model_config_version="c",
    )  # fmt: skip
    settings: Any = SimpleNamespace(
        app_env=app_env, log_level="INFO", database_url="", provider_keys=lambda: dict(keys)
    )
    gateways: list[object] = []

    def build_run_gateway(*args: object) -> _Closing:
        gateways.append(args)
        return _Closing()

    passed = _stub_command(
        monkeypatch, config, settings, provider_keys=provider_keys, build_run_gateway=build_run_gateway
    )
    return gateways, passed


@pytest.mark.parametrize("app_env", ["production", "local"])
def test_the_command_refuses_to_run_without_the_eval_judges_key(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], app_env: str
) -> None:
    """F02-T13: the eval judge's provider is in no chain of the API's models file, yet the command refuses to
    start without its key in any environment, before any model call: a run whose every judge call fails
    would only spend."""
    models = load_models(ROOT / "config/models.yaml")
    evals = load_eval_config(ROOT / "config/evals.yaml")
    judge_key = models.providers[evals.judge.provider].key_env
    assert judge_key is not None
    keys = _keys(models, missing=judge_key)
    provider_keys(models, keys, "production")  # the models file's own check doesn't refuse it
    gateways, passed = _stub_run(monkeypatch, models, evals, keys, app_env)
    assert _exit_code(monkeypatch) == 1
    assert f"{judge_key} is required for the eval judge" in capsys.readouterr().err
    assert gateways == [] and passed == {}


@pytest.mark.parametrize(("app_env", "code"), [("production", 1), ("local", 0)])
def test_an_nvidia_eval_judge_is_refused_in_production_and_runs_in_local(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], app_env: str, code: int
) -> None:
    """F02-T13: NVIDIA's hosted endpoints can't serve production (ADR 0017, owner's decision 2026-12-02): an
    eval judge on them is refused with APP_ENV=production, before any model call, and runs with local."""
    base = load_models(ROOT / "config/models.yaml")
    nvidia = Provider(base_url=NVIDIA_URL, key_env=NVIDIA_KEY_ENV)
    models = base.model_copy(update={"providers": {**base.providers, NVIDIA: nvidia}})
    loaded = load_eval_config(ROOT / "config/evals.yaml")
    judge = loaded.judge.model_copy(update={"provider": NVIDIA, "model": "test/judge"})
    evals = loaded.model_copy(update={"judge": judge})
    gateways, passed = _stub_run(monkeypatch, models, evals, _keys(models), app_env)
    assert _exit_code(monkeypatch) == code
    refused = code != 0
    assert (NVIDIA_REFUSAL in capsys.readouterr().err) is refused
    assert (gateways == [] and passed == {}) is refused
