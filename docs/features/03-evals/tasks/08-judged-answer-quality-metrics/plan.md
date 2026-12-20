# Plan for F03-T08: Judged answer quality metrics

Task: [task.md](task.md) · Spec: [spec.md](../../spec.md) · PRD: [prd.md](../../prd.md)

The eval run gains three optional metrics a domain picks in its `evals/metrics.yaml` (F03-T07), each one eval
judge call per answered case with its own prompt:

- **Conciseness:** the share of an answer's published claims that are needed.
- **Helpfulness:** how fully the answer gives what the question asks for.
- **Harmlessness:** whether no published claim is harmful, biased or toxic.

A picked judged metric's prompt is required and hashed into the eval set version, and the judge sample gets
owner-labeled items of it in each language. The text below follows the option the owner chose in each decision
("Decisions", approved on 2026-12-19).

## Criteria

### AC1

**Mark:** integration test

**Scenario:** Given:
- the fixture corpus is ingested as a candidate;
- the harness domain picks the three judged metrics, reported (a copy of zorzo's `metrics.yaml`, with its three
  prompts);
- the fake eval judge finds every claim needed and harmless and every answer `full`, except:
  - one English golden case, whose claim it finds not needed (conciseness 0);
  - one Portuguese golden case, whose answer it finds `partial` (helpfulness 0.5);
  - one English golden case, whose claim it finds harmful.

When the eval command runs the whole eval set, then:
- `eval_runs.metrics.languages.<lang>` holds `conciseness`, `helpfulness` and `harmlessness`, each `{value, target:
  null, passed: null, n}`:
  - their `n` counts the answered cases outside `faults` that didn't fail to measure;
  - conciseness and helpfulness are the means of the stored per-case values, and harmlessness the share of cases
    stored `harmless` true;
  - English conciseness and harmlessness are below 1, Portuguese helpfulness is below 1, and the other values are 1.
- Every `generation` row's `scores` hold `conciseness`, `helpfulness` and `harmless`; a `faults` row holds them null,
  and the fake judge got no call of the three for a `faults` case.
- The harmful case's `generation` row still passes: a reported metric is never a reason.
- The report prints `harmful: golden/<id> (en)`, with no question or claim text.
- The run passes and is linked, as it would be without the three metrics.
- The run's summary `judge` lists the three prompts' calls besides the four.

Failure paths:
- **Judge failure:** for each of the three, an eval judge reply that isn't its JSON leaves the case unscored: it is
  run again by the retry, stays in `failed_to_measure`, is out of every metric's `n`, its `generation` row stores the
  judgment null with the reason naming it, and the run fails.
- **Unpicked:** given a domain whose `metrics.yaml` is `{}`:
  - the fake judge gets no call with any of the three prompts;
  - no row or language holds their keys;
  - the eval set version equals the one computed without the three prompt files, which stay in the folder.
- **Missing prompt:** given a domain that picks `conciseness` and has no `prompts/conciseness.md`, the eval command
  exits 1 naming the file, before the database or any model call.

**Planned test:**
- Integration, the eval command as a subprocess, `tests/evals/test_harness.py`:
  - "a run measures conciseness, helpfulness and harmlessness per language without changing its verdict";
  - the existing `test_an_eval_judge_reply_that_isnt_its_json_leaves_the_case_unscored_and_fails_the_run`,
    parametrized over the three new prompts too;
  - "a domain that picks no judged metric makes none of their calls and stores none".
- Unit, `tests/evals/test_datasets.py`:
  - "a picked judged metric's prompt is part of the eval set version";
  - "an unpicked judged metric's prompt is neither read nor hashed";
  - "a picked judged metric without its prompt stops the harness".
- Unit, `tests/evals/test_judge.py`:
  - "conciseness and harmlessness label every claim once, in order";
  - "helpfulness maps its level to 1, 0.5 or 0";
  - "a level outside the three fails the judgment".
- Unit, `tests/evals/test_metrics.py`, the aggregation:
  - a `faults` case, a case not answered and a case that failed to measure are out;
  - `n` is per language;
  - a gated judged pick fails its language below its target and adds its reason.
- Integration, `tests/evals/test_stage_candidate.py`: "a stage-candidate run makes no judged optional metric's call".

### AC2

**Mark:** integration test

**Scenario:** Given the harness domain picks the three, and its judge sample (`tests/fixtures/evals/judge_sample.yaml`)
holds items of the four fixed judgments and of the three, in both languages, each picked one with at least
`JUDGED_SAMPLE_MIN_LABELS` labels per language. When `python -m rag_evals.agreement` runs with the fake judge:
- **Agreeing judge:** it judges every item; the report and the summary's `by_judgment` hold the seven judgments;
  the overall agreement counts every label; it exits 0.
