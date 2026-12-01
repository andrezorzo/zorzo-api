"""F02-T03: the snapshot pull (LLD "7. Background processes") against a migrated database and a fake
UptimeRobot server (spec "Testing decisions", seam 3). No test calls the real API."""

import json
import subprocess
from collections.abc import Iterator
from datetime import UTC, datetime, timedelta

import psycopg
import pytest

from tests.conftest import create_migrated_database, drop_database
from tests.dashboard.conftest import run_manage
from tests.fakes.uptimerobot import UPTIME, FakeUptimeRobot

TEST_KEY = "test-uptimerobot-key-0123456789abcdef"  # never a real key
MONITOR_ID = "801234567"
UPTIME_WINDOW = timedelta(days=30)  # the window the plan names (LLD "9. Values and configuration")
CLOCK_SLACK = timedelta(seconds=1)  # `to` is sent to the second
REFUSED_ENDPOINT = "http://127.0.0.1:9/v3"  # the discard port: nothing listens, the connection is refused
EARLIER_PAYLOAD = {"uptime_percent": 98.5, "from": "2026-10-01T00:00:00Z", "to": "2026-10-31T00:00:00Z"}


@pytest.fixture
def db() -> Iterator[str]:
    url = create_migrated_database()
    yield url
    drop_database(url)


def run_pull(url: str, **env: str) -> subprocess.CompletedProcess[str]:
    return run_manage("pull_snapshots", url, **env)


def seed_earlier_snapshot(url: str) -> tuple[int, datetime]:
    with psycopg.connect(url) as conn:
        row = conn.execute(
            "INSERT INTO external_snapshots (taken_at, source, kind, payload) "
            "VALUES (now() - interval '15 minutes', 'uptimerobot', 'uptime', %s::jsonb) "
            "RETURNING id, taken_at",
            [json.dumps(EARLIER_PAYLOAD)],
        ).fetchone()
    assert row is not None
    return row[0], row[1]


def snapshots(url: str) -> list[tuple[int, datetime, str, str, dict[str, object]]]:
    with psycopg.connect(url) as conn:
        return conn.execute(
            "SELECT id, taken_at, source, kind, payload FROM external_snapshots ORDER BY id"
        ).fetchall()


def log_rows(url: str) -> list[tuple[str, str, str, str, object, dict[str, object]]]:
    with psycopg.connect(url) as conn:
        return conn.execute(
            "SELECT level, source, component, event, trace_id, fields FROM log_events ORDER BY id"
        ).fetchall()


def parse_time(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def test_a_good_pull_adds_a_snapshot_with_its_time(db: str) -> None:
    earlier_id, earlier_at = seed_earlier_snapshot(db)
    fake = FakeUptimeRobot()
    endpoint = fake.serve()

    started = datetime.now(UTC) - CLOCK_SLACK
    result = run_pull(
        db, UPTIMEROBOT_API_KEY=TEST_KEY, UPTIMEROBOT_MONITOR_ID=MONITOR_ID, UPTIMEROBOT_ENDPOINT=endpoint
    )
    finished = datetime.now(UTC) + CLOCK_SLACK

    assert result.returncode == 0, result.stdout + result.stderr
    assert "uptimerobot: added" in result.stdout.splitlines()
    assert len(fake.requests) == 1
    request = fake.requests[0]
    assert request.method == "GET"
    assert request.url.path == f"/v3/monitors/{MONITOR_ID}/stats/uptime"
    assert request.headers["authorization"] == f"Bearer {TEST_KEY}"
    window_from, window_to = request.url.params["from"], request.url.params["to"]
    assert parse_time(window_to) - parse_time(window_from) == UPTIME_WINDOW
    assert started <= parse_time(window_to) <= finished

    rows = snapshots(db)
    assert len(rows) == 2
    assert rows[0] == (earlier_id, earlier_at, "uptimerobot", "uptime", EARLIER_PAYLOAD)
    _, taken_at, source, kind, payload = rows[1]
    assert (source, kind) == ("uptimerobot", "uptime")
    assert payload == {"uptime_percent": UPTIME, "from": window_from, "to": window_to}
    assert started <= taken_at <= finished
    assert log_rows(db) == []


# (fake mode, env overrides, error class, HTTP status, UptimeRobot code); a `None` override unsets it.
FAILURES = [
    pytest.param("server_error", {}, "HTTPStatusError", 500, "000-013", id="server_error"),
    pytest.param("unauthorized", {}, "HTTPStatusError", 401, "000-005", id="unauthorized"),
    pytest.param("rate_limited", {}, "HTTPStatusError", 429, "000-014", id="rate_limited"),
    pytest.param("hang", {}, "ReadTimeout", None, None, id="hang"),
    pytest.param("garbage", {}, "InvalidResponse", 200, None, id="garbage"),
    pytest.param("no_uptime", {}, "InvalidResponse", 200, None, id="no_uptime"),
    pytest.param("out_of_range", {}, "InvalidResponse", 200, None, id="out_of_range"),
    pytest.param("ok", {"UPTIMEROBOT_ENDPOINT": REFUSED_ENDPOINT}, "ConnectError", None, None, id="refused"),
    pytest.param("ok", {"UPTIMEROBOT_MONITOR_ID": None}, "ConfigError", None, None, id="no_monitor"),
]


@pytest.mark.parametrize(("mode", "overrides", "error", "status", "code"), FAILURES)
def test_a_failed_pull_is_logged_and_keeps_the_last_snapshot(
    db: str, mode: str, overrides: dict[str, str | None], error: str, status: int | None, code: str | None
) -> None:
    earlier = seed_earlier_snapshot(db)
    fake = FakeUptimeRobot()
    fake.mode = mode
    env = {
        "UPTIMEROBOT_API_KEY": TEST_KEY,
        "UPTIMEROBOT_MONITOR_ID": MONITOR_ID,
        "UPTIMEROBOT_ENDPOINT": fake.serve(),
    }
    env = {k: v for k, v in {**env, **overrides}.items() if v is not None}

    result = run_pull(db, **env)

    assert result.returncode != 0, result.stdout + result.stderr
    assert f"uptimerobot: failed ({error})" in result.stderr.splitlines()
    stored_snapshots, stored_logs = snapshots(db), log_rows(db)
    assert stored_snapshots == [(*earlier, "uptimerobot", "uptime", EARLIER_PAYLOAD)]
    fields = {"source": "uptimerobot", "error": error, "status": status, "code": code}
    assert stored_logs == [("warning", "app", "snapshot", "snapshot_failed", None, fields)]
    if "UPTIMEROBOT_MONITOR_ID" in overrides:  # no id, no call
        assert fake.requests == []
    stored = json.dumps([stored_logs, stored_snapshots], default=str)
    assert TEST_KEY not in stored + result.stdout + result.stderr


@pytest.mark.parametrize("key", [None, ""], ids=["unset", "empty"])
def test_with_no_key_the_command_makes_no_call(db: str, key: str | None) -> None:
    fake = FakeUptimeRobot()
    env = {"UPTIMEROBOT_MONITOR_ID": MONITOR_ID, "UPTIMEROBOT_ENDPOINT": fake.serve()}
    if key is not None:
        env["UPTIMEROBOT_API_KEY"] = key

    result = run_pull(db, **env)

    assert result.returncode == 0, result.stdout + result.stderr
    assert "uptimerobot: skipped (no key)" in result.stdout.splitlines()
    assert fake.requests == []
    assert snapshots(db) == []
    assert log_rows(db) == []
