"""The few rule values the dashboard needs from `limits.yaml` (LLD "6.11 Retention", runner; the budget's cap
and cutoff, F02-T08).

The file's owner and full validator is the core, which the dashboard never imports (ADR 0015); this reader
takes only the names it is given and checks each one.
"""

import math
from collections.abc import Iterable
from pathlib import Path

import yaml

# Floors that catch a units slip (90 meant as days) before the run deletes nearly every row; the core's
# `Limits` keeps the same ones (LLD "6.11 Retention", runner). A name without its own floor or bounds needs
# only to be above zero.
RETENTION_FLOOR_S = 86400  # one day
SESSION_TTL_FLOOR_S = 60
FLOORS = {
    "retention_questions": RETENTION_FLOOR_S,
    "retention_logs": RETENTION_FLOOR_S,
    "retention_retired_versions": RETENTION_FLOOR_S,
    "retention_defense_events": RETENTION_FLOOR_S,
    "session_ttl": SESSION_TTL_FLOOR_S,
}
# Names whose bounds differ from "above zero", as the core's `Limits` checks them: the cap may be 0 (no paid
# spend), the cutoff is a share of the cap.
AT_LEAST_ZERO = frozenset({"daily_budget_usd"})
AT_MOST_ONE = frozenset({"budget_paid_cutoff"})


class LimitsError(Exception):
    """The limits file can't be read, or a value the caller needs is missing or invalid."""


def read_limits(path: Path, names: Iterable[str]) -> dict[str, float]:
    """The named values, each a finite number (a bool is refused) above zero and at least its floor, or within
    its own bounds (`AT_LEAST_ZERO`, `AT_MOST_ONE`)."""
    try:
        values = yaml.safe_load(path.read_text())
    except (OSError, yaml.YAMLError) as exc:
        raise LimitsError(f"cannot read {path}: {type(exc).__name__}") from exc
    if not isinstance(values, dict):
        raise LimitsError(f"{path} is not a mapping")
    found: dict[str, float] = {}
    for name in names:
        value = values.get(name)
        if isinstance(value, bool) or not isinstance(value, int | float) or not math.isfinite(value):
            raise LimitsError(f"{name} must be a number")
        if name in AT_LEAST_ZERO:
            if value < 0:
                raise LimitsError(f"{name} must be at least zero")
        elif value <= 0:
            raise LimitsError(f"{name} must be above zero")
        if name in AT_MOST_ONE and value > 1:
            raise LimitsError(f"{name} must be at most 1")
        floor = FLOORS.get(name)
        if floor is not None and value < floor:
            raise LimitsError(f"{name} must be at least {floor} seconds")
        found[name] = float(value)
    return found
