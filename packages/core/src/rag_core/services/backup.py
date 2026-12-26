"""The backup job's rules (LLD "7. Background processes", Backup and Restore test; F05-T04): the key of a
day's dump, the latest dump, the restore test's checks, and the `log_events` row and alert of each outcome.

The tools, the bucket and the databases come in through the protocols below; nothing here holds a client.
Every outcome writes one `log_events` row with counts and names, never an error's text.
"""

import asyncio
import re
import tempfile
from collections.abc import AsyncIterator, Iterable
from contextlib import AbstractAsyncContextManager, asynccontextmanager
from dataclasses import dataclass
from datetime import date, timedelta
from pathlib import Path
from typing import Final, Protocol

import structlog

from rag_core.ports import AlertKind, BackupStore, EventLog
from rag_core.services.alerts import Alerts

log = structlog.get_logger()

DUMP_PREFIX: Final = "pg/"
DUMP_SUFFIX: Final = ".dump"
DUMP_KEY = re.compile(r"^pg/(\d{4}-\d{2}-\d{2})\.dump$")
# The oldest latest dump the restore test accepts: the nightly backup writes one a day, so an older one means
# the backup timer stopped (LLD section 9).
RESTORE_DUMP_MAX_AGE: Final = timedelta(days=2)
SCRATCH_SUFFIX: Final = "_restore_test"  # the restore test's database, beside the live one
PUBLIC: Final = "public"
COMPONENT: Final = "backup"
BACKUP_FAILED: Final = "backup_failed"
RESTORE_FAILED: Final = "restore_failed"
BACKUP_WRITTEN: Final = "backup_written"
RESTORE_PASSED: Final = "restore_passed"
DUMP_FILE: Final = "zorzo.dump"
# The field of a failure's `log_events` row that names what failed.
STEP_FIELD: Final = "step"
CHECK_FIELD: Final = "check"
# A step's error when it ran past its deadline, or when a stop (SIGTERM: systemd's TimeoutStartSec, a `docker
# stop`) cancelled it; TERMINATED is also the stop's cancellation message.
TIMEOUT: Final = "timeout"
TERMINATED: Final = "terminated"
# Each step's deadline, in seconds. The longest run's steps add up well under the units' TimeoutStartSec
# (30 min), with the units' wait for Postgres (5 min) on top: a hung step fails as itself, with its row and
# alert, before systemd stops the run. The dump and the restore are sized for a database of a few GB.
SECONDS_PER_MINUTE: Final = 60
STEP_DEADLINES_S: Final[dict[str, float]] = {
    "version": 1 * SECONDS_PER_MINUTE,
    "dump": 8 * SECONDS_PER_MINUTE,
    "check": 1 * SECONDS_PER_MINUTE,
    "upload": 4 * SECONDS_PER_MINUTE,
    "list": 1 * SECONDS_PER_MINUTE,
    "scratch": 1 * SECONDS_PER_MINUTE,
    "download": 4 * SECONDS_PER_MINUTE,
    "restore": 8 * SECONDS_PER_MINUTE,
    "tables": 1 * SECONDS_PER_MINUTE,
    # The three reads of the restored database, under the connection's own step, each bounded too.
    "connect": 2 * SECONDS_PER_MINUTE,
    "active_version": 1 * SECONDS_PER_MINUTE,
    "search": 1 * SECONDS_PER_MINUTE,
    "counts": 1 * SECONDS_PER_MINUTE,
}
# The scratch database's drop, after the checks, whatever their outcome.
DROP_DEADLINE_S: Final = 1 * SECONDS_PER_MINUTE


class DumpTools(Protocol):
    """`pg_dump` and `pg_restore` on the live database; each raises on a failure."""

    async def client_major(self) -> int: ...

    async def dump(self, path: Path) -> None: ...

    async def check(self, path: Path) -> None: ...

    async def restore(self, path: Path, database_url: str) -> None: ...


class RestoredReads(Protocol):
    """What the restore test reads of a restored database, over one connection."""

    async def active_versions(self) -> list[tuple[int, int, int]]: ...

    async def nearest_is_itself(self, version: int) -> bool: ...

    async def row_counts(self, tables: set[str]) -> dict[str, int]: ...


