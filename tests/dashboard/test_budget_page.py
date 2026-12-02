"""F02-T08: the budget panels of `/dash/` (spec, seam 1): today's budget and the daily spending.

`budget_daily` and `public_traces` rows are seeded by SQL, as the API writes them, on known UTC days; the page
is read over HTTP through the dashboard, in-process with Django's test client (DEBUG off), with the limits
file of each test. An invalid budget value is checked on the served process, by importing its WSGI module in
a subprocess as gunicorn does.
"""

import os
import re
import subprocess
import sys
from collections.abc import Callable, Iterator
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from pathlib import Path
from typing import Any

import psycopg
import pytest
import yaml
from psycopg.types.json import Jsonb

from tests.conftest import reset_tables, seed_budget
from tests.dashboard.conftest import visible_text

ROOT = Path(__file__).resolve().parents[2]
LIMITS = yaml.safe_load((ROOT / "config/limits.yaml").read_text())
CAP, CUTOFF = 0.10, 0.8
SPEND_DAYS = 14  # SPEND_DAYS (LLD "9. Values and configuration")
TRACE_LIFE = timedelta(days=31)
EDGE = timedelta(minutes=1)
WSGI_TIMEOUT_S = 60
# The gauge's filled arc ends where its share of the half circle does (tests/dashboard/test_charts.py).
FILL_END = {"0.03": (55.92, 37.57), "0.07": (164.08, 37.57), "0.12": (202.0, 112.0)}

LimitsFile = Callable[..., Path]


@pytest.fixture
def db(corpus_database: str) -> Iterator[str]:
    """The fixture corpus database with no budget rows and no traces before and after the test."""
    reset_tables(corpus_database, "budget_daily", "public_traces")
    yield corpus_database
    reset_tables(corpus_database, "budget_daily", "public_traces")


@pytest.fixture
def limits(tmp_path: Path) -> Iterator[LimitsFile]:
    """Points the pages at a limits file with the given cap and cutoff (others as in the repository's)."""
    from django.test import override_settings
    from pages.budget import budget_limits

    overrides: list[Any] = []

    def write(cap: object = CAP, cutoff: object = CUTOFF) -> Path:
        path = tmp_path / "limits.yaml"
        path.write_text(yaml.safe_dump({**LIMITS, "daily_budget_usd": cap, "budget_paid_cutoff": cutoff}))
        override = override_settings(LIMITS_FILE=path)
        override.enable()
        overrides.append(override)
        budget_limits.cache_clear()
        return path

    yield write
    for override in reversed(overrides):
        override.disable()
    budget_limits.cache_clear()


def today() -> date:
    return datetime.now(UTC).date()


def seed_day(url: str, day: date, cost: str) -> None:
    with psycopg.connect(url) as conn:
        conn.execute("INSERT INTO budget_daily (day, cost_usd) VALUES (%s, %s)", (day, Decimal(cost)))


def seed_trace(
    url: str, created_at: datetime, cost: str, outcome: str = "answered", expired: bool = False
) -> None:
    now = datetime.now(UTC)
    with psycopg.connect(url) as conn:
        conn.execute(
            "INSERT INTO public_traces (created_at, expires_at, outcome, cost_usd, payload) "
            "VALUES (%s, %s, %s, %s, %s)",
            (created_at, now - EDGE if expired else now + TRACE_LIFE, outcome, Decimal(cost), Jsonb({})),
        )


def section(html: str, name: str) -> str:
    """One panel's HTML, by its class (`p-budget`, `p-spend`)."""
    found = re.search(rf'<section class="panel {name}".*?</section>', html, re.S)
    assert found is not None, f"no {name} panel"
    return found.group(0)


def spend_rows(panel: str) -> list[tuple[str, str]]:
    """The daily spending's screen-reader table: each day and its spending."""
    return re.findall(r'<tr><th scope="row">([^<]+)</th><td>([^<]+)</td></tr>', panel)


def day_label(day: date) -> str:
    return day.strftime("%m/%d")  # the English chart day (DAY_FORMAT)


def open_dash(pages: Any, **query: str) -> str:
    response = pages.get("/dash/", query)
    assert response.status_code == 200
    return str(response.content.decode())


# -- AC1: today's budget ------------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("spent", "states"),
    [
        pytest.param("0.03", {}, id="below half the cap"),
        pytest.param("0.07", {}, id="above half, below the cutoff"),
        pytest.param("0.12", {"paid_disabled": True, "degraded": True}, id="above the cap"),
    ],
)
def test_the_gauge_shows_todays_spending_against_the_cap_with_the_cutoff_mark(
    pages: Any, db: str, limits: LimitsFile, spent: str, states: dict[str, bool]
) -> None:
    limits()
    seed_budget(db, float(spent), **states)

    panel = section(open_dash(pages), "p-budget")
    text = visible_text(panel)

    assert f"Today's budget 80% today US$ {spent} of US$ 0.1" in text  # never clamped to the cap
    assert "paid cutoff 80%" in text
    gauge = re.search(r'<svg class="gauge"[^>]*>(.*?)</svg>', panel, re.S)
    assert gauge is not None  # drawn on the server, inline
    assert re.search(r'<text class="mark-label"[^>]*>80%</text>', gauge.group(1))
    fill = re.search(r'class="gauge-fill" d="([^"]+)"', gauge.group(1))
    assert fill is not None
    end = [float(n) for n in fill.group(1).split()[-2:]]
    assert end == pytest.approx(FILL_END[spent], abs=0.01)


