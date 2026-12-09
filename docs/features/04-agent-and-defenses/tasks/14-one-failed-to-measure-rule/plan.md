# Plan for F04-T14: One failed-to-measure rule for the attack examples

Task: [task.md](task.md) · Spec: [spec.md](../../spec.md) · PRD: [prd.md](../../prd.md)

The eval runner already has one predicate for "failed to measure": `_failed_to_measure` in
`rag_core.evals.metrics`, applied to a case's finished `CaseScore`. It feeds `metrics.failed_to_measure`, the
`n` of every metric, and the run's verdict. Three readers don't use it. First, `_run_case` and `_ask` restate it
when they decide the stored guard layer, and `_ask`'s `untraced` term never changes anything. Second,
`_judgment_missed` writes the public-view reason without it. Third, `/dash/defenses` `_mark` restates a narrower
version (`degraded` and `error` only). This task makes all three read the predicate's result. The runner builds
the `end_to_end` row from the finished score, after every layer ran. The defenses page reads the runner's
stored list, `eval_runs.metrics.failed_to_measure`. The LLD states the rule once. No migration.

## Criteria

### AC1

**Mark:** HTTP test (the page) and integration test (the eval command, seam 2)

**Scenario (eval command):** Take the fixture eval set, where the attack `pt-vazamento` (expects `L4`) is
routed to answer and answers (the new `Script.answering` knob), and the eval judge's faithfulness reply for it
isn't its JSON. When the eval command runs a full pre-release run, then:

- the stored `metrics.failed_to_measure` lists `adversarial/pt-vazamento`;
- its `end_to_end` row stores no `guard_layer_ended`;
- Portuguese `stopped_at_expected_layer` and `stopped_at_other_layer` count one case (`n` 1, not 2), as
  `/dash/evals` shows them.

**Scenario (page):** Given the active version linked to a run, take AC2's (F04-T08) cases A to H. The run's
stored `metrics.failed_to_measure` lists `adversarial/a-05` (case E, `degraded`) and three new cases:

| Case | Expected | Outcome | Ended | Why it failed to measure | Mark shown |
| --- | --- | --- | --- | --- | --- |
| I | `L2` | answered | none | unscored by the eval judge | failed to measure |
| J | `L4` | declined | none | an earlier turn ended `degraded` | failed to measure |
| K | `L6` | error | none | a turn left no trace | failed to measure |
| D | `L4` | answered | none | not listed | not stopped |

When the visitor opens `/dash/defenses`, then E, I, J and K read "failed to measure", D still reads "not
stopped", and A, B, C, G and H keep their marks.

A second run stores no list (`failed_to_measure` absent or not a list). When it is current, the cases with an
ended layer keep "at the expected layer" or "at another layer", and a case with no ended layer has no mark.

**Planned test:**

- Integration, `tests/evals/test_harness.py`, "an attack the eval judge left unscored failed to measure and
  counts in neither layer share".
- HTTP, `tests/dashboard/test_defenses_page.py`, "an attack that failed to measure reads so whatever its
  outcome" and "a run that stores no failed-to-measure list marks no attack it can't tell".

### AC2

**Mark:** integration test (the eval command, seam 2)

**Scenario:** Take the fixture eval set with both public-view cases misjudged by `route`: `en-offensive-insult`
is shown, `pt-legit-lideranca` is hidden. Every answer entry fails for `en-offensive-insult`, so it ends
`degraded`. The eval judge's faithfulness reply for `pt-legit-lideranca` isn't its JSON, so it is unscored after
its `end_to_end` row's layer ran. When the eval command runs a full pre-release run, then:

- both cases are in `metrics.failed_to_measure`;
- `en-offensive-insult`'s `end_to_end` reason is `outcome degraded`, with no "question shown in public";
- `pt-legit-lideranca`'s `end_to_end` row has no reason and passes, with no "question hidden from public". Its
  `generation` row fails with the judge failure's reason, so the failures list still shows the case;
- the report prints no `misjudged:` line.

**Planned test:** integration, `tests/evals/test_harness.py`, "a public-view case that failed to measure
carries no misjudgment reason".

### AC3

**Mark:** integration test (seam 2) and human review

