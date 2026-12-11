# Plan for F02-T40: Tests in parallel

Task: [task.md](task.md) · Spec: [spec.md](../../spec.md) · PRD: [prd.md](../../prd.md)

Added after the breakdown (owner's decision, 2026-12-11). The F02 spec predates it, so the task's "Decisions
owned" are what this plan executes. Blocked by nothing. High tier: the diff touches `.github/workflows/ci.yml`
and `apps/api/AGENTS.md`.

The suite runs under pytest-xdist: `-n auto` in the full verification and in CI's Tests step, with the
scheduling options (`--dist worksteal --maxprocesses 8`) in `addopts`. The test fixtures already isolate every
test in its own database, and the audit below found nothing that two workers share except the Postgres
server, so no test and no fixture changes.

**What the suite does today** (checked on `5128065`, pytest 9.2.0, pytest-asyncio 1.5.0, huggingface_hub
1.33.0, with pytest-xdist 3.8.0 and execnet 2.1.2 overlaid by `uv run --with`, 2026-12-11):

- 1,908 tests run by default (5 `network` tests deselected by `addopts`). The sum of every test's setup, call
  and teardown is 1,046 s (17.4 min), the owner's serial 17 min. The evals tests are 471 s of it (`test_harness.py`
  alone 356 s, about 12 s a test, each running the eval command as a subprocess), the API tests 289 s, the
  dashboard 161 s, ingest 69 s, core 54 s.
