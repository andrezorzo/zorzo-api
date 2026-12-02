"""The few rule values the dashboard needs from `limits.yaml` (LLD "6.11 Retention", runner; the budget's cap
and cutoff, F02-T08).

The file's owner and full validator is the core, which the dashboard never imports (ADR 0015); this reader
takes only the names it is given and checks each one.
"""

import math
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path

import yaml

RETENTION_FLOOR_S = 86400  # one day
SESSION_TTL_FLOOR_S = 60
BUDGET_NAMES = ("daily_budget_usd", "budget_paid_cutoff")  # what the served pages read (F02-T08)


@dataclass(frozen=True)
class Bounds:
    """Where a value may lie: above `low` (or at it, when `low_included`) and at most `high`."""

    low: float = 0
    low_included: bool = False
    high: float = math.inf
    unit: str = ""

    def admits(self, value: float) -> bool:
        above = value >= self.low if self.low_included else value > self.low
        return above and value <= self.high

    def __str__(self) -> str:
        unit = f" {self.unit}" if self.unit else ""
        text = f"{'at least' if self.low_included else 'above'} {self.low:g}{unit}"
        return text if self.high == math.inf else f"{text} and at most {self.high:g}{unit}"


# Each name's bounds, as the core's `Limits` checks them; a name not listed needs only to be above zero. The
# retention floors catch a units slip (90 meant as days) before the run deletes nearly every row (LLD "6.11
# Retention", runner); the cap may be 0 (no paid spend) and the cutoff is a share of the cap.
ABOVE_ZERO = Bounds()
BOUNDS = {
    "retention_questions": Bounds(RETENTION_FLOOR_S, low_included=True, unit="seconds"),
    "retention_logs": Bounds(RETENTION_FLOOR_S, low_included=True, unit="seconds"),
    "retention_retired_versions": Bounds(RETENTION_FLOOR_S, low_included=True, unit="seconds"),
    "retention_defense_events": Bounds(RETENTION_FLOOR_S, low_included=True, unit="seconds"),
    "session_ttl": Bounds(SESSION_TTL_FLOOR_S, low_included=True, unit="seconds"),
    "daily_budget_usd": Bounds(0, low_included=True),
    "budget_paid_cutoff": Bounds(0, high=1),
}


class LimitsError(Exception):
    """The limits file can't be read, or a value the caller needs is missing or invalid."""


def read_limits(path: Path, names: Iterable[str]) -> dict[str, float]:
    """The named values, each a finite number (a bool is refused) within its `BOUNDS`."""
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
        bounds = BOUNDS.get(name, ABOVE_ZERO)
        if not bounds.admits(value):
            raise LimitsError(f"{name} must be {bounds}")
        found[name] = float(value)
    return found
