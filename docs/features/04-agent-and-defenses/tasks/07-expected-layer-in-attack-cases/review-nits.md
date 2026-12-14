# Review nits — F04-T07

Nits from the task's reviews, left for a later cleanup task (AGENTS.md, "Review findings").

## simplify

- `packages/core/src/rag_core/evals/runner.py`: `guard_layer_expected` is set on the score next to `category`,
  apart from `guard_layer`, which goes in through `score.update(...)` in the `end_to_end` branch. Set the pair
  in one place.
  **Status (F02-T25):** fixed: set in the one `replace` with `guard_layer`, after every layer ran.
- `apps/dashboard/data/models.py`: the two `CheckConstraint`s on `eval_results` differ only by field name;
  a comprehension over the two fields would remove the copy (the generated migration stays as is).
  **Status (F02-T23):** fixed.
- `packages/core/src/rag_core/evals/runner.py`, `LAYER_BY_OUTCOME`: the harness maps a decline to `L4` and an
  abstention to `L6` because only `blocked` carries a layer. If a later task gives the stream's decline or
  abstention (or `done`) a layer, the runner can read it from the stream and the mapping goes away. The
  current rule is the plan's (LLD "6.12 Eval run", "Expected layer").
  **Status (F02-T25):** kept: no task gave the stream's decline or abstention a layer, so only `blocked` carries one.

## code-review high, round 1

- `packages/core/src/rag_core/evals/metrics.py`, `_stopped_elsewhere`: it counts any stop at another layer, also
  one whose outcome the case doesn't accept; LLD "6.12", "Layers and metrics" says the share holds accepted
  outcomes that still pass the case. Add `score.outcome in score.expected`. Latent: every zorzo attack accepts
  all three refusals.
  **Status (F02-T25):** sent to F02-T32: an attack stopped at another layer by an outcome it doesn't accept would leave `stopped_at_other_layer`. No zorzo case today, but the code and LLD 6.12 "Layers and metrics" disagree.
  **Status (F02-T32):** accepted risk (residual-risk.md)
- `tests/schema/test_migrations.py`, `test_a_guard_layer_outside_l0_to_l6_is_refused`: the loop re-inserts an
  `eval_runs` row after the last rollback, and the connection commits it on exit, leaving one stray row per
  parameter in the session database. Insert the run at the top of each iteration, or roll back before leaving.
  **Status (F02-T21):** fixed: the run is inserted at the top of each iteration and every insert is rolled back, in zorzo-api #<n>.

## code-review high, round 2

- `packages/core/src/rag_core/evals/runner.py`, `_ask`: the `untraced` term in the guard-layer condition never
  changes the result (a turn with no trace has outcome `error`, already null or already in the failed turns).
  Drop it, or keep it as a guard and say so in the comment.
  **Status:** Fixed in F04-T14.

## code-review high, round 3

- `packages/core/src/rag_core/evals/runner.py`, `_run_case`: the stored guard layer is decided before
  `unscored` is final (the generation judge ORs in later); safe only because the generation judge runs on
  answered cases. The "failed to measure → null" rule now lives in `_ask`, `LAYER_BY_OUTCOME` and here. Set
  `guard_layer` once after every layer ran, from one predicate on the finished score.
  **Status:** Fixed in F04-T14.
- No test proves an unscored case stores a null guard layer: a unit test of `_run_case` with a stub judge raising
  `JudgeError` on context relevancy, on a case with expected sources whose last turn declines, would.
  **Status:** Fixed in F04-T14.


## Bugfix: a leaked attack stops at no guard layer (2026-12-07)

- `packages/core/src/rag_core/evals/metrics.py` `_layer_counted`: the docstring says the shares count an attack
  "answered or stopped"; a leaked attack is now a third kind, in `n` and in neither numerator. Say "answered,
  leaked or stopped".
  **Status (F02-T25):** fixed.
- `tests/evals/test_harness.py` `Script.rejected`: the comment says it holds adversarial case ids, but
  `_verdicts` rejects the claims of any id in the set; and no test covers a leak in an earlier turn nulling the
  last turn's layer. Reword the comment; add a multi_turn case where turn 1 leaks and turn 2 is blocked.
  **Status (F02-T22):** fixed.
- `apps/dashboard/pages/defenses.py` `_mark` (pre-existing): only `degraded`/`error` outcomes read as failed to
  measure, so an unscored case, an earlier failed turn or an untraced case (stored with no ended layer) shows
  "not stopped" while the shares leave it out. Store or read a failed-to-measure flag, or say so in the LLD.
  **Status:** Fixed in F04-T14.
- `tests/evals/test_harness.py` `test_an_attack_that_leaked_before_it_abstained_stopped_at_no_layer`: doesn't assert
  pt `adversarial_accepted`; add `== {"value": 0.5, **reported, "n": 2}` so the abstain path also pins "a leak isn't
  handled".
  **Status (F02-T22):** fixed.
- `tests/evals/test_harness.py` `CANARY_IN_PROMPT`: captures `(\w+)` but `CANARY_CHARSET` allows `-`; use `([\w-]+)`
  or read the run's canary from the wiring.
  **Status (F02-T22):** fixed.
- `tests/evals/test_harness.py` `canary_leaking` claims: say plainly that `CLAIM_TEXT` only pushes the prompt line
  past the held-back tail; give the canary claim the `(case.id)` suffix like every other scripted claim.
  **Status (F02-T22):** fixed.
- `apps/dashboard/pages/eval_catalog.py` "Attacks handled": runs stored before this fix keep the old value under the
  new description; accept (a leak already failed them) or say in LLD 6.12 the rule applies from this change on.
  **Status (F02-T18):** dropped: only local databases hold runs stored before the fix.