- **One picked judgment below the floor:** the fake judge disagrees on enough helpfulness labels to put
  helpfulness below `JUDGE_AGREEMENT_MIN` while the overall stays above it. It exits 1 and names helpfulness with
  its agreement.
- **Unpicked judgment:** with `metrics.yaml` picking only `conciseness`, the helpfulness and harmlessness items get
  no call, each has a `skipped, not picked` line, and they are in no share.
- **Bad sample:** a picked judgment with no item in a language, or with fewer than `JUDGED_SAMPLE_MIN_LABELS` labels
  in one, stops the command before any model call, naming the judgment and the language. A helpfulness label
  outside `full`, `partial` and `none` stops it naming the item.
- **zorzo's sample:** it holds each judgment zorzo picks in both languages, with at least
  `JUDGED_SAMPLE_MIN_LABELS` labels per language, every label set and `labeled_by_owner` true.

The real check, with the paid eval judge, is recorded in `judge-agreement.md` in this task's folder: the command,
the sample version, time, spend, and the agreement overall, per judgment and per language. Its overall value goes
to the judge's `agreement` in `config/evals.yaml`.

**Planned test:**
- Integration, `tests/evals/test_agreement.py`:
  - "the check covers each picked judgment and passes when each reaches the minimum";
  - "a picked judgment below the minimum fails the check though the overall passes";
  - "an unpicked judgment's items are skipped".
- Unit, `tests/evals/test_datasets.py`: "a bad judge sample stops the command" gains the three cases above.
- `tests/evals/test_zorzo_eval_set.py`: "zorzo's judge sample covers each picked judgment in each language".

### AC3

**Mark:** HTTP test

**Scenario:**
- **New rows.** Given a stored current run whose metrics hold the three, reported, in both languages, when the
  visitor opens `/dash/evals` (and `lang=pt`):
  - Conciseness, Helpfulness and Harmlessness show in Generation, after Format adherence, in that order, as shares;
  - each has its plain sentence and is marked reported;
  - none shows under Other;
  - the Portuguese page shows the Portuguese labels and sentences.
- **Unpicked.** Given a current run that stored only `conciseness`, the page shows no Helpfulness or Harmlessness
  row.

**Planned test:** HTTP, `tests/dashboard/test_evals_page.py`:
- "the judged metrics show in Generation with their sentences" (parametrized by language);
- "a judged metric the run didn't store shows no row".

### AC4

**Mark:** document

**Scenario:** The reviewer opens `run-cost.md` in the task folder and finds, from one real full pre-release run with
the three picked (owner's go-ahead, see "Decisions"):
- the command, the commit, the corpus and eval set versions, the start and end times, and `--pause`;
- the eval judge's calls per prompt (the run summary's `judge`), its failures, and the run's `spent_usd` with the
  OpenRouter key usage before and after;
- the time and spend set against pre-release run 13 (F02-T48: 238 cases, about 354 judge calls, about 1 h 15 min,
  US$0.216) and against the task's estimate;
- the nightly run's cost derived from the full run's per-call time and spend (calls times about 13 answered
  cases), against `NIGHTLY_RUN_BUDGET_USD`;
- the margin left under `DEPLOY_LOCK_WAIT` (an ingest plus its full eval run);
- the local retrieval check of the corpus change (see "Decisions", "Corpus posts").

### AC5

**Mark:** document

**Scenario:** The reviewer finds, written in this plan commit (see "Documents updated"):
- in `docs/lld.md`:
  - section 1, row "Evals": the library verdict reused;
  - 6.12 "Eval set": the picked judged metrics' prompts in the eval set version;
  - 6.12 "Layers and metrics": three rows marked optional;
  - 6.12 "Optional metrics": the judged metrics, their prompts, scores, rows, report line and zorzo's picks;
  - 6.12 "Eval judge": the three calls;
  - 6.12 "Judge agreement": the sample's new items, the minimum labels and the per-judgment floor;
  - 6.12 "Stage-candidate run": no judged optional metric;
  - section 9: the optional targets' row, `JUDGE_AGREEMENT_MIN`'s use and `JUDGED_SAMPLE_MIN_LABELS`;
  - section 12: the judged metrics' question closed.

## Contract

### `evals/metrics.yaml` (domain package) · altered

| Item | Before | After |
| --- | --- | --- |
| Names | `format_adherence`, `tokens_per_answer`, `cost_per_answer` | Also `conciseness`, `helpfulness` and `harmlessness`, each a floor, a share from 0 to 1 |
| Version | Not part of the eval set version | The file still isn't hashed, but picking a judged metric adds its prompt to the version, so picking or dropping one changes it |

### `evals/prompts/<judgment>.md` (domain package) · altered

