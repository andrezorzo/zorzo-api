"""The backup job's rules (LLD "7. Background processes", Backup and Restore test; F05-T04): the key of a
day's dump, the latest dump, the restore test's checks, and the `log_events` row and alert of each outcome.

The tools, the bucket and the databases come in through the protocols below; nothing here holds a client.
Every outcome writes one `log_events` row with counts and names, never an error's text.
"""

import re
import tempfile
from collections.abc import AsyncIterator, Iterable
from contextlib import asynccontextmanager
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


class DumpTools(Protocol):
    """`pg_dump` and `pg_restore` on the live database; each raises on a failure."""

    async def client_major(self) -> int: ...

    async def dump(self, path: Path) -> None: ...

    async def check(self, path: Path) -> None: ...

    async def restore(self, path: Path, database_url: str) -> None: ...


class BackupDatabase(Protocol):
    """The live server: its version, the scratch database, and what the restore test reads of a database."""

    @property
    def name(self) -> str:
        """The live database's name."""
        ...

    def url_for(self, name: str) -> str: ...

    async def server_major(self) -> int: ...

    async def create(self, name: str) -> None: ...

    async def drop(self, name: str) -> None: ...

    async def tables(self, url: str) -> set[tuple[str, str]]: ...

    async def row_counts(self, url: str, tables: set[str]) -> dict[str, int]: ...

    async def active_versions(self, url: str) -> list[tuple[int, int, int]]: ...

    async def nearest_is_itself(self, url: str, version: int) -> bool: ...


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


def latest(keys: Iterable[str]) -> str | None:
    """The newest dump's key; keys that aren't a dump's are ignored."""
    dated = [(day, key) for key in keys if (day := key_day(key)) is not None]
    return max(dated)[1] if dated else None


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


async def _fail(job: Job, kind: AlertKind, step: str, error: str | None, message: str) -> None:
    """The failure's `log_events` row (event named as its alert kind) and the alert."""
    fields: dict[str, str] = {"step": step} if kind == BACKUP_FAILED else {"check": step}
    if error is not None:
        fields["error"] = error
    log.error(kind, **fields)
    job.events.write("error", COMPONENT, kind, fields)
    await job.alerts.raise_(kind, message)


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
        await _fail(job, BACKUP_FAILED, exc.step, exc.error, f"the backup failed at {exc.step}")
        return False
    log.info(BACKUP_WRITTEN, key=key, size=size)
    job.events.write("info", COMPONENT, BACKUP_WRITTEN, {"key": key, "size": size})
    await job.alerts.clear(BACKUP_FAILED)
    return True


async def _same_major(job: Job) -> None:
    """A `pg_dump` of another major version than the server's is refused: an older one can't dump a newer
    server, and a newer one writes a dump the server's own `pg_restore` may not read."""
    client, server = await job.tools.client_major(), await job.database.server_major()
    if client != server:
        raise BackupFailedError("version", f"pg_dump {client}, server {server}")


@asynccontextmanager
async def _step(step: str) -> AsyncIterator[None]:
    """Turns any failure inside into the step's `BackupFailedError`, named by the error's class."""
    try:
        yield
    except BackupFailedError:
        raise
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
        await _fail(job, RESTORE_FAILED, exc.step, exc.error, f"the restore test failed: {exc.step}")
        return False
    finally:
        try:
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
        key = latest(await job.store.keys(DUMP_PREFIX))
    if key is None:
        raise BackupFailedError("no_dump")
    day = key_day(key)
    assert day is not None  # `latest` returns only dump keys
    if today - day > RESTORE_DUMP_MAX_AGE:
        raise BackupFailedError("stale_dump")
    scratch_url = job.database.url_for(scratch)
    with tempfile.TemporaryDirectory(prefix="zorzo-restore-") as folder:
        path = Path(folder) / DUMP_FILE
        async with _step("download"):
            await job.store.get(key, path)
        async with _step("scratch"):
            await job.database.drop(scratch)  # a crashed run may have left it
            await job.database.create(scratch)
        async with _step("restore"):
            await job.tools.restore(path, scratch_url)
    async with _step("tables"):
        live_tables = _public(await job.database.tables(job.database.url_for(live)))
        restored = _public(await job.database.tables(scratch_url))
        if live_tables - restored:
            raise BackupFailedError("tables")
    async with _step("active_version"):
        versions = await job.database.active_versions(scratch_url)
        if len(versions) != 1 or not all(versions[0][1:]):
            raise BackupFailedError("active_version")
    async with _step("search"):
        if not await job.database.nearest_is_itself(scratch_url, versions[0][0]):
            raise BackupFailedError("search")
    async with _step("counts"):
        return key, await job.database.row_counts(scratch_url, restored)


def _public(tables: set[tuple[str, str]]) -> set[str]:
    return {name for schema, name in tables if schema == PUBLIC}


async def restore(
    tools: DumpTools, database: BackupDatabase, store: BackupStore, target_url: str, key: str | None
) -> str:
    """Restore `key` (default: the latest dump) into the empty database at `target_url`, the recovery path;
    returns the key. Refuses a target with tables and a bucket with no dump; a failed restore raises."""
    if await database.tables(target_url):
        raise RestoreRefusedError("the target database has tables: restore only into an empty database")
    if key is None:
        key = latest(await store.keys(DUMP_PREFIX))
        if key is None:
            raise RestoreRefusedError("the bucket holds no dump")
    with tempfile.TemporaryDirectory(prefix="zorzo-restore-") as folder:
        path = Path(folder) / DUMP_FILE
        await store.get(key, path)
        await tools.restore(path, target_url)
    return key
