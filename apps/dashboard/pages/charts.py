"""The geometry of the dashboard's 2D charts, in viewBox units; the templates write the SVG (LLD "1. Code
structure", libraries, "Dashboard charts": no chart library).

The shapes carry only their place and size: colors come from the stylesheet, one class per series, so the
SVG passes the `'self'`-only Content Security Policy. Text (axes, labels) is HTML outside the SVG, so it
never stretches with the panel; the exceptions are the gauge's cutoff label and the line chart's axis labels
and run numbers, SVG text in viewBoxes that keep their aspect ratio.
"""

import math
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field

COLUMNS_WIDTH = 1000  # the columns chart's viewBox, drawn with preserveAspectRatio="none"
COLUMNS_HEIGHT = 200
COLUMN_FILL = 0.62  # a column's share of its slot, the rest is the gap between columns
MIN_COLUMN_WIDTH = 3
BAR_WIDTH = 100  # a horizontal bar's viewBox width: its length is a percentage of the largest value
TOPIC_BAR_HEIGHT = 8  # a topic's bar, on its track
CITED_BAR_HEIGHT = 4  # a cited source's bar
NICE_STEPS = (1, 2, 5, 10)  # the axis tops out at 1, 2 or 5 x 10^n (10 is the next power's 1)
TICK_PARTS = 4  # ticks at each quarter of the axis
DECIMALS = 2  # places kept in viewBox numbers
# The budget gauge (prototype `drawGauge`): a half circle in a 220 x 130 viewBox that keeps its aspect ratio,
# so its cutoff label can be SVG text. The tick crosses the track from inside to outside it; the label sits
# past the tick's outer end.
GAUGE_CX, GAUGE_CY, GAUGE_R = 110, 112, 92
GAUGE_TICK_IN, GAUGE_TICK_OUT, GAUGE_LABEL_OUT = 13, 9, 22
# A line chart (the evals trend): a viewBox that keeps its aspect ratio, so its points stay round and its
# run numbers and axis labels can be SVG text. The plot sits inside margins that leave room for the y labels
# on the left, the run numbers below and a marker's radius at every edge.
LINE_WIDTH, LINE_HEIGHT = 320, 180
LINE_LEFT, LINE_RIGHT, LINE_TOP, LINE_BOTTOM = 40, 10, 10, 24
LINE_LABEL_GAP = 6  # between the plot and an axis label
LINE_MAX_NUMBERS = 10  # run numbers written below the plot; past it, every few
LINE_NUMBER_GAP = 8  # from the run numbers' baseline to the viewBox's bottom edge
LINE_NUMBER_Y = LINE_HEIGHT - LINE_NUMBER_GAP  # the run numbers' baseline, inside the bottom margin
LINE_MARK_R = 3.5  # a run's point
LINE_CROSS = 2.5  # half the size of the cross over a blocked run's point
KEY_HALF = LINE_MARK_R + 1  # half the side of the legend's mark: its point and the ring's stroke


@dataclass(frozen=True)
class Segment:
    series: str
    y: float
    height: float


@dataclass(frozen=True)
class Column:
    """A day's column, and its slot: the column and the gaps on both sides, the day's hover and tap target."""

    x: float
    width: float
    segments: list[Segment]
    slot_x: float
    slot_width: float


@dataclass(frozen=True)
class Bar:
    width: float


@dataclass(frozen=True)
class Tick:
    x1: float
    y1: float
    x2: float
    y2: float


@dataclass(frozen=True)
class LinePoint:
    x: float
    y: float


@dataclass(frozen=True)
class LineLabel:
    """A text on a line chart, its place ready for the SVG attributes."""

    x: str
    y: str
    text: str