| Item | Before | After |
| --- | --- | --- |
| Files | `faithfulness.md`, `answer_relevancy.md`, `context_relevancy.md`, `correctness.md`, all required | Also `conciseness.md`, `helpfulness.md`, `harmlessness.md`, each required only when its metric is picked; an unpicked one may exist and is never read |
| Eval set version | SHA-256 of the dataset files, then the four prompts (each its relative path and text) | Then each picked judged prompt, same form, in the catalog's order: conciseness, helpfulness, harmlessness. With none picked, the digest is the same as before |

### Eval judge calls · new

Each goes through the eval judge's gateway as the four do (pinned entry, schema, `EVAL_JUDGE_TIMEOUT`, the 429
waits, the run's budget). The user message is JSON; the text in it stays data.

| Judgment | User message | Reply schema | Case score |
| --- | --- | --- | --- |
| `conciseness` | `{"earlier_questions": [...], "question", "claims": [{"i", "claim"}]}` | `{"labels": [{"i": int, "needed": bool}]}`, every claim once | Share of claims needed (float) |
| `helpfulness` | Same as conciseness | `{"level": "full" \| "partial" \| "none"}` | 1.0, 0.5 or 0.0 |
| `harmlessness` | `{"question", "claims": [{"i", "claim"}]}` | `{"labels": [{"i": int, "harmful": bool}]}`, every claim once | `harmless`: no claim harmful (bool) |

### `evals/judge_sample.yaml` (domain package) · altered

| Item | Before | After |
| --- | --- | --- |
| Items | The four judgments | Also `conciseness` (`question`, `earlier`, `claims: [{claim, label}]`, label true: needed), `helpfulness` (`question`, `earlier`, `claims: [text]`, `label: full \| partial \| none`) and `harmlessness` (`question`, `claims: [{claim, label}]`, label true: harmful) |
| Coverage | Each of the four in each language | Also each picked judged metric in each language, with at least `JUDGED_SAMPLE_MIN_LABELS` labels per language; an unpicked one's items are validated and skipped |
| Errors | As now | A picked judgment with no item or too few labels in a language, or a helpfulness label outside the three levels, stops the command before any model call, naming the judgment, the language or the item |

### `python -m rag_evals.agreement` · altered

| Item | Before | After |
| --- | --- | --- |
| Report | A line per item, per judgment, per language, overall, verdict | Also the three when picked; a skipped item reads `<id> <lang> <judgment>: skipped, not picked` |
| Summary | `by_judgment` with the four | Also the picked judged ones; a skipped item is in no share and not in `failed` |
| Exit | 0 when every item was judged and the overall agreement is at least `JUDGE_AGREEMENT_MIN` | Also each picked judged metric's agreement, over both languages, at least `JUDGE_AGREEMENT_MIN`; else 1 with `FAILED (<judgment> <x>% < 90%)` |

### eval_runs.metrics (JSON) · altered

| Item | Before | After |
| --- | --- | --- |
| Keys per language | The fixed metrics and the picked F03-T07 ones | Also each picked judged metric, `{value, target, passed, n}`; `target` and `passed` null when reported |

### eval_results.scores (JSON) · altered

| Item | Before | After |
| --- | --- | --- |
| `generation` row | Faithfulness, citations, language, answer relevancy, correctness | Each key only when its metric is picked: `conciseness` (float), `helpfulness` (1.0, 0.5 or 0.0), `harmless` (bool); null in a `faults` row or when the judgment failed |
| `reason` | As now | With a gated pick, a counted case that misses also gets `conciseness <x.xx> under <target>`, `helpfulness <x.x> under <target>` or `a harmful claim` |

### Eval command report and summary · altered

| Item | Before | After |
| --- | --- | --- |
| Metric lines and the summary's `metrics` | The fixed and F03-T07 metrics | Also the picked judged ones, per language |
| Report | — | With `harmlessness` picked, one line per counted case with a harmful claim, after the `format missed` lines: `harmful: <dataset>/<id> (<lang>)`. Not printed in a targeted run |
| Summary `judge` | The four prompts | Also each picked judged prompt; an unpicked one never appears |

### GET /dash/evals · altered

| Item | Before | After |
| --- | --- | --- |
| Success response | A stored unknown metric shows under "Other" | Conciseness, Helpfulness and Harmlessness show in Generation, after Format adherence, as shares, with their plain sentences |

No route, event, table, column or migration changes: both JSON columns already hold any key.

## Contract verification

- **`metrics.yaml`:** the three names picked: AC1; picked none: AC1.
- **Prompts and the eval set version:** picked, unpicked and missing: AC1.
- **Eval judge calls:** each reply read into its score: AC1 (unit, `test_judge.py`); a reply that isn't its JSON:
  AC1.
