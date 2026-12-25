# 36: A faithfulness gate that knows its own noise

**Status:** in progress

**What to build:** the activation gate compares one pre-release run's faithfulness, per language, with
`FAITHFULNESS_MIN` 0.9 (LLD sections 6.1 and 6.12). The number has three sources of chance: the answer model, the
production verifier and the eval judge, each a sampled model. On 2026-12-24 two targeted runs of the same nine
cases with the same image differed by 0.05 in Portuguese (0.917 and 0.967, F05-T34's `investigation.md`), and the
eval judge, given the same claim and passages, changed its verdict in about one call in four on claims near its
bar (the provider check, same file). A full run holds about 120 answered cases per language, most of them one
claim: at a true faithfulness of 0.92 its 95% interval is about ±0.05, so the gate can't tell 0.92 from 0.88, and
a run that passes or fails says as much about chance as about the change.

**Owner's decision (2026-12-24):** rerunning until a run passes is not a fix; the gate must account for its noise.

**Decisions owned:**
- The eval judge's faithfulness verdict by majority of three calls on the same input (or another way to remove
  its own sampling), its cost against `run_budget_usd` (about US$0.15 more per full run), and whether the other
  judgments do the same.
- How a run reports faithfulness: the value with its interval, per language.
- The activation rule: what the interval is compared with (`FAITHFULNESS_MIN`, the active version's last run, or
  both), what a result inside the band decides, and which other gated metrics get the same treatment.
- Whether the judge agreement check (F03-T10) is re-measured under the majority vote.

**Decisions consumed from other tasks:** LLD section 6.1's activation gate and F05-T31's sizing; section 6.12's
targets and eval judge; F03-T10's judge prompts (unchanged).

**Blocked by:** none. **Blocks:** none (F05-T35 can activate version 3 under today's gate).

- [x] **AC1** · The eval judge's faithfulness verdict on a claim is the majority of three calls; a test with a fake
  judge that answers 1, 0, 1 scores the claim backed, and one that fails a call follows LLD 6.12's failure rule.
- [x] **AC2** · A run's report and stored summary show each language's faithfulness with its 95% interval, and
  the activation gate decides by the rule this task sets; checked by unit tests at the interval's edges.
- [ ] **AC3** · On the VPS, the same version's run, made twice, gives the same activation verdict, with the
  intervals recorded in this task folder.
  *(After the merge and the deploy, per the plan: the task stays in progress until `noise-check.md` lands.)*

**Changed in review (owner's decisions, 2026-12-25):** faithfulness reads its interval only from
`EVAL_INTERVAL_MIN_N` (30) answers in a language, by value under it (LLD 6.12 "Pass"); a stage run's results file
keeps each gated rate's interval, and zorzo-site accepts and shows it.
