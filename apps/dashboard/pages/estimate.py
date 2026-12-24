"""The estimated cost (F02-T51; LLD "Dashboard pages", "Estimated cost"): a span's stored tokens at the paid
price of the stage its step calls, read from the dashboard's models file (ADR 0015: its own reader, no `core`
import).

`span estimate = tokens_in * input_per_mtok / 10^6 + tokens_out * output_per_mtok / 10^6`, in `Decimal`. It is
available only when `route`, `answer` and `judge` each have a paid entry with a price; this module hands back
exact values, and the page rounds each figure it shows once (`fmt.COST_STEP`).
"""

import logging
from collections.abc import Iterable
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path

from rag_dashboard.models_file import ModelsFileError, Price, StageChain, read_chains

log = logging.getLogger(__name__)

PRICED_STAGES = ("route", "answer", "judge")
# The models stage each step's calls use (LLD "Models config"); `tools`, `assess` and `reformulate` call
# `route`.
STEP_STAGES = {
    "route": "route",
    "tools": "route",
    "assess": "route",
    "reformulate": "route",
    "answer": "answer",
    "repair": "answer",
    "verify": "judge",
}
# The steps the estimate doesn't price (a tool span included): no model call, or `rerank`, whose model is a
# reranker or the local cross-encoder and whose paid cost is real spending, shown as such (F05-T33); with
# `STEP_STAGES`, every step of the core's stream.
NO_MODEL_STEPS = ("guard", "cache", "retrieve", "rerank", "finish", "tool")
TOKENS_PER_MTOK = 1_000_000


@dataclass(frozen=True)
class PaidPrices:
    by_stage: dict[str, Price]  # every stage of `PRICED_STAGES`

    def span(self, step: str, tokens_in: int | None, tokens_out: int | None) -> Decimal | None:
        """A model span's exact estimate; None for a step the map doesn't price (no
        model call, or unknown)."""
        stage = STEP_STAGES.get(step)
        if stage is None:
            return None
        price = self.by_stage[stage]
        return (
            Decimal(tokens_in or 0) * price.input_per_mtok + Decimal(tokens_out or 0) * price.output_per_mtok
        ) / TOKENS_PER_MTOK

    def shared(self) -> Price | None:
        """The one price every priced stage has, or None when they differ."""
        prices = set(self.by_stage.values())
        return next(iter(prices)) if len(prices) == 1 else None

    def total(self, spans: Iterable[tuple[str, int | None, int | None]]) -> Decimal:
        """The exact sum of the spans' estimates (`(step, tokens_in, tokens_out)`); a span not priced adds
        0."""
        return sum((self.span(*span) or Decimal(0) for span in spans), Decimal(0))


def paid_prices(stages: list[StageChain]) -> PaidPrices | None:
    """The paid entry's price of each priced stage; None unless every one of them has one."""
    found: dict[str, Price] = {}
    for stage in stages:
        if stage.name not in PRICED_STAGES:
            continue
        price = next((entry.price for entry in stage.entries if entry.paid and entry.price), None)
        if price is not None:
            found[stage.name] = price
    return PaidPrices(found) if all(name in found for name in PRICED_STAGES) else None


def read_paid_prices(path: Path) -> PaidPrices | None:
    """The prices of the models file at `path`; None, and an error logged, when it can't be read."""
    try:
        return paid_prices(read_chains(path).stages)
    except ModelsFileError as exc:
        log.error("models_file_unreadable: %s", exc)
        return None
