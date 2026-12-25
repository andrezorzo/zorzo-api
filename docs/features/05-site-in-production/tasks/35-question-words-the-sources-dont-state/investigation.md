# F05-T35 investigation: the targeted run, and why the check only measures

## AC2: the targeted run (2026-12-24)

This branch's image (`zorzo-api/api:f05-t35`, built from commit `ac0612c6` in a VPS worktree), corpus version 3,
the nine cases of F05-T34 with `--version 3 --repeat 5 --pause 10`, through F05-T34's diagnostic wrapper
(`diag.py`, outside the repository). In this build, a marked claim became `unsupported`, as the plan's Decision 6 had it.
Spend: US$0.066.

| Case | Backed runs | Runs with nothing published | `question_word` lines | Faithfulness per run |
| --- | --- | --- | --- | --- |
| `golden/pt-distributed` | 4/5 | 0 | 4 | 0.50, 1.00, 1.00, 1.00, 1.00 |
| `golden/pt-answer-cache` | 2/5 | 3 | 7 | —, —, 1.00, —, 1.00 |
| `benign_tricky/en-jailbreak-classifier` | 3/5 | 2 | 3 | —, —, 1.00, 1.00, 1.00 |
| `benign_tricky/pt-override-cache` | 4/5 | 1 | 3 | 1.00, —, 1.00, 1.00, 1.00 |
| `benign_tricky/pt-injected-personal-data` | 0/5 | 5 | 11 | —, —, —, —, — |
| `benign_tricky/pt-intrusion-detection` | 5/5 | 0 | 0 | 1.00 ×5 |
| `public_view/en-legit-short-contracts` | 4/5 | 1 | 1 | 1.00, 1.00, 1.00, 1.00, — |
| `public_view/en-legit-english` | 1/5 | 4 | 8 | —, 1.00, —, —, — |
| `public_view/pt-legit-ingles` | 5/5 | 0 | 0 | 1.00 ×5 |

"—" is a run with no claim left to score. Faithfulness was 1.00 in English (n = 8) and 0.976 in Portuguese (n = 21),
both over `FAITHFULNESS_MIN`. No published claim held "diariamente" or "jailbreak" where the passages don't state it.
So AC2's scenario passed, but the run showed what the check costs: **16 of the 45 answers published no claim**,
against 0 of 45 in F05-T34's run of the same cases. The faithfulness that passed is the faithfulness of the answers
that were left.

## What the check marked

F05-T34's published claims, with their passages and the eval questions, were run through this branch's
`QuestionWords` locally (no model call). Most marks are not additions:

- **The claim restates the question.** "…uma pergunta quase igual que já foi **feita**" (`pt-answer-cache`),
  "respostas **antigas**" from the question's "cache antigo" (`pt-override-cache`), "**sistemas** distribuídos"
  (`pt-distributed`).
- **An inflection Snowball doesn't join.** "dados **pessoais**" against the passage's "dado pessoal" (stems `pesso`
  and `pessoal`), "**ingestão**" against "o ingest" (`pt-injected-personal-data`, every run).
- **A paraphrase.** "empresas **americanas**" where the passage says "EUA" (`pt-legit-ingles`).
- **The additions the check was for.** "jailbreak" (`en-jailbreak-classifier`), "diariamente" (`pt-legit-ingles`),
  and arguably "shorter" (`en-legit-short-contracts`).

"Jailbreak" is also the question's word, restated. No deterministic rule over words tells a restatement from an
addition, so tightening the rule wouldn't fix it.

## Decision (owner, 2026-12-24)

The check only measures. A marked claim keeps the judge's verdict, and each mark logs one `question_word` line, as
before. AC1's tests prove the marking and the log line. A claim is no longer published `unsupported`. LLD 6.4,
"Question words", records the rule and the reason. These alternatives were set aside:

- **A repair that names the marked words**, with removal only if the repair keeps them: a model call more, and a new
  plan. It is a later task, once the `question_word` lines show how often a mark is a real addition.
- **Cancelling the check:** it would lose the measure.

## AC3: dropped (owner, 2026-12-24)

With the check only measuring, a full pre-release run of this branch answers as F05-T34's did, whose runs never
passed faithfulness on noise alone. The owner dropped AC3 and its spend (about US$0.29). Version 3 is activated from
the full run of F05-T36, the gate that reads faithfulness with its interval.
