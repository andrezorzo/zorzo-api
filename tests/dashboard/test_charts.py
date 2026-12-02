"""F02-T08 AC1: the budget gauge's geometry (prototype `drawGauge`), in its 220 x 130 viewBox.

The half circle is centred at (110, 112) with a radius of 92, from its left end (0% of the cap) over the top
(50%) to its right end (100%). The expected points are worked out by hand from that circle, to two decimals.
"""

import re

import pytest
from pages import charts

POINT = re.compile(r"-?\d+(?:\.\d+)?")
CUTOFF = 0.8  # BUDGET_PAID_CUTOFF in config/limits.yaml


def points(path: str) -> tuple[tuple[float, float], tuple[float, float]]:
    """The start and end points of an SVG arc path (`M x y A r r 0 0 1 x y`)."""
    numbers = [float(n) for n in POINT.findall(path)]
    return (numbers[0], numbers[1]), (numbers[-2], numbers[-1])


@pytest.mark.parametrize(
    ("fraction", "end"),
    [
        pytest.param(0.3, (55.92, 37.57), id="30% of the cap, left of the top"),
        pytest.param(0.7, (164.08, 37.57), id="70% of the cap, past the top"),
        pytest.param(1.2, (202.0, 112.0), id="120% of the cap, at the far end"),
        pytest.param(1.0, (202.0, 112.0), id="the cap, at the far end"),
    ],
)
def test_the_gauges_arc_fills_its_share_stops_at_the_cap_and_marks_the_cutoff(
    fraction: float, end: tuple[float, float]
) -> None:
    gauge = charts.gauge(fraction, CUTOFF)

    assert gauge.fill is not None
    fill_start, fill_end = points(gauge.fill)
    assert fill_start == (18.0, 112.0)  # the fill starts at the left end
    assert fill_end == pytest.approx(end, abs=0.01)
    assert points(gauge.track) == ((18.0, 112.0), (202.0, 112.0))
    # The tint runs from the cutoff to the cap; the tick crosses the track there, its label outside it.
    tint_start, tint_end = points(gauge.tint)
    assert tint_start == pytest.approx((184.43, 57.92), abs=0.01)
    assert tint_end == (202.0, 112.0)
    assert (gauge.tick.x1, gauge.tick.y1) == pytest.approx((173.91, 65.56), abs=0.01)
    assert (gauge.tick.x2, gauge.tick.y2) == pytest.approx((191.71, 52.63), abs=0.01)
    assert (gauge.label_x, gauge.label_y) == pytest.approx((202.23, 44.99), abs=0.01)


def test_a_gauge_with_nothing_spent_has_no_fill() -> None:
    assert charts.gauge(0, CUTOFF).fill is None
