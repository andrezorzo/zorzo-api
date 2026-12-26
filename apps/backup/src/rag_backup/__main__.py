"""The backup command (LLD "7. Background processes", Backup and Restore test; F05-T04).

    python -m rag_backup dump                                      the nightly dump to the backup bucket
    python -m rag_backup restore-test                              restore the latest dump into a scratch
                                                                   database and check it
    python -m rag_backup restore --target-url URL [--key KEY]      restore a dump into an empty database

Exits 0 on success and 1 on any failure. The contract is in apps/backup/AGENTS.md ("Commands").
"""

import argparse
import asyncio
import sys
from datetime import UTC, datetime

import structlog
import yaml
from pydantic import ValidationError
from rag_core.adapters.alerts import PostgresAlertStore, build_alerter
from rag_core.adapters.backup_db import PostgresBackupDatabase
from rag_core.adapters.event_log import PostgresEventLog
from rag_core.adapters.pg_tools import PgTools
from rag_core.adapters.postgres import Database
from rag_core.adapters.r2 import R2BackupStore, s3_client
from rag_core.limits import Limits, load_limits
from rag_core.services.alerts import Alerts
from rag_core.services.backup import (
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


def _store(settings: BackupSettings) -> R2BackupStore:
    client = s3_client(
        settings.r2_endpoint,
        settings.r2_backup_writer_access_key_id.get_secret_value(),
        settings.r2_backup_writer_secret_access_key.get_secret_value(),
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


async def _restore(args: argparse.Namespace, settings: BackupSettings) -> int:
    try:
        key = await restore(
            PgTools(settings.database_url),
            PostgresBackupDatabase(settings.database_url),
            _store(settings),
            args.target_url,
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


def main() -> None:
    parser = argparse.ArgumentParser(prog=PROG, description=__doc__.splitlines()[0])
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("dump", help="dump the database to the backup bucket under today's UTC date")
    commands.add_parser("restore-test", help="restore the latest dump into a scratch database and check it")
    recover = commands.add_parser("restore", help="restore a dump into an empty database")
    recover.add_argument("--target-url", required=True, help="the empty database, as a postgresql:// URL")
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
        sys.exit(asyncio.run(_restore(args, settings)))
    sys.exit(asyncio.run(_job(args.command, settings, limits)))


if __name__ == "__main__":
    main()
