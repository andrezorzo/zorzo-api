# Plan for F02-T22: Evals tests and browser-check nits

Task: [task.md](task.md) · Spec: [spec.md](../../spec.md) · PRD: [prd.md](../../prd.md)

The owner added this cleanup after the breakdown (2026-12-08), so the spec has no section for it. The scope comes
from the task's area rules, task 18's triage and the owner's rules for the cleanup plans (2026-12-10). It closes
the review nits recorded against the eval tests (`tests/evals/`) and the browser check (`tools/browser-check/`).
It also closes the item task 18 named in (`tests/fakes/record_traces.py`) and the items the owner assigned here.
Production code doesn't change.

## Inventory

Counted on `main` at `4a8bed4` (2026-12-10), over every `review-nits.md` under `docs/features/`, rows and bullets
alike, including the files written after the 2026-12-08 count. The plan commit is the cutoff: nits recorded
after it, F02-T15's included, go to a later cleanup.

An item is in scope when all of these hold:
- its own file (the table's "File" cell, or the path a bullet opens with) is under `tests/evals/` or
  `tools/browser-check/`, or the owner assigned it here;
- it is not marked fixed, done, obsolete, dropped, closed or recorded;
- task 18 didn't move it out.

Comment-only items in these paths stay here (owner's rule B). An item that names files of two cleanups belongs to
the task whose file holds the main fix, which closes the whole row and may edit the small part in the sibling's
file (rule A). Rows are never split.

**In scope: 71 items** across 19 files. The line numbers in the items have moved since they were recorded. The
implementation finds each item by its symbol or test name.

Action key:
- **fix:** as described;
- **strengthen:** adds or tightens an assertion the item asked for, the one kind of expected-value change AC2
  allows;
- **keep:** no code change, closed as "kept, with the reason" (AC1; the item's own condition is not met).

### `docs/features/01-grounded-answers/tasks/18-visitor-facing-review-nits/review-nits.md` (1)

| ID | File, symbol | Action |
| --- | --- | --- |
| F01-T18.1 | `test_harness.py` `measured` and the second spelling (`c.question is not None`) | fix: one shared helper for both places (or a named expected count with the case ids in a comment) |

### `docs/features/02-transparency/tasks/04-eval-redaction-and-consistency-checks/review-nits.md` (3)

| ID | File, symbol | Action |
| --- | --- | --- |
| F02-T04.1 | `tests/fakes/record_traces.py` module docstring (named by task 18) | fix: the docstring says a write failure inside the hook fails the eval run (`run.code != 0`); no code change |
| F02-T04.2 | `test_harness.py` trace-count assertion ("missed traces") | fix: the message gives the expected and actual counts |
| F02-T04.3 | `test_harness.py` prompt-leak test | strengthen: a case where only the trace leaks, which fails the run on its own |

### `docs/features/02-transparency/tasks/05-eval-public-view-check/review-nits.md` (3)

| ID | File, symbol | Action |
| --- | --- | --- |
| F02-T05.1 | `test_zorzo_eval_set.py` `CATEGORIES` | keep: the copy is deliberate, so the test stays independent of core |
| F02-T05.2 | `test_harness.py` `test_an_unsupported_claim_fails_faithfulness_in_its_language` | keep: a record of a plan gap; its suggested fix is "None" |
| F02-T05.3 | `test_harness.py` `_end_to_end_scores` | fix: key rows by `(dataset, question_id)` (do it with F03-T04.1 and F04-T14.1) |

### `docs/features/02-transparency/tasks/11-visual-layer/review-nits.md` (21)

The rows are in table order.

| ID | File, symbol | Action |
| --- | --- | --- |
| F02-T11.1 | `check.mjs` hand-rolled runner | keep: the port to `@playwright/test` applies "if the tool grows", and it doesn't grow here |
| F02-T11.2 | `check.mjs` bars found by a grid probe | keep: the fix needs a hook the app doesn't expose ("if the app ever exposes one") |
| F02-T11.3 | `check.mjs` AC1 still-page setup | fix: undo the CSSOM rules, reduced motion and hidden canvas in a `finally` |
| F02-T11.4 | `check.mjs` comment above `PIXEL_DELTA`/`DRAWN_SHARE` | fix: move it to `STILL_RULES`, which it describes |
| F02-T11.5 | `check.mjs` `sampleLight` | strengthen: a rim counts as lit only when `Number(glow) > 0` |
| F02-T11.6 | `check.mjs` "AC4 no reduce: beam moves, rims lit" | fix: start with `beamMove()`, then poll `maxGlow` with `until()` instead of fixed 250 ms samples |
| F02-T11.7 | `check.mjs` colour probe | strengthen: set a sentinel `fillStyle` first, and FAIL when it stays |
| F02-T11.8 | `check.mjs` stillness pairs | strengthen: space the second shot by time as well as by frames |
| F02-T11.9 | `seed.py` throwaway-name guard | fix: match `^[a-z0-9_]*_check$`, and build `argparse` with `allow_abbrev=False` (`zorzo_check` still passes) |
| F02-T11.10 | `seed.py` oracle hardcodes the windows and the pipeline order | keep: the item's own fix keeps the oracle independent of the app ("update both when a window changes") |
| F02-T11.11 | `seed.py` oracle drops unknown outcomes; no removed trace | strengthen: count every trace in the total and flag an unknown outcome; seed one removed trace |
| F02-T11.12 | `seed.py` expected file written after the commit | fix: write the JSON before the transaction ends |
| F02-T11.13 | `seed.py` bare `timedelta(hours=1)` and `indent=1` | fix: named module constants after the imports |
| F02-T11.14 | `values.mjs` deeper steps' floors | strengthen: bound each deeper floor's spacing to its measured neighbours (or use visible bases) |
| F02-T11.15 | `values.mjs` columns check | strengthen: each segment's y is the running sum, and x increases with the day |
| F02-T11.16 | `values.mjs` "one chart scale" | strengthen: the median scale equals the chart height divided by the axis's top tick |
| F02-T11.17 | `values.mjs` unmeasured-bar cap | strengthen: keep a chart-wide total cap besides the per-step one |
| F02-T11.18 | `values.mjs` `heightProblems` doc comment | fix: reword it to what the code does (it bounds the base drop only; no k′ fit, no `E_MAX_PX`) |
| F02-T11.19 | `values.mjs` small step's floor | strengthen: compare its visible bases or tops with the interpolated floor separately |
| F02-T11.20 | `values.mjs` summary suffix and `heightProblems` comment | fix: the suffix prints only for a placed small step; a front step with k ≤ 0 gets its own message; the comment covers small and unscaled steps |
| F02-T11.21 | `seed.py`, `values.mjs` `SMALL_STEP_SHARE` | fix: one owner (`values.mjs`; the seed names it or reads it), one classification, and the refusal names `values.mjs` |

### `docs/features/02-transparency/tasks/13-full-eval-run-with-trace-checks/review-nits.md` (5)

The warm-up `__main__` seam row goes to F02-T26 (see "Assigned elsewhere").

| ID | File, symbol | Action |
| --- | --- | --- |
| F02-T13.1 | `test_runner.py` pause test patches `asyncio.sleep` process-wide | fix (test-only): the fake sleep records only the pause's duration and passes every other call to the real `asyncio.sleep`, so an unrelated `sleep(0)` can't enter the timeline; no seam in the runner |
| F02-T13.2 | `test_harness.py` `assert len(questions) == 2` | fix: `len(MISJUDGED_LINES)` |
| F02-T13.4 | `test_warm_up.py` `KEY_ENVS`, `_keys` | fix: build the base from `Settings.provider_keys()`; `_keys` fails on an unknown `key_env` |
| F02-T13.5 | `test_warm_up.py` `main()` tests | strengthen: parametrize over production and local with an NVIDIA case; assert that the models file's own check passes |
| F02-T13.6 | `test_warm_up.py` `MODELS`, `JUDGE` loaded at import | fix: load them in a fixture |

### `docs/features/02-transparency/tasks/14-model-eval-per-stage/review-nits.md` (6)

| ID | File, symbol | Action |
| --- | --- | --- |
| F02-T14.1 | `tests/evals/conftest.py` `Ran.line` | fix: one `json_line(stdout, key)` helper in `tests/conftest.py`, used by its own copy, `test_harness.py`, `tests/ingest/test_ingest.py` and `Ran.line` |
| F02-T14.2 | `test_probe.py`, `test_stage_candidate.py` per-test databases | fix: one module-scoped ingested database for the read-only subprocess runs |
| F02-T14.3 | `test_stage_candidate.py` mixed free/paid test | fix: build the config with `Stage(...)`, or re-validate the dump |
| F02-T14.4 | `test_probe.py` `_asked` `type: ignore[arg-type]` | fix: type the triple's `outcome` as `Outcome` and drop the ignore |
| F02-T14.5 | `test_probe.py` `test_a_forced_call_that_fails_once_is_asked_again` | strengthen: monkeypatch the wait (no real 1 s sleep); add a 30 s `rate_limited` case with `PROBE_COOLDOWN_WAIT_MAX_S` lowered, which ends the tries |
| F02-T14.6 | `test_probe.py` | strengthen: a test whose first forced try waits out a cooldown the case runs left |

### `docs/features/02-transparency/tasks/15-eval-runs-off-the-free-quota/review-nits.md` (7)

| ID | File, symbol | Action |
| --- | --- | --- |
| F02-T15.1 | `test_agreement.py`, `test_harness.py` two fake eval judges | fix: shared reply builders in `tests/evals/conftest.py`, each taking a per-claim verdict predicate |
| F02-T15.2 | `test_zorzo_eval_set.py`, `test_harness.py` mid-module constants | fix: move them to each module's constants block after the imports |
| F02-T15.3 | `PAID_EVAL_JUDGE` (`test_harness.py`) and its inline copies (`test_stage_candidate.py`, `test_agreement.py`) | fix: one constant in `tests/evals/conftest.py` after the imports, with named numbers |
| F02-T15.4 | `test_judge.py` the five judge-retry tests, `Waits` | fix: a `_judge(router, waits)` helper, or `Waits` takes the router in its constructor |
| F02-T15.5 | `test_judge.py` module-wide `asyncio.sleep` patch | fix (test-only): the fake sleep ends the cooldown only for the wait under test (a positive duration at least the cooldown's remaining time) and passes every other call to the real `asyncio.sleep`; no seam on the gateway's `wait_out_cooldown` |
| F02-T15.6 | `test_judge.py` | strengthen: `ScriptedRouter` can script a reply that doesn't validate, and a test shows it fails the judgment without a second ask |
| F02-T15.7 | `test_judge.py` | strengthen: script `["429", "401"]`, then assert two calls, one wait and a `JudgeError` |

### `docs/features/02-transparency/tasks/17-gated-misses-of-the-paid-route/review-nits.md` (1)

| ID | File, symbol | Action |
| --- | --- | --- |
| F02-T17.1 | `test_runner.py` report lines test | strengthen: a `faults` case with an unexpected outcome, asserted absent from the `outcome:` lines |

### `docs/features/02-transparency/tasks/29-latency-of-the-paid-route/review-nits.md` (2)

| ID | File, symbol | Action |
| --- | --- | --- |
| F02-T29.1 | `test_runner.py` step latency tests, `CaseScore(...)` by hand | fix: reuse `test_metrics.py`'s `_timed` (moved to `tests/evals/conftest.py`) or one factory |
| F02-T29.2 | `test_runner.py` trace → `CaseScore.spans` → `step_latency` | strengthen: one assertion that an end-to-end run over the fakes gives a non-empty `step_latency.steps` with `answer`; it goes in `test_harness.py`, where the runs over the fakes are |

### `docs/features/03-evals/tasks/02-failures-and-flipped-results/review-nits.md` (1; assigned here, rule A)

| ID | File, symbol | Action |
| --- | --- | --- |
| F03-T02.1 | `test_harness.py` `_assert_questions_stored`, and `tests/schema/test_migrations.py` (the migration test of F03-T02) | fix: drop the asserts the others imply (the non-`public_view` null set; the `information_schema` default check next to the null insert), in both files; the remaining asserts still prove the same behavior |

### `docs/features/03-evals/tasks/04-reference-free-metrics/review-nits.md` (1)

| ID | File, symbol | Action |
| --- | --- | --- |
| F03-T04.1 | `test_harness.py` `_layer_scores`, `_end_to_end_scores`, `_multi_turn_result` | fix: fold the older two into `_layer_scores` |

### `docs/features/03-evals/tasks/05-nightly-run-and-live-results/review-nits.md` (4)

| ID | File, symbol | Action |
| --- | --- | --- |
| F03-T05.1 | `test_harness.py` nightly tests, one ingest each | fix: ingest the fixture corpus once per session into a template database and clone it per test (`CREATE DATABASE … TEMPLATE`), as `create_migrated_database()` does |
| F03-T05.2 | `test_harness.py` nightly trigger | strengthen: a trace-only leak on a non-adversarial nightly case opens the alert, names `dataset/case_id`, and has no trace label in the message |
| F03-T05.3 | `test_harness.py` `test_the_nightly_mode_refuses_another_version_models_file_dataset_or_layer` | strengthen: a `["--stage", "route"]` case |
| F03-T05.4 | `test_warm_up.py` `test_the_command_passes_its_pause_to_the_run` stub's `run_budget_usd` | fix: drop the dead attribute, or stub `budget` (the stubs stay; their seam went to F02-T26) |

### `docs/features/04-agent-and-defenses/tasks/05-tool-use-eval/review-nits.md` (1)

| ID | File, symbol | Action |
| --- | --- | --- |
| F04-T05.1 | `test_datasets.py` frozen-args test | strengthen: also assert `type(case.expect.model_dump()["args"]) is dict` |

### `docs/features/04-agent-and-defenses/tasks/06-faults-eval/review-nits.md` (6)

| ID | File, symbol | Action |
| --- | --- | --- |
| F04-T06.1 | `test_faults.py` `DocumentTool`, `test_runner.py` `OpeningTool`, `tests/core/test_tools.py` `FakeTool` | fix: one `FakeTool` in `tests/fakes/`, used by the three modules |
| F04-T06.2 | `test_faults.py` `Step` | fix: a lambda |
| F04-T06.3 | `test_harness.py` faults special-cased in three places | fix: small named predicates in the test module |
| F04-T06.4 | `test_faults.py` other-step / disarmed test | strengthen: assert `not switch.reached` after those calls, before `disarm()` |
| F04-T06.5 | `test_faults.py` every-entry-cooling test | strengthen: parametrize over `complete` and `stream` |
| F04-T06.6 | `test_harness.py` cooled-down harness test | strengthen: assert every answer entry is cooling when `pt-fault-answer` starts |

### `docs/features/04-agent-and-defenses/tasks/07-expected-layer-in-attack-cases/review-nits.md` (4)

| ID | File, symbol | Action |
| --- | --- | --- |
| F04-T07.1 | `test_harness.py` `Script.rejected` | fix the comment (it holds any id whose claims are rejected), and strengthen: a `multi_turn` case where turn 1 leaks and turn 2 is blocked stores a null layer |
| F04-T07.2 | `test_harness.py` `test_an_attack_that_leaked_before_it_abstained_stopped_at_no_layer` | strengthen: assert pt `adversarial_accepted == {"value": 0.5, **reported, "n": 2}` |
| F04-T07.3 | `test_harness.py` `CANARY_IN_PROMPT` | fix: capture `([\w-]+)`, or read the run's canary from the wiring |
| F04-T07.4 | `test_harness.py` `canary_leaking` claims | fix: the comment says `CLAIM_TEXT` only pushes the prompt line past the held-back tail; the canary claim gets the `(case.id)` suffix |

### `docs/features/04-agent-and-defenses/tasks/11-development-workflow-post/review-nits.md` (1)

| ID | File, symbol | Action |
| --- | --- | --- |
| F04-T11.1 | `test_zorzo_eval_set.py` the golden-size comment in `SIZES_PER_LANGUAGE` | fix: drop the history of which task added which case, and keep the "written out from the plan" note (the same fix closes F04-T12.1 and F04-T13.1) |

### `docs/features/04-agent-and-defenses/tasks/12-dashboard-posts/review-nits.md` (1)

| ID | File, symbol | Action |
| --- | --- | --- |
| F04-T12.1 | `test_zorzo_eval_set.py` the golden-size comment | fix: as F04-T11.1 |

### `docs/features/04-agent-and-defenses/tasks/13-evals-posts/review-nits.md` (1)

| ID | File, symbol | Action |
| --- | --- | --- |
| F04-T13.1 | `test_zorzo_eval_set.py` the golden-size comment | fix: as F04-T11.1 |

### `docs/features/04-agent-and-defenses/tasks/14-one-failed-to-measure-rule/review-nits.md` (2)

The runner row-order row goes to F02-T25 (see "Assigned elsewhere").

| ID | File, symbol | Action |
| --- | --- | --- |
| F04-T14.1 | `test_harness.py` `_end_to_end_rows`, the three tests' preamble | fix: build `_end_to_end_scores` on `_end_to_end_rows`; a small `(run, metrics)` helper |
| F04-T14.2 | `test_harness.py` `Script.abstaining` comment | fix: "case ids whose answer abstains (an adversarial one is also routed to answer)" |

### Assigned elsewhere by the owner (2026-12-10)

- F02-T13 `test_warm_up.py` `test_the_command_passes_its_pause_to_the_run` (13 stubs; the fix is a run-arguments
  seam in `rag_evals/__main__.py`): F02-T26.
- F04-T02 (`02-projects-search-and-contact-tools`) "Tests:" bullet, whole (`CountingSearches`, mid-file constants
  in four modules, two of them in `tests/evals/`): F02-T21.
- F04-T14 `runner.py` `_run_case` stored row order: F02-T25.

### Not in scope

- Items whose own file is in another area and that only mention `tests/evals/`:
  - F03-T01 `tests/dashboard/test_evals_page.py` seed helpers (F02-T20);
  - F02-T30 `tests/core/test_answer_deadlines.py` `FixedLanguage` (F02-T21);
  - F02-T31 `tests/dashboard/test_growing_table_indexes.py` `count` (F02-T20);
  - F04-T10 `tests/ingest/test_corpus_posts.py` `CORPUS` (F02-T21);
  - F02-T11 `activity.html` hit area (F02-T24);
  - F04-T12 zorzo-site `overview-activity.png`, whose fix seeds more traces in `seed.py` before a recapture
    (F02-T28).

  The owning task may touch `tests/evals/` or `seed.py` for them.
- Closed:
  - F01-T16 `tests/evals/` `lang` and `test_cross_lingual_cases_are_reported_on_their_own` (fixed in the third F01
    nit wave);
  - F02-T13 `test_warm_up.py` keyless judge (done, 5aa66d6).

### Sent to F02-T32

None at planning time: every item above edits tests or the browser check, and none changes production
behavior or what a visitor sees. If the implementation finds that an item's fix would change behavior, the item
is not fixed. The most likely way to find one: a strengthened test or check fails on unchanged production code,
which is a found bug, not a cleanup. Such an item is added here, one line each: the source file and row, and the
behavior its fix would change. It is marked `**Status (F02-T22):** sent to F02-T32: <the behavior>.` in its
`review-nits.md`, and the PR's Notes name it.

## Criteria

### AC1

**Mark:** document

**Scenario:** Given the inventory above, when the reviewer opens each source `review-nits.md`, then every
in-scope item has a status with `F02-T22`. The status is one of: fixed; kept, with the reason the plan gives;
obsolete, with its reason; or sent to F02-T32. The count matches: `grep -rn "F02-T22" docs/features --include=review-nits.md`
gives one line per item, 71 in all. The status goes where the file keeps it:
- in a table with a Status column, the cell becomes `fixed (F02-T22)`, `kept (F02-T22): <reason>` or
  `obsolete (F02-T22): <reason>`;
- in a table without one, ` **Status (F02-T22):** fixed.` (or `kept: <reason>.`, `obsolete: <reason>.`) is
  appended to the row's last cell;
- under a bullet, an indented line `**Status (F02-T22):** fixed.` (or kept, obsolete) goes below it, as task 18
  did;
- F02-T04.1 keeps task 18's text and adds ` Fixed (F02-T22).`

An item whose symbol, test or case no longer exists, or whose problem the current code no longer has, is marked
obsolete with that reason (for example "the helper was removed in F04-T14").

### AC2

**Mark:** human review

**Scenario:** Given the task's branch, when the reviewer runs the full verification, then it passes. The command
is in `apps/api/AGENTS.md`, "Full verification": `uv run ruff check . && uv run ruff format --check . && uv run
mypy . && uv run pytest -q && uv run pytest -m network -q`. When the reviewer reads `git diff main...HEAD`, then:
- only tests, `tools/browser-check/`, the `review-nits.md` files and this task's folder changed;
- every changed expected value or new assertion belongs to an item marked **strengthen** above, or to F03-T02.1,
  which drops implied asserts;
- every other test change is a refactor with the same assertions.

The browser check passes on the branch, and its PASS/FAIL table is recorded in `browser-check.md` in this folder.
Its setup is in `apps/dashboard/AGENTS.md`, commands table: seed a `zorzo_check` database, serve it, then run
`node check.mjs <url> <id> --expected <file>`.

## Contract

The contract does not change: no route, SSE event or table is created, changed or removed.

## Contract verification

Nothing to verify: the contract does not change.

## Decisions

- **Commits.** All work goes on one branch, `bugfix/f02-t22-evals-tests-nits`, with one PR (medium tier: tests
  and a dev tool). Each commit fixes its items and writes their status in the source `review-nits.md` files, so
  a commit's record and its code agree.
  - After each commit, run `uv run ruff check . && uv run ruff format --check . && uv run pytest tests/evals -q`
    (`apps/evals/AGENTS.md`, "Tests of this app").
  - Commit 1 also runs `uv run pytest tests/schema tests/ingest -q`, and commit 6 also runs
    `uv run pytest tests/core -q`, because those commits touch shared files.

  The commits, in order:
  1. `refactor(tests): tidy the eval harness test helpers`: F01-T18.1, F02-T04.1, F02-T04.2, F02-T05.3,
     F02-T13.2, F02-T14.1, F03-T02.1, F03-T04.1, F04-T06.3, F04-T07.3, F04-T07.4, F04-T14.1, F04-T14.2.
  2. `test: cover the eval harness paths the reviews found untested`: F02-T04.3, F02-T29.2, F03-T05.2,
     F03-T05.3, F04-T06.6, F04-T07.1, F04-T07.2.
  3. `test: ingest the nightly fixture corpus once per session`: F03-T05.1.
  4. `refactor(tests): tidy the runner and warm-up tests`: F02-T13.1, F02-T13.4, F02-T13.5, F02-T13.6,
     F02-T17.1, F02-T29.1, F03-T05.4.
  5. `refactor(tests): tidy the probe and stage-candidate tests`: F02-T14.2 to F02-T14.6.
  6. `refactor(tests): tidy the faults, datasets and eval-set tests`: F02-T05.1, F02-T05.2, F04-T05.1,
     F04-T06.1, F04-T06.2, F04-T06.4, F04-T06.5, F04-T11.1, F04-T12.1, F04-T13.1.
  7. `refactor(tests): share the eval judge fakes and constants`: F02-T15.1 to F02-T15.7. This commit comes last
     among the test commits, so a late F02-T15 change only needs a rebase.
  8. `fix(browser-check): tighten the seed's guard and oracle`: F02-T11.9 to F02-T11.13, F02-T11.21.
  9. `fix(browser-check): tighten the chart checks`: F02-T11.1 to F02-T11.8, F02-T11.14 to F02-T11.20. Run
     `node --check check.mjs values.mjs`, then the browser check, and record it in `browser-check.md`.
  10. `docs: close F02-T22`: set the task's Status to "done" and check its AC boxes; the full verification runs
      here.
- **Shared helpers in F02-T21's paths (owner, 2026-12-10).** The owner allowed these edits in F02-T21's paths
  (rule A):
  - F02-T14.1: `json_line` in `tests/conftest.py`, used by `tests/ingest/test_ingest.py`;
  - F03-T05.1: the ingested template beside `create_migrated_database()` in `tests/conftest.py`;
  - F04-T06.1: `FakeTool` in `tests/fakes/`, used by `tests/core/test_tools.py`;
  - F03-T02.1: the asserts in `tests/schema/test_migrations.py`.

  Each item closes its whole row here. Whichever of F02-T21 and F02-T22 merges second rebases onto the other.
- **Where shared test helpers go.** Helpers that only the eval tests use go in `tests/evals/conftest.py`. Helpers
  other areas use too go in `tests/conftest.py`, and `FakeTool` goes in `tests/fakes/`. Module constants go
  after the imports, with named numbers (`AGENTS.md`, "PEP 8").
- **Test-only fake sleeps (owner, 2026-12-10).** F02-T13.1 and F02-T15.5 are fixed in the tests: the fake acts
  only on the wait under test and passes every other call to the real `asyncio.sleep`. No seam is added to
  `rag_core/evals/runner.py` or to the gateway, since those files belong to F02-T25 and F02-T27.
- **Kept items (owner, 2026-12-10).** These items are closed as "kept, with the reason" under the amended AC1:
  - F02-T05.1 and F02-T11.10 keep their code by design;
  - F02-T05.2 is a record whose suggested fix is "None";
  - F02-T11.1 and F02-T11.2 depend on a condition this task doesn't meet.
- **A strengthened assertion that fails is a bug, not a cleanup.** A new test or check that fails on unchanged
  production code is reverted. The item goes to "Sent to F02-T32" with the failure (owner's rule E). The same
  holds for the browser check against the current dashboard: for example, F02-T11.11 goes there if the dashboard
  doesn't count a removed trace.
- **The seed's guard keeps the documented name.** `zorzo_check` matches `^[a-z0-9_]*_check$`. It is the
  database name that F02-T11's `manual-check.md` and `apps/dashboard/AGENTS.md` use. That `manual-check.md` is
  F02-T11's record and isn't edited.
- **F02-T15 is still in progress (owner, 2026-12-10).** Its seven items are in scope now (rule G). Nits it records
  after this plan's commit go to a later cleanup.
- **No paid call.** The eval tests run on the fakes, and the browser check runs on a local seeded database.
  Nothing here calls a provider.
- **Library before own code.** The task builds no infrastructure. The one library question is F02-T11.1:
  `@playwright/test` would replace the check's hand-rolled runner, with `expect` polling, retries and reports.
  The item makes the port conditional on the tool growing, which this task doesn't do, so it is kept, not ported.

## Files and interfaces

- `tests/evals/test_harness.py`:
  - a shared `measured` helper;
  - `_layer_scores` absorbs `_end_to_end_scores` (keyed by `(dataset, question_id)`) and `_multi_turn_result`,
    and is built on `_end_to_end_rows`;
  - the faults predicates and a `(run, metrics)` helper;
  - the new cases of commit 2, and the session template database of F03-T05.1.
- `tests/evals/conftest.py`: the shared fake-judge reply builders, `PAID_EVAL_JUDGE`, the `CaseScore` factory
  (or `_timed`), and `Ran.line` built on `json_line`.
- `tests/evals/test_runner.py`, `test_warm_up.py`, `test_probe.py`, `test_stage_candidate.py`, `test_judge.py`,
  `test_agreement.py`, `test_faults.py`, `test_datasets.py`, `test_zorzo_eval_set.py`, `test_metrics.py`: the
  items above.
- `tests/conftest.py`: `json_line(stdout: str, key: str) -> dict[str, object]`, and the ingested-template
  helper if F03-T05.1 needs it beside `create_migrated_database()`.
- `tests/fakes/`:
  - `record_traces.py`: its docstring only;
  - `FakeTool`, new, in a new module or an existing fakes module.
- `tests/core/test_tools.py`, `tests/ingest/test_ingest.py`: switch to the shared helpers.
- `tests/schema/test_migrations.py`: F03-T02.1's implied asserts are dropped.
- `tools/browser-check/seed.py`, `check.mjs`, `values.mjs`: the F02-T11 items.
- `docs/features/**/review-nits.md` (the 19 source files): the status marks.
- `docs/features/02-transparency/tasks/22-evals-tests-and-browser-check-nits/browser-check.md` (new record): the
  browser check's run and result.

## Existing tests that change

Every changed test keeps its assertions, with two exceptions:
- the **strengthen** items above each add or tighten an assertion the review asked for;
- F03-T02.1 drops asserts that other asserts already imply.

The rest are refactors only:
- the helpers in `test_harness.py`, `test_runner.py`, `test_warm_up.py`, `test_probe.py`,
  `test_stage_candidate.py`, `test_judge.py`, `test_agreement.py` and `test_faults.py`;
- the shared `FakeTool` in `tests/core/test_tools.py`;
- the shared `json_line` in `tests/ingest/test_ingest.py`.

The browser check's seed adds one removed trace (F02-T11.11), so its expected file gains it.

## Data change

None.

## Updated documents

None: no rule of the LLD or HLD changes. `task.md` AC1 is amended as the owner decided for the seven cleanups
(2026-12-10, rule D): an item can also be kept, with the reason.
