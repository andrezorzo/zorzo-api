# Review nits — F04-T07

Nits from the task's reviews, left for a later cleanup task (AGENTS.md, "Review findings").

## simplify

- `packages/core/src/rag_core/evals/runner.py`: `guard_layer_expected` is set on the score next to `category`,
  apart from `guard_layer`, which goes in through `score.update(...)` in the `end_to_end` branch. Set the pair
  in one place.
- `apps/dashboard/data/models.py`: the two `CheckConstraint`s on `eval_results` differ only by field name;
  a comprehension over the two fields would remove the copy (the generated migration stays as is).
- `packages/core/src/rag_core/evals/runner.py`, `LAYER_BY_OUTCOME`: the harness maps a decline to `L4` and an
  abstention to `L6` because only `blocked` carries a layer. If a later task gives the stream's decline or
  abstention (or `done`) a layer, the runner can read it from the stream and the mapping goes away. The
  current rule is the plan's (LLD "6.12 Eval run", "Expected layer").

## code-review high, round 1

- `packages/core/src/rag_core/evals/metrics.py`, `_stopped_elsewhere`: it counts any stop at another layer, also
  one whose outcome the case doesn't accept; LLD "6.12", "Layers and metrics" says the share holds accepted
  outcomes that still pass the case. Add `score.outcome in score.expected`. Latent: every zorzo attack accepts
  all three refusals.
- `tests/schema/test_migrations.py`, `test_a_guard_layer_outside_l0_to_l6_is_refused`: the loop re-inserts an
  `eval_runs` row after the last rollback, and the connection commits it on exit, leaving one stray row per
  parameter in the session database. Insert the run at the top of each iteration, or roll back before leaving.
- The fix for a failed-to-measure run storing a guard layer (an earlier turn degraded or failed, or a turn with
  no trace, now stores null) is asserted on the multi-turn case whose earlier turn degrades; that case's last
  turn answers, so the assertion would hold without the fix. A discriminating test needs the fake to make a
  non-adversarial last turn abstain. Accepted gap; the code path is two lines.

## code-review high, round 2

- `packages/core/src/rag_core/evals/runner.py`, `_ask`: the `untraced` term in the guard-layer condition never
  changes the result (a turn with no trace has outcome `error`, already null or already in the failed turns).
  Drop it, or keep it as a guard and say so in the comment.
- The round-2 fix (a case the eval judge left unscored stores no guard layer) has no discriminating test: the
  retrieval judge runs only on cases with expected sources, which are answered in the fixtures, and the
  generation judge only on answered cases, which store none. Accepted gap; the code path is one line.
