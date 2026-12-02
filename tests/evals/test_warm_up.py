"""The eval command loads only the models its layers use (a retrieval-only run runs no guard and detects no
language); its `--pause` takes a number of seconds, at least 0 (F02-T13)."""

import argparse
import sys
from types import SimpleNamespace
from typing import Any, cast

import pytest
from rag_core.adapters.factory import provider_keys
from rag_core.evals.config import load_eval_config
from rag_core.evals.runner import LAYERS, Layer, RunReport
from rag_core.models_config import load_models
from rag_evals import __main__ as command
from rag_evals.__main__ import _seconds, _warm_models

from tests.conftest import ROOT

VERSION = 7
PAUSE_S = 2.5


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
        domain=SimpleNamespace(languages={"en": "english"}), models=None, judge_models=None, limits=None,
        evals=SimpleNamespace(run_budget_usd=0, judge=SimpleNamespace(
            name="p/m", json_object_entries=lambda: ())),
        eval_set=None, model_config_version="c",
    )  # fmt: skip
    settings: Any = SimpleNamespace(app_env="local", log_level="INFO", database_url="", provider_keys=dict)
    passed = _stub_command(monkeypatch, config, settings)
    assert _exit_code(monkeypatch, "--pause", str(PAUSE_S)) == 0
    assert passed["pause_s"] == PAUSE_S


def test_production_refuses_to_run_without_the_eval_judges_key(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """F02-T13: the eval judge's provider is in no chain of the API's models file, yet production refuses to
    start without its key, before any model call: a run whose every judge call fails would only spend."""
    models = load_models(ROOT / "config/models.yaml")
    evals = load_eval_config(ROOT / "config/evals.yaml")
    judge_key = models.providers[evals.judge.provider].key_env
    assert judge_key is not None
    keys: dict[str, str | None] = {
        p.key_env: "test-key" for p in models.providers.values() if p.key_env is not None
    }
    keys[judge_key] = None
    config: Any = SimpleNamespace(
        domain=SimpleNamespace(languages={"en": "english"}), models=models,
        judge_models=evals.judge.models(models), limits=None, evals=evals, eval_set=None,
        model_config_version="c",
    )  # fmt: skip
    settings: Any = SimpleNamespace(
        app_env="production", log_level="INFO", database_url="", provider_keys=lambda: dict(keys)
    )
    gateways: list[object] = []

    def build_run_gateway(*args: object) -> _Closing:
        gateways.append(args)
        return _Closing()

    passed = _stub_command(
        monkeypatch,
        config,
        settings,
        provider_keys=provider_keys,
        build_run_gateway=build_run_gateway,
    )
    assert _exit_code(monkeypatch) == 1
    assert f"{judge_key} is required in production" in capsys.readouterr().err
    assert gateways == [] and passed == {}
