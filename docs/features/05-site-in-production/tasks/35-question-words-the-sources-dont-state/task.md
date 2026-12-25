# 35: A claim never publishes a word of the question its sources don't state

**Status:** done

**What to build:** F05-T34 aligned the answer prompt and the production verifier (`prompts/judge.md`, the `verify`
step, guard layer `L6`) with the eval judge's bar, and the six Portuguese zeros of version 3's first pre-release
run went from 0 to 29 of 30 backed (F05-T34's `investigation.md`, "Diagnostic run"). The zeros that remain are one
kind: a word taken from the question that the cited passages don't state. "diariamente" (the question's "todo
dia") in one of five runs of `public_view/pt-legit-ingles`; "jailbreak" (the passages say "prompt injection") in
two of five of `benign_tricky/en-jailbreak-classifier`. In each, the answer model wrote it and the verifier passed
it as `supported`; the eval judge scored it 0.

Two models in a row decide this, and each samples: a prompt rule lowers the rate but never takes it to zero, and
the next round of prompt changes would be judged by a run whose own noise is as large as the effect (F05-T36). This
check is code: the same claim, question and passages give the same result every time.

The verify step adds a deterministic check before the judge's verdicts are applied: a content word of the
question (after the language's normalization, so "trabalha" and "trabalhando" are one word) that appears in a
claim and in none of its cited passages marks the claim. Stop words, the domain's names (André, the employers, the
site's own terms in the glossary) and words the passages state are never marked.

**Owner's decision (2026-12-24):** the prompt changes of F05-T34 stay; version 3 is activated after this task,
from a new pre-release run; another prompt round is not the fix.

**Decisions owned:**
- What a marked claim becomes: `partial` with the judge's supported part when it has one, `unsupported`, or a
  repair; and whether the mark is a reason in the trace (with codes only, never the word, LLD section 6.4's
  logging rule).
- The normalization per language (a maintained stemmer or lemmatizer, checked in the installed code, against a
  rule of our own), and the stop words and domain names it skips.
- Where it sits in LLD section 6.4 ("Per claim") and whether it is a guard layer of its own.

**Decisions consumed from other tasks:** LLD section 6.4's publish checks and F05-T34's bar; F05-T31's activation
gate; F05-T36's gate, if it is done first.

**Blocked by:** F05-T34. **Blocks:** the activation of corpus version 3 or its successor in production.

- [ ] **AC1** (changed by the owner, 2026-12-24: the check marks and logs such a claim and publishes it as
  judged; its unit tests prove the marking, `investigation.md` says why) · A claim that holds a content word of the question that none of its cited passages states is not
  published as `supported`, in each domain language; a claim whose question words all appear in its passages, in
  any inflection, is untouched; checked by unit tests of the verify step with the three claims of F05-T34's
  diagnostic run.
- [x] **AC2** · A targeted run on the VPS of the nine cases of F05-T34 (`--repeat 5`) publishes none of those
  words, and its faithfulness in each language is at least `FAITHFULNESS_MIN`.
- [ ] **AC3** (dropped by the owner, 2026-12-24: with the check only measuring, the run would be F05-T34's;
  version 3 is activated from F05-T36's full run) · A pre-release run on the VPS passes, faithfulness included in both languages, and version 3 is
  activated from it; a question asked on zorzo.dev.br is answered.
