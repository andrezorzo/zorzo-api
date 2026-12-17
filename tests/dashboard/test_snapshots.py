"""F02-T03: the snapshot pull (LLD "7. Background processes") against a migrated database and a fake
UptimeRobot server (spec "Testing decisions", seam 3); F03-T06: its LangSmith source, against a fake LangSmith
server too. No test calls a real API."""

import json
import os
import socket
import subprocess
from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
from pathlib import Path

import psycopg
import pytest

from tests.conftest import create_migrated_database, drop_database
from tests.dashboard.conftest import run_dashboard
from tests.fakes.langsmith import (
    ERROR_RATE,
    LATENCY_P50_S,
    LATENCY_P99_S,
    PROJECT_ID,
    PROJECT_NAME,
    RUNS,
    FakeLangSmith,
)
from tests.fakes.uptimerobot import UPTIME, FakeUptimeRobot

ROOT = Path(__file__).resolve().parents[2]
COMMAND_TIMEOUT_S = 60
TEST_KEY = "test-uptimerobot-key-0123456789abcdef"  # never a real key
MONITOR_ID = "801234567"
UPTIME_WINDOW = timedelta(days=30)  # the window the plan names (LLD "9. Values and configuration")
CLOCK_SLACK = timedelta(seconds=1)  # `to` is sent to the second
REFUSED = "<refused endpoint>"  # an override the test swaps for the `refused_endpoint` fixture's URL
EARLIER_PAYLOAD = {"uptime_percent": 98.5, "from": "2026-10-01T00:00:00Z", "to": "2026-10-31T00:00:00Z"}
TEST_LANGSMITH_KEY = "test-langsmith-key-fedcba9876543210"  # never a real key
LANGSMITH_STATS_WINDOW = timedelta(days=14)  # the window the plan names (LLD "9. Values and configuration")
EARLIER_STATS = {
    "runs": 3,
    "latency_p50_s": 1.5,
    "latency_p99_s": 4.0,
    "error_rate": 0.0,
    "from": "2026-11-01T00:00:00Z",
    "to": "2026-11-15T00:00:00Z",
}
ENV_PREFIXES = ("UPTIMEROBOT_", "LANGSMITH_")  # the shell's own keys never reach the command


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
    """The command as a subprocess. A key of the developer's own shell (`UPTIMEROBOT_*`, `LANGSMITH_*`) never
    reaches it: a test passes what it needs in `env`."""
    own: dict[str, str | None] = {name: None for name in os.environ if name.startswith(ENV_PREFIXES)}
    return run_dashboard([str(ROOT / "apps/dashboard/manage.py"), "pull_snapshots"], url, env=own | env)


def uptimerobot_env(fake: FakeUptimeRobot) -> dict[str, str]:
    return {
        "UPTIMEROBOT_API_KEY": TEST_KEY,
        "UPTIMEROBOT_MONITOR_ID": MONITOR_ID,
        "UPTIMEROBOT_ENDPOINT": fake.serve(),
    }


