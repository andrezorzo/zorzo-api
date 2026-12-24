"""A model router that only reranks, and a gateway over it whose `rerank` stage is one paid entry (F05-T33):
the remote rerank level without a server or a database."""

from collections.abc import AsyncIterator
from pathlib import Path
from typing import Any

from rag_core.adapters.alerts import LogAlerter, LogAlertStore
from rag_core.adapters.event_log import LogEventLog
from rag_core.models_config import Entry, ModelsConfig, Price, Stage, load_models, with_stage
from rag_core.ports import Budget, ChatResult, Cooldown
from rag_core.services.alerts import Alerts
from rag_core.services.gateway import ModelGateway

from tests.fakes.agent import LIMITS

ROOT = Path(__file__).resolve().parents[2]
PAID_RERANK = Entry(
    provider="openrouter",
    model="test/rerank-paid",
    paid=True,
    price=Price(input_per_mtok=1.0, output_per_mtok=0),
)
WITH_PAID_RERANK = with_stage(
    load_models(ROOT / "tests/fixtures/models.test.yaml"), "rerank", Stage(max_tokens=1, chain=[PAID_RERANK])
)


class RerankRouter:
    """A model router whose rerank scores the documents in ascending order (the last first), or raises
    `failure`; no other call is made here."""

    def __init__(self, failure: BaseException | None = None) -> None:
        self.failure = failure
        self.reranks = 0

    async def complete(self, *args: Any, **kwargs: Any) -> ChatResult:
        raise AssertionError("no chat call in a rerank")

    def stream(self, *args: Any, **kwargs: Any) -> AsyncIterator[str | ChatResult]:
        raise AssertionError("no chat call in a rerank")

    async def rerank(
        self, entry_id: str, /, query: str, documents: list[str], *, timeout: float
    ) -> list[float]:
        self.reranks += 1
        if self.failure is not None:
            raise self.failure
        return [float(n) for n in range(len(documents))]

    def strike(self, entry_id: str, /) -> None:
        pass

    async def cooldowns(self) -> dict[str, Cooldown]:
        return {}

    async def close(self) -> None:
        pass


def rerank_gateway(
    router: RerankRouter, budget: Budget, config: ModelsConfig = WITH_PAID_RERANK
) -> ModelGateway:
    """A gateway over `router` that logs its alerts and events instead of storing them."""
    alerts = Alerts(LogAlertStore(), LogAlerter(), LIMITS)
    return ModelGateway(config, router, budget, alerts, LogEventLog(), LIMITS)
