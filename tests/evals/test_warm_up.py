"""The eval command loads only the models its layers use (a retrieval-only run runs no guard and detects no
language); its `--pause` takes a number of seconds, at least 0, and it checks the eval judge's provider
before any setup (F02-T13)."""

import argparse
import re
import sys
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from types import SimpleNamespace
from typing import Any, cast

import pytest
from rag_core.adapters.factory import ConfigError, provider_keys
from rag_core.evals.config import load_eval_config
from rag_core.evals.runner import LAYERS, Layer, RunReport
from rag_core.models_config import NVIDIA_KEY_ENV, ModelsConfig, Provider, load_models
from rag_evals import __main__ as command
from rag_evals import wiring
from rag_evals.wiring import check_provider, pause_seconds, warm_models

from tests.conftest import ROOT

VERSION = 7
PAUSE_S = 2.5
NVIDIA = "nvidia"  # a mirror file's provider for the eval judge
NVIDIA_URL = "https://integrate.api.nvidia.com/v1"
NVIDIA_REFUSAL = "NVIDIA's hosted endpoints can't serve production (ADR 0017)"
KEYLESS = Provider(base_url="http://localhost:11434/v1")  # a provider with no key (Ollama)


@pytest.fixture(scope="module")
def models() -> ModelsConfig:
    """The API's models file."""
    return load_models(ROOT / "config/models.yaml")


@pytest.fixture(scope="module")
def judge() -> str:
    """The eval judge's provider, from the shipped eval config."""
    return load_eval_config(ROOT / "config/evals.yaml").judge.provider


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
    await warm_models(layers, cast(Any, classifier), cast(Any, detector), [cast(Any, reranker)])
    assert reranker.warmed
    assert (classifier.warmed, detector.warmed) == (guard_models, guard_models)


@pytest.mark.parametrize(("text", "seconds"), [("0", 0.0), ("2.5", 2.5)])
def test_a_pause_is_a_number_of_seconds(text: str, seconds: float) -> None:
    assert pause_seconds(text) == seconds


@pytest.mark.parametrize("text", ["-1", "nan", "inf", "x"])
def test_a_pause_below_zero_or_not_a_finite_number_is_refused(text: str) -> None:
    with pytest.raises(argparse.ArgumentTypeError):
        pause_seconds(text)


@asynccontextmanager
async def _open_run(*args: Any, **kwargs: Any) -> AsyncIterator[Any]:
    """The run's database, gateways and wiring, stubbed."""
    yield SimpleNamespace(
        version=VERSION,
        gateway=SimpleNamespace(paid_first=False),
        judge_gateway=None,
        wiring=None,
        store=None,
        db=None,
        budget=SimpleNamespace(spent=0.0),
    )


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

    start_up = {  # the start-up's seams, in the module the commands share
        "EvalSettings": lambda: settings,
        "configure_logging": lambda *args: None,
        "read_config": lambda *args, **kwargs: config,
        "provider_keys": lambda *args: {},
    }
    seams = {"open_run": _open_run, "run_eval": run_eval, "save": save}
    for name, value in {**start_up, **seams, **stubs}.items():
        monkeypatch.setattr(wiring if name in start_up else command, name, value)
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
        models=SimpleNamespace(providers={"p": KEYLESS}),
        evals=SimpleNamespace(paid_first=False, judge=SimpleNamespace(
            name="p/m", provider="p", paid=False), budget=lambda kind: (0, "EVAL_RUN_BUDGET_USD")),
        eval_set=None, model_config_version="c", nightly=None, run_kind="pre_release",
    )  # fmt: skip
    settings: Any = SimpleNamespace(app_env="local", log_level="INFO", database_url="", provider_keys=dict)
    passed = _stub_command(monkeypatch, config, settings)
    assert _exit_code(monkeypatch, "--pause", str(PAUSE_S)) == 0
    assert passed["pause_s"] == PAUSE_S


def _with(models: ModelsConfig, name: str, provider: Provider) -> ModelsConfig:
    """The API's models file with one more provider."""
    return models.model_copy(update={"providers": {**models.providers, name: provider}})


