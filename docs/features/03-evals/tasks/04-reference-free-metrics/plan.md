# Plan for F03-T04: Answer relevancy, context relevancy and correctness

Task: [task.md](task.md) · Spec: [spec.md](../../spec.md) · PRD: [prd.md](../../prd.md)

The eval run gains three metrics. Each is measured by the eval judge, in one call per case with its own prompt, through the same pinned judge gateway as faithfulness:

- **Context relevancy** (retrieval layer): the share of the reranked passages that are relevant to the question.
- **Answer relevancy** (generation layer): the share of an answer's published claims that address the question.
- **Correctness** (generation layer, `facts` only): whether the answer states the expected fact.

The run stores and reports all three per language, with no target. `/dash/evals` shows them in their layers with their plain sentences. A real full run then records what the run costs in time and in the judge's free quota.

## Criteria

### AC1

**Mark:** integration test

**Scenario:** The fixture corpus is ingested as a candidate. The fake provider answers every case. The fake eval judge:
- finds one English golden case's claim irrelevant to its question;
- finds one of the passages of an English golden case irrelevant;
- finds one English `facts` answer missing its expected fact;
- labels everything else relevant and correct.

When the eval command runs the whole eval set, then:
- `eval_runs.metrics` holds, per language, `answer_relevancy`, `context_relevancy` and `correctness`, each with its stored value, `target` null, `passed` null and its `n`. Their cases:
  - `answer_relevancy`: the answered cases;
  - `context_relevancy`: the retrieval layer's cases;
  - `correctness`: the answered `facts` cases.
- The English values are below 1 and the Portuguese ones are 1.
- The run passes and is linked, as it would be without the three metrics.
- Each case's rows hold their scores:
  - `context_relevancy` in the retrieval row;
  - `answer_relevancy` and `correctness` in the generation row, `correctness` null outside `facts`.
- A row whose relevancy or correctness is below 1 still passes on those scores: none of the three is a reason.
- A partial run of the retrieval layer only reports `context_relevancy` and stores nothing.

**Planned test:** integration (eval command as a subprocess), `tests/evals/test_harness.py`, "a run reports answer relevancy, context relevancy and correctness per language without changing its verdict". Unit tests in `tests/evals/test_metrics.py` cover the aggregation: share per case, mean per language, `n`, and no value with no case.

### AC2

**Mark:** integration test

**Scenario:** The eval judge replies with text that isn't the JSON it was asked for, on one case and one prompt (once per prompt: answer relevancy, context relevancy, correctness). Then:
- that case is unscored: it is listed in `failed_to_measure`;
- its row's reason names which judgment failed, with no question or answer text;
- the metric leaves the case out of its `n`;
- the run fails and stores no link, as an unscored faithfulness does (LLD "6.12 Eval run", "Pass" and "Eval judge").

**Planned test:** integration, `tests/evals/test_harness.py`, "an eval judge reply that isn't its JSON on a new metric leaves the case unscored and fails the run" (parametrized by prompt).

### AC3

**Mark:** HTTP test

**Scenario:** A stored current run holds the three metrics in both languages, each with a value, a null target and an `n`. When the visitor opens `/dash/evals`:
- Context relevancy shows in the retrieval layer;
- Answer relevancy and Correctness show in the generation layer;
- each shows its plain sentence and its stored value as a share, marked as reported (no target, no pass or fail);
- none of them shows under "Other";
- the Portuguese page (`lang=pt`) shows their Portuguese labels and sentences.

**Planned test:** HTTP, `tests/dashboard/test_evals_page.py`, "the new metrics show in their layers with their sentences, as reported".

### AC4

**Mark:** document

**Scenario:** The reviewer opens `judge-cost.md` in the task folder and finds a record of one real full eval run, made after the code is merged into the branch. The record gives:
- the command, the commit, the corpus and eval set versions, the start and end time (UTC);
- the run's summary;
- the eval judge's calls and tokens, per prompt, from the run's new `judge` summary;
- the judge's free limits on Groq as the account's console showed them that day, and the share of the daily limits the run used;
- the OpenRouter key's usage before and after the run;
- the first measured values of the three metrics;
- the judge calls an answered case now costs: faithfulness, plus answer relevancy, plus correctness on `facts`, plus context relevancy on each retrieval case. Task 05 sizes the nightly subset against this figure.

