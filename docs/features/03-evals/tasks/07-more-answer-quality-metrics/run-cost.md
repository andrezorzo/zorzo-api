# F03-T07 cost of a full run (AC4)

The task adds no model call, so no real run was made for this record: what a full run costs follows from what the
three optional metrics read. The first real values come from the next pre-release run.

- **Eval judge calls:** the three metrics add 0 per case: format adherence reads the agent gateway's call records
  of the last turn, and tokens and cost per answer read the in-memory trace. So 0 added per full run (238 cases) and
  0 per nightly run (26 cases). The nightly subset (task 05) needs no resizing, and its coverage rule asks nothing
  new of it: a case expecting only `answered` covers each of the three, as faithfulness already requires.
- **Time:** they add only reads of in-memory call records and traces, with no model call. A full run stays at
  pre-release run 13's time (about 1 h 15 min at `--pause 10`; F02-T48's `eval-run.md`), and a nightly run as it is.
- **The eval judge's spend:** no new judge call, so no change to the spend against `EVAL_RUN_BUDGET_USD` or
  `NIGHTLY_RUN_BUDGET_USD`. The eval judge is a paid OpenRouter model and draws on no free quota (LLD "6.12 Eval
  run", "Eval judge").
- **What the new cost metric reports:** the run's real spend per answered case, with the paid model first
  (`EVAL_PAID_FIRST`), summed over the trace's model calls (route, tools, assess, answer and its retries, verify,
  repair); the eval judge's calls are never in it. It is not what a visitor's free answer costs.
- **The local retrieval check of the corpus change:** the owner's, after the posts `evals-layers-and-metrics-en` and
  `-pt` get their new section (plan, "Decisions", "Corpus posts"). To be recorded here: a local retrieval-layer run on
  `golden` and `facts` before and after, with no case losing its expected sources.
