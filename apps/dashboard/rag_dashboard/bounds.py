"""Where a rule value may lie, for the limits reader (`rag_dashboard.limits`)."""

import math
from dataclasses import dataclass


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
