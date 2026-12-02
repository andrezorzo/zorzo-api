"""The eval command loads only the models its layers use (a retrieval-only run runs no guard and detects no
language); its `--pause` takes a number of seconds, at least 0 (F02-T13)."""

import argparse
from typing import Any, cast

import pytest
from rag_core.evals.runner import LAYERS, Layer
from rag_evals.__main__ import _seconds, _warm_models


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