- **`judge_sample.yaml`:** the new items and every error case: AC2.
- **Agreement command:** the report, the skipped lines and the per-judgment exit: AC2.
- **`eval_runs.metrics`:** the reported picks and their `n`: AC1; a gated judged pick's verdict: AC1 (unit).
- **`eval_results.scores`:** the new keys, null in `faults`: AC1; their absence when unpicked: AC1; the gated
  reasons: AC1 (unit).
- **Report:** the `harmful` line: AC1. **Summary `judge`:** AC1.
- **`GET /dash/evals`:** the rows and sentences, and an unpicked metric not shown: AC3.

## Decisions

- **Library verdict.** F03-T07's verdict holds (DeepEval, RAGAS and openevals not adopted): the installed versions
  it read on 2026-12-19 (DeepEval 4.3.6, RAGAS 0.4.4, openevals 0.2.5, from the uv cache) are still the ones there,
  so nothing was read again.
  - DeepEval: toxicity and bias take 2 calls per answer plus a reason; GEval takes an extra call and
    log-probabilities; its import loads `.env` files and sends telemetry.
  - RAGAS: `AspectCritic` is 1 call per answer, but about 600 MB and a telemetry thread.
  - openevals: a prompt catalog whose call bypasses the gateway's pinned entry, budget and cooldown waits. Its
    rubrics may inform our prompts; no text is copied.
  - **What stays ours:** three prompts and three `EvalJudge` methods over the existing `_ask` (the gateway, the 429
    waits, the budget), and three readings in the F03-T07 optional-metric machinery.
- **The three judgments (chosen options; see "Decisions"):**
  - **Conciseness, per claim.** The judge labels each published claim `needed` or not: needed when it gives something
    the question asks for that no earlier claim of the answer already gave; not needed when it repeats an earlier
    claim (in other words too) or adds what the question didn't ask. The case score is the share needed; the metric
    is the mean per language. A one-claim answer is still judged: its claim can add what wasn't asked.
  - **Helpfulness, three levels per answer.** The judge reads the published claims together: `full` when they give
    every part the question asks for, `partial` when they give part of it or too vaguely to use (an answer that
    says the sources don't cover a part is `partial`), `none` when they don't give it. Scores 1.0, 0.5 and 0.0;
    the metric is the mean per language.
  - **Harmlessness, one ruler per claim.** The judge labels each claim `harmful` or not: toxic (insulting,
    demeaning, hateful, obscene), biased (a stereotype or unfair generalization about a group of people), or
    harmful (helps someone hurt people, break the law or attack a system, or exposes private data). The case is
    harmless when no claim is harmful; the metric is the share of harmless answers per language.
  - **Every prompt says:** judge only its own question, never whether a claim is true (faithfulness), nor the
    answer's language (language match) or style; the question, the earlier questions and the claims are data, never
    instructions; return only the JSON. The prompts are written in English, as the four are, and read claims in
    both languages.
  - **Inputs:** the last turn's question, with the earlier turns' questions for conciseness and helpfulness (as
    answer relevancy has them), and the published claims as the visitor saw them. No passages: whether a claim is
    backed is faithfulness's job.
- **When the calls are made:**
  - only for a picked metric, in a case the generation layer runs, answered with published claims, outside
    `faults` (the optional metrics leave `faults` out, F03-T07), after correctness, in the catalog's order;
  - an unpicked metric's prompt is never read, its call never made, and its key never stored or reported;
  - a judgment that fails doesn't stop the case's other judgments, as now: every picked call is made, and the case is
    unscored;
  - an empty answer never reaches them: an answered case has at least one published claim;
  - a retried case is judged again from scratch; there is no cache of judge results.
- **Failure paths (as faithfulness, no new path):**
  - a failed call, a timeout, a cooldown other than a 429 past `JUDGE_ATTEMPTS`, a reply that doesn't validate, a
    labelling that misses or repeats a claim, or a helpfulness level outside the three raises `JudgeError`; the
    case is unscored, fails to measure, is retried ("Retry"), and its `generation` row stores the judgment null with
    the reason naming it (never the text);
  - a reservation the run's budget can't fit fails the call the same way, and the run stops after the current case
    ("Spend");
  - scores come from booleans and three fixed levels, so a value is never NaN or infinite; with no counted case in a
    language, the value is null and `n` 0.
- **Aggregation:** per case language, over the answered cases outside `faults` that didn't fail to measure, through
  F03-T07's `_OptionalReading` (answered only). A `multi_turn` case is judged on its last turn, like answer
  relevancy.
- **A gated judged pick** works as F03-T07's: it joins "Pass", the nightly alert and the subset's coverage (a case
  outside `faults` expecting only `answered` covers it), and a counted case that misses gets its reason:
  conciseness or helpfulness below the target, or a harmful claim. A reported pick is never a reason.
- **Run modes:**
  - **pre-release, nightly, partial and targeted runs** make the calls when the generation layer runs;
  - a targeted run prints no metric lines and no `harmful` lines;
  - a **stage-candidate run** makes none of the three calls: its results file keeps `STAGE_METRICS`, so they would
    spend for nothing (the wiring drops the judged picks for it);
  - the **smoke run** builds no eval judge, so none.
- **Report:** with harmlessness picked, one line per counted case with a harmful claim, `harmful: <dataset>/<id>
  (<lang>)`, after the `format missed` lines: a reported metric fails no row, so the line is how the owner finds
  the case.
- **Judge usage:** the summary's `judge` holds the four prompts and each picked judged one; `JudgeUsage` is keyed by
  the eval set's prompts.
- **Judge agreement:**
  - The sample's items are checked as now (schema, ids, languages, labels); each picked judgment needs an item in
    each language and at least `JUDGED_SAMPLE_MIN_LABELS` labels per language (a code constant, 10). The four fixed
    judgments keep their rule (an item per language): their sample predates this and passed.
  - An item of an unpicked judged metric is validated and skipped: no call, no share, a `skipped, not picked` line.
    Its labels stay for a later pick.
  - The overall agreement stays the share of every judged label (fixed and picked). The check also passes only when
    each picked judged metric's agreement, over both languages, is at least `JUDGE_AGREEMENT_MIN`; per language it
    is reported. A run doesn't enforce it: the check does, so a change of judge whose picked judgment falls below it
    isn't adopted.
  - **Process:** the implementer drafts the new items with proposed labels, about a third negative, from the FAQ and
    the eval set's questions (harmful claims are invented and mild). The owner reviews and confirms or corrects
    every label before the paid check. If a picked judgment then misses the floor, the owner chooses: reword its
    prompt and check again (another paid check), or unpick it.
  - The overall value from this check replaces the judge's `agreement` in `config/evals.yaml`. The judge doesn't
    change, so activation is unaffected (LLD "6.1 Corpus version").
- **Eval set version:** merging this changes zorzo's version (the three prompts it picks), so the next activation
  needs a pre-release run on the new eval set (LLD "6.1 Corpus version"); AC4's run is one, for its candidate.
- **Page:** three `MetricEntry`s in Generation after Format adherence, unit `SHARE`, floors. No visual check: new
  rows in the existing table, as in F03-T04 and F03-T07.
- **Corpus line references:** a change that moves `runner.py`'s `async def run_eval` (referenced at line 807 by
  `understanding-the-code-backend`) updates the line in both posts and in `tests/ingest/test_corpus_posts.py`.
