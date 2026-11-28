"""The few rule values the dashboard needs from `limits.yaml` (LLD "6.11 Retention", runner).

The file's owner and full validator is the core, which the dashboard never imports (ADR 0015); this reader
takes only the names it is given and checks each one.
"""

import math
from collections.abc import Iterable
from pathlib import Path

import yaml


class LimitsError(Exception):
    """The limits file can't be read, or a value the caller needs is missing or invalid."""


def read_limits(path: Path, names: Iterable[str]) -> dict[str, float]:
    """The named values, each a finite number above zero (a bool is refused)."""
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
        if value <= 0:
            raise LimitsError(f"{name} must be above zero")
        found[name] = float(value)
    return found
