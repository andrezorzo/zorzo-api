# Plan for F05-T04: Data and backups on R2

Task: [task.md](task.md) · Spec: [spec.md](../../spec.md) · PRD: [prd.md](../../prd.md)

Blocked by F05-T02, which has an approved plan and no code yet. The owner waived the stop, so this plan builds
on T02's plan:

- one Terraform root in `infra/terraform/`, where this task adds `r2.tf`, and its token scopes go in
  `infra/AGENTS.md`;
- the state in the R2 bucket `zorzo-tfstate`, applied only from the owner's machine, with Terraform's secrets
  in `infra/terraform/.env`, while `infra/.env` is the VPS's env file;
- the edge function's entry `functions/data/[[path]].js`, which this task points at `edge/data.js`;
- `_routes.json` left as it is, and `/data/*` served on any host;
- `wrangler.toml` owning the Function's runtime config, where this task adds the `[[r2_buckets]]` binding;
- the test seam `tests/edge/runtime.mjs` `startEdge({ site, args })`, to which this task passes
  `--persist-to` for a local bucket.

F05-T03 is planned at the same time. It owns the VPS provisioning script, which installs every unit in
`infra/systemd/` (the folder name is consumed from T03), and the production compose. This task drops its
units into that folder and names the env vars and the compose service its jobs need. It doesn't decide how
the production compose is written.

The code goes to two places:

- zorzo-api gets the R2 adapter, the backup job, the Terraform, the units and the tests.
- zorzo-site gets `edge/data.js`, the binding and the edge tests, in a PR merged after T02's.

The production records go in this folder. ADRs 0019 and 0020 are what this task carries out.

## What is known

Checked on 2026-12-08, in the installed or downloaded code, or in the official docs, as noted:

- **The DataPublisher today** (`rag_core/ports`, `adapters/local_publisher.py`, `ingest/publish.py`):
  - `publish(folder, files, manifest)` gets `folder = "data/<hash>/"`, the two files and the manifest bytes.
  - The local adapter strips `data/` and writes into `DATA_DIR`, with the manifest last and atomic.
  - `publish_active` wraps any failure in `PublishError`, which leaves the version active and exits 1 with
    `publish_failed` (`apps/ingest/AGENTS.md`).
  - So the bucket's keys are the URL without `/data/`: `manifest.json` and `<hash>/corpus.json`.
- **The front** (zorzo-site `main`, `assets/js/data/published.js`) reads `data/manifest.json`, then
  `${m.path}corpus.json` and `examples.json`.
  - A failed manifest that isn't a local `404` leaves the page with an empty corpus.
  - T01's plan makes every fetched path absolute, so `m.path` resolves at the site's root under `/pt/` too.
    The edge Playwright test below checks this.
- **boto3 1.44.12** is already in `uv.lock`, through LiteLLM. It was uploaded 2026-11-25, so it is two weeks
  old on 2026-12-09, before any code. Read in the installed botocore and s3transfer:
  - `request_checksum_calculation` and `response_checksum_validation` default to `when_supported`
    (`configprovider.py`).
  - With that default, `PutObject` gets a CRC32 checksum, sent over HTTPS as an `aws-chunked` trailer with
    `X-Amz-Trailer` (`httpchecksum.py`). s3transfer adds `ChecksumAlgorithm` only under `when_supported`.
  - R2's S3 API page doesn't document these headers or trailers for `PutObject`. It does list
    `If-None-Match`.
  - R2's boto3 example uses `region_name="auto"` and `https://<account id>.r2.cloudflarestorage.com`.
- **aiobotocore 3.10.0** needs `botocore<1.43.118,>=1.43.115`, which conflicts with the lock's botocore
  1.44.12 (PyPI metadata).