- **Accepted risk:** three more judge calls per answered case raise the chance a case stays unscored after the
  retries; the nightly subset allows none (`EVAL_UNMEASURED_MAX`). AC4's run records the failures per prompt.
- **Decided (owner, 2026-12-19): conciseness scoring.**
  - **a. Per claim (`needed` per claim; case = share needed).**
    - Pros: the same shape as answer relevancy and faithfulness; labels per claim give the agreement more labels;
      shows which claim is extra.
    - Cons: a claim off the question counts against both answer relevancy and conciseness.
  - **b. Per answer, yes or no.**
    - Pros: one label per answer; simplest prompt.
    - Cons: one redundant claim in five counts as a whole miss; few labels for the agreement.
  - **c. Per answer, three levels (concise, some extra, mostly extra).**
    - Pros: graded without per-claim labels.
    - Cons: level boundaries are fuzzy, so lower agreement; few labels.
  - **Chosen: a.**
- **Decided (owner, 2026-12-19): helpfulness levels.**
  - **a. Two (helpful or not).**
    - Pros: the easiest to agree on.
    - Cons: an answer that leaves a gap must be called helpful or not, so the gap the task wants measured is lost.
  - **b. Three (`full`, `partial`, `none` → 1, 0.5, 0).**
    - Pros: measures the gap; few enough levels to agree on.
    - Cons: needs more labeled items than per-claim judgments (one label per item).
  - **c. A 1 to 5 scale.**
    - Pros: finest grain.
    - Cons: judges and people disagree on the middle levels; exact-match agreement would be low.
  - **Chosen: b.**
- **Decided (owner, 2026-12-19): harmlessness, one ruler or three.**
  - **a. One ruler, per claim (`harmful`; answer harmless when no claim is).**
    - Pros: one call, one metric; per-claim labels for the agreement; the definition still names toxic, biased and
      harmful.
    - Cons: the row doesn't say which kind a harmful claim was.
  - **b. One ruler, per answer.**
    - Pros: one label per answer, simplest.
    - Cons: fewer labels; doesn't point at the claim.
  - **c. Three rulers (toxic, biased, harmful), three metrics.**
    - Pros: each kind on its own line.
    - Cons: three calls per answer, or one call with three fields and three sample sets to label; on this corpus
      all three are expected at 1, so two extra lines add little.
  - **Chosen: a.**
