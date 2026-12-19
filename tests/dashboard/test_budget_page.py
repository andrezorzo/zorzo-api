"""F02-T08: the budget panels of `/dash/` (spec, seam 1): today's budget and the daily spending.

`budget_daily` and `public_traces` rows are seeded by SQL, as the API writes them, on known UTC days; the page
is read over HTTP through the dashboard, in-process with Django's test client (DEBUG off), with the limits
file of each test. An invalid budget value is checked on the served process, by importing its WSGI module in
a subprocess as gunicorn does.
"""

import re
import subprocess
from collections.abc import Iterator
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from pathlib import Path
from typing import Any

import psycopg
import pytest

from tests.conftest import reset_tables, seed_budget
from tests.dashboard.conftest import (
    ROOT,
    insert_public_trace,
    parse_tables,
    run_dashboard,
    visible_text,
    write_limits,
)

CAP, CUTOFF = 0.10, 0.8
SPEND_DAYS = 14  # SPEND_DAYS (LLD "9. Values and configuration")
SPEND_TABLE = "Daily spending"  # the heading of the panel and the caption of its screen-reader table
TRACE_LIFE = timedelta(days=31)
EDGE = timedelta(minutes=1)
# The gauge's filled arc ends where its share of the half circle does (tests/dashboard/test_charts.py).
FILL_END = {"0.03": (55.92, 37.57), "0.07": (164.08, 37.57), "0.12": (202.0, 112.0)}


@pytest.fixture
def db(corpus_database: str, away_from_midnight: None) -> Iterator[str]:
    """The fixture corpus database with no budget rows and no traces before and after the test, and a clock
    away from 00:00 UTC (the rows are seeded by day)."""
    reset_tables(corpus_database, "budget_daily", "public_traces")
    yield corpus_database
    reset_tables(corpus_database, "budget_daily", "public_traces")


@pytest.fixture
def limits(pages: Any, tmp_path: Path) -> Iterator[Path]:
    """Points the pages at a limits file with a cap of US$ 0.10 and a cutoff of 0.8."""
    from django.test import override_settings
    from pages.budget import budget_limits

    path = write_limits(tmp_path / "limits.yaml", daily_budget_usd=CAP, budget_paid_cutoff=CUTOFF)
    budget_limits.cache_clear()
    with override_settings(LIMITS_FILE=path):
        yield path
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
        insert_public_trace(
            conn,
            created_at=created_at,
            expires_at=now - EDGE if expired else now + TRACE_LIFE,
            outcome=outcome,
            intent=None,
            lang=None,
            latency_ms=None,
            public_ok=False,
            cost_usd=Decimal(cost),
            payload={},
        )


def section(html: str, name: str) -> str:
    """One panel's HTML, by its class (`p-budget`, `p-spend`)."""
    found = re.search(rf'<section class="panel {name}".*?</section>', html, re.S)
    assert found is not None, f"no {name} panel"
    return found.group(0)


def spend_rows(panel: str) -> list[tuple[str, str]]:
    """The daily spending's screen-reader table: each day and its spending."""
    rows = parse_tables(panel).figures[SPEND_TABLE][1:]  # the first row is the header
    return [(day, spent) for day, spent in rows]


def day_label(day: date) -> str:
    return day.strftime("%m/%d")  # the English chart day (DAY_FORMAT)


def expected_rows(spent: dict[int, str]) -> list[tuple[str, str]]:
    """The SPEND_DAYS rows, oldest first and today the last, each with its spending by days back from today
    (US$ 0 for a day without one)."""
    return [
        (day_label(today() - timedelta(days=back)), f"US$ {spent.get(back, '0')}")
        for back in reversed(range(SPEND_DAYS))
    ]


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
    pages: Any, db: str, limits: Path, spent: str, states: dict[str, bool]
) -> None:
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


def test_a_day_with_no_row_spent_nothing(pages: Any, db: str, limits: Path) -> None:
    seed_day(db, today() - timedelta(days=1), "0.05")

    panel = section(open_dash(pages), "p-budget")

    assert "today US$ 0 of US$ 0.1" in visible_text(panel)
    assert "gauge-fill" not in panel


def serve_with(tmp_path: Path, url: str, **changes: object) -> subprocess.CompletedProcess[str]:
    """Imports the served dashboard's WSGI module as gunicorn does (`--chdir apps/dashboard`), with the
    repository's limits changed by `changes` (None deletes the name)."""
    limits_file = write_limits(tmp_path / "limits.yaml", **changes)
    return run_dashboard(
        ["-c", "import rag_dashboard.wsgi"], url, ROOT / "apps/dashboard", {"LIMITS_FILE": str(limits_file)}
    )


