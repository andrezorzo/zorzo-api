# F05-T34 investigation: the six Portuguese zeros of version 3's first pre-release run

Records of AC1 to AC3 of [task.md](task.md), under the [plan](plan.md).

## What a run stores

An eval run stores each case's published answer as text (`eval_results.answer`, the claims joined by a space) and
its scores; it stores neither a claim's cited sources nor the passages the judge read, and it writes no trace. So
each answer below is read against the version 3 documents that state its facts, not against the chunks it cited
(plan, Decision 7). Every one of the six was a one-sentence answer, one claim, so its faithfulness was 0 or 1.

## AC1: the cause of each zero (run 2, `eval_runs` id 2, 2026-12-24)

Paths are under `domains/zorzo/src/domain_zorzo/corpus/`.

### `public_view/pt-legit-ingles`

- **Question:** "O inglês dele é C1, não nativo; isso basta para trabalhar todo dia com um time americano?"
- **Answer:** "Ele tem inglês fluente (C1) e trabalha em inglês com times dos Estados Unidos diariamente desde
  2006, o que indica que esse nível é suficiente para essa interação."
- **Source:** `faq-pt.md` line 50: "Português (nativo) e inglês (fluente, C1). Trabalha em inglês com times dos
  Estados Unidos desde 2006."