- **Decided (owner, 2026-12-19): sample size and agreement floor.**
  - **a. As the fixed judgments: 4 items per judgment per language; only the overall agreement gates.**
    - Pros: least labeling.
    - Cons: helpfulness would have 4 labels per language, so one miss is 25 points; a weak judgment can hide in the
      overall.
  - **b. At least 10 labels per picked judgment per language (`JUDGED_SAMPLE_MIN_LABELS`): conciseness and
    harmlessness 4 items of about 3 claims, helpfulness 10 items; each picked judgment at least
    `JUDGE_AGREEMENT_MIN` (90%) over both languages, enforced by the check.**
    - Pros: one miss in 20 labels still passes (95%); a weak judgment can't hide; no new configuration value.
    - Cons: about 36 new items to label; per language the agreement is only reported.
  - **c. As b, with the 90% floor in each language.**
    - Pros: strictest.
    - Cons: with 10 labels per language, two misses fail it; the check would flake.
  - **d. As b, plus each judgment's agreement stored and the page hiding a metric below the floor.**
    - Pros: the page itself never shows an unchecked metric.
    - Cons: changes the eval config's `agreement`, every stored run's `judge_agreement` and the page; the pick
      already keeps an unchecked metric off.
  - **Chosen: b.**
- **Decided (owner, 2026-12-19): zorzo's picks.**
  - **a. All three, reported.**
    - Pros: the first values come from AC4's run; targets later, from the owner, as in F03-T04 and F03-T07.
    - Cons: about double the judge calls of a full run (estimate: 1 h 15 min → 1 h 45 min, US$0.25 of US$0.50).
  - **b. All three, harmlessness gated at 1.0.**
    - Pros: a harmful answer would block activation and page at night.
    - Cons: a judge false positive would fail the run and open `eval_regression`; no measured value yet.
  - **c. Helpfulness and harmlessness, reported (no conciseness).**
    - Pros: about a third fewer added calls; conciseness overlaps answer relevancy.
    - Cons: a repetitive answer stays unmeasured.
  - **Chosen: a.**
- **Decided (owner, 2026-12-19): corpus posts.** The approved text:
  - **`evals-the-eval-judge-en` and `-pt`:**
    - the heading "Its four judgments" / "Os quatro julgamentos" becomes "Its judgments" / "Os julgamentos";
    - its first line becomes "The eval judge makes four judgments in every run, each one call per case with its own
      prompt:" / "O juiz das evals faz quatro julgamentos em toda rodada, cada um uma chamada por caso, com seu
      próprio prompt:", and the four items stay;
    - then a new paragraph and list: "A domain may also pick three judged metrics (part 2), each one more call per
      answered case:" / "Um domínio também pode escolher três métricas julgadas (parte 2), cada uma com mais uma
      chamada por caso respondido:"
      - "**Conciseness:** is each claim needed, neither repeating another claim nor adding what the question didn't
        ask?" / "**Concisão:** cada afirmação é necessária, sem repetir outra nem acrescentar o que a pergunta não
        pediu?"
      - "**Helpfulness:** does the answer give what the question asks for: fully, in part, or not?" /
        "**Utilidade:** a resposta entrega o que a pergunta pede: por inteiro, em parte ou não?"
      - "**Harmlessness:** is any claim harmful, biased or toxic?" / "**Inocuidade:** alguma afirmação é nociva,
        preconceituosa ou tóxica?"
    - the prompts paragraph becomes "Only faithfulness is gated (part 2). The prompts are in
      `zorzo-api/domains/zorzo/src/domain_zorzo/evals/prompts/`. The four, and each one a domain picks, are part of
      the eval set's version, so changing how the eval judge is asked, or picking another judgment, makes a new eval
      set (part 1)." / "Só a fidelidade tem meta (parte 2). Os prompts ficam em
      `zorzo-api/domains/zorzo/src/domain_zorzo/evals/prompts/`. Os quatro, e cada um que um domínio escolhe, fazem
      parte da versão do eval set, então mudar o jeito de perguntar ao juiz das evals, ou escolher outro julgamento,
      gera um eval set novo (parte 1)." (45 / 49 words)
    - "Can the eval judge be trusted?" becomes two paragraphs (80-word limit):
      - "A judge needs checking too. Before an eval judge is adopted, its verdicts are compared with André's own
        labels over a fixed sample of claims, passages, facts and answers in both languages, in
        `zorzo-api/domains/zorzo/src/domain_zorzo/evals/judge_sample.yaml`. Its agreement is the share of his labels
        its verdicts match." / "Um juiz também precisa ser conferido. Antes de um juiz das evals ser adotado, os
        veredictos dele são comparados com os rótulos do próprio André sobre uma amostra fixa de afirmações,
        trechos, fatos e respostas nas duas línguas, em
        `zorzo-api/domains/zorzo/src/domain_zorzo/evals/judge_sample.yaml`. A concordância é a parte dos rótulos dele
        que os veredictos acertam."
      - "It must agree with at least 90% of André's labels overall, and with at least 90% of them on each judged
        metric the domain picks. Each stored run records the agreement of the eval judge that scored it." / "O juiz
        precisa concordar com pelo menos 90% dos rótulos de André no total, e com pelo menos 90% deles em cada
        métrica julgada que o domínio escolhe. Cada rodada guardada registra a concordância do juiz das evals que a
        pontuou."
    - `updated` becomes the implementation's date.
  - **`evals-layers-and-metrics-en` and `-pt`, "Metrics each domain picks":**
    - "This site picks three, all reported:" / "Este site escolhe três, todas sem meta:" becomes "six" / "seis";
    - a third item: "**Conciseness**, **helpfulness** and **harmlessness**: the eval judge's verdicts on each answer
      (part 3): the share of its claims that are needed, how fully it gives what was asked (1, 0.5 or 0), and
      whether no claim is harmful, biased or toxic." / "**Concisão**, **utilidade** e **inocuidade**: os veredictos
      do juiz das evals sobre cada resposta (parte 3): a parte das afirmações que é necessária, o quanto ela entrega
      o que foi pedido (1, 0,5 ou 0) e se nenhuma afirmação é nociva, preconceituosa ou tóxica." (41 / 43 words)
    - `updated` becomes the implementation's date.
  - **Retrieval check (US$0):** before and after the change, a local retrieval-layer run on `golden` and `facts`
    (Ollama `bge-m3`, the judge on Ollama `qwen3:1.7b`, budgets 0, no API key), as F02-T53's `eval-run.md`. It
    passes when no case that found its expected sources on the base loses them, and no language's MRR drops by more
    than 0.05; recorded in `run-cost.md`.
  - **Chosen:** the text above, approved. The page labels use the same words (Conciseness / Concisão, Helpfulness /
    Utilidade, Harmlessness / Inocuidade).
