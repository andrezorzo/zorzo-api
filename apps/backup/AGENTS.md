# AGENTS.md — apps/backup

One-shot job: the nightly database dump to the backup bucket, the monthly restore test, and the restore that
rebuilds a database (LLD "7. Background processes", Backup and Restore test; F05-T04). It holds no rules of its
own: the keys, the checks and the outcome of each run live in `rag_core.services.backup`, `pg_dump` and
`pg_restore` in `rag_core.adapters.pg_tools`, and the bucket in `rag_core.adapters.r2` (`R2BackupStore`).

## Prerequisites

- **`pg_dump` and `pg_restore` 17** on the `PATH`, the major version of the `pgvector/pgvector:pg17` server: the
  job refuses a `pg_dump` of another major version. The image's `backup` target installs Debian trixie's
  `postgresql-client-17`, and the CI installs it from the PostgreSQL apt repository (`.github/workflows/ci.yml`).
  On Ubuntu, Ubuntu's own client is another major version: add the PostgreSQL apt repository as the CI step does,
  then `sudo apt-get install postgresql-client-17` and put `/usr/lib/postgresql/17/bin` first on the `PATH`.
  Without them `tests/backup` is skipped locally (never in CI), so a full verification on a machine without
  them doesn't run it.
- **The tests** need no bucket: they run against moto's S3 server in the pytest process (`tests/fakes/s3.py`).

## Commands

Run from the repository root, with Postgres up and migrated. The job reads `DATABASE_URL`, `R2_ENDPOINT`,
`BACKUP_BUCKET`, `R2_BACKUP_WRITER_ACCESS_KEY_ID`, `R2_BACKUP_WRITER_SECRET_ACCESS_KEY` and, in production (where
they are required), `TELEGRAM_BOT_TOKEN` and `TELEGRAM_CHAT_ID` (LLD section 9); it never holds the data
writer's token. `DOMAIN` isn't read.

| What | Command |
| --- | --- |
| Dump the database to `pg/<UTC date>.dump` (a second run the same day replaces it) | `APP_ENV=local DATABASE_URL=… R2_ENDPOINT=… BACKUP_BUCKET=… R2_BACKUP_WRITER_ACCESS_KEY_ID=… R2_BACKUP_WRITER_SECRET_ACCESS_KEY=… uv run python -m rag_backup dump`, or `docker compose -f infra/compose.yaml run --rm backup dump` with the values in `infra/.env` |
| Restore the latest dump into the scratch database `<database>_restore_test` beside the live one, check it and drop it | the same with `restore-test` |
| Restore a dump into an empty database (the recovery path) | the same with `restore [--key pg/<date>.dump]` and the target's `postgresql://` URL in `RESTORE_TARGET_URL` (Recovery below) |
| Tests of this app | `uv run pytest tests/backup -q` |

`dump` and `restore-test` write one `log_events` row per run (component `backup`: `backup_written` with the key
and size, `backup_failed` with the failed step and the error's class, `restore_passed` with the key and each
table's row count, `restore_failed` with the failed check), log the same line, and open the alert of their kind
on a failure (`backup_failed`, `restore_failed`; Telegram in production, a log line locally), closed by the next
success. They exit 0 on success and 1 on a failure. Each step of `dump` and `restore-test` has a deadline (LLD section 9, `BACKUP_STEP_DEADLINE`; `restore` has none);
SIGTERM (a stop, systemd's timeout) fails the running step as `terminated`, kills its tool and exits 143; Ctrl-C exits 130 at once, even during a transfer. On the VPS, `infra/systemd/zorzo-backup.timer` runs `dump`
nightly and `zorzo-restore-test.timer` runs `restore-test` on the 1st of each month (LLD section 9,
`BACKUP_SCHEDULE` and `RESTORE_TEST_SCHEDULE`); a run by hand is `sudo systemctl start zorzo-backup.service` (or
`zorzo-restore-test.service`), its output in `journalctl -u zorzo-backup`.

## Recovery

`restore` takes its target only from `RESTORE_TARGET_URL`, never from an argument, and refuses to start when it is
unset or blank. It refuses a target database that has any table, and a bucket with no dump; it writes no `log_events`
row and sends no alert. It restores in one transaction: a failed restore leaves the target empty, so the same
command can run again. On a rebuilt VPS (F05-T05's rebuild record), with only Postgres started, so its
database is still empty (`docker compose -f infra/compose.production.yaml up -d postgres`, before anything runs
`migrate`):

```
read -rs RESTORE_TARGET_URL    # type postgresql://zorzo:<password>@postgres:5432/zorzo, not echoed
export RESTORE_TARGET_URL
docker compose -f infra/compose.production.yaml run --rm --no-deps -T -e RESTORE_TARGET_URL backup restore
unset RESTORE_TARGET_URL
```

then the rest of the stack (`migrate` finds every migration applied). The target URL holds the password: it
goes in by the environment (`-e` with no value passes the shell's), so it is never in the process list or the
shell history, and never saved to a file such as `infra/.env`. The
conversations (`langgraph` schema) aren't in the dump: they expire in `SESSION_TTL` anyway, and the API
recreates the schema at start.

## Practices

- Never log or print an error's text, a key or the dump's contents: rows and log lines carry names, counts and
  the error's class only. `pg_dump` and `pg_restore` get the connection through `PG*` variables, never on the
  command line.
- A dump is one `PutObject`, never a multipart upload: a dump past R2's single-upload limit fails the backup
  (LLD section 2, BackupStore).

## Full verification

Same as the repository: see `apps/api/AGENTS.md`, section "Full verification", with the prerequisites above on the
`PATH`.
