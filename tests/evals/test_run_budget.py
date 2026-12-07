"""F01-T11: an eval run's budget (`EVAL_RUN_BUDGET_USD`): a budget of 0 never spends."""

from datetime import date

from rag_core.adapters.run_budget import RunBudget

DAY = date(2026, 11, 28)
VISITORS_CAP = 0.10  # the daily budget the gateway passes; an eval run ignores it
SMALLEST_ESTIMATE = 1e-9


async def test_a_zero_budget_refuses_every_paid_reservation() -> None:
    budget = RunBudget(0.0, "EVAL_RUN_BUDGET_USD")
    assert await budget.reserve(DAY, SMALLEST_ESTIMATE, VISITORS_CAP) is False
    assert await budget.reserve(DAY, SMALLEST_ESTIMATE, VISITORS_CAP) is False
    assert budget.exhausted and budget.spent == 0.0


async def test_a_budget_reserves_until_its_cap() -> None:
    budget = RunBudget(0.01, "EVAL_RUN_BUDGET_USD")
    assert await budget.reserve(DAY, 0.006, VISITORS_CAP) is True
    assert budget.exhausted is False
    assert await budget.reserve(DAY, 0.006, VISITORS_CAP) is False
    assert budget.exhausted is True
