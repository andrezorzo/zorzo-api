# Plan for F02-T41: Site CI in parallel jobs

Task: [task.md](task.md) · Spec: [spec.md](../../spec.md) · PRD: [prd.md](../../prd.md)

Added after the breakdown (owner's decision, 2026-12-11). The F02 spec predates it, so the task's "Decisions
owned" are what this plan executes. Blocked by nothing. The code lands in zorzo-site. **High tier:** the diff
touches `.github/workflows/ci.yml` and `AGENTS.md`, so the owner reads it and authorizes the PR by name.

zorzo-site's one CI job, `browser-tests`, becomes three kinds of job that run side by side: `build-tests` (the
real build, the build tests and the edge tests, one after the other in its own checkout), `playwright` (four
shards of the Playwright tests, a matrix) and `browser-tests`, an aggregate that passes only when every other
job passed. No test, no Playwright setting and no npm script changes.

**What CI does today** (zorzo-site `main` at `cafc12d`, `.github/workflows/ci.yml`; read 2026-12-11):

- One job on `ubuntu-latest` (4 vCPUs: the repository is public) runs, in order: `npm ci`, `npm run fetch-api`,
  `npm run build`, `npm run test:build`, `npm run build:test`, `npm run test:edge`,
  `npx playwright install --with-deps chromium`, `npx playwright test`, and on failure uploads `test-results/` as
  `playwright-traces`. `playwright.config.ts`'s first web server runs `npm run build:test` again before serving
  `dist-test/`.
