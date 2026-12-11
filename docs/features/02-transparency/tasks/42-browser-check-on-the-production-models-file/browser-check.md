# F02-T42 browser check runs (AC3)

At the branch's final commit `9fa18f3` (2026-12-11), each on a fresh database migrated and seeded as in F02-T11's
`manual-check.md`, "Setup", and `node check.mjs <base-url> <trace id> --expected <file>`:

| Models file (seed and dashboard) | Database | Result |
| --- | --- | --- |
| `config/models.yaml` | `zorzo_t42_check` | **57 PASS, 0 FAIL** (plus the MANUAL item, real-finger touch), exit 0 |
| `config/models.local.yaml` | `zorzo_t42_local_check` | **57 PASS, 0 FAIL** (plus the MANUAL item, real-finger touch), exit 0 |

Before the fix, the first setup gave 52 PASS, 5 FAIL ([findings.md](findings.md)). The check keeps
`config/models.local.yaml` as its one standing setup (plan, decision 5).
