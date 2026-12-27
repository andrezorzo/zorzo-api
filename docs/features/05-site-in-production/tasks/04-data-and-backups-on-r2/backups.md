# Backups (F05-T04, AC4)

## Units installed (owner step 5, 2026-12-27)

`sudo infra/provision.sh` installed and enabled the units; `systemctl list-timers 'zorzo-*'`:

| Timer | Next run |
| --- | --- |
| `zorzo-backup.timer` | daily 06:00 CET (05:00 UTC) |
| `zorzo-restore-test.timer` | the 1st of each month, 07:00 CET (06:00 UTC) |

## First run, started by hand

`sudo systemctl start zorzo-backup.service`, then `zorzo-restore-test.service`; both `Result=success`,
`ExecMainStatus=0`.

- `log_events` 3, 2026-12-27 01:05:29 UTC, `backup_written`: key `pg/2026-12-27.dump`, size 4454613 bytes
  (4.2 MiB). One dump per date: the key is the UTC date.
- `log_events` 4, 2026-12-27 01:05:43 UTC, `restore_passed`: the same key restored into the scratch database,
  with every table's rows counted (`chunks` 712, `documents` 96, `corpus_versions` 3, `eval_results` 1786, …), and
  the nearest-neighbour check passed. The scratch database `zorzo_restore_test` is gone afterwards.
- The site stayed up: `/api/healthz` → `200`.

## Retention

The lifecycle rule `expire-dumps` (prefix `pg/`, age 14 days, `backup_retention_days`) is in the applied plan
(`terraform-plan.md`). At about 4.2 MiB a dump, fourteen dumps are about 60 MiB, inside R2's free storage.

## Pending

- The bucket listed again after the second night: two keys, one per date.
- The clean plan after apply (`terraform-plan.md`).
