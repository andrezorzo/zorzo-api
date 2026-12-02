"""F02-T03: the snapshot pull (LLD "7. Background processes") against a migrated database and a fake
UptimeRobot server (spec "Testing decisions", seam 3). No test calls the real API."""

import json
import os
import socket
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
COMMAND_TIMEOUT_S = 60
TEST_KEY = "test-uptimerobot-key-0123456789abcdef"  # never a real key
MONITOR_ID = "801234567"
UPTIME_WINDOW = timedelta(days=30)  # the window the plan names (LLD "9. Values and configuration")
CLOCK_SLACK = timedelta(seconds=1)  # `to` is sent to the second
REFUSED = "<refused endpoint>"  # an override the test swaps for the `refused_endpoint` fixture's URL
EARLIER_PAYLOAD = {"uptime_percent": 98.5, "from": "2026-10-01T00:00:00Z", "to": "2026-10-31T00:00:00Z"}


@pytest.fixture(scope="module")
def refused_endpoint() -> Iterator[str]:
    """An endpoint whose port stays bound, but not listening, for the whole module: a connection is refused
    and no fake server can take the port meanwhile."""
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        yield f"http://127.0.0.1:{sock.getsockname()[1]}/v3"


@pytest.fixture
def db() -> Iterator[str]:
    url = create_migrated_database()
    yield url
    drop_database(url)


def run_pull(url: str, **env: str) -> subprocess.CompletedProcess[str]:
    """The command as a subprocess. A key of the developer's own shell (`UPTIMEROBOT_*`) never reaches it: a
    test passes what it needs in `env`."""
    base = {k: v for k, v in os.environ.items() if not k.startswith("UPTIMEROBOT_")}
    return subprocess.run(
        [sys.executable, str(ROOT / "apps/dashboard/manage.py"), "pull_snapshots"],
        cwd=ROOT,
        env={**base, "DATABASE_URL": url, "APP_ENV": "local", **env},
        capture_output=True,
        text=True,
        timeout=COMMAND_TIMEOUT_S,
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


def test_the_window_is_stored_in_utc(db: str) -> None:
    fake = FakeUptimeRobot()
    fake.mode = "offset"  # the same window, written at +05:00

    result = run_pull(
        db, UPTIMEROBOT_API_KEY=TEST_KEY, UPTIMEROBOT_MONITOR_ID=MONITOR_ID, UPTIMEROBOT_ENDPOINT=fake.serve()
    )

    assert result.returncode == 0, result.stdout + result.stderr
    [answer] = fake.answers
    assert str(answer["from"]).endswith("+05:00") and str(answer["to"]).endswith("+05:00")
    sent = fake.requests[0].url.params  # the UTC `Z` times the pull asked for
    [(_, _, _, _, payload)] = snapshots(db)
    assert payload == {"uptime_percent": UPTIME, "from": sent["from"], "to": sent["to"]}
    assert str(payload["from"]).endswith("Z") and str(payload["to"]).endswith("Z")


def test_a_window_before_the_year_1000_is_stored_as_iso_8601(db: str) -> None:
    fake = FakeUptimeRobot()
    fake.mode = "ancient"

    result = run_pull(
        db, UPTIMEROBOT_API_KEY=TEST_KEY, UPTIMEROBOT_MONITOR_ID=MONITOR_ID, UPTIMEROBOT_ENDPOINT=fake.serve()
    )

    assert result.returncode == 0, result.stdout + result.stderr
    [(_, _, _, _, payload)] = snapshots(db)
    assert payload == {"uptime_percent": UPTIME, "from": "0500-01-01T00:00:00Z", "to": "0500-01-31T00:00:00Z"}


# (fake mode, env overrides, error class, HTTP status, UptimeRobot code); a `None` override unsets it.
FAILURES = [
    pytest.param("server_error", {}, "HTTPStatusError", 500, "000-013", id="server_error"),
    pytest.param("unauthorized", {}, "HTTPStatusError", 401, "000-005", id="unauthorized"),
    pytest.param("rate_limited", {}, "HTTPStatusError", 429, "000-014", id="rate_limited"),
    pytest.param("hang", {}, "ReadTimeout", None, None, id="hang"),
    pytest.param("garbage", {}, "InvalidResponse", 200, None, id="garbage"),
    pytest.param("no_uptime", {}, "InvalidResponse", 200, None, id="no_uptime"),
    pytest.param("out_of_range", {}, "InvalidResponse", 200, None, id="out_of_range"),
    pytest.param("negative", {}, "InvalidResponse", 200, None, id="negative"),
    pytest.param("huge", {}, "InvalidResponse", 200, None, id="huge"),
    pytest.param("boolean", {}, "InvalidResponse", 200, None, id="boolean"),
    pytest.param("string", {}, "InvalidResponse", 200, None, id="string"),
    pytest.param("bad_dates", {}, "InvalidResponse", 200, None, id="bad_dates"),
    pytest.param("reversed", {}, "InvalidResponse", 200, None, id="reversed"),
    pytest.param("edge", {}, "InvalidResponse", 200, None, id="edge"),
    pytest.param("sub_second", {}, "InvalidResponse", 200, None, id="sub_second"),
    pytest.param("ok", {"UPTIMEROBOT_ENDPOINT": REFUSED}, "ConnectError", None, None, id="refused"),
    pytest.param("ok", {"UPTIMEROBOT_MONITOR_ID": None}, "ConfigError", None, None, id="no_monitor"),
    pytest.param("ok", {"UPTIMEROBOT_MONITOR_ID": "../account"}, "ConfigError", None, None, id="bad_monitor"),
]


@pytest.mark.parametrize(("mode", "overrides", "error", "status", "code"), FAILURES)
def test_a_failed_pull_is_logged_and_keeps_the_last_snapshot(
    db: str,
    refused_endpoint: str,
    mode: str,
    overrides: dict[str, str | None],
    error: str,
    status: int | None,
    code: str | None,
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
    env = {k: refused_endpoint if v == REFUSED else v for k, v in env.items()}

    result = run_pull(db, **env)

    assert result.returncode != 0, result.stdout + result.stderr
    assert f"uptimerobot: failed ({error})" in result.stderr.splitlines()
    stored_snapshots, stored_logs = snapshots(db), log_rows(db)
    assert stored_snapshots == [(*earlier, "uptimerobot", "uptime", EARLIER_PAYLOAD)]
    fields = {"source": "uptimerobot", "error": error, "status": status, "code": code}
    assert stored_logs == [("warning", "app", "snapshot", "snapshot_failed", None, fields)]
    if "UPTIMEROBOT_MONITOR_ID" in overrides:  # no valid id, no call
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