def test_a_day_with_no_row_spent_nothing(pages: Any, db: str, limits: LimitsFile) -> None:
    limits()
    seed_day(db, today() - timedelta(days=1), "0.05")

    panel = section(open_dash(pages), "p-budget")

    assert "today US$ 0 of US$ 0.1" in visible_text(panel)
    assert "gauge-fill" not in panel


def serve(limits_file: Path, url: str) -> subprocess.CompletedProcess[str]:
    """Imports the served dashboard's WSGI module as gunicorn does (`--chdir apps/dashboard`)."""
    return subprocess.run(
        [sys.executable, "-c", "import rag_dashboard.wsgi"],
        cwd=ROOT / "apps/dashboard",
        env={**os.environ, "DATABASE_URL": url, "APP_ENV": "local", "LIMITS_FILE": str(limits_file)},
        capture_output=True,
        text=True,
        timeout=WSGI_TIMEOUT_S,
    )


@pytest.mark.parametrize(
    ("values", "name"),
    [
        pytest.param({"daily_budget_usd": None}, "daily_budget_usd", id="cap missing"),
        pytest.param({"daily_budget_usd": -0.01}, "daily_budget_usd", id="cap below zero"),
        pytest.param({"budget_paid_cutoff": 0}, "budget_paid_cutoff", id="cutoff zero"),
        pytest.param({"budget_paid_cutoff": 1.5}, "budget_paid_cutoff", id="cutoff above one"),
    ],
)
def test_an_invalid_budget_value_stops_the_served_dashboard(
    corpus_database: str, tmp_path: Path, values: dict[str, object], name: str
) -> None:
    limits_file = tmp_path / "limits.yaml"
    merged = {**LIMITS, **values}
    limits_file.write_text(yaml.safe_dump({k: v for k, v in merged.items() if v is not None}))

    result = serve(limits_file, corpus_database)

    assert result.returncode != 0
    assert name in result.stderr


def test_a_cap_of_zero_starts_the_served_dashboard(corpus_database: str, tmp_path: Path) -> None:
    limits_file = tmp_path / "limits.yaml"
    limits_file.write_text(yaml.safe_dump({**LIMITS, "daily_budget_usd": 0}))

    result = serve(limits_file, corpus_database)

    assert result.returncode == 0, result.stderr


# -- AC2: the daily spending and the average cost per answer ------------------------------------------------


def test_the_daily_spending_shows_the_recent_utc_days_against_the_cap(
    pages: Any, db: str, limits: LimitsFile
) -> None:
    limits()
    spent = {0: "0.012", 1: "0.034", 5: "0.0567", 9: "0.11", SPEND_DAYS - 1: "0.0789"}  # days back from today
    for back, cost in spent.items():
        seed_day(db, today() - timedelta(days=back), cost)
    seed_day(db, today() - timedelta(days=SPEND_DAYS), "0.0999")  # the day before the first day

    for query in ({}, {"window": "7"}):
        panel = section(open_dash(pages, **query), "p-spend")
        text = visible_text(panel)

        assert "Daily spending cap US$ 0.1" in text
        assert spend_rows(panel) == [
            (day_label(today() - timedelta(days=back)), f"US$ {spent.get(back, '0')}")
            for back in reversed(range(SPEND_DAYS))
        ]  # oldest first, today the last, US$ 0 for a day without a row
        assert "0.0999" not in panel
        plot = re.search(r'<svg class="plot"[^>]*>(.*?)</svg>', panel, re.S)
        assert plot is not None
        assert 'class="cap"' in plot.group(1)


def test_the_average_cost_per_answer_follows_the_window(pages: Any, db: str, limits: LimitsFile) -> None:
    limits()
    now = datetime.now(UTC)
    seed_trace(db, now - EDGE, "0.000002")
    seed_trace(db, now - EDGE, "0.000003", outcome="cached")
    seed_trace(db, now - timedelta(days=10), "0.000010")  # inside only the 30-day window
    seed_trace(db, now - EDGE, "1", expired=True)
    for outcome in ("abstained", "declined", "degraded", "blocked", "error"):
        seed_trace(db, now - EDGE, "0.5", outcome=outcome)

    week = visible_text(section(open_dash(pages, window="7"), "p-budget"))
    month = visible_text(section(open_dash(pages, window="30"), "p-budget"))

    assert "average cost per answer US$ 0.000003" in week  # 0.0000025, rounded half up
    assert "average cost per answer US$ 0.000005" in month


def test_a_window_with_no_answer_shows_a_dash(pages: Any, db: str, limits: LimitsFile) -> None:
    limits()
    seed_trace(db, datetime.now(UTC) - EDGE, "0.5", outcome="abstained")

    assert "average cost per answer —" in visible_text(section(open_dash(pages), "p-budget"))


def test_an_empty_budget_renders_both_panels(pages: Any, db: str, limits: LimitsFile) -> None:
    limits()

    html = open_dash(pages)

    assert "today US$ 0 of US$ 0.1" in visible_text(section(html, "p-budget"))
    spend = section(html, "p-spend")
    days = [today() - timedelta(days=back) for back in reversed(range(SPEND_DAYS))]
    assert spend_rows(spend) == [(day_label(day), "US$ 0") for day in days]
    assert 'class="cap"' in spend