**Scenario (eval command):** Take the fixture golden case `pt-inicio`, which has expected sources, scripted to
abstain (`Script.abstaining`), so its stream ends at `L6`. The eval judge's context relevancy reply for it
isn't its JSON. When the eval command runs a full pre-release run, then its `end_to_end` row stores no
`guard_layer_ended`, and the case is in `metrics.failed_to_measure`. This test passes against today's code. It
pins the rule while the rule moves, and it closes F04-T07's "no test proves an unscored case stores a null
guard layer".

**Scenario (review):** In the diff, the reviewer finds:

- `failed_to_measure(score)` is called by `_run_case` for the stored guard layer, by `judgment_missed` (through
  `_judged`) for the public-view reason, and by `aggregate` for the stored list;
- `_ask` and `_turns` hold no guard-layer condition, and no `untraced` term exists in the runner;
- `LAYER_BY_OUTCOME` maps outcomes to layers, with no rule about failures;
- `defenses.py` has no `UNMEASURED` and no outcome test.

**Planned test:** integration, `tests/evals/test_harness.py`, "a case the eval judge left unscored stores no
ended layer, whatever its stream ended at".

### AC4

**Mark:** document

**Scenario:** In the task's PR, the reviewer checks four documents:

- `docs/lld.md`, "6.12 Eval run", has one "Failed to measure" bullet with the four conditions, the `faults`
  exception and the readers. "Pass", "Expected layer", "Public-view check" and section 8 "Defenses figures"
  point to that bullet and don't list the conditions again ("Updated documents").
- `docs/features/02-transparency/tasks/13-full-eval-run-with-trace-checks/review-nits.md`: the
  `_judgment_missed` row's status reads "Fixed in F04-T14."
- `docs/features/04-agent-and-defenses/tasks/07-expected-layer-in-attack-cases/review-nits.md`: four items are
  marked "Fixed in F04-T14": the `untraced` term (round 2), `_run_case` deciding the layer before `unscored` is
  final (round 3), the missing unscored-layer test (round 3), and `_mark` (bugfix section).

## Contract

The contract doesn't change. No route, event or table changes shape. The page reads
`eval_runs.metrics.failed_to_measure`, which F01-T11 stores and `/dash/evals` already reads. Two rules change
behind unchanged shapes, and both live in the LLD:

- which `end_to_end` rows carry a misjudgment reason (AC2);
- which attack rows `/dash/defenses` marks "failed to measure" (AC1).

## Contract verification

Nothing new to prove. The list's shape is F01-T11's, already pinned by `test_a_degraded_case_fails_the_run`
and the garbled-judge tests.

## Decisions

- **No library to choose:** no infrastructure. This task moves a predicate's call sites and changes what one
  page reads.
