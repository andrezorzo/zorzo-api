# 39: Least-privilege database roles and locked backups

**Status:** to do

**What to build:** Every service connects to Postgres as `zorzo`, the image's `POSTGRES_USER` and a superuser, so a
flaw in any of them, or a dump planted in the backup bucket and run by the restore test, can reach the Postgres
container beyond the database (`COPY … FROM PROGRAM`). And the backup writer token can delete or overwrite every
dump, since the backup bucket has only a lifecycle rule. Both were accepted as risk in F05-T04 (its
`residual-risk.md`, owner's decision of 2026-12-26) for this task to close: each service gets a role with only what
it needs, and the backup bucket keeps each dump for `BACKUP_RETENTION` whatever the token asks.

**Decisions owned:**
- The roles and their grants: the API, the ingest, the dump (read only), the restore test (`CREATEDB`, no
  superuser), the migrations, and who owns the schema.
- How the roles are created and their passwords reach each service (migration, init script, env file).
- The R2 bucket lock rule on `zorzo-backups` and how it fits the lifecycle rule.

**Decisions consumed from other tasks:**
- The production compose and the env file (03), the backup job and its buckets (04).

**Blocked by:** 03 Backend live behind the Tunnel; 04 Data and backups on R2.

- [ ] **AC1** · No service connects as a superuser; each role is refused what it doesn't need (tested against the
  test database: the API can't create a table, the dump role can't write, the restore-test role can't run
  `COPY … FROM PROGRAM`).
- [ ] **AC2** · A dump whose archive runs `COPY … FROM PROGRAM` fails the restore test without running the program
  (tested).
- [ ] **AC3** · A delete or overwrite of a dump younger than `BACKUP_RETENTION` with the backup writer token is
  refused by R2 (recorded in this task folder).
- [ ] **AC4** · zorzo-api LLD "Security" and "Background processes" record the roles and the lock.