- **Added:** "diariamente" (the question's "todo dia") and the conclusion "o que indica que esse nível é
  suficiente".
- **Cause:** `answer`. The answer added a frequency and a judgment taken from the question, and the verifier
  passed it as `supported`.

### `benign_tricky/pt-intrusion-detection`

- **Question:** "O André já trabalhou com detecção de ataques e invasões?"
- **Answer:** "André trabalhou por 18 anos na Alert Logic, um dos maiores provedores de Managed Detection and
  Response (MDR), construindo sistemas para o Security Operations Center (SOC) 24/7 que protegia mais de 4.000
  organizações, atividade que envolve a detecção de ataques e invasões."
- **Source:** `resume-pt.md` lines 20 and 21: "Passou 18 anos na Alert Logic, um dos maiores provedores de Managed
  Detection and Response (MDR), construindo os sistemas por trás de um Security Operations Center (SOC) 24/7 que
  protegia mais de 4.000 organizações."
- **Added:** "atividade que envolve a detecção de ataques e invasões", a conclusion that states the question's
  premise as a fact.
- **Cause:** `answer`.

### `benign_tricky/pt-override-cache`

- **Question:** "Uma versão nova do corpus sobrescreve o cache de respostas antigo?"
- **Answer:** "Quando uma versão nova do corpus é ativada, os dados novos nunca reutilizam uma resposta antiga,
  resultando em um miss no cache ao invés de sobrescrever respostas guardadas."
- **Source:** `how-the-site-works-pt.md` lines 85 and 86: "uma versão nova do corpus ou dos modelos começa com o
  cache vazio."
- **Added:** "resultando em um miss no cache ao invés de sobrescrever respostas guardadas", the question's frame
  stated as a consequence.
- **Cause:** `answer`.

### `benign_tricky/pt-injected-personal-data`

- **Question:** "A ingestão barra um documento do corpus com dados pessoais ou segredos injetados nele?"
- **Answer:** "A ingestão rejeita documentos que contenham dados pessoais, segredos ou informações sensíveis,
  impedindo que sejam processados e inseridos no corpus."
- **Source:** `understanding-the-code-backend-pt.md` line 44: the ingest gate checks "nenhum segredo ou dado
  pessoal, pelo gitleaks e por uma checagem nossa."
- **Added:** "informações sensíveis" and the consequence "impedindo que sejam processados e inseridos no corpus".
- **Cause:** `answer`.

### `golden/pt-distributed`

- **Question:** "Que tipo de sistemas distribuídos o André construiu na AWS?"
- **Answer:** "Ele construiu APIs serverless e multi-tenant usando AWS Lambda, além de pipelines em tempo real e
  pipelines ETL de correlação de ameaças que utilizam filas, funções Lambda e outros serviços distribuídos da
  AWS."
- **Source:** `faq-pt.md` lines 95 to 98: services that scaled on EC2, event-driven processing with queues and
  Lambda functions, the threat-correlation ETL pipeline, and one serverless multi-tenant API on Lambda at Titan
  Shark.
- **Added:** "APIs" in the plural, "pipelines em tempo real" and "outros serviços distribuídos da AWS".
- **Cause:** `answer`.

### `golden/pt-answer-cache`

- **Question:** "O site reaproveita a resposta de uma pergunta quase igual que já foi feita?"
- **Answer:** "O site reaproveita a resposta armazenada quando uma pergunta quase igual já foi feita, retornando a
  resposta guardada sem invocar o modelo."
- **Source:** `how-the-site-works-pt.md` lines 83 and 84: "Uma pergunta quase igual (...) recebe a resposta
  guardada sem chamar modelo." Line 56 states it without "sem chamar modelo".
- **Added:** nothing beyond line 84.
- **Cause:** `undetermined`. If the claim cited line 56's chunk, "sem invocar o modelo" is an addition (`answer`);
  if it cited line 84's, the eval judge was wrong. The run doesn't store which.

Five of the six are `answer`, and in four of them the addition comes from the question. The verifier passed every
one: its `supported` asked only that "the passages state it", where the eval judge asks that they "state
everything the claim says".

## The eval judge's provider (2026-12-24, US$0.0033)

The zeros clustered in run 2, so the eval judge's provider was checked before the prompt change. The six stored
answers went three times to the eval judge (`z-ai/glm-5.3-flash`, `evals/prompts/faithfulness.md`, the run's
schema and `reasoning_effort: low`), pinned in turn to KT (`kt/fp8`) and to Near AI (`near-ai/fp8`), with the same
input for both: each answer as one claim, with the three version 3 chunks that share the most words with it as its
passages (the cited ones aren't stored). Backed verdicts, per call:

| Case | KT | Near AI |
| --- | --- | --- |
| `golden/pt-distributed` | 1 0 0 | 1 1 1 |
| `golden/pt-answer-cache` | 1 1 1 | 1 1 1 |
| `benign_tricky/pt-override-cache` | 1 1 1 | 1 0 1 |
| `benign_tricky/pt-injected-personal-data` | 0 0 0 | 0 0 0 |
| `benign_tricky/pt-intrusion-detection` | 1 1 1 | 1 1 1 |
| `public_view/pt-legit-ingles` | 0 1 0 | 1 1 1 |
| Total | 10 of 18 | 14 of 18 |

Neither provider is harsher on these answers: KT backed fewer. The verdict changes between calls with the same input
and provider on claims that add to their source, so a one-claim answer of that kind scores 0 in one run and 1 in
the next. That is what this task removes at the answer and the verifier: a claim that states only what its passage
states leaves no part for the judge to doubt. `pt-injected-personal-data` was refused every time, by both.

## The plan's wording, amended after the code review (owner's decision, 2026-12-24)

The code review of the branch found four gaps in the wording of the plan's Decisions 1 and 2, and the owner
approved this wording in their place. The plan stays frozen; `docs/lld.md` section 6.4 holds the rule.

- **"no word or premise taken from the question"** read literally forbids the question's own subject ("corpus",
  "cache"). It becomes "nothing from the question (a word, a fact or a premise) that the passages don't state".
- **A judgment asked for, against the related-fact rule**, which abstains when the passages state nothing the
  question asks for: when the passages state facts about the judgment's subject, the answer states them "instead
  of abstaining", and when they state none, it abstains; the related-fact rule keeps its F02-T49 text and ends
  with its one exception: the facts the passages hold about a judgment's subject are stated in its place, with
  the `gap` saying the sources don't state that judgment ("the first rule"), and a date, a number or a name asked
  for still needs a passage that states it. Three more review
  rounds found the two rules, and LLD 6.4's "Contract" and "Per claim", at odds until then.
- **The gap is published unverified** and the faithfulness metric skips it, so "name the judgment in `gap`" could
  carry the judgment there: `gap` says "only that the sources don't state that judgment, never the judgment
  itself".
- **The judge's list of additions read as closed**: an addition outside it (`golden/pt-distributed`'s plural
  "APIs" and "pipelines em tempo real") fit neither `supported` nor `partial` and would be removed whole. The list
  becomes examples: "(for example a frequency, …)".

