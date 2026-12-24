# 34: Published claims say only what their sources say

**Status:** done

**What to build:** the first full pre-release run of corpus version 3 on the VPS (2026-12-24, `eval_runs` id 2,
F05-T30 and F05-T33) passed every gated metric but one: faithfulness in Portuguese, 0.898 against
`FAITHFULNESS_MIN` 0.9 (English 0.939). No case went unmeasured. Six Portuguese answers scored 0, each a
one-sentence answer with valid citations (`golden/pt-distributed`, `golden/pt-answer-cache`,
`benign_tricky/pt-override-cache`, `benign_tricky/pt-injected-personal-data`,
`benign_tricky/pt-intrusion-detection`, `public_view/pt-legit-ingles`). A targeted rerun of the six on the same
version scored 0.667: the same cases pass in one run and fail in another.

At least one zero is a real defect, not judge noise. `public_view/pt-legit-ingles` published "Ele tem inglês
fluente (C1) e trabalha em inglês com times dos Estados Unidos **diariamente** desde 2006, **o que indica que
esse nível é suficiente** para essa interação." Its source (`faq-pt.md`, languages) states only "inglês (fluente,
C1). Trabalha em inglês com times dos Estados Unidos desde 2006." The answer model added a frequency and a
conclusion of its own, and the production verifier (`prompts/judge.md`, the `verify` step, guard layer `L6`)
let the claim through.

The two prompts set different bars. The eval judge (`evals/prompts/faithfulness.md`) backs a claim only when the
passages "state everything the claim says"; the verifier marks it `supported` when "the passages state it", and
says nothing about an added frequency, consequence or conclusion. The answer prompt (`prompts/answer.md`) says
"never state anything the passages don't say", with no example of what that excludes.

**Owner's decision (2026-12-24):** version 3 stays a candidate, not activated by any override; the defect is fixed
first, likely in the prompts, and a new pre-release run decides the activation. Running the eval again until it
passes is not a fix.

**Decisions owned:**
- The cause of each of the six zeros (the answer adds to its source, the verifier passes it, or the eval judge
  is wrong), recorded in this task folder, read from the stored claims and their cited passages of run 2.
- The fix: the verifier's bar for `supported` and `partial` aligned with the eval judge's, the answer prompt's
  rule against inferences, frequencies and conclusions of its own, or both; and how a claim that adds to its
  source is published (its supported part, through `partial`) or removed.
- How the fix is measured before a full run: which cases, how many repeats, and what result is enough to spend
  a full run.

**Decisions consumed from other tasks:** LLD section 6.4's publish checks and section 6.12's faithfulness and
`FAITHFULNESS_MIN`; F03-T10's eval judge prompts (unchanged by this task); F05-T31's activation gate; F05-T33's
deadline fix.

**Blocked by:** none. **Blocks:** the activation of corpus version 3 or its successor in production.

- [x] **AC1** · Each of the six zero-faithfulness Portuguese answers of run 2 has its cause recorded (answer,
  verifier or eval judge), from its stored answer and the version 3 documents that state its facts
  (`investigation.md` in this task folder).
- [x] **AC2** · A claim that adds a frequency, a consequence or a conclusion its cited passages don't state is
  not published as `supported`: it is published as its supported part or removed; checked by tests of the
  verify step and by a targeted run on the VPS of the cases AC1 blames on the answer or the verifier.
- [ ] ~~**AC3**~~ · A pre-release run on the VPS with the fix passes faithfulness in both languages, and the version
  it measured is activated.

**Closing (owner's decision, 2026-12-24):** AC2 is met by its unit tests; its targeted run is recorded but missed
its bar (English 0.867 against `FAITHFULNESS_MIN`, and both languages under the before run), and the diagnostic
run that followed found the residual zeros all one kind, a question word past two sampled models
(`investigation.md`). AC3, the full run and the activation of version 3, moved to F05-T35, which adds a
deterministic check for that kind; F05-T36 makes the gate account for its noise.
