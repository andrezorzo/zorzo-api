# 04: Answer relevancy, context relevancy and correctness

**Status:** in progress

**What to build:** The eval run measures, per language, whether each answer addresses its question (answer relevancy), whether the retrieved passages are relevant to the question (context relevancy) and whether a `facts` answer states the expected fact (correctness), and reports them with the other metrics; they show on `/dash/evals` with their plain sentences. They are reported, not gated, until runs measure them (spec "New metrics").

**Decisions owned:**
- How the three metrics are computed, after a new search for maintained libraries (DeepEval, RAGAS and others) against LLD section 1, "Evals", with the verdict recorded in the plan.
- The judge calls each answered case now costs, which the nightly subset is sized against (05).

**Decisions consumed from other tasks:**
- The metric catalog (01).

**Blocked by:** 01 Evals page with the current results.

- [x] **AC1** · An eval run computes and reports the three metrics per language and stores them with the run's metrics; they don't change the run's verdict.
- [x] **AC2** · A judge failure on these metrics leaves the case unscored, as for faithfulness (LLD "6.12 Eval run", "Eval judge").
- [x] **AC3** · The page shows the three metrics in their layers with their plain sentences, as reported.
- [ ] **AC4** · The task records what a full run then costs in time and in the eval judge's free quota.
- [x] **AC5** · LLD "6.12 Eval run" ("Layers and metrics") and section 1 ("Evals") record the metrics and the library verdict.
