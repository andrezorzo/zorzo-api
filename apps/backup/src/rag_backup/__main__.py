"""The backup command (LLD "7. Background processes", Backup and Restore test; F05-T04).

    python -m rag_backup dump                                      the nightly dump to the backup bucket
    python -m rag_backup restore-test                              restore the latest dump into a scratch
                                                                   database and check it
    python -m rag_backup restore [--key KEY]                       restore a dump into the empty database at
                                                                   RESTORE_TARGET_URL

Exits 0 on success, 1 on any failure, 143 on SIGTERM (the step it stopped is recorded as failed) and 130 on
Ctrl-C, never waiting for a transfer's worker thread. The contract is in apps/backup/AGENTS.md ("Commands").
"""

import argparse
import asyncio
import contextlib
import functools
import logging
import os
import signal
import sys
import traceback
from collections.abc import Awaitable, Callable, Iterable
from datetime import UTC, datetime
from urllib.parse import urlsplit

import structlog
import yaml
from pydantic import ValidationError
from rag_core.adapters.alerts import PostgresAlertStore, build_alerter
from rag_core.adapters.backup_db import PostgresBackupDatabase
from rag_core.adapters.event_log import PostgresEventLog
from rag_core.adapters.pg_tools import PgTools
from rag_core.adapters.postgres import Database
from rag_core.adapters.r2 import BACKUP_MAX_ATTEMPTS, BACKUP_READ_TIMEOUT_S, R2BackupStore, s3_client
from rag_core.limits import Limits, load_limits
from rag_core.services.alerts import Alerts
from rag_core.services.backup import (
    TERMINATED,
    BackupFailedError,
    Job,
    RestoreRefusedError,
    restore,
    run_backup,
    run_restore_test,
)
from rag_core.telemetry import configure_logging

from rag_backup.settings import BackupSettings

log = structlog.get_logger()

PROG = "rag-backup"
DRAIN_TIMEOUT_S = 10.0  # the job's own log_events rows and alert messages, before exit
EXIT_SIGTERM = 128 + signal.SIGTERM
EXIT_SIGINT = 128 + signal.SIGINT
EXIT_FAILURE = 1
REDACTED = "[redacted]"


def _store(settings: BackupSettings) -> R2BackupStore:
    client = s3_client(
        settings.r2_endpoint,
        settings.r2_backup_writer_access_key_id.get_secret_value(),
        settings.r2_backup_writer_secret_access_key.get_secret_value(),
        read_timeout_s=BACKUP_READ_TIMEOUT_S,
        max_attempts=BACKUP_MAX_ATTEMPTS,
    )
    return R2BackupStore(client, settings.backup_bucket)


async def _job(command: str, settings: BackupSettings, limits: Limits) -> int:
    """`dump` or `restore-test`: each records its outcome in `log_events` and opens or closes its alert."""
    db = Database(settings.database_url)
    events = PostgresEventLog(db)
    alerter = build_alerter(settings)
    job = Job(
        PgTools(settings.database_url),
        PostgresBackupDatabase(settings.database_url),
        _store(settings),
        events,
        Alerts(PostgresAlertStore(db), alerter, limits),
    )
    today = datetime.now(UTC).date()
    try:
        if command == "dump":
            ok = await run_backup(job, today)
        else:
            ok = await run_restore_test(job, today)
        return 0 if ok else 1
    finally:
        await events.drain(DRAIN_TIMEOUT_S)
        await alerter.close()
        await db.close()


async def _restore(args: argparse.Namespace, settings: BackupSettings, target_url: str) -> int:
    try:
        key = await restore(
            PgTools(settings.database_url),
            PostgresBackupDatabase(settings.database_url),
            _store(settings),
            target_url,
            args.key,
        )
    except RestoreRefusedError as exc:
        print(f"{PROG}: refusing to restore: {exc}", file=sys.stderr)
        return 1
    except BackupFailedError as exc:
        log.error("restore_failed", step=exc.step, error=exc.error)
        return 1
    except Exception as exc:
        log.error("restore_failed", error=type(exc).__name__)
        return 1
    log.info("restore_done", key=key)
    return 0


