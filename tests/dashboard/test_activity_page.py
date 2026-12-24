"""F02-T06: the activity page `/dash/` (spec, seam 1).

The traces are seeded by SQL on known UTC days, as the API writes them, so each window's figures are known;
the page is read over HTTP through the dashboard, in-process with Django's test client (DEBUG off), against
the fixture corpus database.
"""

import html as html_lib
import re
import uuid
from collections.abc import Iterator, Sequence
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import psycopg
import pytest

from tests.conftest import reset_tables
from tests.dashboard.conftest import (
    TRACE_LIFETIME,
    assert_no_inline_style,
    assert_the_light_is_decorative,
    insert_public_trace,
    page_scripts,
    visible_text,
)

MANIFEST_STATIC_STORAGE = "whitenoise.storage.CompressedManifestStaticFilesStorage"
TEST_CACHE_TTL_S = 41  # not the default, so the header can only come from the setting
EDGE = timedelta(minutes=1)  # how far past a window's edge a row is seeded
RECENT_ROWS = 6  # RECENT_QUESTIONS_MAX (LLD "9. Values and configuration")
TIMES = "\N{MULTIPLICATION SIGN}"  # in the panel titles
STEP_DAYS = 14  # STEP_DAYS (LLD "9. Values and configuration")
SERIES = ("answered", "not in my sources", "declined", "search only", "blocked", "error")


@dataclass
class Span:
    step: str = "route"
    model: str | None = "test/route:free"
    tokens_in: int | None = 100
    tokens_out: int | None = 10
    fallback_reason: str | None = None
    latency_ms: int = 10
    status: str | None = None  # a tool span's (`step` `tool`)


@dataclass
class Row:
    """One `public_traces` row with its spans, as the API writes it."""

    created_at: datetime
    outcome: str = "answered"
    latency_ms: int | None = 1000
    session: str | None = None
    intent: str | None = "about_andre"
    public_ok: bool = True
    removed: bool = False
    expired: bool = False
    question: str = "Which AWS services has he used?"
    claims: list[dict[str, Any]] = field(default_factory=list)
    spans: list[Span] = field(default_factory=list)


def today_start() -> datetime:
    return datetime.now(UTC).replace(hour=0, minute=0, second=0, microsecond=0)


def window_start(days: int) -> datetime:
    """00:00 UTC of the day `days` - 1 days before today (LLD "Activity figures")."""
    return today_start() - timedelta(days=days - 1)


def session_hash(name: str) -> str:
    return name.encode().hex().ljust(64, "0")  # any 64-hex value: the page only counts distinct ones


def seed(url: str, rows: Sequence[Row]) -> list[uuid.UUID]:
    ids = []
    now = datetime.now(UTC)
    with psycopg.connect(url) as conn:
        for row in rows:
            trace_id = insert_public_trace(
                conn,
                created_at=row.created_at,
                expires_at=now - EDGE if row.expired else now + TRACE_LIFETIME,
                outcome=row.outcome,
                intent=row.intent,
                lang=None,
                latency_ms=row.latency_ms,
                public_ok=row.public_ok,
                removed_at=now if row.removed else None,
                session_hash=session_hash(row.session) if row.session else None,
                question=row.question,
                claims=row.claims,
            )
            for span in row.spans:
                conn.execute(
                    "INSERT INTO trace_spans (trace_id, step, started_at, latency_ms, model, provider, "
                    "fallback_reason, tokens_in, tokens_out, status)"
                    " VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)",
                    (
                        trace_id,
                        span.step,
                        row.created_at,
                        span.latency_ms,
                        span.model,
                        "test" if span.model else None,
                        span.fallback_reason,
                        span.tokens_in if span.model else None,
                        span.tokens_out if span.model else None,
                        span.status,
                    ),
                )
            ids.append(trace_id)
    return ids


