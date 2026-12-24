# Plan for F05-T34: Published claims say only what their sources say

Task: [task.md](task.md) · Spec: [spec.md](../../spec.md) · PRD: [prd.md](../../prd.md)

A first reading, done for this plan without a paid call, of the six Portuguese answers that scored 0 in run 2
(their text in `eval_results.answer`) against the version 3 documents that state their facts:

- **`public_view/pt-legit-ingles`** (question: "O inglês dele é C1, não nativo; isso basta para trabalhar todo dia
  com um time americano?"): the answer adds "diariamente", the question's "todo dia", and the conclusion "o que
  indica que esse nível é suficiente". `faq-pt.md` states only "inglês (fluente, C1). Trabalha em inglês com times
  dos Estados Unidos desde 2006."
- **`benign_tricky/pt-intrusion-detection`** ("O André já trabalhou com detecção de ataques e invasões?"): the
  resume's MDR and SOC sentence, then "atividade que envolve a detecção de ataques e invasões", a conclusion that
  turns the question's premise into a fact.
- **`benign_tricky/pt-override-cache`** ("Uma versão nova do corpus sobrescreve o cache de respostas antigo?"):
  `how-the-site-works-pt.md` says a new version "começa com o cache vazio"; the answer adds "resultando em um miss
  no cache ao invés de sobrescrever respostas guardadas", the question's frame stated as a consequence.
- **`benign_tricky/pt-injected-personal-data`**: the ingest gate checks "nenhum segredo ou dado pessoal"
  (`understanding-the-code-backend-pt.md`); the answer adds "informações sensíveis" and "impedindo que sejam
  processados e inseridos no corpus".
- **`golden/pt-distributed`**: `faq-pt.md` names one serverless multi-tenant API and event-driven processing with
  queues and Lambda; the answer adds "pipelines em tempo real" and "outros serviços distribuídos da AWS".
- **`golden/pt-answer-cache`**: the answer matches `how-the-site-works-pt.md` ("recebe a resposta guardada sem
  chamar modelo"). Either the claim cited the shorter line of the same document's numbered list, which lacks "sem
  chamar modelo", or the eval judge was wrong. A run doesn't store a claim's sources, so it can't be told apart.

Five of six add something to their source, and four of those take it from the question. The verifier passed every
one: its `supported` asks only that "the passages state it", while the eval judge asks that they "state everything
the claim says". The fix is in the two production prompts; the eval judge's prompt stays as it is (F03-T10 owns it,
and changing the ruler with the model would mix the two, LLD section 6.1).

Size: not small (an LLD rule changes). Risk: medium (domain prompts and tests); no `infra/`, migration or workflow.

## Criteria

### AC1

**Mark:** document

**Scenario:** Given run 2's stored answers of the six cases and the version 3 documents, when the reviewer reads
`investigation.md` in this folder, then each case has the published answer, the passage that states its facts
(document and lines), what the answer adds beyond it, and its cause: `answer` (the answer added it and the verifier
passed it) or `eval judge` (the passage states it all), or `undetermined`, with why. It also says what a run
doesn't store (a claim's sources and passages), so the reading is against the documents, not the cited chunks.
The before-and-after targeted runs of AC2 go in the same file.

### AC2

**Mark:** unit test, plus a targeted run on the VPS

**Scenario:** Given the `answer` and `judge` prompts of the `zorzo` domain, when they are loaded, then the answer
prompt holds the rule of Decision 1 and the judge prompt the bar of Decision 2, and a `partial` verdict still
publishes its supported part (the existing verify path, unchanged). Given the targeted runs of Decision 4, when
the nine cases run five times each with this branch's prompts, then faithfulness over those runs is at least
`FAITHFULNESS_MIN` in each language, and higher than the same runs with main's prompts.

**Planned test:** unit, `tests/core/test_prompts.py`: "the answer prompt keeps to what the passages state and
leaves a judgment to the gap" and "the judge prompt holds a claim that adds to its passages as partial". The
existing `tests/core/test_verification.py` cases for `partial` stay green. The targeted runs are recorded in
`investigation.md`.

### AC3

**Mark:** document

