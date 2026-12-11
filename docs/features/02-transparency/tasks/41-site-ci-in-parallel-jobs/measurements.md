# F02-T41 measurements

zorzo-site PR [#36](https://github.com/andrezorzo/zorzo-site/pull/36) at `46924b9`, CI run
[48837814236](https://github.com/andrezorzo/zorzo-site/actions/runs/48837814236): the push, then three
`gh run rerun` (2026-12-11). Time is from the attempt's `run_started_at` to the `browser-tests` job's
`completed_at`; AC1's target is 285 s.

## AC1: run time

| Attempt | Run | `build-tests` | Shard 1 | Shard 2 | Shard 3 | Shard 4 | `browser-tests` |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | **194 s** | 134 s | 113 s | 184 s | 175 s | 94 s | 4 s |
| 2 | **214 s** | 171 s | 153 s | 176 s | 202 s | 134 s | 5 s |
| 3 | **638 s** | 189 s | 127 s | 139 s | 625 s | 121 s | 5 s |
| 4 | **206 s** | 196 s | 105 s | 173 s | 165 s | 112 s | 3 s |

Attempt 3 is an outlier outside the workflow's control: in shard 3, `npx playwright install --with-deps
--only-shell chromium` spent 7 min 44 s in `apt-get`, fetching 36 MB at 77 kB/s from the runner's Azure Ubuntu
mirror; its tests took 1.9 min, as in the other attempts, and the other three shards installed at the usual speed.
The old single job had the same exposure (its install took 16 to 75 s in the plan's five runs), but now four jobs
install, so a slow mirror reaches a run more often. AC1 counts attempts 1, 2 and 4, all within 285 s, with
attempt 3 recorded (owner's decision, 2026-12-11).

**Every test runs, none skipped**, in each of the four attempts:

- Shards' `github` reporter summaries: shard 1 "41 passed", shard 2 "42 passed", shard 3 "39 passed", shard 4
  "32 passed", none flaky, none skipped: 154, the total of "Running 154 tests using 2 workers" in the old job on
  `main` ([48785729012](https://github.com/andrezorzo/zorzo-site/actions/runs/48785729012)).
- `npm run test:build`: tests 178, pass 178, fail 0, skipped 0; `npm run test:edge`: tests 4, pass 4: the same
  counts as that old run.
- `npm run build` (the real build) passes in `build-tests` before them.

## AC2: a failing test fails `browser-tests`

Throwaway draft PR [#37](https://github.com/andrezorzo/zorzo-site/pull/37), closed unmerged, its branch deleted:

- A Playwright test that always fails (`expect(1).toBe(2)`), run
  [48837851751](https://github.com/andrezorzo/zorzo-site/actions/runs/48837851751): shard 1 failure, shards 2 to 4
  and `build-tests` success, `browser-tests` failure.
- That test replaced by a `node:test` case that always fails in `tests/build/`, run
  [48838628827](https://github.com/andrezorzo/zorzo-site/actions/runs/48838628827): `build-tests` failure
  (`test:build` tests 179, fail 1), the four shards success, `browser-tests` failure.

## AC3: the failed shard's traces

Run [48837851751](https://github.com/andrezorzo/zorzo-site/actions/runs/48837851751) uploaded one artifact,
`playwright-traces-1` (5.6 kB), holding `trace.zip` and `error-context.md` for the failing test's first attempt
and for its retry (`...-chromium/` and `...-chromium-retry1/`). The passing shards uploaded none.
