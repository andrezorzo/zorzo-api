# 40: Tests in parallel

**Status:** in progress

**What to build:** The full verification that closes a task runs in a few minutes instead of about 17, so a
task doesn't wait idle on its own checks. Today `uv run pytest -q` runs about 1900 tests on one core
(17 min on the owner's 12-core machine, 2026-12-11), and every task runs it at least once, again after each
fix. The tests already give each one its own database (`zorzo_test_<uuid>`, copied from a template the
session builds once) and use no fixed port, so they can be spread across workers. Added after the breakdown
(owner's decision, 2026-12-11).

**Decisions owned:**
- The runner: `pytest-xdist` or another, checked against the maintained libraries (`AGENTS.md`,
  "Dependencies").
- The number of workers locally and on CI, and how it is set (a fixed count, `auto`, or a variable), given
  Postgres's `max_connections` and that each worker builds its own templates and ingests the fixture corpus
  once.
- What happens to a test that can't run beside others: fixed, or marked to run alone.

**Decisions consumed from other tasks:**
- The test database fixtures (`tests/conftest.py`) as they stand.

**Blocked by:** none.

- [ ] **AC1** · The full verification's pytest step runs in parallel and takes at most a third of its serial
  time on the owner's machine, measured both ways and recorded in the task folder (measurement).
- [ ] **AC2** · Three parallel runs of the whole suite in a row pass with no test failing in one and passing in
  another (record of the runs).
- [ ] **AC3** · CI's pytest step runs in parallel, and its time before and after is recorded (CI run links).
- [ ] **AC4** · `apps/api/AGENTS.md` "Full verification" gives the parallel command, and the test databases a
  run leaves behind are none, as before (document; check after a run).
