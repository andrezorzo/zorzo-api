"""What an eval run's gateways use in place of the visitors' budget (LLD "6.12 Eval run", spend): the run's
own budget in memory, so an eval run never touches `budget_daily`. Its event log, alert store and defense log
only write log lines (`LogEventLog`, `LogAlertStore`, `LogDefenseLog`, next to their Postgres twins)."""

from datetime import date, datetime

import structlog

from rag_core.ports import BudgetState

log = structlog.get_logger()

SPENT_DECIMALS = 6  # a spend shown in US$: a millionth of a dollar is below any one call


class RunBudget:
    """The Budget port for one eval run: paid calls reserve against `cap` (`EVAL_RUN_BUDGET_USD`, or a nightly
    run's `NIGHTLY_RUN_BUDGET_USD`: `name`), whatever day it is. The first reservation that doesn't fit marks
    the run `exhausted`, which stops it."""

    def __init__(self, cap: float, name: str) -> None:
        self.cap = cap
        self.name = name
        self.spent = 0.0
        self.exhausted = False

    @property
    def reached(self) -> str | None:
        """Why the run stopped, naming the budget, once a reservation didn't fit; None until then."""
        return f"the run's budget ({self.name}) was reached" if self.exhausted else None

    async def state(self, day: date) -> BudgetState:
        return "normal"

    async def reserve(self, day: date, estimate: float, cap: float) -> bool:
        """`cap` is the visitors' daily budget, which an eval run doesn't use."""
        if self.spent + estimate > self.cap:
            if not self.exhausted:
                log.warning("eval_budget_reached", cap=self.cap, spent=round(self.spent, SPENT_DECIMALS))
            self.exhausted = True
            return False
        self.spent += estimate
        return True

    async def settle(self, day: date, delta: float, cutoff: float, cap: float, now: datetime) -> None:
        self.spent = max(0.0, self.spent + delta)