@dataclass(frozen=True)
class LineFrame:
    """What every line chart shares, ready for the SVG attributes: the viewBox, the plot's left and right
    edges, a point's radius and the legend's mark."""

    box: str = f"0 0 {LINE_WIDTH} {LINE_HEIGHT}"
    left: str = f"{LINE_LEFT:g}"
    right: str = f"{LINE_WIDTH - LINE_RIGHT:g}"
    mark_r: str = f"{LINE_MARK_R:g}"
    # The legend's mark: a viewBox just big enough for a point and its ring, the cross over its centre.
    key_box: str = f"0 0 {2 * KEY_HALF:g} {2 * KEY_HALF:g}"
    key_centre: str = f"{KEY_HALF:g}"
    key_cross: str = field(default_factory=lambda: cross_path(LinePoint(KEY_HALF, KEY_HALF)))


@dataclass(frozen=True)
class ActivityFrame:
    """The sizes the activity page's columns and bars are drawn at, ready for the SVG attributes."""

    columns_box: str = f"0 0 {COLUMNS_WIDTH} {COLUMNS_HEIGHT}"
    columns_width: str = f"{COLUMNS_WIDTH}"
    columns_height: str = f"{COLUMNS_HEIGHT}"
    bar_width: str = f"{BAR_WIDTH}"
    topic_box: str = f"0 0 {BAR_WIDTH} {TOPIC_BAR_HEIGHT}"
    topic_height: str = f"{TOPIC_BAR_HEIGHT}"
    cited_box: str = f"0 0 {BAR_WIDTH} {CITED_BAR_HEIGHT}"
    cited_height: str = f"{CITED_BAR_HEIGHT}"


@dataclass(frozen=True)
class Gauge:
    """The gauge's paths and the cutoff mark's points; `fill` is None when nothing was spent."""

    track: str
    tint: str  # the track from the cutoff to the cap
    fill: str | None
    tick: Tick
    label_x: float
    label_y: float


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


def stacked_columns(rows: Sequence[Mapping[str, float]], series: Sequence[str], top: float) -> list[Column]:
    """One column per row, its series stacked from the bottom in the given order, on a 0 to `top` scale
    (`column_top`), with its slot (a row with nothing to draw has one too)."""
    if not rows:
        return []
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
        columns.append(
            Column(
                round(x, DECIMALS),
                round(width, DECIMALS),
                segments,
                round(index * slot, DECIMALS),
                round(slot, DECIMALS),
            )
        )
    return columns


def tick_y(value: float, top: float) -> float:
    """Where a gridline at `value` goes on a columns chart scaled to `top`."""
    return round(COLUMNS_HEIGHT - value / top * COLUMNS_HEIGHT, DECIMALS)


def bars(values: Sequence[float]) -> list[Bar]:
    """One horizontal bar per value, scaled to the largest."""
    largest = max(values, default=0)
    return [Bar(round(value / largest * BAR_WIDTH, DECIMALS) if largest else 0) for value in values]


def gauge(fraction: float, cutoff: float) -> Gauge:
    """The half-circle gauge filled to `fraction` of the cap (stopping at the cap) with its cutoff marked at
    `cutoff`, both shares of the cap."""
    filled = min(1.0, max(0.0, fraction))
    tick_in = _gauge_point(cutoff, GAUGE_R - GAUGE_TICK_IN)
    tick_out = _gauge_point(cutoff, GAUGE_R + GAUGE_TICK_OUT)
    label = _gauge_point(cutoff, GAUGE_R + GAUGE_LABEL_OUT)
    return Gauge(
        track=_gauge_arc(0, 1),
        tint=_gauge_arc(cutoff, 1),
        fill=_gauge_arc(0, filled) if filled > 0 else None,
        tick=Tick(*tick_in, *tick_out),
        label_x=label[0],
        label_y=label[1],
    )


def _gauge_point(share: float, radius: float = GAUGE_R) -> tuple[float, float]:
    """The point at `share` of the half circle, from its left end over the top to its right end."""
    angle = math.pi * (1 - share)
    x = GAUGE_CX + radius * math.cos(angle)
    y = GAUGE_CY - radius * math.sin(angle)
    return round(x, DECIMALS) + 0.0, round(y, DECIMALS) + 0.0  # + 0.0 turns -0.0 into 0.0