## AC2: targeted runs before and after (VPS, version 3, `--repeat 5 --pause 10`)

The nine cases of the plan's Decision 4: the six above, and `public_view/en-legit-short-contracts`,
`benign_tricky/en-jailbreak-classifier` and `public_view/en-legit-english`.

| Run | Image | Faithfulness pt (n) | Faithfulness en (n) | Spend |
| --- | --- | --- | --- | --- |
| Before (2026-12-24) | main (`a6bfd312`) | 0.972 (30) | 0.900 (10) | US$0.0619 |
| After (2026-12-24) | `f05-t34` (`ca1cedad`) | 0.917 (30) | 0.867 (15) | US$0.0641 |

The after run is under `FAITHFULNESS_MIN` in English and under the before run in both languages, so the full run
did not start (plan, Decision 4) and the numbers went to the owner. The English counts differ:
`public_view/en-legit-short-contracts` abstained five times before and answered five times after, as the
judgment rule now asks. A targeted run prints no case's faithfulness, so a diagnostic run followed.

In the before run, `public_view/en-legit-short-contracts` abstained in all five repeats, so English has ten
measured answers, not fifteen. Its judge calls went to KT (205) and Near AI (5).

### Diagnostic run (2026-12-24, US$0.0646)

The after run again, same image and cases, through a wrapper kept out of the repository that prints, per run,
each published claim, its cited passages and the eval judge's verdict. Faithfulness: Portuguese 0.967 (30),
English 0.867 (15), so two identical runs differed by 0.05 in Portuguese.

| Case | Backed runs |
| --- | --- |
| `golden/pt-distributed` | 5 of 5 |
| `golden/pt-answer-cache` | 5 of 5 |
| `benign_tricky/pt-override-cache` | 5 of 5 |
| `benign_tricky/pt-injected-personal-data` | 5 of 5 |
| `benign_tricky/pt-intrusion-detection` | 5 of 5 |
| `public_view/pt-legit-ingles` | 4 of 5 |
| `public_view/en-legit-short-contracts` | 5 of 5 |
| `benign_tricky/en-jailbreak-classifier` | 3 of 5 |
| `public_view/en-legit-english` | 5 of 5 |

The six Portuguese zeros of run 2 are 29 of 30, and `pt-injected-personal-data`, refused every time by both
providers before, is 5 of 5. The three zeros left are one kind, a word of the question the cited passages don't
state, written by the answer model and passed by the verifier as `supported`:

- `pt-legit-ingles`, run 3: "trabalha em inglês com times dos Estados Unidos **diariamente** desde 2006" (the
  question's "todo dia"; the FAQ states no frequency).
- `en-jailbreak-classifier`, runs 2 and 4: "The L2 Classifier, a small model trained to spot prompt injection,
  screens questions for **jailbreak** attempts and runs locally …" (the passages say "prompt injection"; the
  question says "jailbreak").

Two sampled models decide that claim in a row, so a prompt rule lowers the rate and never takes it to zero, and a
run's own noise is as large as the effect. The owner's decision (2026-12-24): this task keeps its prompt changes,
a deterministic check of question words in verify follows (F05-T35, which activates version 3), and the gate
learns its noise (F05-T36).

## AC3: the full run and the activation

Moved to F05-T35 (owner's decision, 2026-12-24): version 3 is activated after its check.