- The last five runs on `main` (from the run's start to the job's end, and the four slow steps):

  | Run | Whole run | `npm ci` | `test:build` | `playwright install` | `playwright test` |
  | --- | --- | --- | --- | --- | --- |
  | [48785729012](https://github.com/andrezorzo/zorzo-site/actions/runs/48785729012) | 592 s | 11 s | 133 s | 75 s | 354 s |
  | [48761614183](https://github.com/andrezorzo/zorzo-site/actions/runs/48761614183) | 561 s | 12 s | 136 s | 25 s | 367 s |
  | [48761597158](https://github.com/andrezorzo/zorzo-site/actions/runs/48761597158) | 548 s | 12 s | 132 s | 22 s | 362 s |
  | [48695461864](https://github.com/andrezorzo/zorzo-site/actions/runs/48695461864) | 495 s | 10 s | 125 s | 16 s | 324 s |
  | [48641627233](https://github.com/andrezorzo/zorzo-site/actions/runs/48641627233) | 645 s | 12 s | 165 s | 41 s | 407 s |

  Every other step takes 1 to 5 s (`npm run build` 3 s, `build:test` 2 s, `test:edge` 3 s). AC1's target is half
  of 9.5 min: **285 s** (4 min 45 s).
- The Playwright run: "Running 154 tests using 2 workers" (Playwright's default, half the runner's 4 vCPUs),
  `retries: 1` on CI, the `github` reporter, `trace: "retain-on-failure"`. No spec sets a parallel or serial mode
  and none has a `beforeAll`, so without `fullyParallel` each file is one group.
- The build tests run one file at a time (`--test-concurrency=1`), since every `astro build` and `astro sync`
  rewrites the project's shared `.astro/` (zorzo-site `AGENTS.md`, "Commands"; `tests/build/helpers.mjs`).
- **Branch protection:** zorzo-site's `main` has none. `gh api repos/andrezorzo/zorzo-site/branches/main/protection`
  answers 404 "Branch not protected", `.../rulesets` is `[]` and `.../rules/branches/main` is `[]` (2026-12-11).
  No check is required today; the job's comment ("branch protection may require it") is a precaution. AC2 was
  reworded for it (decision below).

**How Playwright splits a run** (checked in the installed `playwright` 1.64.1, `lib/runner/index.js`,
`createTestGroups` and `filterForShard`): without `fullyParallel`, a file's tests form one group; `--shard=i/N`
sizes each shard by test count and gives it the groups whose first test falls in its range. `--list --shard`
on `cafc12d` (no browser started):

- 3 shards: 59, 54, 41 tests (with `--fully-parallel`: 52, 51, 51).
- 4 shards: 41, 42, 39, 32 tests (with `--fully-parallel`: 39, 39, 38, 38).

**Estimate, to be measured in the PR's CI (AC1).** A local timing run was stopped (the machine ran short of memory
with other sessions' runs), so the figures below scale the CI runs above by test count, at 2 workers per shard:

- A shard of 42 tests: 324 to 407 s × 42/154 = 88 to 111 s of tests, plus setup (checkout and Node 5 s, `npm ci`
  12 s, `fetch-api` 1 s, the browser install 16 to 75 s, the web servers' build and start about 10 s): **about
  2 to 3.5 min**.
- `build-tests`: 5 + 12 + 1 + 3 s, `test:build` 125 to 165 s, `build:test` and `test:edge` 5 s: **about 2.5 to
  3.2 min**, now the longest job.
- The aggregate starts when the last job ends and takes about 5 s. The run: **about 3 to 3.5 min**, inside 285 s
  with a minute to spare even when the install takes 75 s.

## Criteria

### AC1

**Mark:** document (a measurement record), human review

**Scenario:** Given the task's PR at its final commit, when its CI runs three times (the push, then two
`gh run rerun`), then every job passes in each, and `measurements.md` in the task folder holds, for each run, its
link, the time from the run's `run_started_at` to the `browser-tests` job's `completed_at` (at most 285 s), each
job's duration, each shard's summary line (passed, flaky, skipped), and the build and edge tests' counts. The
reviewer finds the shards' passed and flaky tests adding up to the total of `npx playwright test --list` at that
commit with none skipped, the build and edge tests' counts equal to a run of the old job on `main`, and the
`npm run build` step present and passing.

### AC2

**Mark:** document (CI run links), human review

**Scenario:** Given a throwaway draft PR in zorzo-site, closed unmerged afterwards, when one commit adds a
Playwright test that always fails (`expect(1).toBe(2)` in a new spec), then its run shows that one shard failed,
the other shards and `build-tests` passed, and `browser-tests` failed; and when a second commit replaces it with
a build test that always fails (a `node:test` case in `tests/build/`), then `build-tests` failed, every shard
passed, and `browser-tests` failed. `measurements.md` links both runs.

### AC3

**Mark:** document (CI run link), human review

**Scenario:** Given AC2's first run, when the reviewer opens its artifacts, then the failed shard uploaded
`playwright-traces-<shard>` holding the failing test's `trace.zip` (two attempts, with `retries: 1`), and the
passing shards uploaded none. `measurements.md` names the artifact.

### AC4

**Mark:** document

**Scenario:** The reviewer opens zorzo-site's `.github/workflows/ci.yml` and finds, above the jobs, a comment
saying which job runs what, why the real build, the build tests and the edge tests share one job (the shared
`.astro/`), why four shards of 2 workers (decision 2), and that `browser-tests` only aggregates (decision 4). In
zorzo-site's `AGENTS.md`, "Commands", the local commands are unchanged, and the "Browser tests" row adds how to
run one CI shard locally (`npx playwright test --shard=2/4`).

## Contract

The contract doesn't change.

## Contract verification

None: no route, event or table.

## Decisions

1. **Library first: Playwright's own `--shard` over a GitHub Actions matrix; the install stays a plain
   `npx playwright install`, with `--only-shell`.** The options for the browser setup, checked 2026-12-11:
   - **The official image** `mcr.microsoft.com/playwright:v1.64.1-noble` (it exists, matching `@playwright/test`
     1.64.1, released 2026-10-14; the docs say to pin the image to the package's version). Its amd64 layers are
     944 MB compressed, since it bakes in Chromium, Firefox and WebKit (`utils/docker/Dockerfile.noble` at
     `v1.64.1`), so each of five jobs would pull about 1 GB to save an install that took 16 to 75 s; the
     Dockerfile installs Node 24, `git`, `openssh-client` and `zstd` but no `python3`, which `tools/serve.py`
     needs, so every job would add an `apt-get` step; it runs as root unless the job sets `--user 1001` (the
     docs' GitHub Actions example), and the docs recommend `--ipc=host` for Chromium. The task's own estimate
     holds: at most the install's seconds, and the gain is in running side by side. Discarded.
   - **Caching the browsers** (`actions/cache` on `~/.cache/ms-playwright`, keyed by the Playwright version):
     Playwright's CI docs say caching browser binaries is not recommended, since restoring takes about as long
     as downloading, and `--with-deps`' system packages (most of the step on a fresh runner) can't be cached.
     Discarded.
   - **The current install, with `--only-shell`.** `npx playwright install --with-deps chromium` downloads both
     Chromium (403 MB unpacked here) and its headless shell (273 MB). The tests run headless with no
     `channel`, and in playwright-core 1.64.1 `getExecutableName` returns `chromium-headless-shell` in that
     case, so Chromium itself is never launched. `--only-shell` skips it (`_defaultBrowsersToInstall` and the
     `chromium` alias, checked in `coreBundle.js`). Chosen, in each shard. The local install command in
     `AGENTS.md` keeps the full Chromium, for headed debugging.
   - **Sharding: Playwright's `--shard=i/N`** with `strategy.job-total` as N. Chosen. Discarded: a service that
     splits by recorded durations (Currents and the like: an account and a third party in CI) and the
     undocumented `PWTEST_SHARD_WEIGHTS` variable (internal, can change in any release).
   - **Merged reports** (`--reporter=blob` per shard and `npx playwright merge-reports`): for an HTML report,
     which the repository doesn't publish. Each shard's `github` reporter already annotates its failures on the
     PR. Discarded.
   - **The aggregate:** `re-actors/alls-green` and similar actions do what one shell line does, and would add
     third-party code to a High-tier workflow. Discarded; the check is inline (decision 4).
   No new action and no new dependency: `actions/checkout@v4`, `actions/setup-node@v4` and
   `actions/upload-artifact@v4` are the ones the workflow already uses.
2. **Four shards, 2 workers each (Playwright's default on the 4-vCPU runner), files not split
   (`fullyParallel` off).** Four shards keep the longest one (42 tests, about 2 to 3.5 min) below the
   `build-tests` job, so the build tests set the run's length; three (59 tests in the first) would leave about
   2.6 to 4.2 min, too close to 285 s when the install is slow. More workers per shard don't help: SwiftShader
   draws the brain on the CPU, and a headless browser's GPU process ran above 150% CPU on the owner's machine, so 4 workers on 4
   vCPUs would make each test slower; shards add CPUs instead. Playwright's CI docs suggest `workers: 1` on
   CI for stability; that would double each shard's time, and the suite passes at 2 today. `fullyParallel`
   would balance the counts better (39, 39, 38, 38) but would also spread a file's tests across workers in local
   runs; at four shards the file split is already within 4 tests of even, so it stays off. If AC1 shows one
   shard far longer than the others, the fallback is `fullyParallel: true` in `playwright.config.ts`, an owner
   call since it changes local runs.
3. **One `build-tests` job runs the real build, the build tests, the fixture build and the edge tests, in that
   order.** They all build into one checkout's `.astro/`, so they stay sequential in one job, as today; separate
   jobs would each pay checkout, `npm ci` and `fetch-api` again to save the edge tests' 3 s. Each shard builds
   `dist-test/` through `playwright.config.ts`'s first web server, in its own checkout. Every shard also starts
   the edge runtime (no `--project` on the command line), though only the one holding `edge-offline.spec.ts`
   uses it: a few seconds, and filtering projects per shard would break the even split.
4. **The aggregate keeps the name `browser-tests`** (the task's decision), `needs: [build-tests, playwright]`,
   `if: always()`, and one step that fails unless every needed job's result is `success`. `if: always()` is what
   makes it an aggregate: without it, a failed shard would skip it, and GitHub reports a skipped job as passing
   to required checks. A cancelled job fails it too. The results reach the step through `env`, not inline in
   the script.
5. **One trace artifact per shard:** `playwright-traces-${{ matrix.shard }}`, uploaded only `if: failure()` in
   that shard, from `test-results/`, kept 7 days as today. upload-artifact v4 refuses two artifacts with one
   name in a run, so the shard number is part of it.
6. **`fail-fast: false` on the matrix,** so a failing shard doesn't cancel the others: every failing test shows
   in one run, and each failing shard uploads its traces.
7. **Unchanged:** the triggers and their `paths-ignore`, the `concurrency` group, `permissions: contents: read`,
   `retries: 1` on CI, `persist-credentials: false`, the npm cache. The job-level `env` (`ZORZO_API_DIR`,
   `ASTRO_TELEMETRY_DISABLED`, `WRANGLER_SEND_METRICS`) moves to the workflow level, so every job gets it.
- **Owner-only steps:** none. AC2's throwaway PR is opened, run and closed by the implementing session.
- **AC2 reads the workflow's `browser-tests` check (owner's decision, 2026-12-11).** AC2 named "the check
  branch protection requires", but zorzo-site's `main` has no branch protection and no ruleset (checked above).
  `main` stays unprotected and AC2 was reworded to "fails the workflow's `browser-tests` check, the one the merge
  decision reads": no settings change, one verdict for the agents and the owner to read before a merge, and
  docs-only PRs, which run no CI (`paths-ignore`), keep merging. Nothing enforces the verdict; a merge still
  relies on the risk-tier rule in `AGENTS.md`. Discarded: protecting `main` with `browser-tests` required (a
  required check that never reports blocks every docs-only PR unless the workflow runs on every PR, and the owner
  is admin and can bypass it), and renaming the aggregate to `ci` (overrides the task's decision for no gain).

## Files and interfaces

All in zorzo-site.

- `.github/workflows/ci.yml`:
  - workflow-level `env`: `ZORZO_API_DIR: .zorzo-api`, `ASTRO_TELEMETRY_DISABLED: "1"`,
    `WRANGLER_SEND_METRICS: "false"`;
  - job `build-tests`: checkout, setup-node, `npm ci`, `npm run fetch-api`, `npm run build`,
    `npm run test:build`, `npm run build:test`, `npm run test:edge`;
  - job `playwright`: `strategy: { fail-fast: false, matrix: { shard: [1, 2, 3, 4] } }`, checkout, setup-node,
    `npm ci`, `npm run fetch-api`, `npx playwright install --with-deps --only-shell chromium`,
    `npx playwright test --shard=${{ matrix.shard }}/${{ strategy.job-total }}`, and on failure
    `actions/upload-artifact@v4` with `name: playwright-traces-${{ matrix.shard }}`;
  - job `browser-tests`: `needs: [build-tests, playwright]`, `if: always()`, one step with
    `env: { RESULTS: "${{ join(needs.*.result, ' ') }}" }` that exits non-zero unless every word is `success`;
  - the comment above the jobs (AC4), replacing the job's current one.
- `AGENTS.md`, "Commands", "Browser tests" row: one clause, "CI runs them in four shards;
  `npx playwright test --shard=2/4` runs one locally" (AC4).
- In zorzo-api, `docs/features/02-transparency/tasks/41-site-ci-in-parallel-jobs/measurements.md` (new, a
  record): AC1 to AC3.
- No change to `playwright.config.ts`, `package.json` or any test (decision 2).

## Existing tests that change

None.

## Data change

None.

## Documents updated

None.

- `docs/lld.md` (zorzo-api): no change. It records no site CI; front facts point to zorzo-site's LLD ("Where
  each piece of information lives").
- `docs/hld.md` (zorzo-api): no change. It doesn't describe zorzo-site's CI jobs.
- zorzo-site `docs/lld.md`, "5. Development data and tests", "Two builds in the tests": "CI also runs `npm run build` on the real rounds
  and zorzo-api `main`" stays true, in the `build-tests` job. No change.
- zorzo-site `AGENTS.md` changes in the task's PR (AC4), not in the plan commit: it is the command's owner.

## Overlaps with sibling tasks

- No zorzo-site PR is open (2026-12-11). A site task that later adds a CI step picks the job it belongs to:
  a build or a `node:test` suite goes in `build-tests` (one `.astro/`), a Playwright spec needs nothing, since
  the shards split whatever files exist.
- A spec file added later shifts the shard split; AC1's figures hold for the suite at the task's commit, and
  decision 2's fallback covers a shard that grows far longer than the others.