@pytest.fixture
def db(corpus_database: str, away_from_midnight: None) -> Iterator[str]:
    """The fixture corpus database with no traces, gateway state or snapshot before and after the test, and a
    clock away from 00:00 UTC (the rows are seeded by day)."""
    reset_tables(corpus_database, "public_traces", "gateway_states", "external_snapshots")
    yield corpus_database
    reset_tables(corpus_database, "public_traces", "gateway_states", "external_snapshots")


def open_activity(pages: Any, **query: str) -> Any:
    return pages.get("/dash/", query)


def text_of(response: Any) -> str:
    assert response.status_code == 200
    return visible_text(response.content.decode())


def hrefs(html: str) -> list[str]:
    return [html_lib.unescape(h) for h in re.findall(r'href="([^"]*)"', html)]


def current_window(html: str) -> list[str]:
    """The window links marked current."""
    return re.findall(r'<a [^>]*href="\?window=(\d+)[^"]*"[^>]*aria-current="true"', html)


# -- AC1: the headline figures follow the window ------------------------------------------------------------


def headline_rows() -> list[Row]:
    """Rows on known days around the 7- and 30-day edges; the figures they make are in the tests below."""
    start7, start30, three_days_ago = window_start(7), window_start(30), today_start() - timedelta(days=3)
    big_answer = Span("answer", "test/answer:free", 15_000, 50, "timeout")
    failed_route = Span(fallback_reason="failed")
    limited_route = Span(tokens_in=90, tokens_out=0, fallback_reason="rate_limited")
    return [
        Row(today_start() + EDGE, "answered", 1000, "s1", spans=[Span(), big_answer]),
        Row(today_start() - timedelta(days=1), "cached", 2000, "s1", spans=[Span("cache", None)]),
        Row(three_days_ago, "abstained", 3000, "s2", public_ok=False, spans=[failed_route]),
        Row(start7 + EDGE, "blocked", 400, "s3", spans=[Span("guard", None)]),
        Row(start7 - EDGE, "declined", 1500, "s4", removed=True, spans=[Span(tokens_in=120, tokens_out=8)]),
        Row(start30 + timedelta(days=9), "degraded", 6400, None, spans=[limited_route]),
        Row(start30 + EDGE, "error", None, "s5"),
        # Outside both windows: before the 30 days, and expired today.
        Row(start30 - EDGE, "answered", 9999, "s6", spans=[Span(tokens_in=1_000_000)]),
        Row(today_start() + EDGE, "answered", 7777, "s7", expired=True, spans=[Span(tokens_in=1_000_000)]),
    ]  # fmt: skip


# What the rows above make in each window, in English (LLD "Activity figures"); the hidden abstained row and
# the removed declined one count like any other.
HEADLINES = {
    "7": [
        "Conversations 3",
        "Questions 4",
        "Median time 1.0 s",
        "p95 time 3.0 s",
        "Success 75 %",  # answered, cached and abstained, of 4
        "Fallback 100 %",  # both traces with a model call fell back
        "Input tokens 15.2 k",
        "Output tokens 70",
    ],
    "30": [
        "Conversations 5",  # the degraded row has no session hash
        "Questions 7",
        "Median time 1.5 s",  # the error row has no time
        "p95 time 6.4 s",
        "Success 42.9 %",
        "Fallback 75 %",  # 3 of the 4 traces with a model call
        "Input tokens 15.4 k",
        "Output tokens 78",
    ],
}


def test_the_headline_figures_follow_the_window(pages: Any, db: str) -> None:
    seed(db, headline_rows())

    for window, headline in HEADLINES.items():
        response = open_activity(pages, window=window)
        text = text_of(response)
        for figure in headline:
            assert figure in text, (window, figure)
        assert current_window(response.content.decode()) == [window]


