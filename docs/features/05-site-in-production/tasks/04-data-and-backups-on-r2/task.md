# 04: Data and backups on R2

**Status:** in progress

**What to build:** The brain on the published site lights the chunks of the corpus version the agent answers from, read from R2 through the edge function, and the database is backed up every night to its own R2 bucket, with a restore tested every month (spec "Data and backups on R2").

**Decisions owned:**
- The R2 adapter of the DataPublisher and its settings.
- How the monthly restore test runs and where it records its result.

**Decisions consumed from other tasks:**
- The edge function's structure and the Terraform's layout (02).

**Blocked by:** 02 Edge on Cloudflare with the static site.

- [ ] **AC1** · An ingest with the R2 adapter writes `data/<hash>/` and then the manifest, in that order (tested against a local S3-compatible server).
- [ ] **AC2** · The edge function serves `/data/*` from the data bucket: the manifest with no cache, the hashed files as immutable (tested in the local Pages runtime with a local bucket).
- [ ] **AC3** · The ingest and backup tokens can each write only their own bucket; the data bucket is read only by the edge function (recorded in this task folder).
- [ ] **AC4** · The nightly backup writes one dump per date to the backup bucket, whose lifecycle expires dumps after `BACKUP_RETENTION`; a restore of the latest dump into a scratch database passes the health check (recorded in this task folder).
- [ ] **AC5** · zorzo-api LLD "Components and dependencies" (DataPublisher) and "Background processes" (backup) match what was built.