### AC5

**Mark:** document

**Scenario:** The reviewer finds:
- in `docs/lld.md`, "6.12 Eval run", "Layers and metrics": the three rows, each with its layer, its definition, its cases and "Reported";
- in "Eval judge": the four prompts, one call each per case, and their part in the eval set version;
- in section 1, "Evals": the library verdict below.

These entries are written in this plan commit (see "Updated documents").

## Contract

### eval_runs.metrics (JSON) · altered

| Item | Before | After |
| --- | --- | --- |
| Keys per language | Faithfulness and the other metrics of LLD "6.12" | Also `answer_relevancy`, `context_relevancy`, `correctness`, each `{value, target: null, passed: null, n}` |

### eval_results.scores (JSON) · altered

| Item | Before | After |
| --- | --- | --- |
| `retrieval` row | `recall`, `mrr`, … | Also `context_relevancy` (share, or null when unscored) |
| `generation` row | `faithfulness`, `citations_valid`, `language_match` | Also `answer_relevancy` (share, or null when unscored) and `correctness` (true, false, or null outside `facts` or when unscored) |

### Eval command summary (stdout JSON) · altered

| Item | Before | After |
| --- | --- | --- |
| Summary | version, eval set, cases, partial, passed, stopped, metrics | Also `judge`: per prompt (`faithfulness`, `answer_relevancy`, `context_relevancy`, `correctness`), calls, failures, tokens in and tokens out |

### GET /dash/evals · altered

| Item | Before | After |
| --- | --- | --- |
| Success response | The three metrics, when stored, under "Other" | In their layers with their plain sentences, as reported |

No table, column, migration or event changes: both JSON columns already hold any key.

## Contract verification

- `eval_runs.metrics` and `eval_results.scores` with the new keys: AC1.
- An unscored new metric in `failed_to_measure` and the row's reason: AC2.
- The summary's `judge` counts: AC1 asserts the calls per prompt on the fixture run; AC4 records real ones.
- `GET /dash/evals` with the three metrics in their layers: AC3.

## Decisions

