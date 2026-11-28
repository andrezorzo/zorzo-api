# 17: Eval set version at activation

**Status:** in progress

**What to build:** Visitors see no change. A corpus version goes live in production only when its linked eval run measured the eval set the repository being deployed holds: a changed dataset or a changed eval judge prompt forces a new eval run before activation, so a version is never activated on a run made with an older ruler or older questions. Added after the breakdown, from the F01 nit cleanup (zorzo-api #54, F01-T11 `review-nits.md`, "From the cleanup reviews"); owner's decision, 2026-11-28 ("option B").

**Decisions consumed from other tasks:** The activation gate (`activation_refusal`, `ActivationGate`) and the stored run's `eval_runs.dataset`, which holds the eval set version (11, LLD "6.1 Corpus version" and "6.12 Eval run"); the eval set version hashing the judge prompt `prompts/faithfulness.md` as well as the dataset files (zorzo-api #54).

**Blocked by:** 11 Eval harness and activation gate; the F01 nit cleanup's second wave (zorzo-api #54, `chore/nits-second-wave`), merged first.

- [ ] **AC1** · In production, a candidate whose linked passing run recorded another eval set version than the repository's is refused: the command exits 1 naming both versions, and the version stays `candidate`; a run of the same eval set version still activates.
- [ ] **AC2** · A gated activation computes the repository's eval set version at startup, from the domain package's `evals/` folder, as the eval command does, next to the models file, limits and prompts it already reads; an eval set that can't be loaded stops the command before any change, naming the file.
- [ ] **AC3** · With `APP_ENV=local`, activation is unaffected: it needs no eval run and doesn't load the eval set.
- [ ] **AC4** · The reviewer finds the rule in LLD "6.1 Corpus version": the linked run's eval set version must equal the repository's (section 6.12).
