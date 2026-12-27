# Review nits left for later

Findings the F05-T04 reviews rated as nits, left out of the PR on purpose: none of them changes behaviour
today. A later cleanup task picks them up.

## Backup command

- `apps/backup/src/rag_backup/__main__.py` `_redact`: a password with percent-encoded characters is taken
  out only in its encoded form, so a traceback that quotes the decoded password keeps it. Also replace
  `urllib.parse.unquote(password)`.
- `apps/backup/src/rag_backup/__main__.py` `_redact`: a password given in the URL's query (`?password=…`)
  isn't taken out. Also redact the `password` values of `parse_qs(urlsplit(url).query)`.

## Backup command, simplify pass

- `infra/systemd/zorzo-backup.service`, `zorzo-restore-test.service`, `zorzo-nightly-eval.service`,
  `zorzo-weekly-eval.service`: each unit repeats its own wait for Postgres before `docker compose run`. Move it
  to one shared script the four units call.
- `apps/backup/src/rag_backup/__main__.py`: the refusal of a non-empty restore target lives in the app. Move the
  rule to `rag_core` next to the backup service, so another caller can't skip it.
- `packages/core/src/rag_core/adapters/backup_db.py` `row_counts`: one `count(*)` per table scans each table
  in full. `pg_class.reltuples` after `ANALYZE` gives the estimate the restore check needs at a fraction of the
  cost.

## Postgres tools

- `packages/core/src/rag_core/adapters/pg_tools.py`: the `PG*` strip of the child's environment is done here
  and again in the tests' helpers. Keep one helper (it disappears with the allowlist below).

- `packages/core/src/rag_core/adapters/pg_tools.py` `PgTools._run`: the child's environment is the parent's
  minus `PG*`, so `pg_dump` and `pg_restore` inherit the R2 keys and the Telegram token they never use.
  Build it from an allowlist (`PATH`, `HOME`, `LANG`, `TZ`) plus `pg_env`.
- `packages/core/src/rag_core/adapters/pg_tools.py` `pg_env`: the URL's query options other than `host`
  (`sslmode`, `connect_timeout`, …) are dropped, so the tools connect with libpq's defaults. Map them to
  their `PG*` variables (`PGSSLMODE`, `PGCONNECT_TIMEOUT`, …).

## Tests

- `tests/backup`, `tests/ingest/test_r2_publish.py`: each module scrubs `R2_*`, `AWS_*` and `DATABASE_URL`
  from the environment on its own. Do it once in `tests/conftest.py`.
- `tests/fakes/s3.py`: the moto server is started outside the `tests/fakes/server.py` `FakeServer`
  registry the other fakes use. Register it there so start and stop follow one pattern.

## CI

- `.github/workflows/ci.yml`, "Install postgresql-client-17": the apt lists are downloaded on every run.
  Cache them (or the `.deb`) keyed on the pinned version.
- `.github/workflows/ci.yml`, same step: the awk check rejects a primary `fpr` that differs from the pin but
  never requires one that matches, so a `pub` record with no `fpr` after it passes. Set `ok = 1` on a match
  and end with `exit !(keys == 1 && ok)`; export `"$FPR!"` so gpg matches only that exact primary key.

## zorzo-site

- `zorzo-site` `edge/data.js`: `writeHttpMetadata` copies the object's stored Content-Type onto the response,
  so a file uploaded with another type is served with it. Set `Content-Type: application/json` after
  `writeHttpMetadata`.
- `zorzo-site` `edge/data.js`: the `catch` that answers 503 drops the error, so a bucket outage leaves no
  trace in the Pages logs. Log the error's name (never the key or the headers) before answering.
- `zorzo-site` `edge/error.js`: the 405 adds `Allow` by copying the response. Give `error()` an extra-headers
  parameter.
- `zorzo-site` `tests/edge/*.test.mjs`: each test file starts its own `wrangler pages dev`. Share one runtime
  across the files, or use wrangler's `getPlatformProxy` for the cases that need only the R2 binding.