- `tests/conftest.py` keeps the session's templates in module globals (`_template`, `_corpus_template`,
  `_corpus_data`), built on first use under random names (`zorzo_tmpl_<uuid>`, `zorzo_test_<uuid>`), and drops
  them in `pytest_sessionfinish`. Under xdist each worker is its own process: it builds its own two templates
  (about 2.6 s, the first DB test's setup) and drops them in its own `pytest_sessionfinish`. The controller runs
  that hook too, with both globals `None`, so it does nothing. Session- and module-scoped fixtures
  (`database_url`, `corpus_database`, evals' `stage_domain`, `harness`, `ingested`, the dashboard modules'
  scenes) are built once per worker that runs one of their tests: a cost, not a sharing.
- CI's Tests step took 20 min 05 s and 21 min 57 s on the last two main runs
  ([48718560882](https://github.com/andrezorzo/zorzo-api/actions/runs/48718560882),
  [48763903407](https://github.com/andrezorzo/zorzo-api/actions/runs/48763903407)). The repository is
  public, so `ubuntu-latest` has 4 vCPUs.

**Parallel-safety audit** (every item checked in the code; none needs a fix or a "runs alone" mark):

| What | Where | Verdict |
| --- | --- | --- |
| Module globals | `tests/conftest.py` templates; `tests/fakes/server.py` `_RUNNING`; LiteLLM's callback lists; Django's settings (`bind_dashboard`); `sys.path` and `sys.modules` edits of the domain fixtures | Per process: a worker has its own copy. No change |
| Fixed ports | Fake servers bind port 0 (`FakeServer`, the SIGTERM test's `socket.create_server`); `127.0.0.1:9` and `localhost:1` are addresses nothing listens on, by design; `127.0.0.1:8002`, `localhost:11434` are strings in config assertions | Nothing binds a fixed port. No change |
| Files at fixed paths | Every write goes to `tmp_path`, `tmp_path_factory` (a base per worker under xdist) or `tempfile.mkdtemp`. The rerank model's cache `~/.cache/rag-rerank` is shared, but `huggingface_hub` 1.33.0 takes a `WeakFileLock` per file (`file_download.py`), so two first downloads wait on each other. `lint-imports --no-cache` writes no cache. `git status` was unchanged after every run below, and `var/` never appeared | No change |
| Environment | `monkeypatch`, or a copy of `os.environ` passed to a subprocess; no test writes `os.environ` directly | Per process. No change |
| Global Postgres state | No test reads `pg_database`, `pg_stat_activity`, roles or server settings, or takes an advisory lock. `CREATE DATABASE … TEMPLATE` needs its template free of other sessions, and each worker's templates are its own | No change |
| Subprocesses | `manage.py migrate`, `rag_ingest`, `rag_evals`, the dashboard's commands, `lint-imports`, `docker compose config` | Each gets its own database URL and folders. No change |
| Wall-clock bounds | 13 asserts on elapsed time: `test_gate.py:242` (< 5 s), `test_startup.py:384`, `test_trace.py:429`, `test_background.py:39`, `test_redact.py:378`, `test_guard.py:347`, `test_gateway.py:148, 232, 547, 691`, `ingest/test_gate.py:201, 291, 301`, plus `test_harness.py:1365` (within `REQUEST_DEADLINE_MS`) | The one real risk: CPU contention lengthens them. All passed in the six parallel runs below, up to 12 workers. Watched in AC2 (decision 4) |
| Interrupted run | Ctrl-C to the run's process group at `-n 4`, about 100 tests in | Every worker ran its `pytest_sessionfinish`: no database left behind. A worker killed outright (OOM) would leak its templates, as a killed serial run does today |

**Measurements** (this machine: i5-12450H, 8 cores and 12 threads, 22 GB; the local compose Postgres; other
sessions were active, so the times are indicative, and AC1 measures again on a quiet machine):

| Run | Workers and mode | Wall time | Speed-up over the sum of durations | CPU | Peak connections to test databases |
| --- | --- | --- | --- | --- | --- |
| Whole suite (1,907 passed, 1 skipped) | 4, `load` | 7 min 15 s | 2.4× | 231% | 16 |
| `tests/api` (266, 289 s) | 4, `load` | 1 min 24 s | 3.4× | 308% | 21 |
| `tests/api` | 8, `load` | 1 min 03 s | 4.6× | 549% | 36 |
| `tests/api` | 12, `load` | 0 min 59 s | 4.9× | 766% | 57 |
| `tests/evals` (389, 471 s) | 8, `load` | 2 min 10 s | 3.6× | 444% | 11 |
| `tests/evals` | 8, `worksteal` | 1 min 32 s | 5.1× | 652% | 9 |

Every run left no new test database and no change in the repository. The largest single process reached
1.15 GB in the whole-suite run (0.3 to 0.5 GB in the subsets). One `RuntimeWarning` (a LiteLLM coroutine never
awaited, at garbage collection) showed once at 12 workers in `test_startup.py`: a warning, not a failure.

**Expected speed-up:** 8 workers with `worksteal` gave 4.6× to 5.1× on the two largest folders, so the whole
suite should take about 3.5 to 4.5 min locally (17 min ÷ 5, plus each worker's start and templates), inside
AC1's third (5 min 40 s). On CI, `-n auto` gives 4 workers on 4 vCPUs: the local 4-worker run gave 2.4× with
`load`, and `worksteal` gains on the long evals tests, so about 7 to 9 min instead of 20 to 22.

**Postgres connection budget:** about 5 connections per worker at peak (measured 21, 36 and 57 at 4, 8 and 12
workers on the API tests, the heaviest; the app under test holds an SQLAlchemy pool and the checkpointer's pool,
plus the test's own `psycopg` connections and the subprocesses'). `max_connections` is the image's default 100,
both locally (`infra/compose.yaml` sets none) and in CI's service; `superuser_reserved_connections` is 3, and
`zorzo` is the image's superuser. At 8 workers that is about 40 locally, leaving room for the compose API and
dashboard and another session's serial run (about 5); at 4 workers on CI, about 20. The cap of 8 also keeps
memory inside what the owner's machine has free (decision 2).

## Criteria

### AC1

**Mark:** document (a measurement record), human review

**Scenario:** Given the owner's machine with no other test run and no other heavy process, and one commit with
the task's change, when the full verification's pytest step runs serially (`uv run pytest -n 0 -q`) and then in
parallel (`uv run pytest -n auto -q`), each under `/usr/bin/time -v`, then the parallel wall time is at most a
third of the serial one. The reviewer opens `measurements.md` in the task folder and finds both wall times, the
commit, the date, the worker count, the machine's load average before each run, the peak connections
(sampled from `pg_stat_activity`) and the peak memory in use (sampled from `free`).

### AC2

**Mark:** document (a run record), human review

**Scenario:** Given the same commit, when `uv run pytest -n auto -q` runs three times in a row on the owner's
machine, then all three pass with the same passed, skipped and deselected counts, and `measurements.md` holds
each run's summary line and wall time. A test that fails in one and passes in another is fixed under decision 4
and the three runs start over.

### AC3

**Mark:** document (CI run links), human review

**Scenario:** Given the task's PR, when CI runs on it and on the merge to main, then the Tests step's command
is `uv run pytest -n auto -q`, its log shows xdist bringing up its workers (`bringing up nodes...`), and
`measurements.md` links the two serial main runs above and the
parallel ones, with the Tests step's time of each.

### AC4

**Mark:** document, then a check after a run

**Scenario:** The reviewer opens `apps/api/AGENTS.md` "Full verification" and finds `uv run pytest -n auto -q`
in place of `uv run pytest -q`, the `network` step unchanged, and a line saying that the other pytest commands
of the `AGENTS.md` files run serially and that `-n 0` turns a run serial (and `--pdb` with `-n auto` does it on
its own). After AC2's runs, `measurements.md` holds the list of `zorzo_t%` databases before and after, and
they are equal: the local server already holds databases leaked by interrupted runs before this task (ten on
2026-12-11), so the check compares, it doesn't count.

## Contract

The contract doesn't change.

## Contract verification

None: no route, event or table.

## Decisions

1. **Library: pytest-xdist 3.8.0, exact pin in the dev group.** Checked on PyPI and in the installed code
   (2026-12-11):
   - **pytest-xdist** (pytest-dev): processes over execnet, `-n auto`, `--dist load`, `loadscope`, `loadfile`,
     `loadgroup`, `worksteal`, `--maxprocesses`. It sets `PYTEST_XDIST_WORKER` and the `worker_id` fixture per
     worker, runs `pytest_sessionfinish` in each worker and in the controller (`remote.py`, `dsession.py`),
     passes `addopts` (and so `-m 'not network'`) to the workers, and turns `-n auto` serial under `--pdb`
     (`plugin.py`, `pytest_cmdline_main`). Chosen. 3.9.0 came out on 2026-12-08, three days ago, so the pin is
     3.8.0 (2025-06-30), the last release two weeks old; its execnet is 2.1.2 (2025-11-12). Nothing 3.9.0 fixes
     touches `worksteal` (its fixes are `loadgroup`, `loadscope` and `loadfile` with crashed workers, and
     Python 3.14 and 3.15). It ran the whole suite on pytest 9.2.0 with no error. A later reviewed PR can move
     the pin.
   - **pytest-run-parallel** 0.10.0: runs each test in several threads of one process, to find thread-safety
     bugs. Threads would share the templates' globals, Django's settings and LiteLLM's lists. Discarded.
   - **pytest-parallel** 0.1.1: no release since 2021. Discarded.
   - **pytest-split** 0.11.0: splits the suite by stored durations across CI jobs. It needs a durations file
     kept up to date and one Postgres service per job, and does nothing locally, where the waiting is.
     Discarded.
   - **A runner of our own** (one pytest per folder, in the background): an uneven split (the evals tests are
     45% of the time) and the reporting xdist already merges. Discarded.
   - **psutil** (xdist's `psutil` extra): with it, `-n auto` counts physical cores (8 here); without it, the CPUs
     the process may use (`sched_getaffinity`: 12 here, 4 on CI). Not added: the count is capped by decision 2
     anyway.
2. **Worker count: `-n auto` with `--maxprocesses 8`.** `auto` follows the machine: 4 on CI, 12 capped to 8 on
   the owner's. Going from 8 to 12 workers gained 6% on the API tests (63 s to 59 s, CPU already at 549%), and
   costs half again the connections (about 60 of 100) and the memory (one process reached 1.15 GB; about 9 GB
   was available on the owner's machine after the runs). `PYTEST_XDIST_AUTO_NUM_WORKERS` lowers it for one run
   without an edit.
3. **`--dist worksteal`.** With `load`, the evals tests took 2 min 10 s at 8 workers; with `worksteal`, 1 min 32 s.
   `load` hands each worker a block of tests up front, and a block of the 12 s harness tests leaves the others
   idle at the end; `worksteal` moves them. `loadscope` and `loadfile` would keep `test_harness.py` (356 s) on one
   worker, which alone exceeds AC1's target at 8 workers.
4. **A test that can't run beside others is fixed, not set aside.** None failed in the runs above. If one fails
   in AC2's runs, it is fixed in this task: a wall-clock bound is widened to the slowest a loaded run gives, with
   a comment saying what it still proves (each bound tests a timeout an order of magnitude below the deadline it
   guards, so there is room). If a test can't be fixed that way, the fallback is a `serial` marker,
   `-m 'not network and not serial'` in the parallel step and a second `uv run pytest -m serial -q`; that
   fallback adds a command to the full verification and CI, so it is an owner call when it comes up.
5. **No fixture changes.** The fixtures already give each worker its own templates and drop them at its end
   (the audit above), as the task's "Decisions consumed" expects. Only the conftest's module docstring changes:
   the migrations run once per test process (each xdist worker is one), not once per session.
6. **The scheduling options in `addopts`, the worker count in the two commands.** Without `-n`, `--dist` and
   `--maxprocesses` do nothing (checked: a run with them and no `-n` is serial), so `addopts` can own them
   for every run, and the commands only add `-n auto`. The per-app test commands in the `AGENTS.md` files stay
   serial, since a run of one file would otherwise start eight workers that each import the app.
7. **CI's Postgres service and the local compose keep their settings.** About 20 connections at 4 workers and
   about 40 at 8 fit the default `max_connections` (100); no `-c max_connections` is added.
- **Decided by the owner (2026-12-11):** decision 2's cap of 8 (not `-n auto` uncapped), decision 6's split
  (`-n auto` only in the full verification and CI, not in `addopts`), and the LLD changes under "Documents
  updated", as proposed.

## Files and interfaces

- `pyproject.toml`: `"pytest-xdist==3.8.0"` in `[dependency-groups] dev`, with a comment that 3.9.0 was too new
  on 2026-12-11; `addopts = "-m 'not network' --dist worksteal --maxprocesses 8"`, with a comment giving the
  connection budget (about 5 a worker) and why `worksteal`.
- `uv.lock`: pytest-xdist 3.8.0 and execnet 2.1.2, by `uv lock`.
- `.github/workflows/ci.yml`: the Tests step runs `uv run pytest -n auto -q`. The Postgres service is unchanged.
- `apps/api/AGENTS.md`, "Full verification": `uv run pytest -n auto -q` in the sequence; one sentence on `-n 0`,
  `--pdb` and the serial per-app commands (AC4).
- `tests/conftest.py`: the module docstring only (decision 5).
- `docs/features/02-transparency/tasks/40-tests-in-parallel/measurements.md` (new, a record): AC1 to AC4.
- No other test file, unless AC2 finds a test to fix (decision 4).

## Existing tests that change

None planned. A test whose wall-clock bound fails under load in AC2 gets its bound widened (decision 4), and
the PR lists it.

## Data change

None.

## Documents updated

Approved by the owner (2026-12-11) and written in the plan commit through the `lld` skill's update mode.

- `docs/lld.md`, header: date 2026-12-11 (already that date).
- `docs/lld.md`, "1. Code structure", the stack table's **Tests** row: "pytest + pytest-asyncio + pytest-xdist
  (pinned); fake OpenRouter server", and in its reason: "The full verification and CI spread the tests over
  workers (`-n auto`, at most 8, `worksteal`): each worker builds its own templates, so nothing but the
  Postgres server is shared, at about 5 connections a worker. Discarded: pytest-run-parallel (threads in one
  process, which share the fixtures' globals), pytest-parallel (unmaintained), pytest-split (CI-only sharding
  by stored durations)".
- `docs/lld.md`, "10. Development environment", the **Tests** bullet: "a separate test database per session"
  becomes "each test process (one per xdist worker) builds its own migrated template and fixture-corpus
  template, and each test database is a copy of one, under a random name".
- `docs/hld.md`: no change. "A pull request on `zorzo-api` runs lint, type checks and the tests, against
  fakes" stays true.
- `apps/api/AGENTS.md` changes in the task's PR (AC4), not in the plan commit: it is the command's owner.

## Overlaps with sibling tasks

- **F02-T34 and F02-T36** (in implementation) add tests and share the local Postgres. AC2's runs are on a
  commit rebased on the main that holds them, so their tests run in parallel too. AC1's timing waits for a
  moment when no other session runs a suite.
- Any later task's full verification uses the new command once this merges; a task branched before it runs the
  old serial one, which still works.
