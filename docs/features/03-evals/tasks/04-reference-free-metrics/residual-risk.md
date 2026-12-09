# Residual risk (F03-T04)

| Risk | Why it is accepted | What would show it |
| --- | --- | --- |
| A retrieval case whose search found no passage stays out of `context_relevancy`'s n, while recall counts it as 0. | Changing the metric's denominator moves eval numbers and gates just before launch; revisit after launch. (F02-T18, owner, 2026-12-09) | A retrieval case with no passage in a run, with `context_relevancy` and recall disagreeing about it. |