- **moto 5.2.6** (2026-11-23; 5.2.7 came out 2026-12-07). Run in a scratch venv with boto3 1.44.12:
  - `moto.server.ThreadedMotoServer` serves S3 on `127.0.0.1` in a thread.
  - It needs `flask` and `flask-cors` (`werkzeug_app.py`) besides `moto[s3]`. The `server` extra would also
    pull docker, cfn-lint and aws-xray-sdk.
  - A client with `region_name="auto"` writes and reads; `create_bucket` needs a real region, so the fixture
    creates buckets with `us-east-1`.
  - The recorder (`/moto-api/recorder/start-recording`, file at `MOTO_RECORDER_FILEPATH`) writes one JSON
    line per request, with method and URL, in order.
  - With `when_required` no checksum header is sent. With `when_supported` the CRC32 headers appear.
- **MinIO** server repository archived 2026-04-25, community edition source-only (its GitHub page).
- **wrangler 4.167.0**, read in `wrangler-dist/cli.js`:
  - `wrangler r2 object put <bucket>/<key> --file <f> --content-type <t>` is local by default and takes
    `--persist-to`.
  - `pages dev --persist-to` resolves the same `<dir>/v3` root (`getLocalPersistencePath`,
    `getDefaultPersistRoot`).
  - `pages dev` also has `--r2 BINDING`, which isn't needed, since `wrangler.toml` binds the bucket.
- **Cloudflare provider 5.29.0 docs** (`docs/resources/*.md` at the tag):
  - `cloudflare_r2_bucket` takes `name`, `location` (`enam`, honored only at first creation) and
    `storage_class`.
  - `cloudflare_r2_bucket_lifecycle` takes `rules` with `conditions.prefix`,
    `delete_objects_transition.condition {type = "Age", max_age}` (seconds) and
    `abort_multipart_uploads_transition`. It has no import.
  - `cloudflare_r2_managed_domain` takes `enabled`, for the public `r2.dev` URL.
