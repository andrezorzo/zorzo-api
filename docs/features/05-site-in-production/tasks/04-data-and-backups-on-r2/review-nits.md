# Review nits left for later

Findings the F05-T04 reviews rated as nits, left out of the PR on purpose: none of them changes behaviour
today. A later cleanup task picks them up.

## Backup command

- `apps/backup/src/rag_backup/__main__.py` `_redact`: a password with percent-encoded characters is taken
  out only in its encoded form, so a traceback that quotes the decoded password keeps it. Also replace
  `urllib.parse.unquote(password)`.
- `apps/backup/src/rag_backup/__main__.py` `_redact`: a password given in the URL's query (`?password=…`)
  isn't taken out. Also redact the `password` values of `parse_qs(urlsplit(url).query)`.

## Postgres tools

- `packages/core/src/rag_core/adapters/pg_tools.py` `PgTools._run`: the child's environment is the parent's
  minus `PG*`, so `pg_dump` and `pg_restore` inherit the R2 keys and the Telegram token they never use.
  Build it from an allowlist (`PATH`, `HOME`, `LANG`, `TZ`) plus `pg_env`.
- `packages/core/src/rag_core/adapters/pg_tools.py` `pg_env`: the URL's query options other than `host`
  (`sslmode`, `connect_timeout`, …) are dropped, so the tools connect with libpq's defaults. Map them to
  their `PG*` variables (`PGSSLMODE`, `PGCONNECT_TIMEOUT`, …).

## zorzo-site

- `zorzo-site` `edge/data.js`: `writeHttpMetadata` copies the object's stored Content-Type onto the response,
  so a file uploaded with another type is served with it. Set `Content-Type: application/json` after
  `writeHttpMetadata`.
