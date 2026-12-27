"""F05-T04 (review): a hung step fails as itself under its deadline, and a stop (SIGTERM) fails the running
step, each with its `log_events` row and alert, before systemd's TimeoutStartSec. The job's rules against
in-memory fakes; the entry point's SIGTERM against a test database with a `pg_dump` that never ends."""

import asyncio
import os
import signal
import socket
import subprocess
import sys
import time
from collections.abc import AsyncIterator, Iterator
from contextlib import asynccontextmanager
from datetime import date, datetime
from pathlib import Path
from typing import Any, Literal

import psycopg
import pytest
import rag_backup.__main__ as entry
from pydantic import SecretStr
from rag_backup.__main__ import _store
from rag_backup.settings import BackupSettings
from rag_core.ports import AlertKind
from rag_core.services import backup as service
from rag_core.services.alerts import Alerts
from rag_core.services.backup import TERMINATED, Job, dump_key, restore, run_backup, run_restore_test

from tests.conftest import ROOT, create_empty_database, create_migrated_database, drop_database
from tests.fakes.agent import LIMITS
from tests.fakes.alerter import RecordingAlerter
from tests.fakes.s3 import S3Server

TODAY = date(2026, 12, 26)
SHORT_DEADLINE_S = 0.05
HANG_S = 3600.0  # a step that never ends on its own
SLOW_S = 0.3  # a step that ends, past SHORT_DEADLINE_S
SERVER_MAJOR = 17
LIVE = "zorzo"
BACKUP_BUCKET = "zorzo-backups"
SIGTERM_WAIT_S = 30
STARTED_WAIT_S = 30
POLL_S = 0.05
EXIT_SIGTERM = 128 + signal.SIGTERM


class Tools:
    """`pg_dump` and `pg_restore`; `hang` names the call that never ends, `slow` one that takes `SLOW_S`."""

    def __init__(self, hang: str | None = None, slow: str | None = None) -> None:
        self.hang = hang
        self.slow = slow
        self.started = asyncio.Event()
        self.restored = False

    async def _call(self, name: str) -> None:
        if self.hang == name:
            self.started.set()
            await asyncio.sleep(HANG_S)
        if self.slow == name:
            await asyncio.sleep(SLOW_S)

    async def client_major(self) -> int:
        return SERVER_MAJOR

    async def dump(self, path: Path) -> None:
        await self._call("dump")
        path.write_bytes(b"dump")

    async def check(self, path: Path) -> None:
        await self._call("check")

    async def restore(self, path: Path, database_url: str) -> None:
        await self._call("restore")
        self.restored = True


class Reads:
    def __init__(self, hang: str | None) -> None:
        self.hang = hang

    async def active_versions(self) -> list[tuple[int, int, int]]:
        return [(1, 1, 1)]

    async def nearest_is_itself(self, version: int) -> bool:
        if self.hang == "search":
            await asyncio.sleep(HANG_S)
        return True

    async def row_counts(self, tables: set[str]) -> dict[str, int]:
        return dict.fromkeys(tables, 1)


class Database:
    def __init__(self, hang: str | None = None, empty: str | None = None) -> None:
        self.hang = hang
        self.empty = empty  # the URL of a database with no table (the recovery's target)
        self.dropped: list[str] = []

    @property
    def name(self) -> str:
        return LIVE

    def url_for(self, name: str) -> str:
        return f"postgresql://zorzo@localhost/{name}"

    async def server_major(self) -> int:
        return SERVER_MAJOR

    async def recreate(self, name: str) -> None:
        pass

    async def drop(self, name: str) -> None:
        self.dropped.append(name)

    async def tables(self, url: str) -> set[tuple[str, str]]:
        return set() if url == self.empty else {("public", "chunks")}

    @asynccontextmanager
    async def restored(self, url: str) -> AsyncIterator[Reads]:
        yield Reads(self.hang)


class Store:
    async def put(self, key: str, path: Path) -> None:
        pass

    async def keys(self, prefix: str) -> list[str]:
        return [dump_key(TODAY)]

    async def get(self, key: str, path: Path) -> None:
        path.write_bytes(b"dump")


class Events:
    def __init__(self) -> None:
        self.rows: list[tuple[str, str, dict[str, Any]]] = []

    def write(self, level: str, component: str, event: str, fields: dict[str, Any]) -> None:
        self.rows.append((level, event, fields))

    async def drain(self, timeout: float | None = None) -> None:
        pass


