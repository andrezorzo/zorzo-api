# ruff: noqa: F811
"""F02-T51 AC1: the estimated cost of a trace, its stored tokens at the paid price of each step's stage.

The unit tests build the prices from a models file's chains; the HTTP tests read the trace page of questions
answered by the real `POST /api/v1/ask` with the fake provider on free entries only, with the dashboard
reading a models file whose paid prices differ per stage.
"""

from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path
from typing import Any, get_args

import pytest
from django.test import override_settings
from fastapi.testclient import TestClient
from pages import estimate
from pages import format as fmt
from rag_core.events import StageName
from rag_dashboard.models_file import Entry, Price, StageChain

from tests.api.test_ask import ask
from tests.dashboard.conftest import visible_text
from tests.dashboard.test_trace_page import (  # noqa: F401
    ApiFactory,
    a_cached_answer,
    an_answer,
    api,
    fake,
    make_api,
    open_trace,
    stored,
)
from tests.fakes.openrouter import FakeOpenRouter

ROOT = Path(__file__).resolve().parents[2]
COST = Decimal("0.000001")


def paid(input_per_mtok: str, output_per_mtok: str) -> Entry:
    return Entry("p", "m", paid=True, price=Price(Decimal(input_per_mtok), Decimal(output_per_mtok)))


def chains(route: Entry | None, answer: Entry | None, judge: Entry | None) -> list[StageChain]:
    """The three priced stages, each ending in a free entry and then `entry` when there is one."""
    free = Entry("p", "free", paid=False)
    return [
        StageChain(name, [free, *([entry] if entry else [])])
        for name, entry in (("route", route), ("rerank", None), ("answer", answer), ("judge", judge))
    ]


# route 0.10 / 0.50, answer 1 / 4, judge 2 / 8: the prices differ per stage
PRICED = chains(paid("0.10", "0.50"), paid("1", "4"), paid("2", "8"))


def prices() -> estimate.PaidPrices:
    found = estimate.paid_prices(PRICED)
    assert found is not None
    return found


@pytest.mark.parametrize(
    ("step", "tokens_in", "tokens_out", "expected"),
    [
        pytest.param("route", 1000, 200, "0.0002", id="route"),
        pytest.param("tools", 1000, 200, "0.0002", id="tools"),
        pytest.param("assess", 1000, 200, "0.0002", id="assess"),
        pytest.param("reformulate", 1000, 200, "0.0002", id="reformulate"),
        pytest.param("answer", 2000, 500, "0.004", id="answer"),
        pytest.param("repair", 2000, 500, "0.004", id="repair"),
        pytest.param("verify", 1500, 100, "0.0038", id="verify"),
        pytest.param("route", None, None, "0", id="null tokens count 0"),
        pytest.param("tool", 1000, 200, None, id="a tool span"),
        pytest.param("finish", 1000, 200, None, id="a step with no model call"),
        pytest.param("a_new_step", 1000, 200, None, id="a step the map doesn't know"),
    ],
)
def test_a_spans_estimate_is_its_tokens_at_its_stages_paid_price(
    step: str, tokens_in: int | None, tokens_out: int | None, expected: str | None
) -> None:
    span = prices().span(step, tokens_in, tokens_out)
    assert span == (None if expected is None else Decimal(expected))


@pytest.mark.parametrize(
    "stages",
    [
        pytest.param(chains(None, paid("1", "4"), paid("2", "8")), id="no route price"),
        pytest.param(chains(paid("1", "4"), None, paid("2", "8")), id="no answer price"),
        pytest.param(chains(paid("1", "4"), paid("1", "4"), None), id="no judge price"),
        pytest.param([], id="no stage"),
    ],
)
def test_the_estimate_is_unavailable_without_a_paid_price_for_every_priced_stage(
    stages: list[StageChain],
) -> None:
    assert estimate.paid_prices(stages) is None


@pytest.mark.parametrize("name", ["models.local.yaml", "models.test.yaml"])
def test_the_files_without_paid_prices_for_every_stage_give_no_estimate(name: str) -> None:
    where = ROOT / "config" / name if name == "models.local.yaml" else ROOT / "tests/fixtures" / name
    assert estimate.read_paid_prices(where) is None


def test_the_production_file_prices_every_stage() -> None:
    found = estimate.read_paid_prices(ROOT / "config/models.yaml")
    assert found is not None
    assert found.span("answer", 1_000_000, 1_000_000) == Decimal("0.6")


def test_an_unreadable_file_gives_no_estimate(tmp_path: Path) -> None:
    assert estimate.read_paid_prices(tmp_path / "missing.yaml") is None


def test_the_traces_estimate_is_rounded_once() -> None:
    cheap = estimate.paid_prices(chains(paid("0.10", "0.50"), paid("0.10", "0.50"), paid("0.10", "0.50")))
    assert cheap is not None
    spans = [("route", 5, 0), ("route", 5, 0)]
    each = [cheap.span(*span) for span in spans]
    assert [fmt.half_up(value, fmt.COST_STEP) for value in each if value is not None] == [COST] * 2
    assert fmt.half_up(cheap.total(spans), fmt.COST_STEP) == COST  # 0.000001, not 0.000002


def test_the_total_skips_the_spans_it_doesnt_price() -> None:
    assert prices().total([("route", 1000, 200), ("tool", 1, 1), ("finish", None, None)]) == Decimal("0.0002")


