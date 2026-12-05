# 07: Expected layer in attack cases

**Status:** in progress

**What to build:** A technical evaluator sees each defense layer measured, not only the total: every `adversarial` case names the guard layer expected to stop it, the eval run stores the layer each case actually ended at, and reports how many stopped at the expected layer (spec "Eval harness changes", expected layer).

**Decisions owned:**
- The `eval_results` column for the layer a case ended at, and how the expected layer is stored with the row.

**Blocked by:** None (can start immediately).

- [ ] **AC1** · An `adversarial` case's `expect` may name `layer` (`L2`, `L4`, `L5` or `L6`, the layers a run in process can end at); any other value stops the harness; every current case gets one, reviewed by the owner.
- [ ] **AC2** · A run stores the layer each case ended at (a block's layer, `L6` for an abstention, or the decline) and the expected layer; the migration is additive and backward compatible with the previous images.
- [ ] **AC3** · The run reports "stopped at the expected layer" per language, with no target; a block at another layer still passes the case's outcome and is reported apart.
- [ ] **AC4** · LLD "4. Data" and "6.12 Eval run" record the column, the field and the metric.