@pytest.mark.parametrize("app_env", ["production", "local"])
def test_the_eval_judges_key_is_required_in_any_environment(
    app_env: str, models: ModelsConfig, judge: str
) -> None:
    """F02-T13: the judge's provider is in no chain of the API's models file, so the file's own check doesn't
    require its key; the command does, in any environment: a run whose every judge call fails would only
    spend."""
    key_env = models.providers[judge].key_env
    assert key_env is not None
    keys: dict[str, str | None] = {name: "test-key" for name in models.providers} | {judge: None}
    with pytest.raises(ConfigError, match=f"{key_env} is required for the eval judge"):
        check_provider(models, judge, keys, app_env)


@pytest.mark.parametrize(("app_env", "refused"), [("production", True), ("local", False)])
def test_an_nvidia_eval_judge_is_refused_in_production_only(
    app_env: str, refused: bool, models: ModelsConfig
) -> None:
    """F02-T13: NVIDIA's hosted endpoints can't serve production (ADR 0017, owner's decision 2026-12-02)."""
    with_nvidia = _with(models, NVIDIA, Provider(base_url=NVIDIA_URL, key_env=NVIDIA_KEY_ENV))
    keys: dict[str, str | None] = {NVIDIA: "test-key"}
    if refused:
        with pytest.raises(ConfigError, match=re.escape(NVIDIA_REFUSAL)):
            check_provider(with_nvidia, NVIDIA, keys, app_env)
    else:
        check_provider(with_nvidia, NVIDIA, keys, app_env)


def test_a_keyless_eval_judge_provider_is_accepted(models: ModelsConfig) -> None:
    check_provider(_with(models, "ollama", KEYLESS), "ollama", {"ollama": None}, "production")


@pytest.mark.parametrize(
    ("app_env", "nvidia"), [("local", False), ("production", False), ("production", True)],
    ids=["local, no key", "production, no key", "production, NVIDIA"],
)  # fmt: skip
def test_the_command_refuses_a_judge_it_cant_use_before_any_setup(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    models: ModelsConfig,
    judge: str,
    app_env: str,
    nvidia: bool,
) -> None:
    """F02-T13: the refusal (no key for the judge's provider, in any environment; an NVIDIA judge in
    production) exits 1 before the database, the embedder or any gateway."""
    evals = load_eval_config(ROOT / "config/evals.yaml")
    if nvidia:
        models = _with(models, NVIDIA, Provider(base_url=NVIDIA_URL, key_env=NVIDIA_KEY_ENV))
        evals = evals.model_copy(update={"judge": evals.judge.model_copy(update={"provider": NVIDIA})})
        judge, refusal = NVIDIA, re.escape(NVIDIA_REFUSAL)
    else:
        # In production the models file's own check refuses the missing key first, with its own message.
        where = "in production" if app_env == "production" else "for the eval judge"
        refusal = f"{models.providers[judge].key_env} is required {where}"
    judge_key = models.providers[judge].key_env
    keys: dict[str, str | None] = {
        p.key_env: "test-key" for p in models.providers.values() if p.key_env is not None
    }
    if not nvidia:
        keys[str(judge_key)] = None
    # The models file's own check passes with every key set: the judge's missing key is what is refused.
    assert provider_keys(models, {**keys, str(judge_key): "test-key"}, app_env)
    config: Any = SimpleNamespace(models=models, evals=evals, run_kind="pre_release")
    settings: Any = SimpleNamespace(
        app_env=app_env, log_level="INFO", database_url="", provider_keys=lambda: keys
    )
    touched: list[str] = []

    @asynccontextmanager
    async def open_run(*args: Any) -> AsyncIterator[Any]:
        touched.append("database")
        yield None

    passed = _stub_command(monkeypatch, config, settings, provider_keys=provider_keys, open_run=open_run)
    assert _exit_code(monkeypatch) == 1
    assert re.search(refusal, capsys.readouterr().err)
    assert touched == [] and passed == {}