- **Images:** `python:3.13-slim` is Debian trixie (docker-library's `library/python`), and trixie ships
  `postgresql-17` 17.12, the major version of the `pgvector/pgvector:pg17` server.
- **Not verified, checked at implementation:**
  - whether R2 accepts botocore's default checksum trailers. `when_required` works either way.
  - that `pages dev` finds objects seeded by `r2 object put` under the same `--persist-to` and bucket name.
    The first edge test is the check.
  - R2's default rule on a new bucket (abort incomplete multipart uploads after 7 days), which Terraform
    replaces on the backup bucket.
  - whether the R2 token form offers client IP filtering.
  - the dashboard names of the token permissions.

## Criteria

### AC1

**Mark:** integration test.

**Scenario:** Given a migrated database, the fixture corpus and moto's S3 server with the data bucket, when
the ingest command runs with `--activate`, `DATA_PUBLISHER=r2` and `R2_ENDPOINT` pointing at that server:

- every `PUT` of a `<hash>/` key comes before the one `PUT` of `manifest.json`;
- the manifest's `path` names that folder;
- the bucket holds `<hash>/corpus.json` and `<hash>/examples.json` with the version's chunks and the domain's
  examples, each with `Content-Type: application/json`.

When the bucket can't be reached, the command exits 1 with `publish_failed`, no manifest is written, and the
version stays active.

**Planned test:** integration, `tests/ingest/test_r2_publish.py` (new; the ingest command as a subprocess, as
`test_ingest.py` runs it, against `tests/fakes/s3.py`):

- "writes the folder and then the manifest to the bucket";
- "publishing the same data again writes the same keys";
- "an unreachable bucket fails the publish and leaves the version active".

### AC2

**Mark:** integration test and Playwright test.

**Scenario:** Given the fixture build served by Pages' local runtime with `edge/data.js` and a local `zorzo-data`
bucket seeded with zorzo-site's `demo-data/` files:

- when a client requests `/data/manifest.json`, the edge function runs and answers `200` with the
  manifest, `Cache-Control: no-cache`, an `ETag` and `Content-Type: application/json`;
- a `GET` with that `If-None-Match` answers `304`;
- `/data/<hash>/corpus.json` answers `200` with `Cache-Control: public, max-age=31536000, immutable`;
- `HEAD` answers the same headers with no body;
- a missing key, a path that isn't a key (`/data/x`, `/data/<hash>/corpus.js`, an uppercase hash) and bare `/data` and `/data/`
  answer `404` with the `not_found` body and `Cache-Control: no-store`;
- `POST` answers `405` with `Allow: GET, HEAD`;
- given a bucket that throws, the handler answers `503` with the `unavailable` body.

Given the same runtime, when a visitor opens `/` or `/pt/`, the brain loads the seeded corpus: the requests
go to `/data/manifest.json` and `/data/<hash>/corpus.json` and answer `200`, and none goes to `/pt/data/`.

**Planned test:**

- Integration, `zorzo-site/tests/edge/data.test.mjs` (new, `node:test`; seeds a temporary `--persist-to`
  folder through `tests/edge/r2.mjs`, then `startEdge({ args: ["--persist-to", dir] })`):
  - "the manifest is served from the bucket with no-cache and an ETag";
  - "a matching If-None-Match gets 304";
  - "a hashed file is immutable for a year";
  - "HEAD answers the headers without a body";
  - "anything that isn't a published key answers 404";
  - "another method answers 405";
  - "a bucket error answers 503" (imports `edge/data.js` with a throwing stub binding; no runtime).
- Playwright, `zorzo-site/tests/e2e/edge-data.spec.ts` (new, the `edge` project): "the brain loads the
  published corpus through the edge function", once per language.

### AC3

**Mark:** human review.

**Scenario:** Given `r2-access.md` in this folder, when the reviewer reads it, then it shows:

- the output of `infra/check_r2_access.py`, run on the VPS with the env file loaded: the data writer token
  writes, reads and deletes a probe key in `zorzo-data` and is refused (`AccessDenied`) in `zorzo-backups` and
  `zorzo-tfstate`; the backup writer token is the same the other way round;
- an anonymous `GET` of each bucket's S3 URL refused, and `r2.dev` access disabled on both
  (`cloudflare_r2_managed_domain`, read back with `wrangler r2 bucket dev-url get`);
- the Pages project's Functions bindings showing only `DATA` → `zorzo-data`;
- `curl -sSI https://zorzo.dev.br/data/manifest.json` answering `200` with `Cache-Control: no-cache`.

### AC4

**Mark:** human review.

**Scenario:** Given `backups.md` in this folder, when the reviewer reads it, then it shows:

- `zorzo-backups`' `pg/` listing with one dump per date over at least two nights of the timer;
- the bucket's lifecycle read back from R2 (`wrangler r2 bucket lifecycle list zorzo-backups`): `pg/` deleted
  at `BACKUP_RETENTION` (14 days), and incomplete multipart uploads aborted after a day;
- `systemctl start zorzo-restore-test.service` and its journal, ending in `restore_passed` with the dump's key
  and each table's row count, and `zorzo_restore_test` gone afterwards;
- the run taken after the first production activation, so the dump holds an active corpus version.

`terraform-plan.md` in this folder holds the reviewed plan of `r2.tf` with the owner's verdict and date, and a
later clean `plan -detailed-exitcode` exiting `0`, as T02's AC2 does.

Supporting tests, not the proof: `tests/backup/test_backup.py` (below, "Files and interfaces"), and the units'
cases in `tests/infra/test_systemd_units.py`.

### AC5

**Mark:** document.

**Scenario:** Given the task's PRs, when the reviewer reads zorzo-api `docs/lld.md`, then:

- section 2 (the DataPublisher and BackupStore rows), section 5 "Published data" (serving `/data/*`) and
  section 7 (Backup, Restore test) describe what was built;
- their status reads existing;
- section 9's values and variables match the settings classes, the units and `r2.tf`.

zorzo-site `docs/lld.md` "Edge function" describes `/data/*`.

## Contract

The API contract doesn't change, and no table changes. The edge adds this:

### `GET`, `HEAD /data/<key>` (and bare `/data`) · edge function · changed (was T02's `503`)

| Item | What it is |
| --- | --- |
| Authentication | Public, on any host |
| Path | `<key>` is `manifest.json` or `<64 lowercase hex>/<[a-z0-9_-]+>.json`; anything else is `404` without reading the bucket |
| Headers read | `If-None-Match` (on `GET`) |
| Response | `200` with the object's bytes (`HEAD`: no body); `304` on a matching `If-None-Match` |
| Response headers | `Content-Type` as stored (`application/json`), `ETag`, `X-Content-Type-Options: nosniff`; `Cache-Control: no-cache` on the manifest, `public, max-age=31536000, immutable` on a hashed file |
| Errors | `404 not_found` (not a key, or no such object); `405 method_not_allowed` with `Allow: GET, HEAD`; `503 unavailable` (bucket error). Body as in LLD section 3 "Errors", `trace_id` null, `Cache-Control: no-store` |

The published files' shapes don't change (LLD "Published data"). Their keys in `zorzo-data` are the path
under `/data/`.

## Contract verification

- `200` on the manifest and on a hashed file, each with its `Cache-Control`, `ETag` and `Content-Type`;
  `304`; `HEAD`: AC2.
- `404` for each kind of path, `405`, `503`: AC2.
- The bucket's keys, and their order on publish: AC1.
- No other reader of the data bucket: AC3.

## Decisions

**Libraries before our code**, one verdict per piece:

- **R2 client:** boto3, a direct dependency of `rag-core` pinned at `==1.44.12`, the release the lock already
  holds through LiteLLM.
  - It is called through `asyncio.to_thread`, so the async ports don't block the loop.
  - The client is built once in `rag_core/adapters/r2.py` with:
    - `region_name="auto"`;
    - `request_checksum_calculation` and `response_checksum_validation` set to `"when_required"`;
    - `retries={"mode": "standard", "max_attempts": 3}`;
    - connect and read timeouts as named constants.
  - `when_required` sends what R2 documents, whatever it does with botocore's default trailer. The bytes
    still travel over TLS, and a dump is read back whole by the restore test.
  - Not used:
    - aiobotocore, whose botocore range conflicts with the lock;
    - obstore, a second client;
    - httpx with SigV4 of our own, which is signing code we would own;
    - the `minio` client, a second client for one provider.
- **Local S3 server for Seam 4:** moto 5.2.6's `ThreadedMotoServer`, in the pytest process. Dev dependencies:
  `moto[s3]==5.2.6`, `flask==3.1.3` and `flask-cors==6.0.5`, all at least two weeks old. Its recorder gives
  the order of the writes, which AC1 asserts, with no proxy of our own. Not used:
  - MinIO, archived and source-only;
  - LocalStack, an account and a container for one service;
  - a fake S3 of our own in `tests/fakes/`, which would also hide the SigV4 and XML that boto3 really sends.
- **Local bucket for Seam 2:** wrangler 4.167.0, already T02's devDependency. `r2 object put --local
  --persist-to` seeds it, and `pages dev --persist-to` serves it with the binding `wrangler.toml` declares.
  Miniflare's storage format isn't written by hand.
- **Dump and restore:** `pg_dump` and `pg_restore` from Debian trixie's `postgresql-client-17` in a `backup`
  image target. Not used:
  - pgBackRest and WAL-G, built for point-in-time recovery with WAL archiving: a daemon or `archive_command`
    on the server, for a database that a nightly dump recovers within the HLD's terms;
  - `docker compose exec postgres pg_dump`, which matches the server's version exactly, but a job in a
    container can't call it, and the job must reach the alerts service.
- **Scheduling:** systemd timers, as the other background jobs (LLD section 1, "Scheduled jobs").

**The R2 adapter of the DataPublisher** (decision owned):

- `R2DataPublisher(client, bucket)` puts each file at `<hash>/<name>`, in the order `files` gives, then
  `manifest.json`, each with `ContentType="application/json"`. A failure raises, so `publish_active`'s
  `PublishError` path is unchanged.
  - The folder isn't checked before writing: rewriting identical bytes is harmless, and it saves a request.
  - The edge function sets `Cache-Control`, so no cache metadata is stored on the objects.
- **Settings** (`IngestSettings`):
  - `data_publisher: Literal["local", "r2"] = "local"`;
  - `r2_endpoint` and `data_bucket`;
  - `r2_data_writer_access_key_id` and `r2_data_writer_secret_access_key` (`SecretStr`).
  - With `r2`, all four are required.
  - In production, `local` is refused, and so is an `R2_ENDPOINT` that isn't `https`, so a production ingest
    can never publish to a folder nobody serves.
  - The ingest's `_main` builds the publisher from the settings.
- **The bucket layout** is the local adapter's, with `data/` stripped. So the URL `/data/<key>` is the key,
  and the dev proxy and the edge function serve the same paths.
- **Old folders are kept** (LLD "Published data"): a page that loaded the previous manifest can still fetch
  its files, and they take a few hundred kilobytes each.

**`/data/*` in the edge function** (consumed structure from T02):

- `functions/data/[[path]].js` becomes `export { data as onRequest } from "../../edge/data.js"`.
- `edge/data.js` follows the contract above:
  - The key is checked against the two patterns before any bucket call. This keeps traversal and probes from
    costing an R2 read.
  - `GET` uses `env.DATA.get(key, { onlyIf: request.headers })`: an object without a body means the
    precondition failed, which answers `304`. `HEAD` uses `env.DATA.head(key)`.
  - Headers come from `object.writeHttpMetadata`, `object.httpEtag` and the cache rule.
  - A thrown binding call, or no binding, answers `503`.
- **The manifest is `no-cache`, not `no-store`.** The browser revalidates it on every load. A `304` is cheaper
  than the body, and an activation still shows on the next load.
- **No edge Cache API for `/data/*`.** The hashed files are cached by the browser. A cold visitor costs three
  Function invocations and three R2 reads, far inside the Workers quota and R2's free operations (ADR 0019).
- **`wrangler.toml`:** `[[r2_buckets]]` with `binding = "DATA"` and `bucket_name = "zorzo-data"`, at the top
  level, so previews read the same public data.

**R2 in Terraform** (`infra/terraform/r2.tf`, consuming T02's layout):

- `cloudflare_r2_bucket.data` (`zorzo-data`) and `.backups` (`zorzo-backups`):
  - `location = "enam"`, near the VPS;
  - `storage_class = "Standard"`, since Infrequent Access bills a 30-day minimum;
  - `lifecycle { prevent_destroy = true }` on both.
- `cloudflare_r2_managed_domain` with `enabled = false` for each, so the "no public URL" of AC3 is code and
  not a dashboard default. No custom domain on either.
- `cloudflare_r2_bucket_lifecycle.backups` has two rules:
  - `expire-dumps`: prefix `pg/`, delete at `var.backup_retention_days * 86400`;
  - `abort-multipart`: prefix `""`, after one day.

  The data bucket keeps R2's default rule, since it has nothing to expire.
- `variables.tf` gains `backup_retention_days` (default 14, the owner of `BACKUP_RETENTION`). `outputs.tf` gains
  `data_bucket`, `backup_bucket` and `r2_endpoint`.
- `infra/AGENTS.md` adds Account "Workers R2 Storage Edit" to Terraform's token scopes, plus the two writer
  tokens below.

**Scoped tokens** (owner's step):

- Two R2 API tokens, each with Object Read & Write on one bucket only: `zorzo-data-writer` and
  `zorzo-backup-writer`. They are made in the dashboard and kept only in the VPS's `infra/.env`.
- If the form offers it, each token is limited to the VPS's address.
- R2 has no write-only token. The backup token's read is what the restore test uses.
- See the open question below.

**The backup job** (decision owned: how the restore test runs and where it records its result):

- **A new app, `apps/backup` (`rag_backup`).** It is a one-shot command, wired like `apps/evals`.
  - Its settings hold only the backup token, so the ingest container never holds it and the backup container
    never holds the data token.
  - It uses the core alerts service and Telegram adapter, which `backup_failed` and `restore_failed` need
    (LLD "6.10 Alerts").
  - The dashboard can't import the core (ADR 0015), so its commands can't send these alerts.
  - It gets an image target `backup`: the base image plus `postgresql-client-17`, as the non-root `app` user.
- **Commands:**
  - `python -m rag_backup dump`;
  - `python -m rag_backup restore-test`;
  - `python -m rag_backup restore --target-url URL [--key pg/<date>.dump]`, which restores into an empty
    database and refuses one with tables. It is the recovery path F05-T05's rebuild record uses.
- **Pieces:**
  - The rules are in `rag_core/services/backup.py`: the key for a date, choosing the latest key, the checks,
    and which alert and `log_events` row each outcome gets.
  - `pg_dump` and `pg_restore` run as subprocesses in `rag_core/adapters/pg_tools.py`. The connection goes
    through the `PG*` environment variables parsed from `DATABASE_URL`, never on the command line, so the
    password isn't in the process list.
  - Creating and dropping the scratch database goes through the Postgres adapter.
  - The bucket goes through `R2BackupStore` (port `BackupStore`).
- **The dump:**
  - `pg_dump -Fc --exclude-schema=langgraph`, checked with `pg_restore --list` before the upload;
  - one `PutObject` to `pg/<UTC date>.dump`;
  - the job refuses a `pg_dump` whose major version differs from `server_version_num`.
- **The restore test is the health check AC4 names,** as LLD section 7 now lists it:
  - the restore exits `0`;
  - the latest dump is at most `RESTORE_DUMP_MAX_AGE` old;
  - every live `public` table exists in the restored database;
  - there is one active corpus version with documents and chunks;
  - a nearest-neighbour search on one of its chunks' embeddings returns that chunk.

  The API's `/api/healthz` would only show that the database answers and the budget row reads, which the
  restore already shows. The search shows that the vectors and their index came back. The scratch database
  is dropped whatever the outcome.
- **Where results go:**
  - one `log_events` row per run (`backup_written`, `backup_failed`, `restore_passed`, `restore_failed`, with
    counts and never error text);
  - the journal;
  - the alert of its kind, which opens on a failure and closes on the next success.

  `log_events` keeps 14 days, but an open alert reminds every `ALERT_REPEAT_AFTER` until a pass closes it,
  so a failure isn't lost.
  - If the database is down, the alert can't be recorded or sent. The API's health check and UptimeRobot's
    `site_down` cover that case.
- **Schedules:**
  - `BACKUP_SCHEDULE` at 05:00 UTC, after retention (03:30), so rows retention deleted leave the backups
    sooner, and after the nightly eval;
  - `RESTORE_TEST_SCHEDULE` at 06:00 UTC on the 1st;
  - both `Persistent=true`.
- **Units:** `infra/systemd/zorzo-backup.{service,timer}` and `zorzo-restore-test.{service,timer}`, in the
  form of `zorzo-nightly-eval.service`:
  - the `COMPOSE_FILE` check and the wait for Postgres;
  - `docker compose run --rm --no-deps -T backup dump` (or `restore-test`);
  - `TimeoutStartSec` 30 min.

  T03's provisioning script installs them with the others.
- **No client-side encryption of the dumps.** The database holds no visitor personal data (HLD section 7),
  the bucket is private with a scoped token, and R2 encrypts at rest. A key of our own would add a secret
  that a rebuild needs and could lose. The admin's password hash is in the dump; that risk is accepted with
  a private bucket.
- **Compose:** `infra/compose.yaml` gains a `backup` service (target `backup`, profile `backup`, its env from
  `infra/.env`). The production compose is T03's. Whichever task merges second puts the `backup` service there
  and the ingest's `DATA_PUBLISHER=r2` and `R2_*` variables, named in LLD section 9.
- **CI:** `ci.yml` installs `postgresql-client-17` from the PostgreSQL apt repository (the runner's client is
  older), as it installs gitleaks. `apps/backup/AGENTS.md` names the same prerequisite for local runs. This
  makes the code PR high risk, which it already is through `infra/`.

**Out of scope here:** expiring old data folders, a Range request on `/data/*`, a heartbeat monitor for a timer
that never runs (the restore test's dump-age check is the backstop), and point-in-time recovery.

- **The owner makes the two writer tokens by hand as R2 API tokens** (owner's decision, 2026-12-08), not
  Terraform: creating them would give Terraform's own token the right to mint tokens with any account
  permission, and both secrets would sit in the state. A lost token is remade in a minute, as the state
  bucket's is (T02).

## Owner steps outside the repositories

In order. Each is recorded where its criterion says.

1. **Terraform token:** add Account "Workers R2 Storage Edit" to the token in `infra/terraform/.env`. The
   name is checked in the dashboard.
2. **Plan and apply:** `terraform plan -out=tfplan` with `r2.tf`. Read it, record the verdict in
   `terraform-plan.md`, then `apply tfplan`. Later, the clean plan (AC4).
3. **Writer tokens:** in R2 → Manage API tokens, make `zorzo-data-writer` (Object Read & Write, `zorzo-data`
   only) and `zorzo-backup-writer` (the same on `zorzo-backups`). Limit each to the VPS's address if the form
   allows. Put each Access Key ID and Secret Access Key in the VPS's `infra/.env`, with `R2_ENDPOINT`
   (Terraform output), `DATA_BUCKET` and `BACKUP_BUCKET`. They are never printed and never kept elsewhere.
4. **Access check:** on the VPS, run `infra/check_r2_access.py` with the env loaded, plus the anonymous and
   `r2.dev` checks, after the zorzo-site deploy carrying the binding (AC3).
5. **Units:** installed by T03's provisioning script, or by hand as their header says. After the first
   production activation, start `zorzo-backup.service` once, then `zorzo-restore-test.service`, and record
   both. List the bucket again after the second night (AC4).

## Files and interfaces

zorzo-api:

- `packages/core/pyproject.toml`: `boto3==1.44.12`.
- `packages/core/src/rag_core/adapters/r2.py` (new):
  - `s3_client(endpoint: str, access_key_id: str, secret_access_key: str) -> S3Client`;
  - `R2DataPublisher(client, bucket)`, implementing `DataPublisher`;
  - `R2BackupStore(client, bucket)`, with `put(key, path)`, `keys(prefix) -> list[str]` and `get(key, path)`.
- `packages/core/src/rag_core/adapters/pg_tools.py` (new): `PgTools(database_url)`, with:
  - `dump(path)`;
  - `check(path)`;
  - `restore(path, database_url)`;
  - `client_major()`.
- `packages/core/src/rag_core/ports/__init__.py`: `BackupStore` protocol.
- `packages/core/src/rag_core/services/backup.py` (new):
  - `dump_key(day)`, `latest(keys)`;
  - `run_backup(...)`, `run_restore_test(...)`, `restore(...)`;
  - `RESTORE_DUMP_MAX_AGE`.
- `packages/core/src/rag_core/telemetry.py`: the `boto3`, `botocore`, `s3transfer` and `urllib3` loggers at
  `warning`.
- `apps/ingest/src/rag_ingest/settings.py` and `__main__.py`: the publisher settings and the choice of
  publisher. `apps/ingest/AGENTS.md`: the R2 variables.
- `apps/backup/` (new):
  - `pyproject.toml`;
  - `src/rag_backup/__main__.py`, `settings.py` (`BackupSettings`, Telegram required in production);
  - `AGENTS.md`: prerequisites, commands, recovery, full verification.
- `pyproject.toml`:
  - the workspace member and dependency `rag-backup`, and `mypy_path`;
  - import-linter: `rag_backup` in `root_packages`, in the core's forbidden list and in the network contract,
    with `boto3` and `botocore` forbidden outside `rag_core.adapters`;
  - dev dependencies: `moto[s3]==5.2.6`, `flask==3.1.3`, `flask-cors==6.0.5`.
- `infra/Dockerfile`: target `backup`. `infra/compose.yaml`: service `backup`.
- `infra/systemd/zorzo-backup.service`, `.timer`, `zorzo-restore-test.service`, `.timer` (new).
- `infra/terraform/r2.tf` (new). `variables.tf` and `outputs.tf` as above.
- `infra/check_r2_access.py` (new): the two-token matrix over the three buckets. It prints allowed or denied
  per pair and never a key.
- `infra/AGENTS.md`: the token scopes and the access check.
- `.github/workflows/ci.yml`: `postgresql-client-17`.
- `tests/fakes/s3.py` (new): `S3Server`. It runs moto on a free `127.0.0.1` port, creates buckets, starts and
  reads the recording, and sets `MOTO_RECORDER_FILEPATH` under the test's temporary folder before moto is
  imported.
- `tests/ingest/test_r2_publish.py` (new, AC1).
- `tests/ingest/test_settings.py` (new):
  - "production refuses the local publisher";
  - "the R2 publisher needs its four settings";
  - "production refuses an http endpoint".
- `tests/backup/test_backup.py` (new; the command as a subprocess against a migrated test database and moto):
  - "a dump goes to the bucket under its date";
  - "a second dump the same day replaces it";
  - "the restore test restores the latest dump, passes and drops the scratch database";
  - "the restore test fails and opens restore_failed with no dump, a stale dump or a dump that won't restore";
  - "a failed upload opens backup_failed and the next dump closes it";
  - "restore refuses a database with tables".
- `tests/infra/test_systemd_units.py`: the two timers and services. `tests/infra/test_compose.py`: the
  `backup` service.
- This folder: `terraform-plan.md`, `r2-access.md`, `backups.md` (records).

The `infra/`, `.github/` and Dockerfile changes make the zorzo-api PR high risk, so the owner names it.

zorzo-site:

- `functions/data/[[path]].js`: points at `edge/data.js`.
- `edge/data.js` (new): `data(context) → Promise<Response>`.
- `wrangler.toml`: `[[r2_buckets]]`.
- `tests/edge/r2.mjs` (new): `seedBucket(persistDir, bucket, files)`, through `wrangler r2 object put --local`.
- `tests/edge/data.test.mjs` (new). `tests/e2e/edge-data.spec.ts` (new).
- `tests/edge/serve.mjs`: seeds `demo-data/` into a temporary folder and passes `--persist-to`.
- `docs/lld.md` "Edge function": the `/data/*` rules, pointing to zorzo-api's LLD for the contract.

## Existing tests that change

- **T02's `zorzo-site/tests/edge/routes.test.mjs`** (planned, not written yet): `/data/manifest.json` and
  `/data/<hash>/corpus.json` leave "the backend and data prefixes run the edge function and answer 503". The
  data route's answers are AC2's, which still checks the probe header.
- **`tests/test_architecture.py`:** unchanged count ("5 kept"); the contracts gain modules, not contracts.

## Data change

None.

## Documents updated

- `docs/lld.md`, section 1:
  - the code tree gains `apps/backup/` (planned);
  - the libraries table gains "R2 client" (boto3 and its checksum settings, moto for tests, the verdicts).
- `docs/lld.md`, section 2:
  - the Apps row names `apps/backup`;
  - the DataPublisher row takes the planned R2 adapter in place of the one-line rule: keys, order, the
    `DATA_PUBLISHER` choice, the refusal of `local` in production;
  - a new BackupStore port row.
- `docs/lld.md`, section 3:
  - "Security", edge access: `/data/*` is served on any host from the binding, and the bucket has no other
    reader;
  - "Logs": the boto3 family of loggers at `warning`.
- `docs/lld.md`, section 5 "Published data": a new "Serving `/data/*`" block (keys, methods, `404`, `405`,
  `503`, cache headers, `304`, old folders kept).
- `docs/lld.md`, section 7: the Backup and Restore test rows rewritten in place with their commands, checks,
  `log_events` rows and alerts (still planned).
- `docs/lld.md`, section 9:
  - values: `BACKUP_RETENTION`'s owner is `var.backup_retention_days`; new `BACKUP_SCHEDULE`,
    `RESTORE_TEST_SCHEDULE` and `RESTORE_DUMP_MAX_AGE`;
  - variables: `DATA_PUBLISHER`, `R2_ENDPOINT`, the writer tokens' variables named out, and the backup app
    added to `DATABASE_URL`, `LIMITS_FILE` and `TELEGRAM_*`.
- `docs/lld.md`, section 10, DataPublisher: the R2 adapter and the backup run against moto, and `/data/*` in
  zorzo-site's edge tests.
- `docs/hld.md`, section 5 "Architecture": the containers diagram and table gain the Backup job and the Backup
  bucket.