def test_a_rerank_span_counts_in_neither_the_fallback_rate_nor_the_questions_that_called_a_model(
    pages: Any, db: str
) -> None:
    # F05-T33: a rerank span's model may be the local cross-encoder; the headline reads the chat models only.
    paid_rerank = Span("rerank", "mongodb/rerank-2.5", 0, 0)
    local_rerank = Span("rerank", "cross-encoder/mmarco-mMiniLMv2-L12-H384-v1", 0, 0, "timeout")
    seed(
        db,
        [
            Row(today_start() + EDGE, "answered", 1000, "s1", spans=[Span(), paid_rerank]),
            Row(today_start() + EDGE, "degraded", 4000, "s2", spans=[local_rerank]),  # search-only
        ],
    )
    text = text_of(open_activity(pages, window="7"))
    assert "Fallback 0 %" in text  # one question called a model, and it didn't fall back
    assert "Input tokens 100" in text


@pytest.mark.parametrize("query", [{}, {"window": "14"}, {"window": "abc"}, {"window": ""}])
def test_a_missing_or_invalid_window_is_30_days(pages: Any, db: str, query: dict[str, str]) -> None:
    seed(db, headline_rows())

    response = open_activity(pages, **query)

    text = text_of(response)
    for figure in HEADLINES["30"]:
        assert figure in text, figure
    assert current_window(response.content.decode()) == ["30"]


def test_the_language_switch_keeps_the_window(pages: Any, db: str) -> None:
    english = open_activity(pages, window="7", stray="x").content.decode()
    portuguese = open_activity(pages, window="7", lang="pt").content.decode()

    assert "?lang=pt&window=7" in hrefs(english)  # the canonical window, never the raw query
    assert not any("stray" in href for href in hrefs(english))
    assert {"?window=7&lang=en", "?window=30&lang=en"} <= set(hrefs(english))
    assert {"?window=7&lang=pt", "?window=30&lang=pt", "?lang=en&window=7"} <= set(hrefs(portuguese))
    assert 'class="tab is-active" aria-current="page" href="/dash/?lang=en"' in english


# -- AC2: the charts' figures are in the HTML --------------------------------------------------------------


def chunks_by_doc(url: str) -> dict[str, list[int]]:
    with psycopg.connect(url) as conn:
        rows = conn.execute(
            "SELECT d.doc_key, c.id FROM chunks c JOIN documents d ON d.id = c.document_id "
            "JOIN corpus_versions v ON v.version = d.corpus_version WHERE v.status = 'active' ORDER BY c.id"
        ).fetchall()
    found: dict[str, list[int]] = {}
    for key, chunk in rows:
        found.setdefault(key, []).append(chunk)
    return found


def claim(verdict: str, *sources: int) -> dict[str, Any]:
    return {"text": "He used Lambda.", "verdict": verdict, "sources": list(sources)}


def chart_rows(url: str) -> list[Row]:
    chunks = chunks_by_doc(url)
    faq, narrative, site = chunks["faq-en"], chunks["narrativa-pt"], chunks["site-design"]
    today = today_start() + EDGE
    two_days_ago = today - timedelta(days=2)
    return [
        # Two answers cite the FAQ (one of them hidden), one the career narrative; unsupported and gap claims
        # cite nothing.
        Row(today, "answered", claims=[claim("supported", faq[0]), claim("partial", faq[-1], narrative[0])]),
        Row(today, "cached", public_ok=False, claims=[claim("supported", faq[0])]),
        Row(today, "abstained", claims=[claim("unsupported", site[0]), claim("gap")]),
        Row(two_days_ago, "answered", intent="off_topic", removed=True),
        Row(two_days_ago, "blocked", intent=None),
        Row(two_days_ago, "error", intent=None),
        Row(two_days_ago, "degraded", intent=None),
        Row(two_days_ago, "declined", intent="off_topic"),
        # In the 30-day window only.
        Row(window_start(7) - EDGE, "answered", intent="project", claims=[claim("supported", site[0])]),
        # Outside every window: before the 30 days, and expired today. Neither counts anywhere.
        Row(window_start(30) - EDGE, "answered", claims=[claim("supported", site[0])]),
        Row(today, "answered", intent="expired_topic", expired=True, claims=[claim("supported", site[0])]),
    ]