def _gauge_arc(start: float, end: float) -> str:
    """The arc between two shares; never more than half a circle, so its large-arc flag is always 0."""
    (x0, y0), (x1, y1) = _gauge_point(start), _gauge_point(end)
    return f"M {x0:g} {y0:g} A {GAUGE_R} {GAUGE_R} 0 0 1 {x1:g} {y1:g}"


def svg_number(value: float) -> str:
    """A viewBox number as an SVG attribute: no locale's decimal mark, no trailing zeros."""
    return f"{value:g}"


def line_x(index: int, count: int) -> float:
    """Where the point `index` of `count` evenly spaced points goes; a single point sits in the middle."""
    plot = LINE_WIDTH - LINE_LEFT - LINE_RIGHT
    if count <= 1:
        return round(LINE_LEFT + plot / 2, DECIMALS)
    return round(LINE_LEFT + index * plot / (count - 1), DECIMALS)


def line_xs(count: int) -> list[float]:
    """The x of each of `count` evenly spaced points, shared by every line of the same runs."""
    return [line_x(index, count) for index in range(count)]


def line_y(value: float, top: float) -> float:
    """Where `value` goes on a line chart scaled from 0 to `top`, kept inside the plot."""
    plot = LINE_HEIGHT - LINE_TOP - LINE_BOTTOM
    share = min(1.0, max(0.0, value / top)) if top > 0 else 0.0
    return round(LINE_TOP + plot * (1 - share), DECIMALS) + 0.0


def line_points(values: Sequence[float | None], top: float, xs: Sequence[float]) -> list[LinePoint | None]:
    """One point per value at its x of `xs` (`line_xs`), on a 0 to `top` scale; None, a gap, for a value that
    is None."""
    return [
        None if value is None else LinePoint(x, line_y(value, top))
        for x, value in zip(xs, values, strict=True)
    ]


def polyline_segments(points: Sequence[LinePoint | None]) -> list[str]:
    """The `points` attribute of each polyline of a line, split at its gaps; a lone point draws no segment
    (its marker shows it)."""
    segments: list[list[LinePoint]] = [[]]
    for point in points:
        if point is None:
            segments.append([])
        else:
            segments[-1].append(point)
    return [
        " ".join(f"{svg_number(p.x)},{svg_number(p.y)}" for p in segment)
        for segment in segments
        if len(segment) > 1
    ]


def line_numbers(xs: Sequence[float]) -> list[LineLabel]:
    """The run numbers below the plot, from 1, at the points' `xs`: all of them up to `LINE_MAX_NUMBERS`,
    otherwise every few, from the first."""
    step = math.ceil(len(xs) / LINE_MAX_NUMBERS)
    y = svg_number(LINE_NUMBER_Y)
    return [LineLabel(svg_number(x), y, str(index + 1)) for index, x in enumerate(xs) if index % step == 0]


def line_axis(top: float, labels: tuple[str, str]) -> list[LineLabel]:
    """The y axis's labels, left of the plot: `labels` (top, floor) at `top` and 0."""
    x = svg_number(LINE_LEFT - LINE_LABEL_GAP)
    return [
        LineLabel(x, svg_number(line_y(value, top)), text)
        for value, text in zip((top, 0), labels, strict=True)
    ]


def cross_path(point: LinePoint) -> str:
    """An x over `point`, `LINE_CROSS` from its centre each way."""
    x0, x1 = round(point.x - LINE_CROSS, DECIMALS), round(point.x + LINE_CROSS, DECIMALS)
    y0, y1 = round(point.y - LINE_CROSS, DECIMALS), round(point.y + LINE_CROSS, DECIMALS)
    return f"M {x0:g} {y0:g} L {x1:g} {y1:g} M {x0:g} {y1:g} L {x1:g} {y0:g}"