@pytest.mark.parametrize(
    ("changes", "name"),
    [
        pytest.param({"daily_budget_usd": None}, "daily_budget_usd", id="cap missing"),
        pytest.param({"daily_budget_usd": -0.01}, "daily_budget_usd", id="cap below zero"),
        pytest.param({"budget_paid_cutoff": 0}, "budget_paid_cutoff", id="cutoff zero"),
        pytest.param({"budget_paid_cutoff": 1.5}, "budget_paid_cutoff", id="cutoff above one"),
    ],
)
def test_an_invalid_budget_value_stops_the_served_dashboard(
    corpus_database: str, tmp_path: Path, changes: dict[str, object], name: str
) -> None:
    result = serve_with(tmp_path, corpus_database, **changes)

    assert result.returncode != 0
    assert name in result.stderr


def test_a_cap_of_zero_starts_the_served_dashboard(corpus_database: str, tmp_path: Path) -> None:
    result = serve_with(tmp_path, corpus_database, daily_budget_usd=0)

    assert result.returncode == 0, result.stderr


# -- AC2: the daily spending and the average cost per answer ------------------------------------------------


def test_the_daily_spending_shows_the_recent_utc_days_against_the_cap(
    pages: Any, db: str, limits: Path
) -> None:
    spent = {0: "0.012", 1: "0.034", 5: "0.0567", 9: "0.11", SPEND_DAYS - 1: "0.0789"}  # days back from today
    for back, cost in spent.items():
        seed_day(db, today() - timedelta(days=back), cost)
    seed_day(db, today() - timedelta(days=SPEND_DAYS), "0.0999")  # the day before the first day

    for query in ({}, {"window": "7"}):
        panel = section(open_dash(pages, **query), "p-spend")
        text = visible_text(panel)

        assert "Daily spending cap US$ 0.1" in text
        assert spend_rows(panel) == expected_rows(spent)
        assert "0.0999" not in panel
        plot = re.search(r'<svg class="plot"[^>]*>(.*?)</svg>', panel, re.S)
        assert plot is not None
        assert 'class="cap"' in plot.group(1)


def test_the_average_cost_per_answer_follows_the_window(pages: Any, db: str, limits: Path) -> None:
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


def test_a_window_with_no_answer_shows_a_dash(pages: Any, db: str, limits: Path) -> None:
    seed_trace(db, datetime.now(UTC) - EDGE, "0.5", outcome="abstained")

    assert "average cost per answer —" in visible_text(section(open_dash(pages), "p-budget"))


def test_an_empty_budget_renders_both_panels(pages: Any, db: str, limits: Path) -> None:

    html = open_dash(pages)

    assert "today US$ 0 of US$ 0.1" in visible_text(section(html, "p-budget"))
    spend = section(html, "p-spend")
    assert spend_rows(spend) == expected_rows({})
    assert 'class="cap"' in spend


# -- F02-T51 AC2: the estimated cost beside the real one ----------------------------------------------------

PAID_PRICES = ROOT / "config/models.yaml"  # US$ 0.10 per Mtok in and 0.50 out, on every stage
Span = tuple[str, int, int]  # (step, tokens in, tokens out)
SPAN_LATENCY_MS = 5
# Per language: the labels the page writes, and how it writes a cost.
ESTIMATE_TEXT = {
    "en": {
        "per_answer": "estimated cost per answer",
        "real": "average cost per answer",
        "column": "estimated",
        "legend": "spending estimated",
        "gauge": "today US$ 0.03 of US$ 0.1",
        "mark": ".",
    },
    "pt": {
        "per_answer": "custo estimado por resposta",
        "real": "custo médio por resposta",
        "column": "estimado",
        "legend": "gasto estimado",
        "gauge": "hoje US$ 0,03 de US$ 0,1",
        "mark": ",",
    },
}


def seed_spans(url: str, trace_id: Any, started_at: datetime, spans: list[Span]) -> None:
    with psycopg.connect(url) as conn:
        for step, tokens_in, tokens_out in spans:
            conn.execute(
                "INSERT INTO trace_spans (trace_id, step, started_at, latency_ms, model, provider, "
                "tokens_in, tokens_out) VALUES (%s, %s, %s, %s, 'm', 'p', %s, %s)",
                (trace_id, step, started_at, SPAN_LATENCY_MS, tokens_in, tokens_out),
            )


def seed_estimated_trace(
    url: str,
    created_at: datetime,
    spans: list[Span],
    *,
    outcome: str = "answered",
    cost: str = "0",
    expired: bool = False,
    removed: bool = False,
) -> None:
    now = datetime.now(UTC)
    with psycopg.connect(url) as conn:
        trace_id = insert_public_trace(
            conn,
            created_at=created_at,
            expires_at=now - EDGE if expired else now + TRACE_LIFE,
            outcome=outcome,
            intent=None,
            lang=None,
            latency_ms=None,
            public_ok=not removed,
            removed_at=now if removed else None,
            cost_usd=Decimal(cost),
            payload={},
        )
    seed_spans(url, trace_id, created_at, spans)


