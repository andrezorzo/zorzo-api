"""F02-T03: the snapshot pull (LLD "7. Background processes") against a migrated database and a fake
UptimeRobot server (spec "Testing decisions", seam 3). No test calls the real API."""

import json
import os
import subprocess
import sys
from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
from pathlib import Path

import psycopg
import pytest

from tests.conftest import create_migrated_database, drop_database
from tests.fakes.uptimerobot import UPTIME, FakeUptimeRobot

ROOT = Path(__file__).resolve().parents[2]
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
    base = {k: v for k, v in os.environ.items() if not k.startswith("UPTIMEROBOT_")}
    return subprocess.run(
        [sys.executable, str(ROOT / "apps/dashboard/manage.py"), "pull_snapshots"],
        cwd=ROOT,
        env={**base, "DATABASE_URL": url, "APP_ENV": "local", **env},
        capture_output=True,
        text=True,
        timeout=60,
    )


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


# (fake mode, error class, HTTP status, UptimeRobot code); "refused" and "no_monitor" aren't fake modes.
FAILURES = [
    ("server_error", "HTTPStatusError", 500, "000-013"),
    ("unauthorized", "HTTPStatusError", 401, "000-005"),
    ("rate_limited", "HTTPStatusError", 429, "000-014"),
    ("hang", "ReadTimeout", None, None),
    ("garbage", "InvalidResponse", 200, None),
    ("no_uptime", "InvalidResponse", 200, None),
    ("out_of_range", "InvalidResponse", 200, None),
    ("refused", "ConnectError", None, None),
    ("no_monitor", "ConfigError", None, None),
]


@pytest.mark.parametrize(("mode", "error", "status", "code"), FAILURES, ids=[f[0] for f in FAILURES])
def test_a_failed_pull_is_logged_and_keeps_the_last_snapshot(
    db: str, mode: str, error: str, status: int | None, code: str | None
) -> None:
    earlier = seed_earlier_snapshot(db)
    fake = FakeUptimeRobot()
    fake.mode = mode
    env = {
        "UPTIMEROBOT_API_KEY": TEST_KEY,
        "UPTIMEROBOT_MONITOR_ID": MONITOR_ID,
        "UPTIMEROBOT_ENDPOINT": fake.serve(),
    }
    if mode == "refused":
        env["UPTIMEROBOT_ENDPOINT"] = REFUSED_ENDPOINT
    if mode == "no_monitor":
        del env["UPTIMEROBOT_MONITOR_ID"]

    result = run_pull(db, **env)

    assert result.returncode != 0, result.stdout + result.stderr
    assert f"uptimerobot: failed ({error})" in result.stderr.splitlines()
    assert [(r[0], r[1]) for r in snapshots(db)] == [earlier]
    assert snapshots(db)[0][4] == EARLIER_PAYLOAD
    fields = {"source": "uptimerobot", "error": error, "status": status, "code": code}
    assert log_rows(db) == [("warning", "app", "snapshot", "snapshot_failed", None, fields)]
    if mode == "no_monitor":
        assert fake.requests == []
    stored = json.dumps([log_rows(db), snapshots(db)], default=str)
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
