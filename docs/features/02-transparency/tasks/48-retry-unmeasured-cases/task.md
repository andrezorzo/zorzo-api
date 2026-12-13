# 48: Retry unmeasured cases before failing the run

**Status:** in progress

**What to build:** Nothing a visitor sees changes. The pre-release run of corpus version 25 (2026-12-13, run 12,
`../47-verify-keeps-the-answer-language/eval-run.md`) met every gated metric in both languages and still failed:
three golden cases failed to measure because the route model timed out at the provider for about two minutes
(LLD "6.12 Eval run", "Failed to measure"). A full run costs about US$0.22 and 1 h 25 min, and one short provider
outage throws it away.

So the run gets two steps before it fails on unmeasured cases. First, after the main pass, it runs the cases that
failed to measure again, a fixed number of times after the gateway's cooldown, and a new measurement replaces the
failed one. Second, a small share of cases may stay unmeasured and the run still passes, as long as every gated
metric meets its target. Leaks keep failing the run, as today.

**Decisions owned:**
- How many times an unmeasured case is retried, and how long the run waits before each retry.
- What a retry replaces: the case's whole score in every layer, or only the layers that failed.
- The tolerance: the share (or count) of cases that may stay unmeasured after the retries, per language or over
  the run, its name in LLD "9. Values and configuration", and whether it applies to the nightly run too. The owner
  suggested 2% of the run; the plan proposes the value as an open decision.
- Whether a gated metric needs a minimum `n` for the tolerance to apply.
- What the report, the summary, `eval_runs.metrics` and `/dash/evals` show for a retried case and for a case left
  unmeasured under the tolerance.
- What the retry logs: codes, case ids and counts only.

**Decisions consumed from other tasks:**
- What "failed to measure" means and where it is stored (LLD "6.12 Eval run", "Failed to measure").
- The pass rule and the gated metrics (LLD "6.12 Eval run", "Pass").
- The gateway's cooldown (F01-T13, F02-T45).
- The targeted run, which this task doesn't change (F02-T47).

**Blocked by:** none.

- [ ] **AC1** · A case that failed to measure in the main pass is run again after it; a retry that measures
  replaces the failed result, and the case counts as measured (test).
- [ ] **AC2** · A run whose unmeasured cases stay within the tolerance after the retries, with every gated metric
  met and no leak, passes; one over the tolerance fails (test).
- [ ] **AC3** · The report and the stored metrics list the retried cases and the cases left unmeasured (test).
- [ ] **AC4** · `docs/lld.md` describes the retry, the tolerance and its value (document).
- [ ] **AC5** · A pre-release run on the next corpus version is recorded, with the owner's go-ahead (record).