class BackupDatabase(Protocol):
    """The live server: its version, its tables, the scratch database, and the reads of a restored one."""

    @property
    def name(self) -> str:
        """The live database's name."""
        ...

    def url_for(self, name: str) -> str: ...

    async def server_major(self) -> int: ...

    async def recreate(self, name: str) -> None: ...

    async def drop(self, name: str) -> None: ...

    async def tables(self, url: str) -> set[tuple[str, str]]: ...

    def restored(self, url: str) -> AbstractAsyncContextManager[RestoredReads]: ...


class BackupFailedError(Exception):
    """A step that failed; `step` names it, for the `log_events` row and the alert."""

    def __init__(self, step: str, error: str | None = None) -> None:
        super().__init__(step)
        self.step = step
        self.error = error


class RestoreRefusedError(Exception):
    """The `restore` command's refusal: a target with tables, or no dump to restore."""


def dump_key(day: date) -> str:
    """The key of `day`'s dump (a UTC date)."""
    return f"{DUMP_PREFIX}{day.isoformat()}{DUMP_SUFFIX}"


def key_day(key: str) -> date | None:
    """The date of a dump's key, or None for a key that isn't a dump's."""
    found = DUMP_KEY.match(key)
    if found is None:
        return None
    try:
        return date.fromisoformat(found[1])
    except ValueError:
        return None


def latest(keys: Iterable[str]) -> tuple[date, str] | None:
    """The newest dump's date and key; keys that aren't a dump's are ignored."""
    dated = [(day, key) for key in keys if (day := key_day(key)) is not None]
    return max(dated) if dated else None


def scratch_name(live: str) -> str:
    return f"{live}{SCRATCH_SUFFIX}"


@dataclass(frozen=True)
class Job:
    """What every command of the job is given."""

    tools: DumpTools
    database: BackupDatabase
    store: BackupStore
    events: EventLog
    alerts: Alerts


async def _fail(job: Job, kind: AlertKind, field: str, failed: "BackupFailedError") -> None:
    """The failure's `log_events` row (event named as its alert kind, `field` naming what failed) and the
    alert."""
    fields = {field: failed.step, **({"error": failed.error} if failed.error is not None else {})}
    log.error(kind, **fields)
    job.events.write("error", COMPONENT, kind, fields)
    await job.alerts.raise_(kind, f"the {field} {failed.step} failed")


async def run_backup(job: Job, today: date) -> bool:
    """Dump the database, check the dump reads, and put it as `today`'s key; True when written."""
    key = dump_key(today)
    try:
        with tempfile.TemporaryDirectory(prefix="zorzo-backup-") as folder:
            path = Path(folder) / DUMP_FILE
            async with _step("version"):
                await _same_major(job)
            async with _step("dump"):
                await job.tools.dump(path)
            async with _step("check"):
                await job.tools.check(path)
            async with _step("upload"):
                await job.store.put(key, path)
            size = path.stat().st_size
    except BackupFailedError as exc:
        await _fail(job, BACKUP_FAILED, STEP_FIELD, exc)
        return False
    log.info(BACKUP_WRITTEN, key=key, size=size)
    job.events.write("info", COMPONENT, BACKUP_WRITTEN, {"key": key, "size": size})
    await job.alerts.clear(BACKUP_FAILED)
    return True


async def _same_major(job: Job) -> None:
    """A `pg_dump` of another major version than the server's is refused: an older one can't dump a newer
    server, and a newer one writes a dump the server's own `pg_restore` may not read."""
    client, server = await asyncio.gather(job.tools.client_major(), job.database.server_major())
    if client != server:
        raise BackupFailedError("version", f"pg_dump {client}, server {server}")


@asynccontextmanager
async def _step(step: str, bounded: bool = True) -> AsyncIterator[None]:
    """Runs the step under its deadline (`STEP_DEADLINES_S`; none when not `bounded`) and turns any failure
    inside into the step's `BackupFailedError`, named by the error's class: `timeout` past the deadline,
    `terminated` when a stop cancelled the run, so either is recorded like any failure."""
    try:
        async with asyncio.timeout(STEP_DEADLINES_S[step] if bounded else None):
            yield
    except BackupFailedError:
        raise
    except TimeoutError as exc:
        raise BackupFailedError(step, TIMEOUT) from exc
    except asyncio.CancelledError as exc:
        # A stop cancels the run with TERMINATED as the message (rag_backup's SIGTERM handler): the run ends
        # with the failure's row and alert instead of the cancellation, and the entry point exits as stopped.
        # Any other cancellation, an enclosing step's deadline among them, goes on as it is.
        if exc.args != (TERMINATED,):
            raise
        task = asyncio.current_task()
        if task is not None:
            task.uncancel()
        raise BackupFailedError(step, TERMINATED) from exc
    except Exception as exc:
        raise BackupFailedError(step, type(exc).__name__) from exc


