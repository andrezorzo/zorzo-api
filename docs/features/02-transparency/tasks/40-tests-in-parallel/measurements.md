# Measurements for F02-T40: Tests in parallel

Commit `bea70bb` (the task's change), 2026-12-11, on the owner's machine: i5-12450H, 8 cores and 12 threads,
22 GB, the local compose Postgres (`max_connections` 100). No other test run and no other heavy process during
the runs. Environment: `APP_ENV=local`, `DATABASE_URL` set.

Each run went under `/usr/bin/time -v`, one after the other. A sampler read `pg_stat_activity` (client backends)
and `free -m` once a second during each run. "Test-database connections" counts the backends on `zorzo_t%`
databases; "all" counts every client backend on the server.

## AC1: serial against parallel

| Run | Command | Workers | Load average before (1, 5, 15 min) | Wall time | CPU | Peak connections (test databases / all) | Memory in use before → peak | Largest process |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Serial | `uv run pytest -n 0 -q` | 1 | 0.60, 1.59, 2.81 | 15 min 56 s | 96% | 15 / 16 | 14.0 GB → 17.1 GB | 1.38 GB |
| Parallel | `uv run pytest -n auto -q` | 8 (`auto` gives 12, capped by `--maxprocesses 8`) | as AC2's run 1 | as AC2's run 1 | as AC2's run 1 | as AC2's run 1 | as AC2's run 1 | 1.17 GB |

The parallel run takes 18% of the serial time (a 5.4× speed-up); AC1's bound is a third, 5 min 19 s.
The worker count was read from a verbose run of the same command (`created: 8/8 workers`); `-q` hides it.

## AC2: three parallel runs in a row

| Run | Load average before (1, 5, 15 min) | Summary line | Wall time | CPU | Peak connections (test databases / all) | Memory in use before → peak |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | 2.53, 1.72, 2.03 | `1917 passed, 1 skipped in 172.91s (0:02:52)` | 2 min 56 s | 656% | 25 / 26 | 14.3 GB → 20.5 GB |
| 2 | 9.66, 5.64, 3.50 | `1917 passed, 1 skipped in 176.05s (0:02:56)` | 2 min 59 s | 649% | 26 / 27 | 14.4 GB → 20.8 GB |
| 3 | 8.43, 7.33, 4.56 | `1917 passed, 1 skipped in 174.58s (0:02:54)` | 2 min 58 s | 653% | 23 / 24 | 14.8 GB → 21.0 GB |

All three passed with the same counts, and no test failed in any run, so decision 4 had nothing to fix. The
higher load average before runs 2 and 3 is the previous run's, still decaying: they started right after it.

The serial summary reads `1917 passed, 1 skipped, 5 deselected`; under xdist the summary leaves out the
deselected count, since the workers deselect, not the controller. The 5 `network` tests stay deselected:
`addopts` (and so `-m 'not network'`) reaches every worker, and the totals match the serial run's 1,918 tests.

## AC3: CI before and after

Serial, the Tests step on the last two main runs before this task:

- [48718560882](https://github.com/andrezorzo/zorzo-api/actions/runs/48718560882): 20 min 05 s.
- [48763903407](https://github.com/andrezorzo/zorzo-api/actions/runs/48763903407): 21 min 57 s.

Parallel (`uv run pytest -n auto -q`, 4 workers on `ubuntu-latest`), the PR's run:

- [48795619330](https://github.com/andrezorzo/zorzo-api/actions/runs/48795619330): 6 min 28 s (the whole `check`
  job: 7 min 18 s), about a third of the serial runs.

## AC4: test databases left behind

The `zorzo_t%` databases on the local server, listed before the serial run and after each of the four runs.
The ten are leaks from interrupted runs before this task; every list after a run equals the list before it:

```text
zorzo_test_609f09225d42
zorzo_test_e82776858475
zorzo_tmpl_0d3631770365
zorzo_tmpl_292ce48a8426
zorzo_tmpl_4755d8104719
zorzo_tmpl_552775650091
zorzo_tmpl_56ff3fb2ad2f
zorzo_tmpl_bf203403cfe8
zorzo_tmpl_c673e4ed0c15
zorzo_tmpl_ebb9e8157f68
```

`git status` was clean after every run.