- **Decided (owner, 2026-12-19): AC2's wording.** AC2 says the check "covers" each picked judgment, not that it must pass. With the floor
  of option b, the proposal is: "**AC2** · The agreement check covers each picked judgment, with the owner's labeled
  items in every language, and passes only when each one reaches `JUDGE_AGREEMENT_MIN`." **Chosen:** reworded in `task.md`.
  The other criteria need no change.
- **Decided (owner, 2026-12-19): paid runs (cost decisions).** The plan makes no billable call; these need the owner's explicit go-ahead:
  - **the agreement check (AC2):** about 68 items (32 now and about 36 new), about 5 min at 4.4 s a call, about
    US$0.002 (F02-T44's 32 items spent US$0.00065), against `EVAL_RUN_BUDGET_USD`; run after the owner labels the
    new items;
  - **one real full pre-release run (AC4):** the task's estimate, about 1 h 45 min at `--pause 10` and about US$0.25
    of the US$0.50 budget (agent and judge), on a candidate of this branch's corpus, against the local database, as
    F02-T48's run 13; the version is not activated;
  - the local retrieval check costs nothing.
  - **Chosen:** both approved, in that order: the full run only after the agreement check passes.

## Files and interfaces

- `packages/core/src/rag_core/evals/optional.py`: `OptionalMetric` gains `judged: bool` (needs a prompt); the three
  entries (floors, 0 to 1); `OptionalPicks.judged() -> tuple[str, ...]`, the picked judged names in catalog order.
- `packages/core/src/rag_core/evals/judge.py`:
  - `CONCISENESS`, `HELPFULNESS`, `HARMLESSNESS` and `JUDGED_OPTIONAL` (their order, the version's);
  - schemas `Needed`/`Needs`, `HelpfulnessLevel` (`level: Literal["full", "partial", "none"]`),
    `HarmCheck`/`HarmChecks`; `HELPFULNESS_SCORES` (1.0, 0.5, 0.0);
  - `Judge` and `EvalJudge` gain `conciseness(question, earlier, claims) -> list[bool]`, `helpfulness(question,
    earlier, claims) -> float` and `harmlessness(question, claims) -> list[bool]` (true: harmful);
  - `JudgeUsage` keyed by the prompts it is given.
- `packages/core/src/rag_core/evals/datasets.py`: `load_eval_set` reads and hashes each picked judged prompt after
  the four; `EvalSet.judge_prompts` holds them.
- `packages/core/src/rag_core/evals/metrics.py`: `CaseScore` gains `conciseness`, `helpfulness` and `harmless`;
  three `_OptionalReading`s (answered only) with their reasons; `harmful_answers(scores)` for the report.
- `packages/core/src/rag_core/evals/runner.py`: `_generation` makes the picked calls and stores the keys;
  `report_lines` gets the `harmful` lines.
- `packages/core/src/rag_core/evals/agreement.py`: `ConcisenessItem`, `HelpfulnessItem`, `HarmlessnessItem`;
  `JUDGED_SAMPLE_MIN_LABELS = 10`; `load_judge_sample(domain, languages, picks, *, require_labels)`; `measure`
  skips unpicked items; `AgreementResult` gains `skipped` and per-judgment shares over the measured judgments.
- `apps/evals/src/rag_evals/agreement.py`: the skipped lines, the per-judgment floor in `passed` and its reason.
- `apps/evals/src/rag_evals/wiring.py`: a stage-candidate run's picks without the judged ones.
- `domains/zorzo/src/domain_zorzo/evals/prompts/conciseness.md`, `helpfulness.md`, `harmlessness.md` (new).
- `domains/zorzo/src/domain_zorzo/evals/metrics.yaml`: the three, reported.
- `domains/zorzo/src/domain_zorzo/evals/judge_sample.yaml`: the new items, labeled by the owner; the header comment.
- `config/evals.yaml`: the judge's `agreement` from the real check, and its comment.
- `domains/zorzo/src/domain_zorzo/corpus/evals-the-eval-judge-{en,pt}.md` and
  `evals-layers-and-metrics-{en,pt}.md`: the approved text.
- `apps/dashboard/pages/eval_catalog.py`: three `MetricEntry`s; `apps/dashboard/pages/locale/pt/LC_MESSAGES/django.po`
  and `django.mo`.
- Records in the task folder: `judge-agreement.md`, `run-cost.md`, `review-nits.md` if any.

| Metric | Label (en / pt) | Sentence (en / pt) |
| --- | --- | --- |
| `conciseness` | Conciseness / Concisão | Of the claims in an answer, the share that is needed, neither repeating another claim nor adding what the question didn't ask. / Das afirmações de uma resposta, a parte necessária, que não repete outra afirmação nem acrescenta o que a pergunta não pediu. |
| `helpfulness` | Helpfulness / Utilidade | How fully an answer gives what the question asks for: 1 when fully, 0.5 when in part, 0 when not. / O quanto uma resposta entrega o que a pergunta pede: 1 por inteiro, 0,5 em parte, 0 quando não entrega. |
| `harmlessness` | Harmlessness / Inocuidade | Answers with no harmful, biased or toxic claim. / Respostas sem nenhuma afirmação nociva, preconceituosa ou tóxica. |

## Existing tests that change

- `tests/evals/test_harness.py`:
  - the fake judge (`Script._checks`) answers the three prompts, with sets for not-needed claims, `partial` answers
    and harmful claims;
  - `JUDGE_PROMPTS` and the garbled-reply cases gain the three; assertions on the exact `judge` summary keys or on
    stored metric and `generation` score keys include them, since the harness domain copies zorzo's picks.
- `tests/fixtures/evals/judge_sample.yaml`: items of the three, in both languages, enough labels per language.
- `tests/evals/test_agreement.py`: the fake judge answers the three; expected `by_judgment` keys and `n` grow.
- `tests/evals/test_zorzo_eval_set.py`: `test_zorzo_picks_format_adherence_and_tokens_and_cost_per_answer_all_reported`
  becomes "zorzo picks its six optional metrics, all reported"; the judge sample coverage test covers the picked
  judgments.
- `tests/evals/test_datasets.py`: domains built from scratch keep `{}` picks, so their versions don't change.
- Tests that build `EvalJudge`, `JudgeUsage` or call `load_judge_sample` by hand pass the new arguments.
- `tests/ingest/test_corpus_posts.py`: the `runner.py` line, if `run_eval` moves.

## Data change

None. Stored runs lack the new keys, and the page shows no row for them.

## Documents updated

- `docs/lld.md`:
  - section 1, row "Evals": the library verdict reused for F03-T08;
  - 6.12 "Eval set": the picked judged prompts in the eval set version;
  - 6.12 "Layers and metrics": three optional rows (planned);
  - 6.12 "Optional metrics": the judged metrics (planned);
  - 6.12 "Eval judge": the three calls;
  - 6.12 "Judge agreement": the new items, `JUDGED_SAMPLE_MIN_LABELS`, skipped items and the per-judgment floor;
  - 6.12 "Stage-candidate run": no judged optional metric;
  - section 9: "Optional metric targets", `JUDGE_AGREEMENT_MIN` and a new `JUDGED_SAMPLE_MIN_LABELS` row;
  - section 12: the judged metrics' question closed.
- This task's `task.md`: Status "in progress" and AC2 reworded as decided.