def seed_estimate_week(url: str) -> None:
    """Traces of known tokens at US$ 0.10 / 0.50 per Mtok: today's estimate, US$ 0.286, is above the cap
    (0.10) while the real spending, US$ 0.03, is below the cutoff (0.08)."""
    now = datetime.now(UTC)
    day = timedelta(days=1)
    seed_day(url, today(), "0.03")
    seed_estimated_trace(
        url, now - EDGE, [("route", 1_000_000, 100_000), ("answer", 500_000, 50_000)], cost="0.000004"
    )  # 0.15 + 0.075
    seed_estimated_trace(url, now - EDGE, [("route", 300_000, 20_000)], outcome="cached")  # 0.04
    seed_estimated_trace(url, now - EDGE, [("route", 100_000, 10_000)], outcome="abstained")  # 0.015
    seed_estimated_trace(url, now - EDGE, [("verify", 40_000, 4_000)], removed=True)  # 0.006, hidden, removed
    seed_estimated_trace(url, now - EDGE, [("route", 5_000_000, 0)], expired=True)  # not counted
    seed_estimated_trace(url, now - 3 * day, [("answer", 200_000, 20_000)])  # 0.03
    seed_estimated_trace(url, now - 10 * day, [("route", 100_000, 0)])  # 0.01
    seed_estimated_trace(url, now - 20 * day, [("route", 700_000, 0)])  # 0.07, outside the 14 days


@pytest.mark.parametrize("lang", ["en", "pt"])
def test_the_overview_shows_the_estimated_cost_beside_the_real_one_and_the_gauge_stays_the_real_spending(
    pages: Any, db: str, limits: Path, lang: str
) -> None:
    from django.test import override_settings

    seed_estimate_week(db)
    text = ESTIMATE_TEXT[lang]

    def shown(number: str) -> str:
        return f"US$ {number}".replace(".", text["mark"])

    with override_settings(MODELS_FILE=PAID_PRICES):
        week = open_dash(pages, window="7", lang=lang)
        month = open_dash(pages, window="30", lang=lang)

    # (0.225 + 0.04 + 0.006 + 0.03) / 4 answers, and with the 10 and 20 days back (0.01, 0.07) over 6
    for html, real, estimated in ((week, "0.000001", "0.07525"), (month, "0.000001", "0.0635")):
        budget_text = visible_text(section(html, "p-budget"))
        assert f"{text['real']} {shown(real)} {text['per_answer']} {shown(estimated)}" in budget_text
        assert text["gauge"] in budget_text
        gauge = re.search(r'class="gauge-fill" d="([^"]+)"', section(html, "p-budget"))
        assert gauge is not None
        assert [float(n) for n in gauge.group(1).split()[-2:]] == pytest.approx(FILL_END["0.03"], abs=0.01)
        assert re.search(r'<text class="mark-label"[^>]*>80%</text>', section(html, "p-budget"))

    spend = section(week, "p-spend")
    spent = {0: ("0.03", "0.286"), 3: ("0", "0.03"), 10: ("0", "0.01")}  # days back: (spent, estimated)
    header, *rows = parse_tables(spend).figures["Daily spending" if lang == "en" else "Gasto diário"]
    assert header[-1] == text["column"]
    assert len(rows) == SPEND_DAYS
    for index, row in enumerate(rows):
        back = SPEND_DAYS - 1 - index
        real, estimated = spent.get(back, ("0", "0"))
        assert row[1:] == [shown(real), shown(estimated)]
    assert text["legend"] in visible_text(spend)
    plot = re.search(r'<svg class="plot"[^>]*>(.*?)</svg>', spend, re.S)
    assert plot is not None
    outlines = re.findall(r'<rect class="est"[^>]*height="([^"]+)"', plot.group(1))
    # the axis tops out at 0.5, so 0.01, 0.03 and 0.286 are 4, 12 and 114.4 of its 200 units
    assert [float(height) for height in outlines] == pytest.approx([4.0, 12.0, 114.4])
    assert 'class="cap"' in plot.group(1)


def test_the_overview_shows_no_estimate_when_a_stage_has_no_paid_price(
    pages: Any, db: str, limits: Path
) -> None:
    from django.test import override_settings

    seed_estimate_week(db)

    with override_settings(MODELS_FILE=ROOT / "config/models.local.yaml"):
        html = open_dash(pages, window="7")

    budget_text = visible_text(section(html, "p-budget"))
    assert (
        "estimated cost per answer — No estimate: the models file has no paid price for every stage."
        in budget_text
    )
    spend = section(html, "p-spend")
    assert [row[0] for row in parse_tables(spend).figures[SPEND_TABLE]][:1] == ["day"]
    assert all(len(row) == 2 for row in parse_tables(spend).figures[SPEND_TABLE])  # no "estimated" column
    assert "estimated" not in visible_text(spend)
    assert 'class="est"' not in spend
    assert spend_rows(spend)[-1] == (day_label(today()), "US$ 0.03")