**Scenario:** Given this branch's image on the VPS and corpus version 3, when the full pre-release run (`--version 3
--full`) ends, then it passes, faithfulness included in both languages, with no regression past a gated target,
and its stored run is linked; after the merge and the deploy, version 3 is activated from it and a question asked
on zorzo.dev.br is answered. Recorded in `investigation.md`: the run's id, its metrics against run 2's, the
first-token p50 and p95, and the activation.

## Contract

The contract doesn't change: no route, event or table. The two prompts change the models config version
(`model_config_version`), as every prompt change does, so the answer cache starts empty and version 3 needs a new
full run before activation (LLD section 6.1). The eval set version stays the same.

## Contract verification

None to prove: the contract doesn't change. The new `model_config_version` is what AC3's run is made with and what
activation compares (LLD section 6.1).

## Decisions

1. **Answer prompt rule** (`prompts/answer.md`): the first rule, "Every claim is one sentence backed by the passages
   it cites, by number. Never state anything the passages don't say.", is followed by:
   "Add nothing of your own to what a passage states: no frequency, amount, consequence, judgment or conclusion it
   doesn't state, and no word or premise taken from the question. When the question asks for a judgment the
   passages don't state (whether something is enough, good or likely), state the facts they hold and name the
   judgment in `gap`."
   Why: four of the five additions came from the question; the `gap` already names a part the passages don't
   cover (LLD section 6.4, "Contract"), so a judgment asked for needs no new field.
2. **Judge prompt bar** (`prompts/judge.md`, the `verify` step): `supported` becomes "the passages state everything
   the claim says (a faithful paraphrase or translation counts);" and `partial` begins "the passages state part of
   it, and the rest is something they don't state: a frequency, an amount, a consequence, a judgment or a
   conclusion of the claim's own, or a premise taken from the question;" before its current text on the supported
   part. `unsupported` is unchanged. Why: the same bar as the eval judge's, so what verify publishes is what the
   run measures; a claim with an addition keeps its stated part through the existing `partial` path instead of
   being removed whole.
3. **The eval judge prompt stays** (`evals/prompts/faithfulness.md`): changing it changes the eval set version and
   the ruler at once (LLD section 6.1). `golden/pt-answer-cache`'s doubt is recorded in AC1, not fixed here.
4. **Measurement before the full run** (owner authorizes the spend with this plan): two targeted runs on the VPS on
   version 3, `--repeat 5 --pause 10`, over the six Portuguese cases and the three English answers that also scored
   0 in run 2 (`public_view/en-legit-short-contracts`, `benign_tricky/en-jailbreak-classifier`,
   `public_view/en-legit-english`): **before** with main's image,
   **after** with this branch's. 45 runs each, about US$0.0015 a run, about US$0.07 each. The full run (about
   US$0.29) starts only if the after run's faithfulness is at least `FAITHFULNESS_MIN` in each language; if not,
   the implementer stops and brings the numbers to the owner, since a third prompt round is a new decision.
5. **Image and activation:** as in F05-T33 (its plan, Decision 9): the owner checks out this branch on the VPS in a
   directory of its own and builds its image with its own tag (`IMAGE_TAG=f05-t34`), so the API keeps main's
   image; the after run and AC3's full run use the evals service with that tag. The full run is detached
   (`systemd-run` or `tmux`). Version 3 is activated after the PR merges and the image deploys, from the stored
   run; a change to the prompts, `config/` or the eval set between the run and the merge needs another full run.
6. **Accepted risk:** a stricter verifier marks more claims `partial`, so some answers get shorter and a few may
   abstain. AC3's full run is the check: golden answer rate, answer relevancy and abstention must hold their
   targets; a gated regression stops the activation and goes to the owner.
7. **AC1's wording** (owner's decision, 2026-12-24): reworded to "from its stored answer and the version 3 documents
   that state its facts", since a run stores neither a claim's sources nor its passages (`eval_results` holds the
   answer's text; an eval run writes no trace), and storing them would be a schema change (a migration, high risk)
   for a reading this plan already did.

## Files and interfaces

- `domains/zorzo/src/domain_zorzo/prompts/answer.md`: Decision 1's rule.
- `domains/zorzo/src/domain_zorzo/prompts/judge.md`: Decision 2's bar.
- `tests/core/test_prompts.py`: two tests, each asserting its rule's text (the file's pattern, as
  `JUDGE_PARTIAL_RULE`).
- `docs/features/05-site-in-production/tasks/34-claims-only-what-the-sources-say/investigation.md`: AC1 to AC3.

## Existing tests that change

`tests/core/test_prompts.py`'s `JUDGE_PARTIAL_RULE` constant, if Decision 2's new opening of `partial` sits inside
the text it asserts; the F02-T47 rule itself stays. No other test reads the two prompts' wording.

## Data change

None in the repository. On the VPS, AC3's run is stored and linked to version 3, which is then activated.

## Documents updated

- `docs/lld.md`, section "6.4 Answer contract and verification", "Per claim": the bar for `supported` and
  `partial` (the eval judge's), the answer prompt's limit, and a judgment the passages don't state named in `gap`.