- **Library verdict** (searched again, 2026-12-04; behaviour read in the installed code, nothing executed):
  - **DeepEval 4.3.4: discarded.**
    - Calls per case: answer relevancy takes 2 (statement extraction, then verdicts) even with `include_reason=False`. Contextual relevancy takes one call per passage.
    - There is no correctness metric, only the generic GEval.
    - On import it loads `.env`, `.env.{APP_ENV}` and `.env.local` (`config/settings.py`, `autoload_dotenv`). It registers a `pytest11` plugin that our test runs would load. Every `measure` queues PostHog telemetry unless opted out.
  - **RAGAS 0.4.4: discarded.**
    - Answer relevancy takes 3 generations plus an embedding model. `FactualCorrectness` takes 2 calls in precision mode and 4 in recall or f1. `AnswerCorrectness` takes 3 calls plus embeddings.
    - `ContextRelevance` swallows every exception into NaN. That would hide the judge's quota and deadline errors, which must leave a case unscored.
    - It pulls about 600 MB (langchain, datasets, pyarrow), and its import starts a telemetry thread.
  - **Arize Phoenix evals 3.10.0, TruLens 2.16.0, Opik 2.2: not adopted.** Each brings a tracing or eval platform the gateway and the stored runs already cover. Their code was not read for this verdict.
  - **continuous-eval and UpTrain: discarded.** Unmaintained since 2025-01 and 2024-05.
  - **What stays ours:** three prompts and three schema-checked calls next to `judge_claims`, through the same gateway, which already owns the pinned entry, JSON mode, validation, spend and the deadline. Ideas taken from the libraries:
    - per-statement yes/no shares (DeepEval's answer relevancy), with our published claims as the statements, so no extraction call;
    - the recall direction of correctness (RAGAS): is the reference fact stated in the answer.
- **One call per metric and case, never one combined call:** each prompt is a ruler of its own. A combined reply would put three judgments behind one schema, and one miss would unscore all three. The passages, which carry most of the tokens, go only to the context relevancy call either way.
- **Context relevancy is measured where recall is:** the retrieval layer's cases (with expected sources, one question each), over the `RERANK_TOP_N` passages it reranked. The score is the share of passages the judge labels relevant, and the metric is the mean per language. The reasons:
  - the same passages as recall, so the page compares like with like;
  - no chat model;
  - fewer calls than over every answered case;
  - it also works in a retrieval-only partial run.

  It is reference-free, so it could cover cases without expected sources later. That is a change to the LLD row, not this task.
- **Answer relevancy is per claim:** the judge labels each published claim as addressing the question or not. For `multi_turn`, the judge also sees the earlier turns' questions, since the last one depends on them. The score is the share per answer, and the metric is the mean over answered cases. It measures whether what was published answers the question. The answer's completeness against the facts is correctness's job.
- **Correctness is per answer, on `facts`:** given the question, the expected answer and the published claims, the judge says whether the claims state the expected fact; a paraphrase or translation counts. The metric is the rate over the answered `facts` cases. An unanswered `facts` case is already an end-to-end miss.
- **Reported, not gated:** no target, `passed` null, not in `GATED`, and never a reason on its row (spec "New metrics"). The targets come later, by the owner, into LLD "9. Values and configuration".
- **The prompts are part of the eval set version:** `prompts/answer_relevancy.md`, `context_relevancy.md` and `correctness.md` sit next to `faithfulness.md`, and the version's SHA-256 covers all four. So the first run after this task has a new eval set version.
- **Judge counts in the summary:** the judge's wrapper counts calls, failures and tokens per prompt from each `Completion.usage`. It counts in memory and prints them in the summary. It stores nothing, and the run's verdict ignores them. AC4 needs them, and the planned per-call stats of F02-T14 are per gateway entry, not per prompt.
- **Page tests seed rows with SQL** and harness tests use the fake provider, as F03-T01–T03 and F02-T13 did.
- **A judge failure on a new metric fails the run (owner's decision, 2026-12-04):** AC2 as written. The case is unscored, as with faithfulness (LLD "Pass": a failed measurement is not a result). AC1 then means a low value never changes the verdict, while a failed measurement does, so a run that stores the three metrics has measured every case. Accepted cost: a flaky judge can block an activation through a metric that isn't gated.
- **The judge's free daily quota is measured by AC4's run (owner's decision, 2026-12-04):**
  - **Estimate:** a full run today makes about 93 faithfulness calls. This task adds about 93 answer relevancy calls, 16 correctness calls and 56 context relevancy calls, about 260 judge calls in all.
  - **The risk is tokens:** a context relevancy call carries up to `CONTEXT_MAX_TOKENS` of passages, roughly 150K tokens per run for that prompt alone. Groq's rate-limits page lists `qwen/qwen3.8-27b` at 30 RPM, 1K RPD, 8K TPM and 200K TPD, but marks those as the Developer plan's base limits; the free plan's numbers weren't readable there.
  - **If a run exceeds it:** the judge answers 429, cases go unscored, and the run fails (LLD "Eval judge": no fallback).
  - **What the task does:**
    - The design stays as it is, and AC4's run measures it.
    - Before the run, the free limits are read in the account's console.
    - If one run doesn't fit, the record says so, and the remedy is a later owner call outside this plan: a paid judge tier, or context relevancy over fewer passages.
    - `--pause` already keeps the run under the per-minute limits.
- **AC4's real run (owner's decision, 2026-12-04):**
  - One full run, up to `EVAL_RUN_BUDGET_USD` (US$0.50) on the chains' paid entry, plus the providers' free quotas. F02-T13's full run spent US$0.003.
  - It runs on the first free UTC day after the F02-T14 round, which uses the same OpenRouter free quota, against the local database, with `--pause 30` (about two hours).
  - If it stops on the budget or on a 429, the record says so, and one retry is allowed the next UTC day.
## Files and interfaces

- `packages/core/src/rag_core/evals/judge.py`:
  - `judge_answer_relevancy(gateway, prompt, question, earlier, claims, …) -> list[bool]`;
  - `judge_context_relevancy(gateway, prompt, question, passages, …) -> list[bool]`;
  - `judge_correctness(gateway, prompt, question, expected, claims, …) -> bool`;
  - their strict schemas (`ClaimRelevance`, `PassageRelevance`, `FactCheck`);
  - `JudgeError` on a failed call or an incomplete labelling;
  - a `JudgeUsage` counter per prompt.
- `packages/core/src/rag_core/evals/metrics.py`:
  - `CaseScore` gains `answer_relevancy`, `context_relevancy` and `correctness`;
  - the reported metrics in `_language` (and the share helper);
  - `_failed_to_measure` keeps reading `unscored`, which now covers any of the four judgments.
- `packages/core/src/rag_core/evals/runner.py`:
  - `EvalWiring` gains the three judge callables;
  - `_retrieval` judges its passages;
  - `_generation` judges relevancy and, on `facts`, correctness;
  - the rows' scores and reasons;
  - `RunReport.summary()` gains `judge`.
- `packages/core/src/rag_core/evals/datasets.py`: the four judge prompts (`EvalSet.judge_prompts`) and their place in the version hash.
- `apps/evals/src/rag_evals/__main__.py`: wiring of the three judge calls and of the usage counter.
- `domains/zorzo/src/domain_zorzo/evals/prompts/`: `answer_relevancy.md`, `context_relevancy.md`, `correctness.md`. The harness test domain also gets them.
- `apps/dashboard/pages/eval_catalog.py`: three `MetricEntry`s, which also sets their order in the layer:
  - `context_relevancy` after the cross-lingual ones;
  - `answer_relevancy` and `correctness` after `language_match`.
- `apps/dashboard/pages/locale/pt/LC_MESSAGES/django.po` and `django.mo`: the labels and sentences.
- Tests: `tests/evals/test_harness.py`, `tests/evals/test_metrics.py`, `tests/evals/test_datasets.py`, `tests/dashboard/test_evals_page.py`.

## Existing tests that change

- `tests/evals/test_harness.py`, `Script._checks`: the fake eval judge answers every judge call by its model. It now dispatches by the payload's keys to the four prompts, and the existing "isn't its JSON" case keeps targeting faithfulness.
- `tests/evals/test_datasets.py`: the eval set version now changes with any of the four prompts, not only `faithfulness.md`.

## Data change

None. Stored runs keep their metrics and simply lack the three keys. The page shows no row for a metric a run didn't store.

## Updated documents

- `docs/lld.md`, header: date.
- `docs/lld.md`, section 1, "Code structure", libraries table, row "Evals": the verdict above (DeepEval 4.3.4, RAGAS 0.4.4 and the others), replacing "evaluated again with F03's reference-free metrics".
- `docs/lld.md`, "6.12 Eval run":
  - "Eval set": the version hashes the four judge prompts.
  - "Layers and metrics": three rows, each "Reported" (planned, F03-T04):
    - context relevancy, `retrieval`, with expected sources;
    - answer relevancy, `generation`, answered;
    - correctness, `generation`, answered `facts`.
  - "Eval judge": one call per prompt and case, with a failure leaving the case unscored.
- `docs/lld.md`, "12. Open questions", the line on a change of the judge prompt: it names the four prompts.
- `docs/lld.md`, "12. Open questions": a new line, the agent metrics (tool and argument correctness, step
  efficiency, plan adherence and quality, task completion, route accuracy) to evaluate again in F04's spec
  (owner's decision, 2026-12-04).