async def run_restore_test(job: Job, today: date) -> bool:
    """Restore the latest dump into the scratch database beside the live one and check it; the scratch
    database is dropped whatever the outcome. True when every check passed."""
    live = job.database.name
    scratch = scratch_name(live)
    try:
        key, counts = await _restore_and_check(job, today, live, scratch)
    except BackupFailedError as exc:
        await _fail(job, RESTORE_FAILED, CHECK_FIELD, exc)
        return False
    finally:
        try:
            async with asyncio.timeout(DROP_DEADLINE_S):
                await job.database.drop(scratch)
        except Exception as exc:  # the next run drops it first
            log.error("restore_scratch_not_dropped", error=type(exc).__name__)
    log.info(RESTORE_PASSED, key=key, counts=counts)
    job.events.write("info", COMPONENT, RESTORE_PASSED, {"key": key, "counts": counts})
    await job.alerts.clear(RESTORE_FAILED)
    return True


async def _restore_and_check(job: Job, today: date, live: str, scratch: str) -> tuple[str, dict[str, int]]:
    """The restore test's checks, in order; returns the dump's key and each restored table's row count."""
    async with _step("list"):
        found = latest(await job.store.keys(DUMP_PREFIX))
    if found is None:
        raise BackupFailedError("no_dump")
    day, key = found
    if today - day > RESTORE_DUMP_MAX_AGE:
        raise BackupFailedError("stale_dump")
    scratch_url = job.database.url_for(scratch)
    async with _step("scratch"):
        await job.database.recreate(scratch)  # a crashed run may have left it
    await _download_and_restore(job.tools, job.store, key, scratch_url)
    async with _step("tables"):
        live_tables = _public(await job.database.tables(job.database.url_for(live)))
        restored = _public(await job.database.tables(scratch_url))
        if live_tables - restored:
            raise BackupFailedError("tables")
    # One connection for the three reads; failing to open it is the `connect` step's failure.
    async with _step("connect"), job.database.restored(scratch_url) as reads:
        async with _step("active_version"):
            versions = await reads.active_versions()
            if len(versions) != 1 or not all(versions[0][1:]):
                raise BackupFailedError("active_version")
        async with _step("search"):
            if not await reads.nearest_is_itself(versions[0][0]):
                raise BackupFailedError("search")
        async with _step("counts"):
            return key, await reads.row_counts(restored)


async def _download_and_restore(
    tools: DumpTools, store: BackupStore, key: str, target_url: str, bounded: bool = True
) -> None:
    """Downloads the dump at `key` to a temporary folder and restores it into the database at `target_url`;
    a failure is the `download` or `restore` step's `BackupFailedError`. Not `bounded`, the steps have no
    deadline."""
    with tempfile.TemporaryDirectory(prefix="zorzo-restore-") as folder:
        path = Path(folder) / DUMP_FILE
        async with _step("download", bounded):
            await store.get(key, path)
        async with _step("restore", bounded):
            await tools.restore(path, target_url)


def _public(tables: set[tuple[str, str]]) -> set[str]:
    return {name for schema, name in tables if schema == PUBLIC}


async def restore(
    tools: DumpTools, database: BackupDatabase, store: BackupStore, target_url: str, key: str | None
) -> str:
    """Restore `key` (default: the latest dump) into the empty database at `target_url`, the recovery path;
    returns the key. Refuses a target with tables and a bucket with no dump; a failed download or restore
    raises `BackupFailedError`."""
    if await database.tables(target_url):
        raise RestoreRefusedError("the target database has tables: restore only into an empty database")
    if key is None:
        found = latest(await store.keys(DUMP_PREFIX))
        if found is None:
            raise RestoreRefusedError("the bucket holds no dump")
        _, key = found
    # No step deadline: the owner runs it by hand, under no unit's timeout, and a restore cut short is rolled
    # back (one transaction), so a deadline smaller than the database would make every retry fail.
    await _download_and_restore(tools, store, key, target_url, bounded=False)
    return key