def daily_panel(html: str) -> str:
    """The questions-per-day panel's markup, up to the next panel."""
    start = html.index('class="panel p-daily"')
    return html[start : html.index('class="panel ', start + 1)]


def day_label(moment: datetime) -> str:
    return moment.strftime("%m/%d")


def test_the_charts_figures_are_in_the_html(pages: Any, db: str) -> None:
    """Hidden and removed rows count; expired ones and those before the window don't."""
    seed(db, chart_rows(db))

    week, month = open_activity(pages, window="7"), open_activity(pages, window="30")

    html, text = week.content.decode(), text_of(week)
    month_text = text_of(month)
    # Questions per day: one row per UTC day of the window, a count per outcome series, then the total.
    assert f"day {' '.join(SERIES)} total" in text
    today, two_days_ago = today_start(), today_start() - timedelta(days=2)
    day_before_window = today - timedelta(days=7)  # the 8th day counting today
    for texts in (text, month_text):
        assert f"{day_label(today)} 2 1 0 0 0 0 3" in texts  # cached counts as answered
        assert f"{day_label(two_days_ago)} 1 0 1 1 1 1 5" in texts
    for empty in (1, 3, 4, 5, 6):
        assert f"{day_label(today - timedelta(days=empty))} 0 0 0 0 0 0 0" in text
    assert f"{day_label(day_before_window)} 1 0" not in text  # no row for a day before the window
    assert f"{day_label(day_before_window)} 1 0 0 0 0 0 1" in month_text
    # one column per day, each with its figures on hover; the daily spending's columns share the class
    assert daily_panel(html).count('class="col-day"') == 7
    assert daily_panel(month.content.decode()).count('class="col-day"') == 30
    assert f"<title>{day_label(today)} · answered 2 · not in my sources 1" in html
    # Topics: each intent's share of the window's questions with one and its count, highest first.
    assert "about_andre 60% 3 off_topic 40% 2" in text
    assert "about_andre 50% 3 off_topic 33.3% 2 project 16.7% 1" in month_text
    for texts in (text, month_text):
        assert "expired_topic" not in texts
    # Most cited sources: answers citing each document, with its title and kind.
    assert "01 FAQ faq 2 02 Narrativa de carreira narrative 1" in text
    assert "How this site works" not in text
    assert "01 FAQ faq 2 02 How this site works site_doc 1 03 Narrativa de carreira narrative 1" in month_text
    assert "see the 3 sources" in text and "/dash/sources?lang=en" in hrefs(html)
    # Each chart is an inline SVG drawn on the server.
    for panel in ("p-daily", "p-topics", "p-cited"):
        section = re.search(rf'<section class="panel {panel}".*?</section>', html, re.S)
        assert section is not None and "<svg" in section.group(0), panel


# -- F02-T11 AC1: the time per step, a table the 3D chart replaces -----------------------------------------


def step_rows() -> list[Row]:
    today = today_start() + EDGE
    two_days_ago = today - timedelta(days=2)
    return [
        # Today: two route spans of one hidden trace and one of another, so route's figure is their mean
        # (100 + 201 + 151) / 3 = 150.67, rounded half up to 151 ms; a step the pipeline's order doesn't know
        # goes last.
        Row(today, public_ok=False, spans=[Span("route", latency_ms=100), Span("route", latency_ms=201)]),
        Row(today, spans=[Span("route", latency_ms=151), Span("retrieve", latency_ms=40), Span("custom")]),
        # Two days ago: a removed trace's spans count; retrieve has no span that day.
        Row(two_days_ago, removed=True, spans=[Span("route", latency_ms=30), Span("guard", latency_ms=7)]),
        # The day before the first day, and expired today: their spans count nowhere (no rerank or answer
        # column, route's figures unchanged).
        Row(window_start(STEP_DAYS) - EDGE, spans=[Span("route", latency_ms=9999), Span("rerank")]),
        Row(today, expired=True, spans=[Span("route", latency_ms=5000), Span("answer")]),
    ]


