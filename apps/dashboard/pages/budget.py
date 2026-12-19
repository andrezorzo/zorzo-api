"""The figures of the budget panels of `/dash/` (LLD "Dashboard pages", "Budget figures"): today's paid
spending against the cap, the daily spending of the recent UTC days, and the average cost per answer of the
window; with the estimated cost (F02-T51) beside the day's spending and the average, from `estimate`.

The spending is `budget_daily` as the API writes it (LLD "6.2 Daily budget"): one row per UTC day with a paid
reservation, so a day without a row spent nothing. The cap and the cutoff are read from `limits.yaml` with
the dashboard's own reader (ADR 0015), once per process.
"""

import functools
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal

from data.models import BudgetDay, PublicTrace, TraceSpan
from django.conf import settings
from django.db.models import Avg, QuerySet, Sum
from django.db.models.functions import Now, TruncDate
from rag_dashboard.limits import BUDGET_NAMES, read_limits

from pages import format as fmt
from pages.activity import day_range, window_start
from pages.estimate import PaidPrices

SPEND_DAYS = 14  # LLD "9. Values and configuration"
ANSWER_OUTCOMES = ("answered", "cached")  # GLOSSARY "Answer", "Cached answer"


@dataclass(frozen=True)
class BudgetLimits:
    cap: Decimal  # DAILY_BUDGET_USD
    cutoff: float  # BUDGET_PAID_CUTOFF, a share of the cap


@dataclass(frozen=True)
class SpendDay:
    day: date
    cost_usd: Decimal


@dataclass(frozen=True)
class Estimate:
    """The estimated cost at the paid price (F02-T51)."""

    per_answer: Decimal | None  # the window's mean per answer; None with no answer
    days: list[Decimal]  # each day's, parallel to `Budget.days`


@dataclass(frozen=True)
class Budget:
    limits: BudgetLimits
    days: list[SpendDay]  # the last SPEND_DAYS UTC days, oldest first, today the last
    per_answer: Decimal | None  # None with no answer in the window
    estimate: Estimate | None = None  # None when the estimate is unavailable

    @property
    def today(self) -> Decimal:
        return self.days[-1].cost_usd

    @property
    def fraction(self) -> float:
        """Today's share of the cap; with a cap of 0, nothing (0) or everything (1)."""
        if self.limits.cap == 0:
            return 0.0 if self.today == 0 else 1.0
        return float(self.today / self.limits.cap)


@functools.cache
def budget_limits() -> BudgetLimits:
    """The cap and cutoff, read once per process; the served process reads them at start (`wsgi.py`), so an
    invalid value stops it there (`LimitsError`)."""
    values = read_limits(settings.LIMITS_FILE, BUDGET_NAMES)
    return BudgetLimits(cap=Decimal(repr(values["daily_budget_usd"])), cutoff=values["budget_paid_cutoff"])


def budget(
    window: int, limits: BudgetLimits, prices: PaidPrices | None, now: datetime | None = None
) -> Budget:
    now = now or datetime.now(UTC)
    today = now.astimezone(UTC).date()
    first = today - timedelta(days=SPEND_DAYS - 1)
    spent = dict(BudgetDay.objects.filter(day__range=(first, today)).values_list("day", "cost_usd"))
    days = [SpendDay(day, spent.get(day, Decimal(0))) for day in day_range(first, SPEND_DAYS)]
    start = window_start(window, now)
    estimate = None
    if prices:
        estimate = Estimate(
            per_answer=_estimated_per_answer(start, prices),
            days=_estimated_days(window_start(SPEND_DAYS, now), [day.day for day in days], prices),
        )
    return Budget(limits=limits, days=days, per_answer=_per_answer(start), estimate=estimate)


def _answers(start: datetime) -> QuerySet[PublicTrace]:
    """The window's answers: the traces from `start`, not expired, whose outcome is an answer."""
    return PublicTrace.objects.filter(
        created_at__gte=start, expires_at__gt=Now(), outcome__in=ANSWER_OUTCOMES
    )


def _per_answer(start: datetime) -> Decimal | None:
    """The mean `cost_usd` of the window's answers (LLD "Activity figures" rows), rounded half up to the
    cost columns' scale."""
    mean = _answers(start).aggregate(mean=Avg("cost_usd"))["mean"]
    return None if mean is None else fmt.half_up(Decimal(mean), fmt.COST_STEP)


def _estimated_per_answer(start: datetime, prices: PaidPrices) -> Decimal | None:
    """The mean estimate of the window's answers (the traces `_per_answer` averages), rounded half up once;
    None with no answer."""
    answers = _answers(start)
    count = answers.count()
    if count == 0:
        return None
    spans = TraceSpan.objects.filter(trace__in=answers, model__isnull=False)
    tokens = spans.values_list("step").annotate(tokens_in=Sum("tokens_in"), tokens_out=Sum("tokens_out"))
    return fmt.half_up(prices.total(tokens) / count, fmt.COST_STEP)


def _estimated_days(first: datetime, days: list[date], prices: PaidPrices) -> list[Decimal]:
    """Each UTC day's estimate: the traces created that day, whatever their outcome, removed ones included,
    not expired; rounded half up once per day."""
    spans = TraceSpan.objects.filter(
        trace__created_at__gte=first, trace__expires_at__gt=Now(), model__isnull=False
    )
    tokens = (
        spans.annotate(day=TruncDate("trace__created_at", tzinfo=UTC))
        .values_list("day", "step")
        .annotate(tokens_in=Sum("tokens_in"), tokens_out=Sum("tokens_out"))
    )
    exact: dict[date, Decimal] = {day: Decimal(0) for day in days}
    for day, step, tokens_in, tokens_out in tokens:
        if day in exact:
            exact[day] += prices.span(step, tokens_in, tokens_out) or Decimal(0)
    return [fmt.half_up(exact[day], fmt.COST_STEP) for day in days]
