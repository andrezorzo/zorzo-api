# 41: Site CI in parallel jobs

**Status:** in progress

**What to build:** A zorzo-site pull request gets its CI verdict in a few minutes instead of about 9.5, so a
task doesn't wait idle on it. In the run of zorzo-site main after #32 (2026-12-11), the one `browser-tests` job
spent 367 s in `npx playwright test` and 136 s in `npm run test:build`, one after the other; installing
Chromium took 25 s and everything else about 25 s. A ready Playwright image would save at most those 25 s, so
the gain is in running the suites side by side: the Playwright tests split into shards across jobs, and the
build tests in a job of their own. Added after the breakdown (owner's decision, 2026-12-11).

**Decisions owned:**
- The number of Playwright shards and of workers per shard, given that the 3D scene renders through software
  WebGL (swiftshader) on the runner.
- How the jobs are split (build tests, edge tests, the real build, the shards) and what each one builds, since
  no two Astro builds can share one checkout's `.astro/` (zorzo-site `AGENTS.md`, "Commands").
- The check branch protection requires: the workflow keeps a job named `browser-tests` (an aggregate that
  passes only when every job passes), or the protection rule changes with it.
- How a failed shard's Playwright traces are uploaded (one artifact per shard).

**Decisions consumed from other tasks:**
- The site's test commands as they stand (zorzo-site `AGENTS.md`, "Commands").

**Blocked by:** none.

- [ ] **AC1** · A zorzo-site pull request's CI runs the real build, the build tests, the edge tests and every
  Playwright test, none skipped, and its time from start to verdict is at most half of today's 9.5 minutes,
  measured on three runs (CI run links).
- [ ] **AC2** · A failing test in any job fails the workflow's `browser-tests` check, the one the merge decision
  reads (zorzo-site's `main` has no branch protection; owner's decision, 2026-12-11), shown once with a
  deliberately failing test on a throwaway branch (CI run link).
- [ ] **AC3** · A failing Playwright shard uploads its traces (CI run link, from the run of AC2).
- [ ] **AC4** · The workflow's comments say how the jobs are split and why, and zorzo-site `AGENTS.md` still
  gives the local commands (document).