def step_table(days: dict[int, str]) -> str:
    """The table's text: caption, header, then one row per UTC day of the last `STEP_DAYS`, today last; a day
    missing from `days` (by how many days before today) has no span of any step."""
    header = "Mean time per step and UTC day day guard route retrieve custom"
    rows = [
        f"{day_label(today_start() - timedelta(days=back))} {days.get(back, '— — — —')}"
        for back in range(STEP_DAYS - 1, -1, -1)
    ]
    return " ".join([header, *rows])


def test_the_time_per_step_shows_each_steps_mean_per_utc_day_as_a_table(pages: Any, db: str) -> None:
    seed(db, step_rows())

    for query in ({}, {"window": "7"}):  # it doesn't follow the window
        response = open_activity(pages, **query)
        html, text = response.content.decode(), text_of(response)

        assert step_table({0: "— 151 ms 40 ms 10 ms", 2: "7 ms 30 ms — —"}) in text, query
        assert 'data-ms="151"' in html and 'data-ms="9999"' not in html
        host = re.search(r"<div [^>]*class=\"steps3d\"[^>]*>", html)
        assert host is not None and " hidden" in host.group(0)
        assert 'data-three="/dash/static/pages/vendor/three/three.module.min.js"' in host.group(0)


def test_tool_spans_are_not_a_step_in_the_time_per_step(pages: Any, db: str) -> None:
    """F04-T01 AC5: `tools` comes after `rerank`, and a tool call's span (inside `tools`' time) is no step."""
    tool = Span("tool", model=None, latency_ms=500, status="ok")
    steps = [Span("assess", latency_ms=30), Span("tools", latency_ms=20), tool, Span("rerank", latency_ms=10)]
    seed(db, [Row(today_start() + EDGE, spans=steps)])
    text = text_of(open_activity(pages))
    assert "Mean time per step and UTC day day rerank tools assess " in text
    assert "10 ms 20 ms 30 ms" in text and "500 ms" not in text


def test_with_no_step_in_the_last_days_the_panel_says_so(pages: Any, db: str) -> None:
    seed(db, [Row(window_start(STEP_DAYS) - EDGE, spans=[Span("route")])])

    response = open_activity(pages)

    assert f"Time per step {TIMES} day No step times in the last 14 days yet." in text_of(response)
    html = response.content.decode()
    assert "steps-table" not in html and "data-three" not in html


def test_the_activity_page_reads_without_javascript_and_sends_the_cache_and_security_headers(
    pages: Any, db: str
) -> None:
    from django.test import override_settings

    seed(db, chart_rows(db))

    with override_settings(DASH_CACHE_TTL=TEST_CACHE_TTL_S):
        response = open_activity(pages, lang="pt")

    html = response.content.decode().lower()
    assert page_scripts(html) == ["pages/js/light.js", "pages/js/tips.js", "pages/js/steps3d.js"]
    assert_no_inline_style(html)
    assert response["Content-Type"] == "text/html; charset=utf-8"
    assert response["Content-Language"] == "pt"
    assert response["Cache-Control"] == f"public, max-age={TEST_CACHE_TTL_S}"
    assert response["X-Content-Type-Options"] == "nosniff"
    assert response["X-Frame-Options"] == "DENY"
    assert response["Referrer-Policy"] == "same-origin"
    policy = dict(
        (d.split()[0], d.split()[1:]) for d in response["Content-Security-Policy"].split(";") if d.strip()
    )
    for directive in ("default-src", "script-src", "style-src", "font-src", "img-src"):
        assert policy[directive] == ["'self'"], directive


def test_the_light_is_decorative(pages: Any, db: str) -> None:
    seed(db, chart_rows(db) + step_rows())

    assert_the_light_is_decorative(open_activity(pages).content.decode())


