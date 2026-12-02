"""The figures of the budget panels of `/dash/` (LLD "Dashboard pages", "Budget figures"): today's paid
spending against the cap, the daily spending of the recent UTC days, and the average cost per answer of the
window.

The spending is `budget_daily` as the API writes it (LLD "6.2 Daily budget"): one row per UTC day with a paid
reservation, so a day without a row spent nothing. The cap and the cutoff are read from `limits.yaml` with
the dashboard's own reader (ADR 0015), once per process.
"""

import functools
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from decimal import ROUND_HALF_UP, Decimal

from data.models import BudgetDay, PublicTrace
from django.conf import settings
from django.db.models import Avg
from django.db.models.functions import Now
from rag_dashboard.limits import read_limits

from pages.activity import window_start

SPEND_DAYS = 14  # LLD "9. Values and configuration"
BUDGET_NAMES = ("daily_budget_usd", "budget_paid_cutoff")
ANSWER_OUTCOMES = ("answered", "cached")  # GLOSSARY "Answer", "Cached answer"
COST_DECIMALS = 6  # the cost columns' scale
COST_STEP = Decimal(1).scaleb(-COST_DECIMALS)


@dataclass(frozen=True)
class BudgetLimits:
    cap: Decimal  # DAILY_BUDGET_USD
    cutoff: float  # BUDGET_PAID_CUTOFF, a share of the cap


@dataclass(frozen=True)
class SpendDay:
    day: date
    cost_usd: Decimal


@dataclass(frozen=True)
class Budget:
    today: Decimal
    cap: Decimal
    cutoff: float
    days: list[SpendDay]  # the last SPEND_DAYS UTC days, oldest first, today the last
    per_answer: Decimal | None  # None with no answer in the window

    @property
    def fraction(self) -> float:
        """Today's share of the cap; with a cap of 0, nothing (0) or everything (1)."""
        if self.cap == 0:
            return 0.0 if self.today == 0 else 1.0
        return float(self.today / self.cap)


@functools.cache
def budget_limits() -> BudgetLimits:
    """The cap and cutoff, read once per process; the served process reads them at start (`wsgi.py`), so an
    invalid value stops it there (`LimitsError`)."""
    values = read_limits(settings.LIMITS_FILE, BUDGET_NAMES)
    return BudgetLimits(cap=Decimal(repr(values["daily_budget_usd"])), cutoff=values["budget_paid_cutoff"])


def budget(window: int, limits: BudgetLimits, now: datetime | None = None) -> Budget:
    now = now or datetime.now(UTC)
    today = now.astimezone(UTC).date()
    first = today - timedelta(days=SPEND_DAYS - 1)
    spent = dict(BudgetDay.objects.filter(day__range=(first, today)).values_list("day", "cost_usd"))
    days = [
        SpendDay(day, spent.get(day, Decimal(0)))
        for day in (first + timedelta(days=n) for n in range(SPEND_DAYS))
    ]
    return Budget(
        today=days[-1].cost_usd,
        cap=limits.cap,
        cutoff=limits.cutoff,
        days=days,
        per_answer=_per_answer(window_start(window, now)),
    )


def _per_answer(start: datetime) -> Decimal | None:
    """The mean `cost_usd` of the window's answers (LLD "Activity figures" rows), rounded half up to the
    cost columns' scale."""
    mean = PublicTrace.objects.filter(
        created_at__gte=start, expires_at__gt=Now(), outcome__in=ANSWER_OUTCOMES
    ).aggregate(mean=Avg("cost_usd"))["mean"]
    return None if mean is None else Decimal(mean).quantize(COST_STEP, ROUND_HALF_UP)
