"""What an eval run's gateways use in place of the visitors' stores (LLD "6.12 Eval run", spend): the run's
own budget in memory, and an event log, alert store and defense log that only write log lines. An eval run
never touches `budget_daily`, `log_events`, `alert_states` or `defense_events`."""

from datetime import date, datetime
from typing import Any, Literal
from uuid import UUID

import structlog

from rag_core.ports import AlertKind, BudgetState

log = structlog.get_logger()


class RunBudget:
    """The Budget port for one eval run: paid calls reserve against `cap` (`EVAL_RUN_BUDGET_USD`), whatever
    day it is. The first reservation that doesn't fit marks the run `exhausted`, which stops it."""

    def __init__(self, cap: float) -> None:
        self.cap = cap
        self.spent = 0.0
        self.exhausted = False

    async def state(self, day: date) -> BudgetState:
        return "normal"

    async def reserve(self, day: date, estimate: float, cap: float) -> bool:
        """`cap` is the visitors' daily budget, which an eval run doesn't use."""
        if self.spent + estimate > self.cap:
            if not self.exhausted:
                log.warning("eval_budget_reached", cap=self.cap, spent=round(self.spent, 6))
            self.exhausted = True
            return False
        self.spent += estimate
        return True

    async def settle(self, day: date, delta: float, cutoff: float, cap: float, now: datetime) -> None:
        self.spent = max(0.0, self.spent + delta)


class LogEventLog:
    """The EventLog port as log lines: an eval run's cooldowns."""

    def write(self, level: str, component: str, event: str, fields: dict[str, Any]) -> None:
        getattr(log, level.lower(), log.info)(event, component=component, **fields)

    async def drain(self, timeout: float | None = None) -> None:
        return None


class LogAlertStore:
    """The AlertStore port as log lines: an eval run's incidents open none, so nothing is ever sent."""

    async def open(
        self, kind: AlertKind, now: datetime, remind_before: datetime
    ) -> Literal["opened", "remind"] | None:
        log.warning("eval_alert_not_raised", kind=kind)
        return None

    async def close(self, kind: AlertKind, now: datetime) -> bool:
        return False


class LogDefenseLog:
    """The DefenseLog port as log lines: an eval question the guard blocks is no visitor's."""

    def record(self, layer: str, category: str, action: str, trace_id: UUID) -> None:
        log.info("eval_defense", layer=layer, category=category, action=action)

    async def drain(self, timeout: float | None = None) -> None:
        return None
