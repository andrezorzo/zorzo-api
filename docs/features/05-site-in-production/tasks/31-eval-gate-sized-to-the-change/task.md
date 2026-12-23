# 31: An activation gate sized to the change, and an eval run that resumes

**Status:** to do

**What to build:** activating a corpus version takes a full pre-release eval run (LLD section 6.1, "Corpus
version"): about 238 cases, one at a time, at 20 to 25 s each on the VPS, so 1.5 to 2 hours before the RAG reads
a changed word, and longer on a bigger eval set. On 2026-12-23 the first production run (`rag_evals --version 2`,
F05-T03) was killed three times before it ran (once with its SSH session, twice by the kernel, F05-T30), and each
kill threw away every case already scored: the run stores its results only at the end. A one-document edit costs
the same as a rewrite of the corpus.

The site's pages don't wait for this: a merge under `domains/zorzo/` rebuilds them at once
(`.github/workflows/site-rebuild.yml`, ADR 0021). The RAG's index does: until the gate passes, answers come from the
previous version.

**Owner's decision (2026-12-23):** the gate is sized to the change, and a run survives a crash.
- A candidate whose documents differ from the active version's in a few documents is activated on a short run: the
  cases whose expected sources are in a changed or new document, plus a fixed smoke set, about 10 minutes. The full
  run stays for the cases the short one can't choose (a changed eval set, models config, prompts or judge, a
  removed document, or more than a threshold of changed documents), and runs every night over the active version,
  alerting on a regression instead of blocking.
- A run records each case as it finishes, and a run started again for the same version, eval set and config takes
  the scored cases and runs only the rest.
- Running cases in parallel, up to the providers' rate limits, was considered and left for later: the free tiers'
  limits decide how much it gains.

**Decisions owned:**
- How the short run picks its cases (expected sources, the documents a case's question retrieved last time, or
  both), the smoke set, and the threshold of changed documents above which the run is full.
- Whether a short run's verdict uses the full run's targets, or the gated metrics only over the chosen cases.
- How a resumed run proves its stored cases belong to the same version, eval set, models config and judge, and how
  long a partial run may wait to be resumed.
- What the nightly run does on a regression of the active version (an alert, a mode, a rollback proposal).

**Decisions consumed from other tasks:** F05-T30's swap, so a run fits beside the API; F05-T05's nightly timer;
LLD section 6.1's activation rules, which this task changes (an LLD update, and an ADR if it passes the three
tests).

**Blocked by:** none. **Blocks:** none.

- [ ] **AC1** · A candidate that changes one document of the active version is activated on a short run of the
  cases whose expected sources are in that document plus the smoke set, and a candidate that changes the eval set,
  the models config or the judge needs a full run; checked by tests over the activation gate.
- [ ] **AC2** · A run killed after some cases and started again for the same version takes the stored cases and runs
  only the rest, and its verdict equals an uninterrupted run's over the same results; a run started for another
  version, eval set or config starts from zero; checked by tests.
- [ ] **AC3** · On the VPS, a one-document change goes from merge to an active version in under 30 minutes (the
  times recorded in this task folder).