async def _stoppable(command: Callable[[], Awaitable[int]]) -> int:
    """Runs the command; SIGTERM (systemd's TimeoutStartSec or a stop, `docker stop`) cancels it with
    TERMINATED as the message, so the running step fails as `terminated` with its row and alert, and the
    cleanup still runs. Exits as stopped."""
    loop = asyncio.get_running_loop()
    task = asyncio.current_task()
    terminated = False

    def on_sigterm() -> None:
        nonlocal terminated
        terminated = True
        # Handled once: a second SIGTERM gets the default action and kills the process, cleanup or not.
        loop.remove_signal_handler(signal.SIGTERM)
        if task is not None:
            task.cancel(TERMINATED)

    with contextlib.suppress(NotImplementedError):  # no signal handlers on Windows event loops
        loop.add_signal_handler(signal.SIGTERM, on_sigterm)
    try:
        code = await command()
    except asyncio.CancelledError:  # stopped outside any step: nothing to record
        if terminated:
            return EXIT_SIGTERM
        raise
    return EXIT_SIGTERM if terminated else code


def _exit_now(code: int) -> None:
    """Ends the process at once, once the outcome is recorded and the connections closed: a transfer its
    deadline or a stop cut short may still hold an `asyncio.to_thread` worker, which `asyncio.run` and the
    interpreter's exit would wait for (as PID 1 in the container, past systemd's SIGTERM too)."""
    logging.shutdown()
    sys.stdout.flush()
    sys.stderr.flush()
    os._exit(code)


def _redact(text: str, urls: Iterable[str]) -> str:
    """`text` with each database URL, and its password on its own, taken out."""
    for url in urls:
        password = urlsplit(url).password
        for secret in (url, password):
            if secret:
                text = text.replace(secret, REDACTED)
    return text


async def _run(command: Callable[[], Awaitable[int]], urls: Iterable[str]) -> None:
    """Every way out ends in `_exit_now`: the command's code; 130 for Ctrl-C (asyncio.run turns the first
    SIGINT into the cancellation of this task) or another cancellation; 1 for an error the command let out,
    its traceback written first without the database URLs (`urls`)."""
    code = EXIT_FAILURE
    try:
        code = await _stoppable(command)
    except (asyncio.CancelledError, KeyboardInterrupt):
        code = EXIT_SIGINT
    except Exception as exc:
        log.error("backup_command_crashed", error=type(exc).__name__)
        print(_redact("".join(traceback.format_exception(exc)), urls), file=sys.stderr)
    finally:
        _exit_now(code)


def main() -> None:
    parser = argparse.ArgumentParser(prog=PROG, description=__doc__.splitlines()[0])
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("dump", help="dump the database to the backup bucket under today's UTC date")
    commands.add_parser("restore-test", help="restore the latest dump into a scratch database and check it")
    recover = commands.add_parser(
        "restore", help="restore a dump into the empty database at RESTORE_TARGET_URL (a postgresql:// URL)"
    )
    recover.add_argument("--key", help="the dump's key, pg/<date>.dump (default: the latest)")
    args = parser.parse_args()
    try:
        settings = BackupSettings()  # type: ignore[call-arg]
        configure_logging(settings.app_env, settings.log_level)
        limits = load_limits(settings.limits_file)
    except (ValidationError, yaml.YAMLError, OSError) as exc:
        print(f"{PROG}: refusing to start: {exc}", file=sys.stderr)
        sys.exit(1)
    if args.command == "restore":
        target = settings.restore_target_url.get_secret_value().strip() if settings.restore_target_url else ""
        if not target:
            print(
                f"{PROG}: refusing to restore: set RESTORE_TARGET_URL to the empty database's URL",
                file=sys.stderr,
            )
            sys.exit(1)
        command: Callable[[], Awaitable[int]] = functools.partial(_restore, args, settings, target)
        urls = [settings.database_url, target]
    else:
        command = functools.partial(_job, args.command, settings, limits)
        urls = [settings.database_url]
    try:
        asyncio.run(_run(command, urls))
    except KeyboardInterrupt:  # a second Ctrl-C, outside the task: asyncio.run raises it as it is
        _exit_now(EXIT_SIGINT)


if __name__ == "__main__":
    main()
