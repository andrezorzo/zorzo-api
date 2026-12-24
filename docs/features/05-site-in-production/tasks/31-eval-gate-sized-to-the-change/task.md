# 31: An activation gate sized to the change

**Status:** in progress

**What to build:** activating a corpus version takes a full pre-release eval run (LLD section 6.1, "Corpus
version"): about 238 cases, one at a time, at 20 to 25 s each on the VPS, so 1.5 to 2 hours before the RAG reads
a changed word, and longer on a bigger eval set. On 2026-12-23 the first production run (`rag_evals --version 2`,
F05-T03) was killed three times before it ran (once with its SSH session, twice by the kernel, F05-T30), and each
kill threw away every case already scored: the run stores its results only at the end. A one-document edit costs
the same as a rewrite of the corpus.

The site's pages don't wait for this: a merge under `domains/zorzo/` rebuilds them at once
(`.github/workflows/site-rebuild.yml`, ADR 0021). The RAG's index does: until the gate passes, answers come from the
previous version.

**Owner's decision (2026-12-23):** the gate is sized to the change. A run that survives a crash was split off to
F05-T32, so this task ships first: the next corpus version (the owner's FAQ review of 2026-12-23, which changes
documents and the eval set's facts) is activated on a short run.
- A candidate whose documents differ from the active version's in a few documents is activated on a short run: the
  cases whose expected sources are in a changed or new document, the eval set's new or changed cases, plus a fixed
  smoke set, about 10 minutes. The full run stays for what the short one can't choose (a changed models config,
  prompt, judge or metric, a removed document, or more than a threshold of changed documents), and runs every night
  over the active version, alerting on a regression instead of blocking.
- Running cases in parallel, up to the providers' rate limits, was considered and left for later: the free tiers'
  limits decide how much it gains.

**Decisions owned:**
- How the short run picks its cases (expected sources, the documents a case's question retrieved last time, or
  both), the smoke set, and the threshold of changed documents above which the run is full.
- Whether a short run's verdict uses the full run's targets, or the gated metrics only over the chosen cases.
- How a case counts as changed in the eval set (its question, expectations or sources), so that the eval set
  version check of LLD section 6.1 accepts a short run over a changed set.
- What the nightly run does on a regression of the active version (an alert, a mode, a rollback proposal).

**Decisions consumed from other tasks:** F05-T30's swap, so a run fits beside the API (planned in the same wave); F05-T05's nightly timer;
LLD section 6.1's activation rules, which this task changes (an LLD update, and an ADR if it passes the three
tests).

**Blocked by:** none. **Blocks:** F05-T32.

- [ ] **AC1** · A candidate that changes one document of the active version is activated on a short run of the
  cases whose expected sources are in that document plus the base set, and a retrieval sweep over every case with
  expected sources, which blocks the activation when a case loses its expected sources or a language's reciprocal
  rank drops by more than `SWEEP_MRR_DROP_MAX`; one that also changes eval cases adds those cases to the short run;
  one that changes the models config, a prompt or the judge needs a full run; checked by tests over the activation
  gate.
- [ ] **AC2** · On the VPS, a one-document change goes from merge to an active version in under 30 minutes (the
  times recorded in this task folder).
- [ ] **AC3** · The weekly full run asks the whole eval set on the active version under the VPS lock, reserving
  against `EVAL_RUN_BUDGET_USD`; a regression opens `eval_regression_full`, which a passing nightly subset run does
  not close, and it never blocks; checked by tests.