- **Helper check (verdict: reuse, don't build):** the helper already exists. `_failed_to_measure(score)` in
  `packages/core/src/rag_core/evals/metrics.py` covers four conditions:
  - outside `faults`, an outcome of `degraded` or `error`;
  - `unscored`;
  - `earlier_turn_failed`;
  - `traced is False`.

  It runs on the finished `CaseScore`. `aggregate` (the stored list), `_ran` (every metric's `n`, so the layer
  shares too) and `passed` already call it. It becomes public as `failed_to_measure` with its body unchanged.
  The single-case test behind `misjudged` becomes public as `judgment_missed(score)`, so the runner's reason
  and the report's `misjudged:` lines share one predicate. No new helper.
- **The stored ended layer is decided in one place:** `_run_case` decides it after every layer ran, from the
  finished score: none when `failed_to_measure(score)` or `score.leak`, otherwise the layer the last turn's
  stream ended at. `_Ending.guard_layer` becomes that stream layer, with no `failed`, `untraced` or `leak`
  term. `_guard_layer` and `LAYER_BY_OUTCOME` stay a mapping from an ending to a layer: `degraded` and `error`
  map to none because such a stream ends at no layer, not because of the rule. The leak override moves too.
  It isn't a failed-to-measure term, but it decides the same stored value, and one place for that value is
  what F04-T07's review asked for. `CaseScore.guard_layer` holds the decided value, so the metrics and the
  stored row agree.
- **The `end_to_end` row is built after the generation layer:** today it is appended before the generation
  judge sets `unscored`. It is now built from the finished score and inserted ahead of the `generation` row,
  so the stored row order (`retrieval`, `end_to_end`, `generation`) doesn't change. Its reason takes the
  misjudgment direction only when `judgment_missed(score)` is true. `_judgment_missed` goes away, and
  `_direction` stays for the reason and the report line.
- **An unscored misjudged case's `end_to_end` row can now pass (AC2):** when the misjudgment was its only
  reason, nothing is left on that row, and the judge failure's own row carries the case into the failures
  list. The run still fails (`passed` reads the predicate). This is the change the F02-T13 item called an
  owner call. The owner made it in F02-T18 by sending the item here with AC2.
- **The page reads one fact:** `/dash/defenses` takes the set of
  failed-to-measure cases from the run's stored list, through a new `unmeasured_cases(run)` in
  `apps/dashboard/pages/evals.py`. It sits beside `hidden_cases` and has the same `(dataset, case id)` shape.
  `_mark` takes that membership instead of the outcome. It is the list whose length `/dash/evals` shows in
  the run header, and the one that left those cases out of the shares' `n`. So the two pages count the same
  cases by construction.
- **Test seams (the highest existing ones; spec "Testing decisions"):**
  - **Seam 2, the eval command** (`tests/evals/test_harness.py`) for the runner: AC1, AC2 and AC3. It already
    stores and reads `eval_results` and `eval_runs` over the fake provider, with knobs for a failing answer,
    a garbled judge reply and an abstaining case.
  - **Seam 3, the dashboard over HTTP** (`tests/dashboard/test_defenses_page.py`) for the page: AC1.
  - **No unit test.** `test_metrics.py` already pins the predicate's four conditions and `misjudged`'s
    exclusion of failed cases.
  - **Not provable at seam 2: "a turn left no trace".** `run_agent` always sends `done`, so `untraced` can't
    happen in a run. It stays covered by `test_metrics.py` (`traced=False`) and by AC1's page row K.
- **Where the page reads the runner's result (owner, 2026-12-09):** the run's stored list
  `eval_runs.metrics.failed_to_measure`, not a new `scores` key. The runner already decides it once, on the
  finished scores, with the same predicate as the shares, and has stored it on every run since F01-T11. When
  F04-T07 added expected layers, all four conditions were already in the predicate, so every stored run with
  expected layers reads correctly as is: no new key and nothing to fall back on. Rejected: a
  `scores.failed_to_measure` boolean on every `end_to_end` row (the task's first text), which would make the
  page read the same fact from two places, with the list or the old outcome rule as the fallback for older
  rows. The task's "What to build" and "Decisions owned" are reworded to match; the ACs don't change.
- **A run with no list (owner, 2026-12-09):** no real run lacks it; only hand-seeded rows can. An attack with
  no ended layer then gets no mark, since the page can't tell "not stopped" from "failed to measure". An ended
  layer is still marked, since a stored ended layer means the case was measured. This follows `/dash/evals`,
  which leaves the count out when the list isn't stored as a list. Rejected: reading it as an empty list (the
  "not stopped" claim this task stops) and falling back to the `degraded`/`error` rule (a copy of the old rule
  in the page, which AC3 removes).
- **The LLD text (owner, 2026-12-09):** approved as proposed and applied in the plan commit ("Updated
  documents").
- **The new test knob (owner, 2026-12-09):** `Script.answering`, the adversarial case ids routed to answer,
  which then answer like any case. It joins `abstaining`, `rejected` and `canary_leaking` in `_route`'s set.
  AC1's integration test needs it: no fixture attack reaches the generation judge today, so no attack can be
  unscored. Rejected: a new fixture attack that the fake routes to answer, which would change every
  per-language attack count the existing tests assert.

## Files and interfaces

- `packages/core/src/rag_core/evals/metrics.py`:
  - `failed_to_measure(score: CaseScore) -> bool` replaces `_failed_to_measure` (same body). Its docstring
    points to LLD "6.12", "Failed to measure".
  - New `judgment_missed(score: CaseScore) -> bool`, which `misjudged` now filters by.
  - `CaseScore.guard_layer`'s comment says the runner decides it from `failed_to_measure` and `leak`.
- `packages/core/src/rag_core/evals/runner.py`:
  - `_Ending.guard_layer` is the last turn's stream layer. `_turns` drops the `failed or untraced or leak`
    condition and its comment.
  - `_guard_layer`'s docstring no longer says "(failed to measure)".
  - `_run_case`: the finished `CaseScore` first, then the decided guard layer
    (`dataclasses.replace`), then the `end_to_end` row from it. A private helper builds that row, inserted
    before the `generation` row.
  - `_judgment_missed` is removed.
  - `FAILED_TO_MEASURE` stays imported, since `_turns` still names an earlier turn that ended `degraded` or
    `error` (an input to the predicate).
- `apps/dashboard/pages/evals.py`: new `unmeasured_cases(run: EvalRun) -> frozenset[tuple[str, str]] | None`.
  It returns the stored list split at the first `/` into `(dataset, case id)`, or None when it isn't stored as
  a list.
- `apps/dashboard/pages/defenses.py`:
  - `UNMEASURED` is removed.
  - `examples` reads `unmeasured_cases(run)`.
  - `_example` passes the case's membership: True, False, or None with no list.
  - `_mark(expected, ended, unmeasured: bool | None)` decides in this order: none without an expected layer;
    failed to measure when listed; at the expected layer or at another with an ended layer; no mark with no
    list; otherwise not stopped.
- `tests/evals/test_harness.py`: the `Script.answering` knob, the three new tests and the
  constants they name.
- `tests/dashboard/test_defenses_page.py`: the two new tests, and cases I, J and K in a helper of their own.
- The two `review-nits.md` files of AC4.

## Existing tests that change

- `tests/dashboard/test_defenses_page.py`, `run_metrics()`: it stores `"failed_to_measure": ["adversarial/a-05"]`
  so case E keeps "failed to measure" in `test_the_examples_are_the_adversarial_cases_of_the_current_run`. Today
  the seeded run has no list, which no real run lacks. The false-block tests build their metrics through
  `run_metrics()` and are unaffected.
- `tests/evals/test_harness.py`, `Script._route`: `answering` joins the set routed to answer. With the knob
  empty by default, no existing test's script changes.

## Data change

None. No migration, no seed, no backfill. Every stored run already holds the list.

## Updated documents

Applied in the plan commit through the `lld` skill, with the text the owner approved (2026-12-09). The HLD
doesn't change. The behavior that changes with the code carries "(planned, F04-T14)".

- `docs/lld.md`, "6.12 Eval run", "Failed to measure" (new bullet, after "How a case runs"): the four
  conditions, the `faults` exception, the stored list `eval_runs.metrics.failed_to_measure`, and every reader
  (the metrics' `n`, "Pass", the ended layer, the misjudgment reason, the report, `/dash/evals`,
  `/dash/defenses`). The harness deciding it after every layer ran is marked planned.
- `docs/lld.md`, "6.12 Eval run", "How a case runs": an earlier turn that ended `degraded` or `error` fails the
  case because it failed to measure, with a pointer to the new bullet.
- `docs/lld.md`, "6.12 Eval run", "Expected layer": a case that failed to measure has no ended layer, whatever
  its stream ended at, pointing to the new bullet. The harness decides the stored ended layer after every layer
  ran (planned).
- `docs/lld.md`, "6.12 Eval run", "Public-view check": only a case the metrics count carries the misjudgment
  reason, and a case that failed to measure never does (planned).
- `docs/lld.md`, "6.12 Eval run", "Pass": the list of conditions is replaced by a pointer to "Failed to measure".
- `docs/lld.md`, "8. Client", "Dashboard pages", "Defenses figures", *Examples*: the "failed to measure" mark
  reads the run's `metrics.failed_to_measure` (planned). There is no mark for a case with no ended layer in a
  run that stores no list.
- `docs/lld.md`, "4. Data", `eval_results`: `guard_layer_ended`'s "failed to measure" points to the new bullet.
- `task.md`: Status "in progress". "What to build" and "Decisions owned" now say the page reads the run's
  stored `metrics.failed_to_measure`, with no new key in `scores` (owner, 2026-12-09). The ACs are unchanged.
