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
