"""Rule values (LLD "Values and configuration"): an invalid combination stops the app at startup."""

from pathlib import Path

import pytest
import yaml
from data.retention import RETENTION_NAMES
from pydantic import ValidationError
from rag_core.limits import RETENTION_FLOOR_S, SESSION_TTL_FLOOR_S, Limits, load_limits
from rag_dashboard import limits as dashboard_limits
from rag_dashboard.limits import BUDGET_NAMES, read_limits

ROOT = Path(__file__).resolve().parents[2]


def test_the_answer_reserve_must_leave_time_before_the_answer() -> None:
    values = yaml.safe_load((ROOT / "config/limits.yaml").read_text())
    with pytest.raises(ValidationError, match="answer_reserve"):
        Limits.model_validate({**values, "answer_reserve": values["request_deadline"]})


def test_the_answer_reserve_must_hold_the_judges_timeout() -> None:
    values = yaml.safe_load((ROOT / "config/limits.yaml").read_text())
    judge = float(values["timeout_judge"])
    with pytest.raises(ValidationError, match=rf"answer_reserve \({judge}\).*timeout_judge \({judge}\)"):
        Limits.model_validate({**values, "answer_reserve": judge})


def test_the_verify_reserve_must_fit_in_the_judges_timeout() -> None:
    values = yaml.safe_load((ROOT / "config/limits.yaml").read_text())
    judge = float(values["timeout_judge"])
    too_long = judge + 1
    with pytest.raises(ValidationError, match=rf"verify_reserve \({too_long}\).*timeout_judge \({judge}\)"):
        Limits.model_validate({**values, "verify_reserve": too_long})
    assert Limits.model_validate({**values, "verify_reserve": judge}).verify_reserve == judge


def test_the_guard_threshold_is_a_probability() -> None:
    values = yaml.safe_load((ROOT / "config/limits.yaml").read_text())
    assert Limits.model_validate(values).guard_threshold == 0.5
    for bad in (0, 1.5, -0.1):
        with pytest.raises(ValidationError, match="guard_threshold"):
            Limits.model_validate({**values, "guard_threshold": bad})


def test_the_dashboard_reads_the_same_retention_values_as_the_core() -> None:
    """The dashboard reads its retention values with its own reader (ADR 0015); the file stays their only
    owner, and the core validates them with the rest (F01-T15)."""
    path = ROOT / "config/limits.yaml"
    core = load_limits(path)
    assert read_limits(path, RETENTION_NAMES) == {name: getattr(core, name) for name in RETENTION_NAMES}
    assert (dashboard_limits.RETENTION_FLOOR_S, dashboard_limits.SESSION_TTL_FLOOR_S) == (
        RETENTION_FLOOR_S,
        SESSION_TTL_FLOOR_S,
    )
    # A new retention value without a floor would otherwise pass anything above zero.
    assert set(RETENTION_NAMES) <= dashboard_limits.BOUNDS.keys()


def test_the_dashboard_reads_the_same_cap_and_cutoff_as_the_core(tmp_path: Path) -> None:
    """The served pages read `DAILY_BUDGET_USD` and `BUDGET_PAID_CUTOFF` with the dashboard's reader
    (F02-T08), with the core's bounds: a cap of 0 is accepted, a cutoff must be above 0 and at most 1."""
    path = ROOT / "config/limits.yaml"
    core = load_limits(path)
    assert read_limits(path, BUDGET_NAMES) == {name: getattr(core, name) for name in BUDGET_NAMES}
    values = yaml.safe_load(path.read_text())
    edges = tmp_path / "limits.yaml"
    edges.write_text(yaml.safe_dump({**values, "daily_budget_usd": 0, "budget_paid_cutoff": 1}))
    assert read_limits(edges, BUDGET_NAMES) == {"daily_budget_usd": 0, "budget_paid_cutoff": 1}
    assert Limits.model_validate({**values, "daily_budget_usd": 0, "budget_paid_cutoff": 1})


@pytest.mark.parametrize(
    ("name", "too_small"),
    [
        # A units slip (90 meant as days) passes "above zero" and would delete nearly every row.
        ("retention_questions", 90),
        ("retention_logs", 86399),
        ("retention_retired_versions", 1),
        ("retention_defense_events", 3600),
        ("retention_public_traces", 600),
        ("session_ttl", 59),
    ],
)
def test_a_retention_window_below_its_floor_is_refused(name: str, too_small: int) -> None:
    values = yaml.safe_load((ROOT / "config/limits.yaml").read_text())
    with pytest.raises(ValidationError, match=name):
        Limits.model_validate({**values, name: too_small})
