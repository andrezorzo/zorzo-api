"""F02-T07 AC1, AC3: the status and active chain panels of `/dash/`.

The gateway state is written by the real API (`POST /api/v1/ask` with the fake provider; the state written
through its own reporter), and read back over HTTP through the dashboard, in-process with Django's test client
(DEBUG off), against the same database. Only the states no running API writes on purpose (stale, unreadable)
and the uptime snapshots are seeded with SQL.
"""

from collections.abc import Callable, Iterator
from contextlib import ExitStack
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import psycopg
import pytest
import yaml
from fastapi.testclient import TestClient
from psycopg.types.json import Jsonb

from tests.api.test_answer import ANSWER_A, ANSWER_B, CLAIMS, JUDGE, answer, routed, verdicts
from tests.api.test_ask import ask
from tests.conftest import ROOT, api_settings, build_app, reset_tables, seed_budget
from tests.dashboard.conftest import visible_text
from tests.fakes.openrouter import FakeOpenRouter, Reply

STATE_TABLES = ("gateway_states", "external_snapshots", "budget_daily", "alert_states", "log_events")
TEST_MODELS = ROOT / "tests/fixtures/models.test.yaml"
STALE_MODEL = "stale/only-in-the-old-state"
TIME = "%H:%M:%S"

ApiFactory = Callable[..., TestClient]


@pytest.fixture
def fake() -> FakeOpenRouter:
    return FakeOpenRouter()


@pytest.fixture
def make_api(corpus_database: str, fake: FakeOpenRouter) -> Iterator[ApiFactory]:
    """Builds the API under test (its models file given); every one built is stopped, and the state tables
    emptied, after the test."""
    reset_tables(corpus_database, *STATE_TABLES)
    with ExitStack() as running:

        def make(models_file: Path = TEST_MODELS) -> TestClient:
            app = build_app(api_settings(corpus_database, models_file=models_file), openrouter=fake)
            return running.enter_context(TestClient(app))

        yield make
    reset_tables(corpus_database, *STATE_TABLES)


@pytest.fixture
def db(corpus_database: str) -> Iterator[str]:
    """The fixture corpus database with no state, snapshot or budget row before and after the test."""
    reset_tables(corpus_database, *STATE_TABLES)
    yield corpus_database
    reset_tables(corpus_database, *STATE_TABLES)


def write_state(api: TestClient) -> None:
    """The API writes its gateway state now (its loop also does, every refresh and on a change)."""
    app: Any = api.app
    assert api.portal is not None
    api.portal.call(app.state.status.report)


def open_status(pages: Any, models_file: Path = TEST_MODELS) -> str:
    from django.test import override_settings

    with override_settings(MODELS_FILE=models_file):
        response = pages.get("/dash/")
    assert response.status_code == 200
    return str(response.content.decode())


def stored_state(url: str) -> dict[str, Any]:
    with psycopg.connect(url) as conn:
        row = conn.execute("SELECT taken_at, cooldowns FROM gateway_states").fetchone()
    assert row is not None
    return {"taken_at": row[0], "cooldowns": row[1]}


def clock(moment: datetime) -> str:
    """A time as the page shows it: UTC, with the date only when it isn't today's."""
    moment = moment.astimezone(UTC)
    shown = moment.strftime(TIME)
    return shown if moment.date() == datetime.now(UTC).date() else f"{moment:%m/%d} {shown}"


def seed_state(url: str, *, fresh: bool, cooldowns: object, sha: str = "x" * 64) -> datetime:
    """A state row as a process wrote it; returns its `taken_at`."""
    taken_at = datetime.now(UTC) - timedelta(minutes=10 if not fresh else 0)
    fresh_until = taken_at + timedelta(seconds=60)
    with psycopg.connect(url) as conn:
        conn.execute(
            "INSERT INTO gateway_states (process_id, seq, taken_at, fresh_until, mode, cooldowns, "
            "models_sha256) VALUES (gen_random_uuid(), 1, %s, %s, 'normal', %s, %s)",
            (taken_at, fresh_until, Jsonb(cooldowns), sha),
        )
    return taken_at


def seed_uptime(url: str, taken_at: datetime, percent: float, days: int) -> None:
    to = taken_at
    payload = {
        "uptime_percent": percent,
        "from": (to - timedelta(days=days)).isoformat(),
        "to": to.isoformat(),
    }
    with psycopg.connect(url) as conn:
        conn.execute(
            "INSERT INTO external_snapshots (taken_at, source, kind, payload) "
            "VALUES (%s, 'uptimerobot', 'uptime', %s)",
            (taken_at, Jsonb(payload)),
        )


def status_panel(html: str) -> str:
    start = html.index('class="panel p-status"')
    return visible_text(html[start : html.index("</section>", start)])


def chain_panel(html: str) -> str:
    start = html.index('class="panel p-chain"')
    return visible_text(html[start : html.index("</section>", start)])


# -- AC1: the API's mode and cooldowns, as of the time they were taken --------------------------------------


