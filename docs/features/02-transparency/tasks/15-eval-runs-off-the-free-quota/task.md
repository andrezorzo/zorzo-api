# 15: Eval runs off the free quota

**Status:** in progress

**What to build:** A full eval run finishes with every case measured, without spending the free model quota the
visitors' answers depend on. Task 14's closing run (`eval-run.md`, run 1, 2026-12-07) failed because Groq's free
quota ran out 15 minutes in: Groq's free plan allows each model 200K tokens and 1,000 requests a day per organization,
and route, answer and the eval judge all drew from it, so 63 of 218 cases failed to measure. No chain order fits a
full run in that quota. The eval judge moves off Groq, and eval runs (pre-release and nightly) call the paid entry
first, within the run budgets that already exist, while the visitors' chains stay on the free entries. Owner's
decision, 2026-12-07.

**Decisions owned:**
- The eval judge's model and provider, outside Groq's free quota, with its agreement check.
- How an eval run puts the paid entry first while the production chains keep their order, and what a full run then
  costs against `run_budget_usd` and `nightly_run_budget_usd`.

**Decisions consumed from other tasks:**
- The chain order per stage (14).
- The run budgets and the nightly run (F03-T05).

**Blocked by:** 14 Model eval per stage.

- [ ] **AC1** · The eval judge runs on a model outside Groq's free quota, and its agreement check against the
  owner's labels is recorded in the task folder.
- [ ] **AC2** · Pre-release and nightly eval runs call the paid entry first in every stage, within their run budgets;
  the production chains keep task 14's order.
- [ ] **AC3** · A full eval run with this setup is recorded in the task folder, in the format of task 14's
  `eval-run.md`, with its time and cost; the candidate version is activated only if it passes (moved from task 14's
  AC5, owner's decision, 2026-12-07).
