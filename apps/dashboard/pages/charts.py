"""The geometry of the dashboard's 2D charts, in viewBox units; the templates write the SVG (LLD "1. Code
structure", libraries, "Dashboard charts": no chart library).

The shapes carry only their place and size: colors come from the stylesheet, one class per series, so the
SVG passes the `'self'`-only Content Security Policy. Text (axes, labels) is HTML outside the SVG, so it
never stretches with the panel.
"""

import math
from collections.abc import Mapping, Sequence
from dataclasses import dataclass

COLUMNS_WIDTH = 1000  # the columns chart's viewBox, drawn with preserveAspectRatio="none"
COLUMNS_HEIGHT = 200
COLUMN_FILL = 0.62  # a column's share of its slot, the rest is the gap between columns
MIN_COLUMN_WIDTH = 3
BAR_WIDTH = 100  # a horizontal bar's viewBox width: its length is a percentage of the largest value
NICE_STEPS = (1, 2, 5, 10)  # the axis tops out at 1, 2 or 5 x 10^n (10 is the next power's 1)
TICK_PARTS = 4  # ticks at each quarter of the axis
DECIMALS = 2  # places kept in viewBox numbers


@dataclass(frozen=True)
class Segment:
    series: str
    y: float
    height: float


@dataclass(frozen=True)
class Column:
    x: float
    width: float
    segments: list[Segment]


@dataclass(frozen=True)
class Bar:
    value: float
    width: float


def nice_max(value: float) -> float:
    """The smallest 1, 2 or 5 x 10^n at or above `value`; 1 when there is nothing to show."""
    if value <= 0:
        return 1
    power = 10 ** math.floor(math.log10(value))
    return float(next(step * power for step in NICE_STEPS if step * power >= value))


def ticks(top: float) -> list[float]:
    """The axis values from 0 to `top`, at each quarter."""
    return [top * part / TICK_PARTS for part in range(TICK_PARTS + 1)]


def column_top(
    rows: Sequence[Mapping[str, float]], series: Sequence[str], ceiling: float | None = None
) -> float:
    """The axis top of a stacked columns chart: the busiest row, or the ceiling when it is higher."""
    busiest = max((sum(row.get(s, 0) for s in series) for row in rows), default=0)
    return nice_max(max(busiest, ceiling or 0))


def stacked_columns(
    rows: Sequence[Mapping[str, float]], series: Sequence[str], ceiling: float | None = None
) -> list[Column]:
    """One column per row, its series stacked from the bottom in the given order, on the scale of
    `column_top` (a ceiling, such as a daily cap, stays inside the chart)."""
    if not rows:
        return []
    top = column_top(rows, series, ceiling)
    slot = COLUMNS_WIDTH / len(rows)
    width = max(slot * COLUMN_FILL, MIN_COLUMN_WIDTH)
    columns = []
    for index, row in enumerate(rows):
        base = 0.0
        segments = []
        for name in series:
            value = row.get(name, 0)
            if value <= 0:
                continue
            height = value / top * COLUMNS_HEIGHT
            base += height
            segments.append(Segment(name, round(COLUMNS_HEIGHT - base, DECIMALS), round(height, DECIMALS)))
        x = index * slot + (slot - width) / 2
        columns.append(Column(round(x, DECIMALS), round(width, DECIMALS), segments))
    return columns


def tick_y(value: float, top: float) -> float:
    """Where a gridline at `value` goes on a columns chart scaled to `top`."""
    return round(COLUMNS_HEIGHT - value / top * COLUMNS_HEIGHT, DECIMALS)


def bars(values: Sequence[float]) -> list[Bar]:
    """One horizontal bar per value, scaled to the largest."""
    largest = max(values, default=0)
    return [Bar(value, round(value / largest * BAR_WIDTH, DECIMALS) if largest else 0) for value in values]