def seed_earlier_snapshot(
    url: str, source: str = "uptimerobot", kind: str = "uptime", payload: dict[str, object] = EARLIER_PAYLOAD
) -> tuple[int, datetime]:
    with psycopg.connect(url) as conn:
        row = conn.execute(
            "INSERT INTO external_snapshots (taken_at, source, kind, payload) "
            "VALUES (now() - interval '15 minutes', %s, %s, %s::jsonb) "
            "RETURNING id, taken_at",
            [source, kind, json.dumps(payload)],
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

    started = datetime.now(UTC) - CLOCK_SLACK
    result = run_pull(db, **uptimerobot_env(fake))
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

    result = run_pull(db, **uptimerobot_env(fake))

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

    result = run_pull(db, **uptimerobot_env(fake))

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
    env = {k: v for k, v in {**uptimerobot_env(fake), **overrides}.items() if v is not None}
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
    env = {k: v for k, v in {**uptimerobot_env(fake), "UPTIMEROBOT_API_KEY": key}.items() if v is not None}

    result = run_pull(db, **env)

    assert result.returncode == 0, result.stdout + result.stderr
    assert "uptimerobot: skipped (no key)" in result.stdout.splitlines()
    assert fake.requests == []
    assert snapshots(db) == []
    assert log_rows(db) == []


# -- F03-T06: the LangSmith source ---------------------------------------------------------------------------


def langsmith_env(fake: FakeLangSmith) -> dict[str, str]:
    return {
        "LANGSMITH_API_KEY": TEST_LANGSMITH_KEY,
        "LANGSMITH_PROJECT": PROJECT_NAME,
        "LANGSMITH_ENDPOINT": fake.serve(),
    }


def seed_earlier_stats(url: str) -> tuple[int, datetime]:
    return seed_earlier_snapshot(url, "langsmith", "project_stats", EARLIER_STATS)


def test_a_good_langsmith_pull_adds_its_project_stats(db: str) -> None:
    earlier_id, earlier_at = seed_earlier_stats(db)
    langsmith, uptimerobot = FakeLangSmith(), FakeUptimeRobot()

    started = datetime.now(UTC) - CLOCK_SLACK
    result = run_pull(db, **uptimerobot_env(uptimerobot), **langsmith_env(langsmith))
    finished = datetime.now(UTC) + CLOCK_SLACK

    assert result.returncode == 0, result.stdout + result.stderr
    assert result.stdout.splitlines() == ["uptimerobot: added", "langsmith: added"]
    lookup, stats = langsmith.requests
    assert (lookup.method, lookup.url.path) == ("GET", "/sessions")
    assert dict(lookup.url.params) == {"name": PROJECT_NAME, "limit": "1"}
    assert (stats.method, stats.url.path) == ("POST", "/runs/stats")
    assert lookup.headers["x-api-key"] == stats.headers["x-api-key"] == TEST_LANGSMITH_KEY
    body = json.loads(stats.content)
    assert set(body) == {"session", "is_root", "start_time"}
    assert body["session"] == [PROJECT_ID]
    assert body["is_root"] is True  # root runs only: one per question

    rows = snapshots(db)
    assert [row[2:4] for row in rows] == [
        ("langsmith", "project_stats"),
        ("uptimerobot", "uptime"),
        ("langsmith", "project_stats"),
    ]
    assert rows[0] == (earlier_id, earlier_at, "langsmith", "project_stats", EARLIER_STATS)
    _, taken_at, _, _, payload = rows[2]
    window_to = str(payload.pop("to"))  # checked below, against the clock
    assert payload == {
        "runs": RUNS,
        "latency_p50_s": LATENCY_P50_S,
        "latency_p99_s": LATENCY_P99_S,
        "error_rate": ERROR_RATE,
        "from": body["start_time"],
    }
    window_from = str(payload["from"])
    assert window_from.endswith("Z") and window_to.endswith("Z")
    assert parse_time(window_to) - parse_time(window_from) == LANGSMITH_STATS_WINDOW
    assert started <= parse_time(window_to) <= finished
    assert started <= taken_at <= finished
    assert log_rows(db) == []


def test_a_project_with_no_runs_stores_its_figures_as_null(db: str) -> None:
    langsmith = FakeLangSmith()
    langsmith.stats.update(run_count=0, latency_p50=None, latency_p99=None, error_rate=None)

    result = run_pull(db, **langsmith_env(langsmith))

    assert result.returncode == 0, result.stdout + result.stderr
    [(_, _, source, _, payload)] = snapshots(db)
    assert source == "langsmith"
    assert {k: payload[k] for k in ("runs", "latency_p50_s", "latency_p99_s", "error_rate")} == {
        "runs": 0,
        "latency_p50_s": None,
        "latency_p99_s": None,
        "error_rate": None,
    }


# LangSmith answers null figures with a run count when every root run in the window is still pending:
# (stats overrides, the stored payload's figures).
FIGURES = {"latency_p50_s": LATENCY_P50_S, "latency_p99_s": LATENCY_P99_S, "error_rate": ERROR_RATE}


@pytest.mark.parametrize(
    ("nulls", "stored"),
    [
        pytest.param({"error_rate": None}, {**FIGURES, "error_rate": None}, id="null_error_rate"),
        pytest.param({"latency_p99": None}, {**FIGURES, "latency_p99_s": None}, id="null_latency"),
        pytest.param(
            {"latency_p50": None, "latency_p99": None, "error_rate": None},
            {name: None for name in FIGURES},
            id="all_null",
        ),
    ],
)
def test_pending_runs_store_their_figures_as_null(
    db: str, nulls: dict[str, object], stored: dict[str, object]
) -> None:
    langsmith = FakeLangSmith()
    langsmith.stats.update(nulls)

    result = run_pull(db, **langsmith_env(langsmith))

    assert result.returncode == 0, result.stdout + result.stderr
    [(_, _, source, _, payload)] = snapshots(db)
    assert source == "langsmith"
    assert {k: payload[k] for k in ("runs", *stored)} == {"runs": RUNS, **stored}
    assert log_rows(db) == []


MISSING = object()  # a stats override that deletes the key

# The failures of the transport and the project lookup: (fake mode, project list, env overrides, error class,
# HTTP status); a `None` override unsets it.
LANGSMITH_FAILURES = [
    pytest.param("server_error", None, {}, "HTTPStatusError", 500, id="server_error"),
    pytest.param("sessions_error", None, {}, "HTTPStatusError", 500, id="sessions_error"),
    pytest.param("garbage", None, {}, "InvalidResponse", 200, id="garbage"),
    pytest.param("ok", [], {}, "ProjectNotFound", 200, id="project_not_found"),
    pytest.param("ok", [{"name": PROJECT_NAME}], {}, "InvalidResponse", 200, id="project_without_id"),
    pytest.param("ok", None, {"LANGSMITH_ENDPOINT": REFUSED}, "ConnectError", None, id="refused"),
    pytest.param("ok", None, {"LANGSMITH_PROJECT": None}, "ConfigError", None, id="no_project"),
    pytest.param("ok", None, {"LANGSMITH_PROJECT": ""}, "ConfigError", None, id="empty_project"),
    pytest.param("ok", None, {"LANGSMITH_PROJECT": "  "}, "ConfigError", None, id="blank_project"),
]
# The stats replies the pull refuses as invalid, by id: the overrides of the fake's stats.
INVALID_STATS = {
    "negative_count": {"run_count": -1},
    "boolean_count": {"run_count": True},
    "float_count": {"run_count": 3.0},
    "no_count": {"run_count": MISSING},
    "error_rate_above_1": {"error_rate": 1.5},
    "negative_error_rate": {"error_rate": -0.1},
    "no_error_rate": {"error_rate": MISSING},
    "negative_latency": {"latency_p50": -0.5},
    "string_latency": {"latency_p50": "2.3"},
    "huge_latency": {"latency_p99": 10**400},
    "no_latency": {"latency_p99": MISSING},
}


@pytest.mark.parametrize(("mode", "projects", "overrides", "error", "status"), LANGSMITH_FAILURES)
def test_a_failed_langsmith_pull_is_logged_and_keeps_the_last_snapshot(
    db: str,
    refused_endpoint: str,
    mode: str,
    projects: list[dict[str, object]] | None,
    overrides: dict[str, str | None],
    error: str,
    status: int | None,
) -> None:
    assert_langsmith_failure(db, refused_endpoint, mode, projects, {}, overrides, error, status)


@pytest.mark.parametrize("stats", INVALID_STATS.values(), ids=INVALID_STATS)
def test_an_invalid_langsmith_stats_reply_is_logged_and_keeps_the_last_snapshot(
    db: str, refused_endpoint: str, stats: dict[str, object]
) -> None:
    assert_langsmith_failure(db, refused_endpoint, "ok", None, stats, {}, "InvalidResponse", 200)


def assert_langsmith_failure(
    db: str,
    refused_endpoint: str,
    mode: str,
    projects: list[dict[str, object]] | None,
    stats: dict[str, object],
    overrides: dict[str, str | None],
    error: str,
    status: int | None,
) -> None:
    """The pull against a LangSmith that fails as given: it exits non-zero, logs the failure, keeps the last
    snapshot, and UptimeRobot is pulled as before."""
    earlier = seed_earlier_stats(db)
    langsmith, uptimerobot = FakeLangSmith(), FakeUptimeRobot()
    langsmith.mode = mode
    if projects is not None:
        langsmith.projects = projects
    for key, value in stats.items():
        if value is MISSING:
            del langsmith.stats[key]
        else:
            langsmith.stats[key] = value
    wanted = {**uptimerobot_env(uptimerobot), **langsmith_env(langsmith), **overrides}
    env = {k: refused_endpoint if v == REFUSED else v for k, v in wanted.items() if v is not None}

    result = run_pull(db, **env)

    assert result.returncode != 0, result.stdout + result.stderr
    assert result.stdout.splitlines() == ["uptimerobot: added"]  # UptimeRobot is pulled as before
    assert f"langsmith: failed ({error})" in result.stderr.splitlines()
    stored_snapshots, stored_logs = snapshots(db), log_rows(db)
    assert stored_snapshots[0] == (*earlier, "langsmith", "project_stats", EARLIER_STATS)
    assert [row[2:4] for row in stored_snapshots[1:]] == [("uptimerobot", "uptime")]
    fields = {"source": "langsmith", "error": error, "status": status, "code": None}
    assert stored_logs == [("warning", "app", "snapshot", "snapshot_failed", None, fields)]
    if "LANGSMITH_PROJECT" in overrides:  # no project, no call
        assert langsmith.requests == []
    stored = json.dumps([stored_logs, stored_snapshots], default=str)
    assert TEST_LANGSMITH_KEY not in stored + result.stdout + result.stderr


@pytest.mark.parametrize("key", [None, "", "  "], ids=["unset", "empty", "blank"])
def test_without_the_langsmith_key_no_call_is_made(db: str, key: str | None) -> None:
    langsmith, uptimerobot = FakeLangSmith(), FakeUptimeRobot()
    wanted = {**uptimerobot_env(uptimerobot), **langsmith_env(langsmith), "LANGSMITH_API_KEY": key}
    env = {k: v for k, v in wanted.items() if v is not None}

    result = run_pull(db, **env)

    assert result.returncode == 0, result.stdout + result.stderr
    assert result.stdout.splitlines() == ["uptimerobot: added", "langsmith: skipped (no key)"]
    assert langsmith.requests == []
    assert [row[2:4] for row in snapshots(db)] == [("uptimerobot", "uptime")]
    assert log_rows(db) == []


def test_an_uptimerobot_failure_doesnt_stop_langsmith(db: str) -> None:
    langsmith, uptimerobot = FakeLangSmith(), FakeUptimeRobot()
    uptimerobot.mode = "server_error"

    result = run_pull(db, **uptimerobot_env(uptimerobot), **langsmith_env(langsmith))

    assert result.returncode != 0, result.stdout + result.stderr
    assert result.stdout.splitlines() == ["langsmith: added"]
    assert "uptimerobot: failed (HTTPStatusError)" in result.stderr.splitlines()
    assert [row[2:4] for row in snapshots(db)] == [("langsmith", "project_stats")]
    fields = {"source": "uptimerobot", "error": "HTTPStatusError", "status": 500, "code": "000-013"}
    assert log_rows(db) == [("warning", "app", "snapshot", "snapshot_failed", None, fields)]