class AlertStore:
    """Opens each kind once, like `alert_states`."""

    def __init__(self) -> None:
        self.open_kinds: set[str] = set()

    async def open(
        self, kind: AlertKind, now: datetime, remind_before: datetime
    ) -> Literal["opened", "remind"] | None:
        if kind in self.open_kinds:
            return None
        self.open_kinds.add(kind)
        return "opened"

    async def close(self, kind: AlertKind, now: datetime) -> bool:
        was_open = kind in self.open_kinds
        self.open_kinds.discard(kind)
        return was_open


def job(tools: Tools, database: Database) -> tuple[Job, Events, RecordingAlerter]:
    events, alerter = Events(), RecordingAlerter()
    return Job(tools, database, Store(), events, Alerts(AlertStore(), alerter, LIMITS)), events, alerter


@pytest.fixture
def short(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    """Every step's deadline cut short, so a hung step fails at once."""
    for step in service.STEP_DEADLINES_S:
        monkeypatch.setitem(service.STEP_DEADLINES_S, step, SHORT_DEADLINE_S)
    yield


@pytest.mark.usefixtures("short")
@pytest.mark.parametrize("step", ["dump", "check"])
async def test_a_hung_backup_step_fails_as_itself_with_its_row_and_alert(step: str) -> None:
    run, events, alerter = job(Tools(hang=step), Database())

    assert await run_backup(run, TODAY) is False

    assert events.rows == [("error", "backup_failed", {"step": step, "error": "timeout"})]
    assert alerter.sent == [("backup_failed", f"the step {step} failed")]


@pytest.mark.usefixtures("short")
async def test_a_hung_restore_fails_the_restore_test_and_still_drops_the_scratch_database() -> None:
    database = Database()
    run, events, alerter = job(Tools(hang="restore"), database)

    assert await run_restore_test(run, TODAY) is False

    assert events.rows == [("error", "restore_failed", {"check": "restore", "error": "timeout"})]
    assert alerter.sent == [("restore_failed", "the check restore failed")]
    assert database.dropped == [f"{LIVE}_restore_test"]


@pytest.mark.usefixtures("short")
async def test_the_recovery_restore_has_no_step_deadline_while_the_restore_test_has() -> None:
    # A large database's restore outlasts the restore test's deadline; the recovery must still finish, or each
    # retry would be cut and rolled back.
    tools = Tools(slow="restore")
    target = "postgresql://zorzo@localhost/rebuilt"

    key = await restore(tools, Database(empty=target), Store(), target, None)

    assert key == dump_key(TODAY)
    assert tools.restored
    run, events, _ = job(Tools(slow="restore"), Database())
    assert await run_restore_test(run, TODAY) is False
    assert events.rows == [("error", "restore_failed", {"check": "restore", "error": "timeout"})]


async def test_an_enclosing_steps_deadline_fails_as_the_enclosing_step(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # The restored database's reads run under the `connect` step: its deadline, shorter here than the hung
    # search's own, names `connect`.
    monkeypatch.setitem(service.STEP_DEADLINES_S, "connect", SHORT_DEADLINE_S)
    run, events, _ = job(Tools(), Database(hang="search"))

    assert await run_restore_test(run, TODAY) is False

    assert events.rows == [("error", "restore_failed", {"check": "connect", "error": "timeout"})]


async def test_a_stop_fails_the_running_step_with_its_row_and_alert() -> None:
    tools = Tools(hang="dump")
    run, events, alerter = job(tools, Database())
    task = asyncio.create_task(run_backup(run, TODAY))
    await tools.started.wait()

    task.cancel(TERMINATED)

    assert await task is False
    assert events.rows == [("error", "backup_failed", {"step": "dump", "error": TERMINATED})]
    assert alerter.sent == [("backup_failed", "the step dump failed")]
    assert task.cancelling() == 0  # the stop is recorded, not left pending


def test_the_step_deadlines_end_before_the_units_timeout() -> None:
    # TimeoutStartSec=30min holds the wait for Postgres (5 min) too; the longest run's steps fit in the rest.
    budget_s = (30 - 5) * 60
    deadlines = service.STEP_DEADLINES_S
    backup_s = sum(deadlines[step] for step in ("version", "dump", "check", "upload"))
    restore_test_s = (
        sum(deadlines[step] for step in ("list", "scratch", "download", "restore", "tables", "connect"))
        + service.DROP_DEADLINE_S
    )
    assert max(backup_s, restore_test_s) < budget_s


# The entry point: a `pg_dump` that reports version 17, then never ends (and leaves its pid behind).
HANGING_PG_DUMP = """#!/bin/sh
if [ "$1" = "--version" ]; then echo "pg_dump (PostgreSQL) 17.12"; exit 0; fi
echo $$ > "{pid_file}"
exec sleep 3600
"""


@pytest.fixture
def db() -> Iterator[str]:
    url = create_migrated_database()
    yield url
    drop_database(url)


def wait_for(path: Path) -> None:
    end = time.monotonic() + STARTED_WAIT_S
    while not (path.exists() and path.read_text().strip()):
        assert time.monotonic() < end, f"{path} never appeared"
        time.sleep(POLL_S)


def pid_alive(pid: int) -> bool:
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    return True


def test_sigterm_records_the_running_step_as_failed_kills_the_tool_and_exits_143(
    db: str, tmp_path: Path
) -> None:
    bin_dir, pid_file = tmp_path / "bin", tmp_path / "pg_dump.pid"
    bin_dir.mkdir()
    pg_dump = bin_dir / "pg_dump"
    pg_dump.write_text(HANGING_PG_DUMP.format(pid_file=pid_file))
    pg_dump.chmod(0o755)
    with S3Server([BACKUP_BUCKET]) as s3:
        process = subprocess.Popen(
            [sys.executable, "-m", "rag_backup", "dump"],
            cwd=ROOT,
            env={
                "PATH": f"{bin_dir}:{os.environ['PATH']}",
                "HOME": os.environ.get("HOME", "/tmp"),
                "APP_ENV": "local",
                "DATABASE_URL": db,
                "BACKUP_BUCKET": BACKUP_BUCKET,
                **s3.env("R2_BACKUP_WRITER"),
            },
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
        )
        try:
            wait_for(pid_file)
            process.send_signal(signal.SIGTERM)
            out, _ = process.communicate(timeout=SIGTERM_WAIT_S)
        finally:
            process.kill()

    assert process.returncode == EXIT_SIGTERM, out
    assert not pid_alive(int(pid_file.read_text()))
    with psycopg.connect(db) as conn:
        found = conn.execute("SELECT fields FROM log_events WHERE event = 'backup_failed'").fetchall()
        alert = conn.execute(
            "SELECT closed_at IS NULL FROM alert_states WHERE kind = 'backup_failed'"
        ).fetchall()
    assert found == [({"step": "dump", "error": TERMINATED},)]
    assert alert == [(True,)]


# The command with the upload's deadline cut short, through the module's own seam.
SHORT_UPLOAD = f"""
import sys
from rag_core.services import backup
backup.STEP_DEADLINES_S["upload"] = {SHORT_DEADLINE_S}
from rag_backup.__main__ import main
sys.argv = ["rag_backup", "dump"]
main()
"""
# Well under the backup client's own bound on a stalled request (its read timeout, times its attempts).
HUNG_UPLOAD_EXIT_S = 20
FAKE_PG_DUMP = """#!/bin/sh
if [ "$1" = "--version" ]; then echo "pg_dump (PostgreSQL) 17.12"; exit 0; fi
for arg; do case "$arg" in --file=*) echo dump > "${arg#--file=}";; esac; done
"""
FAKE_PG_RESTORE = "#!/bin/sh\nexit 0\n"


def test_a_hung_upload_is_recorded_and_the_command_exits_without_waiting_for_the_transfer(
    db: str, tmp_path: Path
) -> None:
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    for name, script in (("pg_dump", FAKE_PG_DUMP), ("pg_restore", FAKE_PG_RESTORE)):
        (bin_dir / name).write_text(script)
        (bin_dir / name).chmod(0o755)
    # An endpoint that accepts the connection and never answers: the PutObject hangs in its worker thread.
    with socket.socket() as black_hole:
        black_hole.bind(("127.0.0.1", 0))
        black_hole.listen()
        endpoint = f"http://127.0.0.1:{black_hole.getsockname()[1]}"
        started = time.monotonic()
        done = subprocess.run(
            [sys.executable, "-c", SHORT_UPLOAD],
            cwd=ROOT,
            env={
                "PATH": f"{bin_dir}:{os.environ['PATH']}",
                "HOME": os.environ.get("HOME", "/tmp"),
                "APP_ENV": "local",
                "DATABASE_URL": db,
                "BACKUP_BUCKET": BACKUP_BUCKET,
                "R2_ENDPOINT": endpoint,
                "R2_BACKUP_WRITER_ACCESS_KEY_ID": "test",
                "R2_BACKUP_WRITER_SECRET_ACCESS_KEY": "test",
            },
            capture_output=True,
            text=True,
            timeout=HUNG_UPLOAD_EXIT_S * 3,
        )
        elapsed = time.monotonic() - started

    assert done.returncode == 1, done.stdout + done.stderr
    assert elapsed < HUNG_UPLOAD_EXIT_S
    with psycopg.connect(db) as conn:
        found = conn.execute("SELECT fields FROM log_events WHERE event = 'backup_failed'").fetchall()
        alert = conn.execute(
            "SELECT closed_at IS NULL FROM alert_states WHERE kind = 'backup_failed'"
        ).fetchall()
    assert found == [({"step": "upload", "error": "timeout"},)]
    assert alert == [(True,)]


def test_the_backup_stores_own_bound_on_a_stalled_request_ends_before_the_steps_deadline() -> None:
    client = _store(
        BackupSettings(
            app_env="local",
            database_url="postgresql://zorzo@localhost/zorzo",
            r2_endpoint="http://127.0.0.1:9",
            backup_bucket=BACKUP_BUCKET,
            r2_backup_writer_access_key_id=SecretStr("test"),
            r2_backup_writer_secret_access_key=SecretStr("test"),
        )
    ).client
    config = client.meta.config
    attempts = config.retries["total_max_attempts"]
    worst_s = attempts * (config.connect_timeout + config.read_timeout)

    assert worst_s < min(service.STEP_DEADLINES_S["upload"], service.STEP_DEADLINES_S["download"])


EXIT_SIGINT = 128 + signal.SIGINT
# Well under the backup client's own bound on a stalled request, so only an exit that skips the worker passes.
INTERRUPTED_EXIT_S = 20
CONNECTED_WAIT_S = 30


@pytest.fixture
def empty_db() -> Iterator[str]:
    url = create_empty_database()
    yield url
    drop_database(url)


# A pytest started with SIGINT ignored (in the background, under nohup, on some CI runners) hands the ignore
# to the child, and Ctrl-C would never reach it: the child puts Python's own handler back first (asyncio.run
# turns Ctrl-C into a cancellation only over that handler), then runs the command. No `preexec_fn`: Python
# between fork and exec isn't safe with the test process's threads.
CTRL_C_RESTORE = [
    sys.executable,
    "-c",
    "import runpy, signal; signal.signal(signal.SIGINT, signal.default_int_handler); "
    "runpy.run_module('rag_backup', run_name='__main__', alter_sys=True)",
    "restore",
]


def test_ctrl_c_on_a_restore_stuck_in_a_transfer_exits_130_at_once(db: str, empty_db: str) -> None:
    # The recovery restore has no deadline: Ctrl-C is the owner's only stop, and it must not wait for the
    # transfer's worker thread.
    with socket.socket() as black_hole:
        black_hole.bind(("127.0.0.1", 0))
        black_hole.listen()
        black_hole.settimeout(CONNECTED_WAIT_S)
        process = subprocess.Popen(
            CTRL_C_RESTORE,
            cwd=ROOT,
            env={
                "PATH": os.environ["PATH"],
                "HOME": os.environ.get("HOME", "/tmp"),
                "APP_ENV": "local",
                "DATABASE_URL": db,
                "BACKUP_BUCKET": BACKUP_BUCKET,
                "R2_ENDPOINT": f"http://127.0.0.1:{black_hole.getsockname()[1]}",
                "R2_BACKUP_WRITER_ACCESS_KEY_ID": "test",
                "R2_BACKUP_WRITER_SECRET_ACCESS_KEY": "test",
                "RESTORE_TARGET_URL": empty_db,
            },
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
        )
        try:
            connection, _ = black_hole.accept()  # the listing of the dumps is now waiting for an answer
            with connection:
                started = time.monotonic()
                process.send_signal(signal.SIGINT)
                out, _ = process.communicate(timeout=INTERRUPTED_EXIT_S * 3)
                elapsed = time.monotonic() - started
        finally:
            process.kill()

    assert process.returncode == EXIT_SIGINT, out
    assert elapsed < INTERRUPTED_EXIT_S
    assert empty_db not in out


SECRET_URL = "postgresql://zorzo:s3cret-pw@postgres:5432/zorzo"


async def test_an_error_out_of_the_command_still_ends_the_process_with_1_and_no_url(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    # A cleanup that raises (a close, a drain): the process still ends at once, through the same exit.
    codes: list[int] = []
    monkeypatch.setattr(entry, "_exit_now", codes.append)

    async def cleanup_fails() -> int:
        raise RuntimeError(f"could not close {SECRET_URL}")

    await entry._run(cleanup_fails, [SECRET_URL])

    assert codes == [1]
    err = capsys.readouterr().err
    assert "RuntimeError" in err
    assert SECRET_URL not in err
    assert "s3cret-pw" not in err


async def test_a_cancellation_out_of_the_command_ends_the_process_with_130(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    codes: list[int] = []
    monkeypatch.setattr(entry, "_exit_now", codes.append)

    async def cancelled() -> int:
        raise asyncio.CancelledError

    await entry._run(cancelled, [])

    assert codes == [EXIT_SIGINT]