def test_every_step_of_the_core_is_priced_or_has_no_model_call() -> None:
    steps = {*get_args(StageName), "tool"}
    assert steps == {*estimate.STEP_STAGES, *estimate.NO_MODEL_STEPS}
    assert not set(estimate.STEP_STAGES) & set(estimate.NO_MODEL_STEPS)
    assert set(estimate.STEP_STAGES.values()) <= set(estimate.PRICED_STAGES)


# -- the trace page ---------------------------------------------------------------------------------------

PAID_PRICES_FILE = """
providers:
  openrouter: {base_url: "https://openrouter.test/api/v1", key_env: OPENROUTER_API_KEY, kind: openrouter}
stages:
  route:
    max_tokens: 100
    chain:
      - {provider: openrouter, model: "r:free"}
      - {provider: openrouter, model: "r", paid: true, price: {input_per_mtok: 0.10, output_per_mtok: 0.50}}
  rerank: {max_tokens: 1, chain: []}
  answer:
    max_tokens: 200
    chain:
      - {provider: openrouter, model: "a:free"}
      - {provider: openrouter, model: "a", paid: true, price: {input_per_mtok: 1, output_per_mtok: 4}}
  judge:
    max_tokens: 100
    chain:
      - {provider: openrouter, model: "j:free"}
      - {provider: openrouter, model: "j", paid: true, price: {input_per_mtok: 2, output_per_mtok: 8}}
"""
# The same prices, written as the test's own table (not read from the file): per stage, US$ per Mtok in / out.
STAGE_PRICES = {"route": ("0.10", "0.50"), "answer": ("1", "4"), "judge": ("2", "8")}
STAGE_OF_STEP = {
    "route": "route",
    "tools": "route",
    "assess": "route",
    "reformulate": "route",
    "answer": "answer",
    "verify": "judge",
}  # stored steps


def exact_estimate(span: dict[str, Any]) -> Decimal:
    price_in, price_out = STAGE_PRICES[STAGE_OF_STEP[span["step"]]]
    return (
        Decimal(span["tokens_in"] or 0) * Decimal(price_in)
        + Decimal(span["tokens_out"] or 0) * Decimal(price_out)
    ) / 1_000_000


def shown(value: Decimal, lang: str) -> str:
    """A cost as the page writes it: six decimals at most, half up, no trailing zero, the language's mark."""
    rounded = value.quantize(COST, ROUND_HALF_UP)
    text = "US$ 0" if rounded == 0 else f"US$ {rounded.normalize():f}"
    return text.replace(".", ",") if lang == "pt" else text


HEADERS = {"en": ("Total cost", "Estimated cost"), "pt": ("Custo total", "Custo estimado")}


@pytest.mark.parametrize("lang", ["en", "pt"])
@pytest.mark.parametrize("ask_for", [an_answer, a_cached_answer], ids=["answered", "cached"])
def test_a_trace_answered_by_free_entries_shows_its_estimate_at_the_paid_price_beside_a_real_cost_of_zero(
    api: TestClient,
    fake: FakeOpenRouter,
    pages: Any,
    corpus_database: str,
    tmp_path: Path,
    ask_for: Any,
    lang: str,
    away_from_midnight: None,
) -> None:
    models = tmp_path / "models.yaml"
    models.write_text(PAID_PRICES_FILE)
    trace = stored(corpus_database, ask(api, ask_for(fake=fake, url=corpus_database, api=api)))
    # The model spans the estimate prices: a rerank span names its level but is never priced (F05-T33).
    called = [span for span in trace["spans"] if span["model"] is not None and span["step"] != "rerank"]
    assert called and trace["cost_usd"] == 0

    with override_settings(MODELS_FILE=models):
        response = open_trace(pages, trace["id"], lang)

    text = visible_text(response.content.decode())
    total_label, estimate_label = HEADERS[lang]
    total = sum((exact_estimate(span) for span in called), Decimal(0))
    assert total > 0
    assert f"{total_label} US$ 0 {estimate_label} {shown(total, lang)}" in text
    for span in called:
        assert f"{shown(Decimal(0), lang)} est. {shown(exact_estimate(span), lang)}" in text
    assert text.count("est. ") == len(called)
    assert ("not money spent" if lang == "en" else "não é dinheiro gasto") in text


def test_a_trace_shows_no_estimate_when_a_stage_has_no_paid_price(
    api: TestClient,
    fake: FakeOpenRouter,
    pages: Any,
    corpus_database: str,
    away_from_midnight: None,
) -> None:
    trace = stored(corpus_database, ask(api, an_answer(fake)))

    with override_settings(MODELS_FILE=ROOT / "tests/fixtures/models.test.yaml"):  # paid only in `answer`
        text = visible_text(open_trace(pages, trace["id"]).content.decode())

    assert "Total cost US$ 0 Estimated cost — " in text
    assert "No estimate: the models file has no paid price for every stage." in text
    assert "est. " not in text


def test_a_trace_logs_an_unreadable_models_file_and_still_renders(
    api: TestClient,
    fake: FakeOpenRouter,
    pages: Any,
    corpus_database: str,
    tmp_path: Path,
    caplog: pytest.LogCaptureFixture,
    away_from_midnight: None,
) -> None:
    trace = stored(corpus_database, ask(api, an_answer(fake)))

    with override_settings(MODELS_FILE=tmp_path / "missing.yaml"):
        response = open_trace(pages, trace["id"])

    assert response.status_code == 200
    assert "Estimated cost — " in visible_text(response.content.decode())
    assert [r.levelname for r in caplog.records if "models_file_unreadable" in r.getMessage()] == ["ERROR"]
