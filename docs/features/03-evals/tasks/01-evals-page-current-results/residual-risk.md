# Residual risk (F03-T01)

| Risk | Why it is accepted | What would show it |
| --- | --- | --- |
| A target's direction (`at_most`) is declared in the dashboard's `eval_catalog.py` while the core decides it (`rag_core/evals/metrics.py`) (T32-22). | The catalog matches the core today; storing the bound needs a harness change and a page change. | A metric's direction changing, or a new upper-bound metric, in `rag_core/evals/metrics.py`. (F02-T32) |
| `_is_metric` reads a group whose member is named `value`, `target`, `passed` or `n` as one metric (T32-23). | No stored group has such a member. | The harness adding a group member with one of those names. (F02-T32) |
| `_flatten` lets a top-level `group.name` key and a `group` member of the same name overwrite each other (T32-24). | The harness writes no such collision. | The harness writing both a dotted top-level key and a group member of that name. (F02-T32) |
| A catalog metric with a target stored as a bare value reads "reported", as if it had no target (T32-25). | The harness writes each target as a mapping; only a hand-edited or malformed row has a bare one. | A malformed stored target from the harness. (F02-T32) |
| `n` and the dataset case counts print as raw ints, while values use `format.count` (T32-36). | Grouping only shows at 1,000 and up, and no eval-set size or `n` reaches it. | An eval set or an `n` of 1,000 or more. (F02-T32) |