def test_the_status_shows_the_apis_mode_and_cooldowns_as_of_the_time_they_were_taken(
    make_api: ApiFactory, fake: FakeOpenRouter, pages: Any, corpus_database: str
) -> None:
    api = make_api()
    fake.script_schema("RouteResult", routed())
    fake.script_schema("AssessResult", Reply('{"sufficient": true}'))
    fake.script(ANSWER_A, "rate_limited")  # 429 with Retry-After: 30
    fake.script(ANSWER_B, answer(CLAIMS))
    fake.script(JUDGE, verdicts((0, "supported"), (1, "supported")))
    ask(api)
    write_state(api)
    app: Any = api.app
    assert api.portal is not None
    held = api.portal.call(app.state.gateway.models.cooldowns)
    cooldown = held[f"answer:openrouter/{ANSWER_A}"]
    until = datetime.fromtimestamp(cooldown.started_at + cooldown.length_s, UTC)

    html = open_status(pages)

    status = status_panel(html)
    taken_at = stored_state(corpus_database)["taken_at"]
    assert f"normal mode · as of {clock(taken_at)} UTC" in status
    assert f"openrouter answer · {ANSWER_A} until {clock(until)} UTC 429" in status
    assert "openrouter available" not in status  # the provider has an entry cooling
    chain = chain_panel(html)
    assert f"openrouter/{ANSWER_A} paused" in chain
    assert f"openrouter/{ANSWER_B} paused" not in chain


def test_a_degraded_mode_shows_its_reason(make_api: ApiFactory, pages: Any, corpus_database: str) -> None:
    api = make_api()
    write_state(api)
    assert "normal mode" in status_panel(open_status(pages))
    seed_budget(corpus_database, 0.10, paid_disabled=True, degraded=True)  # today's budget at the cap
    write_state(api)

    status = status_panel(open_status(pages))

    taken_at = stored_state(corpus_database)["taken_at"]
    assert f"search-only mode · today's budget is spent · as of {clock(taken_at)} UTC" in status


def test_a_missing_state_shows_as_unknown(db: str, pages: Any) -> None:
    status = status_panel(open_status(pages))
    assert "state unknown · no state yet" in status
    assert "openrouter unknown" in status


def test_a_stale_state_shows_as_unknown_with_its_time_and_none_of_its_cooldowns(db: str, pages: Any) -> None:
    cooldowns = [{"stage": "answer", "provider": "openrouter", "model": STALE_MODEL, "status": "429",
                  "started_at": "2026-12-01T10:00:00Z", "until": "2026-12-01T10:00:30Z"}]  # fmt: skip
    taken_at = seed_state(db, fresh=False, cooldowns=cooldowns)

    html = open_status(pages)

    status = status_panel(html)
    assert f"state unknown · last state at {clock(taken_at)} UTC" in status
    assert "normal mode" not in status
    assert "openrouter unknown" in status
    assert STALE_MODEL not in html


@pytest.mark.parametrize(
    "cooldowns",
    [
        pytest.param({"not": "a list"}, id="not a list"),
        pytest.param([{"stage": "answer", "provider": "openrouter"}], id="fields missing"),
        pytest.param(
            [
                {
                    "stage": "answer",
                    "provider": "openrouter",
                    "model": "m",
                    "status": "429",
                    "started_at": "yesterday",
                    "until": "later",
                }
            ],
            id="times unreadable",
        ),
    ],
)
def test_an_unreadable_state_shows_as_unknown(db: str, pages: Any, cooldowns: object) -> None:
    seed_state(db, fresh=True, cooldowns=cooldowns)
    status = status_panel(open_status(pages))
    assert "state unknown" in status
    assert "normal mode" not in status


# -- AC3: the uptime and the active chain -------------------------------------------------------------------


def test_the_uptime_is_the_latest_snapshot_with_its_time(db: str, pages: Any) -> None:
    newer = datetime.now(UTC) - timedelta(minutes=5)
    seed_uptime(db, newer - timedelta(hours=1), 97.5, 7)
    seed_uptime(db, newer, 99.96, 30)  # one decimal, rounded down: never more than measured

    status = status_panel(open_status(pages))

    assert f"Uptime 30 d 99.9% UptimeRobot · {clock(newer)} UTC" in status


def test_no_snapshot_the_uptime_is_unavailable(db: str, pages: Any) -> None:
    assert "Uptime unavailable" in status_panel(open_status(pages))


@pytest.fixture
def local_only_rerank(tmp_path: Path) -> Path:
    """The test models file with an empty `rerank` chain (local rerank levels only)."""
    models = yaml.safe_load(TEST_MODELS.read_text())
    models["stages"]["rerank"]["chain"] = []
    path = tmp_path / "models.yaml"
    path.write_text(yaml.safe_dump(models, sort_keys=False))
    return path


def test_the_active_chain_is_the_models_file_the_api_runs_with(
    make_api: ApiFactory, pages: Any, local_only_rerank: Path
) -> None:
    write_state(make_api(local_only_rerank))

    html = open_status(pages, local_only_rerank)

    assert chain_panel(html).endswith(
        "route openrouter/test/route:free "
        "rerank no remote entries "
        f"answer openrouter/{ANSWER_A} → openrouter/{ANSWER_B} → openrouter/test/answer-paid paid "
        f"judge openrouter/{JUDGE}"
    )
    assert "openrouter available" in status_panel(html)


def test_a_different_models_file_shows_the_chain_as_unknown(
    make_api: ApiFactory, pages: Any, local_only_rerank: Path
) -> None:
    write_state(make_api(local_only_rerank))

    chain = chain_panel(open_status(pages, TEST_MODELS))  # the dashboard's file isn't the API's

    assert "the running chain is unknown" in chain
    assert "openrouter/test/route:free" not in chain


def test_an_unreadable_models_file_leaves_the_page_up(db: str, pages: Any, tmp_path: Path) -> None:
    broken = tmp_path / "models.yaml"
    broken.write_text("stages: [")
    assert "chain unavailable" in chain_panel(open_status(pages, broken))
    assert "chain unavailable" in chain_panel(open_status(pages, tmp_path / "missing.yaml"))