def test_an_empty_window_renders_every_panel(pages: Any, db: str) -> None:
    text = text_of(open_activity(pages))

    assert "Questions 0" in text and "Median time —" in text and "Success —" in text
    assert "Input tokens —" in text
    for empty in (
        "No questions in this window yet.",
        "No topics in this window yet.",
        "No cited sources in this window yet.",
        "No public questions yet.",
        "state unknown · no state yet",  # F02-T07: no gateway state written
        "Uptime unavailable",
    ):
        assert empty in text, empty


def test_every_static_file_the_activity_page_names_exists(pages: Any, db: str, tmp_path: Path) -> None:
    """With production's manifest storage, `{% static %}` fails on a path `collectstatic` didn't collect; the
    spans put the 3D chart's host, and its three.js URL, on the page."""
    from django.conf import settings
    from django.core.management import call_command
    from django.test import override_settings

    seed(db, step_rows())
    manifest = {**settings.STORAGES, "staticfiles": {"BACKEND": MANIFEST_STATIC_STORAGE}}
    with override_settings(STORAGES=manifest, STATIC_ROOT=tmp_path):
        call_command("collectstatic", interactive=False, verbosity=0)
        html = open_activity(pages).content.decode()
    linked = re.findall(r'(?:href|src|data-three)="/dash/static/([^"]+)"', html)
    assert any(path.startswith("pages/vendor/three/three.module.min.") for path in linked)
    for path in linked:
        assert (tmp_path / path).is_file(), path


# -- AC3: the recent questions list only public answered, abstained and cached questions -------------------


def test_recent_questions_list_only_public_answered_abstained_and_cached_questions(
    pages: Any, db: str
) -> None:
    now = datetime.now(UTC) - timedelta(hours=1)

    def at(seconds: int, outcome: str = "answered", **kwargs: Any) -> Row:
        return Row(
            now - timedelta(seconds=seconds), outcome, question=f"Question {outcome} {seconds}?", **kwargs
        )

    # Every refused row is newer than the last shown one, so each filter is what keeps it out.
    allowed = [at(0), at(120, "abstained"), at(240, "cached"), *(at(n * 120) for n in range(3, 8))]
    refused = [
        *(at(30 + n * 60, outcome) for n, outcome in enumerate(("declined", "blocked", "degraded", "error"))),
        at(270, public_ok=False),
        at(330, removed=True),
        at(390, expired=True),
    ]
    ids = seed(db, [*allowed, *refused])

    html = open_activity(pages).content.decode()

    shown = allowed[:RECENT_ROWS]
    positions = [html.index(html_lib.escape(row.question)) for row in shown]
    assert positions == sorted(positions)  # newest first
    text = visible_text(html)
    for row, trace_id in zip(shown, ids, strict=False):
        assert f"/dash/t/{trace_id}?lang=en" in hrefs(html)
        assert f"Open the trace of: {row.question}" in html_lib.unescape(html)
    assert "Question answered 0? answered 1.0 s" in text
    assert "Question abstained 120? not in my sources 1.0 s" in text
    assert "Question cached 240? reused answer 1.0 s" in text
    for row in [*allowed[RECENT_ROWS:], *refused]:
        assert row.question not in html, row.question


# -- AC4: conversations count distinct sessions, and rows without one count as questions only ---------------


def test_conversations_count_distinct_sessions_and_rows_without_one_count_as_questions_only(
    pages: Any, db: str
) -> None:
    today = today_start() + EDGE
    ids = seed(db, [Row(today, session="a"), Row(today, session="a"), Row(today, session="b"), Row(today)])

    html = open_activity(pages).content.decode()
    trace_html = pages.get(f"/dash/t/{ids[0]}").content.decode()

    text = visible_text(html)
    assert "Conversations 2" in text and "Questions 4" in text
    for name in ("a", "b"):
        assert session_hash(name) not in html and session_hash(name) not in trace_html
