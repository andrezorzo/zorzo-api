"""The eval command loads only the models its layers use (a retrieval-only run runs no guard and detects no
language); its `--pause` takes a number of seconds, at least 0 (F02-T13)."""

import argparse
import sys
from types import SimpleNamespace
from typing import Any, cast

import pytest
from rag_core.evals.runner import LAYERS, Layer, RunReport
from rag_evals import __main__ as command
from rag_evals.__main__ import _seconds, _warm_models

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


def test_the_command_passes_its_pause_to_the_run(monkeypatch: pytest.MonkeyPatch) -> None:
    """F02-T13: `--pause` reaches `run_eval` as `pause_s`; every database and model seam is stubbed."""
    passed: dict[str, Any] = {}

    async def run_eval(*args: Any, **kwargs: Any) -> RunReport:
        passed.update(kwargs)
        return RunReport(eval_set="t@0", version=VERSION, partial=False, passed=True)

    async def save(*args: Any, **kwargs: Any) -> tuple[None, bool]:
        return None, False

    config: Any = SimpleNamespace(
        domain=SimpleNamespace(languages={"en": "english"}), models=None, judge_models=None, limits=None,
        evals=SimpleNamespace(run_budget_usd=0, judge=SimpleNamespace(
            name="p/m", json_object_entries=lambda: ())),
        eval_set=None, model_config_version="c",
    )  # fmt: skip
    settings: Any = SimpleNamespace(app_env="local", log_level="INFO", database_url="", provider_keys=dict)
    for name, value in {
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
    }.items():
        monkeypatch.setattr(command, name, value)
    monkeypatch.setattr(sys, "argv", ["rag_evals", "--version", str(VERSION), "--pause", str(PAUSE_S)])
    with pytest.raises(SystemExit) as exited:
        command.main()
    assert exited.value.code == 0
    assert passed["pause_s"] == PAUSE_S
