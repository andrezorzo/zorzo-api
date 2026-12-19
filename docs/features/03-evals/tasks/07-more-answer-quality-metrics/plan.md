# Plan for F03-T07: More answer quality metrics, chosen per domain

Task: [task.md](task.md) · Spec: [spec.md](../../spec.md) · PRD: [prd.md](../../prd.md)

Each domain picks, in its package's `evals/metrics.yaml`, which optional metrics its eval runs measure and whether
each one gates. This task builds the three optional metrics that need no eval judge call:

- **Format adherence:** the answer step's first model output already met the answer contract.
- **Tokens per answer** and **cost per answer:** read from the in-memory trace.

zorzo picks all three, reported. The judged metrics (conciseness, helpfulness, harmlessness) are F03-T08; pairwise
preference is an open question in LLD "12. Open questions" (see "Decisions").

## Criteria

### AC1

**Mark:** integration test

**Scenario:** Given:
- the fixture corpus is ingested as a candidate;
- the harness domain picks the three metrics, reported (a copy of zorzo's `metrics.yaml`);
- the fake provider answers every case and reports its token counts and cost per reply;
- one English golden case's first answer draft is not the answer contract, and its `answer_contract` fallback
  answers with the contract;
- one English `multi_turn` case's first turn gets a draft that is not the contract, and its last turn's draft is the
  contract.

When the eval command runs the whole eval set, then:
- `eval_runs.metrics.languages.<lang>` holds `format_adherence`, `tokens_per_answer` and `cost_per_answer`, each
  `{value, target: null, passed: null, n}`.
- `format_adherence`:
  - English is below 1, Portuguese is 1;
  - its `n` counts the cases outside `faults`, not failed to measure, whose last turn's answer step gave a model
    output;
  - the multi-turn case counts as met: only its last turn is read.
- `tokens_per_answer` and `cost_per_answer`:
  - their `n` counts the answered cases outside `faults` that did not fail to measure;
  - each value is the mean of the `tokens` and `cost_usd` those cases' `end_to_end` rows store;
  - an answered golden case's stored `tokens` equal the sum of the token counts its fake replies reported.
- The malformed case's `end_to_end` row stores `format_first_ok` false and still passes: a reported metric is never
  a reason.
- The report prints `format missed: golden/<id> (en): answer:<provider>/<model> schema_miss`, with no question or
  answer text.
- The run passes and is linked, as it would be without the three metrics.
- An eval judge failure (a garbled reply) leaves the case unscored, listed in `failed_to_measure`, and out of the
  three metrics' `n`. This is the faithfulness rule, with no new path: none of the three calls the judge.

**Planned test:**
- Integration, the eval command as a subprocess, `tests/evals/test_harness.py`: "a run measures format adherence and
  tokens and cost per answer per language without changing its verdict".
- The existing `test_an_eval_judge_reply_that_isnt_its_json_leaves_the_case_unscored_and_fails_the_run` also asserts
  that the case is out of the three metrics' `n`.
- Unit, `tests/evals/test_metrics.py`, the aggregation:
  - a `faults` case is out;
  - a case that failed to measure is out;
  - a case with no answer output is not counted;
  - a provider failure followed by an `ok` output counts as met;
  - an `empty` output counts as missed;
  - `n` is per language;
  - with no case, the value is null and `n` is 0.

### AC2

**Mark:** integration test

**Scenario:**
1. **Gated pick.** Given a per-test copy of the harness domain whose `metrics.yaml` is `format_adherence: {target:
   1.0}`, and one English golden case whose first draft is not the contract. When the eval command runs the whole
   eval set, then:
   - `format_adherence` is stored with `target` 1.0, English `passed` false and Portuguese `passed` true;
   - no language holds `tokens_per_answer` or `cost_per_answer`, and no row's `scores` holds `tokens` or `cost_usd`;
   - the case's `end_to_end` row fails with the reason `answer format missed on the first output`;
   - the run fails and is not linked.
2. **No pick.** Given a copy whose `metrics.yaml` is `{}`, the run stores none of the three metrics, and no row holds
   their score keys.
3. **Invalid file.** Given a `metrics.yaml` that is missing, names an unknown metric, has a value other than
   `reported` or `{target: <number>}`, has a share target outside 0 to 1, or has a negative target, the eval command
   exits 1 naming the file and the problem, before the database or any model call.
4. **Nightly alert.** Given a stored nightly run in which a gated optional pick missed its target in one language, the
   `eval_regression` alert names that metric with its language, value and target. A nightly subset with no case
   covering a gated pick in a language stops the command.
5. **zorzo's choice.** zorzo's `metrics.yaml` picks the three metrics, each `reported`.

That an unpicked metric isn't shown is proved by AC3.

**Planned test:**
- Integration, `tests/evals/test_harness.py`:
  - "a domain that gates format adherence fails the run on a first output off the format";
  - "a domain that picks no optional metric stores none".
- Unit, `tests/evals/test_datasets.py`: "an invalid metrics file stops the eval set's load" (parametrized).
- Unit, `tests/evals/test_nightly.py`:
  - "a missed gated optional pick is named in the regression alert";
  - "the subset must cover a gated optional pick".
- `tests/evals/test_zorzo_eval_set.py`: "zorzo picks format adherence and tokens and cost per answer, all reported".

### AC3

**Mark:** HTTP test

**Scenario:**
- **New rows.** Given a stored current run whose metrics hold the three, reported, in both languages, when the visitor
  opens `/dash/evals` (and `lang=pt`):
  - Format adherence shows in Generation after Correctness, as a share;
  - Tokens per answer and Cost per answer show in End to end after First token p95;
  - tokens show as a whole number rounded half up, grouped (`1234.5` → `1,235`);
  - cost shows in US$, rounded half up to six decimals (`US$ 0.000123`);
  - each has its plain sentence and is marked reported;
  - none shows under Other;
  - the Portuguese page shows the Portuguese labels and sentences.
- **Unpicked metric.** Given a current run that stored only `format_adherence`, the page shows no Tokens per answer or
  Cost per answer row.
- **Gated cost in the trend.** Given stored `pre_release` runs with a gated `cost_per_answer` (target 0.0005), the
  trend has its chart:
  - its target reads `≤ US$ 0.0005`;
  - its axis tops at `charts.nice_max` of the largest value or target, not at a count's floor of 1.

**Planned test:** HTTP, `tests/dashboard/test_evals_page.py`:
- "the optional metrics show in their layers with their sentences and units" (parametrized by language);
- "a metric the run didn't store shows no row";
- "a gated cost per answer charts on its own scale".

### AC4

**Mark:** document

**Scenario:** The reviewer opens `run-cost.md` in the task folder and finds:
- **Judge calls:** the three metrics add 0 per case, so 0 per full run (238 cases) and 0 per nightly run (26 cases).
  The nightly subset (task 05) needs no resizing.
- **Time:** they add only reads of in-memory call records and traces, with no model call. A full run stays at
  pre-release run 13's time (about 1 h 15 min at `--pause 10`, F02-T48's `eval-run.md`), and a nightly run as it
  is.
- **The eval judge's spend:** no new judge call, so no change to the spend against `EVAL_RUN_BUDGET_USD` or
  `NIGHTLY_RUN_BUDGET_USD`. The judge draws on no free quota (LLD "6.12 Eval run", "Eval judge").
- **The local retrieval check of the corpus change:** see "Decisions".

No real run is needed, since the task adds no model call. The first real values come from the next pre-release run.

### AC5

**Mark:** document

**Scenario:** The reviewer finds, written in this plan commit (see "Updated documents"):
- in `docs/lld.md`:
  - section 1, row "Evals": the library verdict below;
  - 6.12 "Eval set": the domain's `metrics.yaml`;
  - 6.12 "Layers and metrics": three rows marked optional;
  - 6.12: a new bullet, "Optional metrics", with the per-domain choice and zorzo's picks;
  - 6.12 "Pass" and "Nightly run" (subset coverage): the gated picks;
  - section 8 "Evals figures": the units;
  - section 9: the optional targets' row;
  - section 12: the two open questions;
- in `docs/hld.md`: the domain part row.

## Contract

### `evals/metrics.yaml` (domain package) · new

| Item | Shape |
| --- | --- |
| Where | `domains/<name>/src/domain_<name>/evals/metrics.yaml`. Required: a missing file stops the load, as a missing dataset does |
| Content | A mapping from optional metric name to `reported`, or to `{target: <number>}`, which gates the metric. An empty file or `{}` picks none |
| Names | `format_adherence` (a floor, a share from 0 to 1); `tokens_per_answer` (a ceiling, ≥ 0); `cost_per_answer` (a ceiling in US$, ≥ 0) |
| Errors | An unknown name, any other value, an extra key beside `target`, or a target outside its bounds raises `DomainError`, naming the file and the problem. Every command that loads the eval set (pre-release, nightly, targeted, stage-candidate, smoke, agreement) then exits 1, before the database or any model call |
| Version | Not part of the eval set version |

### eval_runs.metrics (JSON) · altered

| Item | Before | After |
| --- | --- | --- |
| Keys per language | The fixed metrics of LLD 6.12 | Also each metric the domain picked, `{value, target, passed, n}`. `target` and `passed` are null when reported; a gated pick has its target and fails when it has no value |

### eval_results.scores (JSON) · altered

| Item | Before | After |
| --- | --- | --- |
| `end_to_end` row | Outcome, leaks, trace checks, tool calls… | Each key only when its metric is picked: `format_first_ok` (true, false, or null when not counted); `tokens` (int, from the last turn's trace, null with no trace); `cost_usd` (float, same rule) |
| `reason` | As now | With a gated pick, a counted case that misses also gets `answer format missed on the first output`, `tokens <n> over <target>` or `cost <x> over <target>` |

### Eval command report and summary · altered

| Item | Before | After |
| --- | --- | --- |
| Metric lines and the summary's `metrics` | The fixed metrics | Also the picked ones, per language |
| Report | — | With `format_adherence` picked, one line per counted case that missed, after the language-miss lines: `format missed: <dataset>/<id> (<lang>): <entry id> <schema_miss or empty>`. Not printed in a targeted run |

### GET /dash/evals · altered

| Item | Before | After |
| --- | --- | --- |
| Success response | A stored unknown metric shows under "Other" | The three metrics show in their layers with their plain sentences and units (tokens as a whole grouped number, cost in US$ with six decimals); a gated pick charts in the trend on its own scale |

No route, event, table, column or migration changes: both JSON columns already hold any key.

## Contract verification

- **`metrics.yaml`:**
  - a valid file with picks: AC1 and AC2;
  - an empty file: AC2;
  - every error case: AC2.
- **`eval_runs.metrics`:**
  - the reported picks: AC1;
  - a gated pick with its target and verdict, and an unpicked metric absent: AC2.
- **`eval_results.scores`:**
  - the new keys: AC1;
  - their absence when unpicked: AC2;
  - the gated reason: AC2.
- **Report:** the `format missed` line, AC1.
- **Nightly alert naming a gated pick:** AC2.
- **`GET /dash/evals`:**
  - the rows, the units and the trend scale: AC3;
  - an unpicked metric not shown: AC3.

## Decisions

- **Library verdict.** Searched again on 2026-12-19. The behaviour was read in the installed code, from the uv cache;
  nothing was run.
  - **DeepEval 4.3.6: discarded.**
    - It has no first-output format metric: `JsonCorrectnessMetric` validates the final output against a schema and
      asks the judge for a reason.
    - It has no tokens or cost per answer: it counts only its own judge's cost.
    - Toxicity and bias take 2 judge calls per answer (opinions, then verdicts), plus a reason call unless
      `include_reason=False`.
    - GEval writes its steps in an extra call and asks for `top_logprobs`.
    - Arena GEval, the pairwise one, takes 3 calls per comparison: steps, compare, and a rewritten reason it can't
      turn off.
    - Its import still loads `.env` files (`autoload_dotenv()` in `deepeval/__init__.py`), registers a `pytest11`
      plugin and carries PostHog telemetry.
  - **RAGAS 0.4.4: discarded.**
    - `AspectCritic`, with the predefined `harmfulness`, `maliciousness` and `conciseness`, is one call per answer
      with a binary verdict.
    - It brings about 600 MB (langchain, datasets…) and a telemetry thread, and its metrics turn judge errors into
      NaN (F03-T04).
  - **openevals 0.2.5 (MIT): not a dependency.**
    - It is a catalog of judge prompts (conciseness, RAG helpfulness, toxicity, fairness) and a
      `create_llm_as_judge` that calls a LangChain chat model (`init_chat_model`) or an OpenAI client.
    - That would bypass the gateway's pinned entry, its `params`, the budget reservation and the cooldown waits.
    - It brings langchain and langchain-openai.
    - Its rubrics may inform F03-T08's prompts; no text is copied.
  - **Phoenix, TruLens, Opik, continuous-eval and UpTrain:** as F03-T04's verdict.
  - **What stays ours:**
    - format adherence, from the eval gateway's call records, which already hold each `answer` stream's `schema_miss`
      or `empty` verdict;
    - tokens and cost per answer, from the in-memory trace's spans and cost, which the trace checks already build.
- **Format adherence.**
  - **What it reads:** the agent gateway's call records of the last turn. `call_count()` is snapshotted before each
    turn; cases run one at a time, so the records are the case's own.
  - **The first output:** the first record with call `STREAM_CALL` (`answer`) whose outcome is a model output: `ok`,
    `schema_miss` or `empty`.
    - The case met the format when that record is `ok`.
    - A provider failure (`rate_limited`, `timeout`, `other`) isn't an output and is skipped, so the first output of
      the entry the chain fell back to is the one read.
    - A contract fallback (`answer_contract`), a language retry (`answer_language`) or a repair (`repair`) is never
      the first output.
    - `empty` is a miss: it is the model's output, reasoning that used up `max_tokens` or a filter.
  - **Not counted:**
    - a case whose answer step gave no output: blocked, declined, contact, search-only, cut before the answer, or a
      canary stop that left no record;
    - a `faults` case;
    - a case that failed to measure.
  - **Layer:** `generation`, since it measures the answer model; its cases include answers that abstained.
  - **Metric:** the rate per language.
  - **Paid first:** with `EVAL_PAID_FIRST`, the first output is the paid entry's unless it failed as a provider. The
    record names the entry.
- **Tokens and cost per answer.**
  - **What they read:** the last turn's stored trace, when every turn left one.
    - Tokens are the sum of `tokens_in` and `tokens_out` over its spans; a null count is 0.
    - Cost is the trace's `cost_usd`.
    - Every model call the trace holds counts: route, tools, assess, answer and its retries, verify, repair. The eval
      judge has its own gateway and summary, and never counts.
  - **Counted:** the answered cases (with claims published), outside `faults`, that didn't fail to measure.
  - **Metric:** the mean per language, in the `end_to_end` layer.
  - **When gated:** both are bounds from above.
  - **The cost is the run's real spend** at the chain order the run used: the paid entry first with
    `EVAL_PAID_FIRST`, and a free fallback costs 0. The plain sentence says so, since it isn't what a visitor's free
    answer costs.
- **Unpicked metrics are neither computed nor stored:** no key in `eval_runs.metrics`, no `scores` key and no report
  line. The page shows only stored metrics, so it never shows them.
- **A gated pick:**
  - joins the "Pass" rule: `passed` reads `GATED` plus the gated picks;
  - joins `missed`, so the nightly `eval_regression` alert names it, after the fixed metrics, in language order;
  - joins `load_nightly`'s subset coverage: a case expecting only `answered` covers each of the three, which
    faithfulness already requires;
  - adds a reason to the `end_to_end` row of a counted case that misses: `answer format missed on the first output`,
    `tokens <n> over <target>`, or `cost <x> over <target>` with the cost in six decimals.

  A reported pick is never a reason.
- **Run modes:**
  - **partial run:** prints the picks (a retrieval-only run shows `n` 0) and stores nothing;
  - **targeted run:** prints no metric lines and no `format missed` lines;
  - **stage-candidate run:** its results file keeps `STAGE_METRICS`;
  - **smoke run:** measures no optional metric;
  - **retried case:** its last attempt's values replace the earlier attempt's, by the "Retry" rule.
- **Page:**
  - new units `TOKENS` (rounded half up to a whole number, `format.count`) and `USD` (`format.cost`, `COST_STEP`);
  - in the trend, a count keeps its axis floor of 1; tokens and cost top at `charts.nice_max` of their largest value
    or target;
  - format adherence sits after Correctness, and tokens and cost after First token p95;
  - no visual check, as in F03-T04: these are new rows in the existing table.
- **Judge calls:** 0 per case, so the nightly subset doesn't change and no free quota is spent.
- **Split (owner's decision, 2026-12-19):**
  - this task builds the per-domain picks, format adherence, and tokens and cost per answer;
  - F03-T08, blocked by this task, builds conciseness, helpfulness and harmlessness. Those need judge prompts,
    owner-labeled items in `judge_sample.yaml`, an agreement re-run and a paid real run;
  - pairwise preference isn't built in F03. It compares two answer sets, the model rounds' results files hold no
    answers, and comparing models is Phase 2 (spec, "Out of scope"). It is a question in LLD "12. Open questions".
- **Scope of the choice (owner's decision, 2026-12-19):**
  - only the optional metrics can be picked;
  - the fixed metrics of LLD 6.12 stay always on: they are the PRD's gates, and the page, the trend and the nightly
    coverage rely on them.
- **Where the picks and targets live (owner's decision, 2026-12-19):**
  - both live in the domain package's `evals/metrics.yaml`, and LLD "9. Values and configuration" names it as the
    owner of the optional targets;
  - picks in the domain file with targets in `config/evals.yaml` was discarded, since it would split one decision
    over two files;
  - the file isn't part of the eval set version: like a target in `config/evals.yaml`, a pick changes what a run
    reports, not the ruler.
- **zorzo's picks (owner's decision, 2026-12-19):** all three, reported. Their targets come later, from the owner,
  once runs measure them, as in F03-T04.
- **AC4 reworded (owner's decision, 2026-12-19):**
  - it said "the eval judge's free quota", but the judge has been a paid OpenRouter model since F02-T15 and F02-T44,
    and draws on no free quota;
  - it now reads "…costs in time and in the eval judge's calls and spend";
  - it is proved without a real run, since the task adds no model call.
- **Corpus posts (owner's decision, 2026-12-19):**
  - `evals-layers-and-metrics-en` and `-pt` list every metric, so the implementation adds a section, "Metrics each
    domain picks" / "Métricas que cada domínio escolhe", that names the three, reported, with the cost caveat, and
    bumps `updated`;
  - before and after the change, a local retrieval-layer run on `golden` and `facts` (local models, no billable
    call, as F05-T21 did) checks that no case loses its expected sources, recorded in `run-cost.md`;
  - the post text is part of the implementation, not of this plan commit.
- **Cost per answer and F02-T51 (owner's decision, 2026-12-19):**
  - this task stores the trace's real cost, and F02-T51's estimate at the paid price stays the dashboard's, so the
    two tasks don't depend on each other;
  - the estimate can later be derived from tokens per answer.

## Files and interfaces

- `packages/core/src/rag_core/evals/optional.py` (new):
  - `OPTIONAL_METRICS: Mapping[str, OptionalMetric]`, where `OptionalMetric(layer, at_most, lower, upper)`;
  - `Pick` (`reported` or `target`);
  - `OptionalPicks`, with `picked(name)` and `gated() -> dict[str, float]`;
  - `parse_picks(text, where) -> OptionalPicks`, which raises `DomainError`.
- `packages/core/src/rag_core/evals/datasets.py`: `METRICS_FILE = "metrics.yaml"`; `load_eval_set` reads it, not
  hashed; `EvalSet.metrics: OptionalPicks`.
- `packages/core/src/rag_core/evals/metrics.py`:
  - `CaseScore` gains `format_first_ok: bool | None`, `format_miss: tuple[str, str] | None` (entry, outcome),
    `tokens: int | None` and `cost_usd: float | None`;
  - `_optional(scores, picks)`;
  - `aggregate(..., picks)`;
  - `passed(..., picks)` and `missed(metrics, picks)` cover the gated picks;
  - `format_misses(scores)` for the report lines.
- `packages/core/src/rag_core/evals/runner.py`:
  - `EvalWiring` gains `calls: CallLog` (a protocol: `call_count()` and `stats(since)`) and `picks: OptionalPicks`;
  - `_turns` snapshots the call count per turn;
  - `_Ending` gains `first_answer: CallRecord | None`, `tokens` and `cost_usd`;
  - `_end_to_end_row` gets the picked keys and the gated reasons;
  - `report_lines` gets the `format missed` lines.
- `packages/core/src/rag_core/evals/nightly.py`: the gated picks' coverage.
- `apps/evals/src/rag_evals/wiring.py`: `build_wiring` passes the agent gateway as `calls`, and
  `config.eval_set.metrics` as `picks`.
- `domains/zorzo/src/domain_zorzo/evals/metrics.yaml` (new): the three metrics, `reported`, with a comment pointing to
  LLD 6.12 "Optional metrics".
- `domains/zorzo/src/domain_zorzo/corpus/evals-layers-and-metrics-{en,pt}.md`: the new section.
- `apps/dashboard/pages/eval_catalog.py`: the units `TOKENS` and `USD`, and three `MetricEntry`s (`at_most=True` for
  tokens and cost).
- `apps/dashboard/pages/evals.py`: `_formatter` and `_axis_top` for the new units.
- `apps/dashboard/pages/locale/pt/LC_MESSAGES/django.po` and `django.mo`.
- Tests:
  - `tests/evals/test_harness.py`, `test_metrics.py`, `test_datasets.py`, `test_nightly.py` and
    `test_zorzo_eval_set.py`;
  - `tests/dashboard/test_evals_page.py`.

| Metric | Label (en / pt) | Sentence (en / pt) |
| --- | --- | --- |
| `format_adherence` | Format adherence / Aderência ao formato | Answers whose model's first draft already had the required format, before any second try. / Respostas cujo primeiro rascunho do modelo já veio no formato exigido, antes de qualquer nova tentativa. |
| `tokens_per_answer` | Tokens per answer / Tokens por resposta | Model tokens read and written to produce one answer, on average. / Tokens lidos e escritos pelos modelos para produzir uma resposta, em média. |
| `cost_per_answer` | Cost per answer / Custo por resposta | What the models cost for one answer, on average, with the eval's model order (the paid model first). / Quanto os modelos custam por resposta, em média, na ordem de modelos da avaliação (o modelo pago primeiro). |

## Existing tests that change

- `tests/evals/test_harness.py`:
  - `Script` gains `malformed_first` (case ids) and `malformed_turns` (questions): their first answer reply isn't the
    contract;
  - assertions on the exact set of stored metric keys or `end_to_end` score keys now include the harness domain's
    picks, which come from its copy of zorzo's file;
  - AC2 needs a per-test copy of the domain.
- Tests that build `EvalWiring`, or call `aggregate`, `passed` or `missed`, by hand pass the new arguments.
- Test domains built from scratch in `tests/evals/test_datasets.py` get a `metrics.yaml`; the domains copied from
  zorzo already carry one.

## Data change

None. Stored runs lack the new keys, and the page shows no row for them.

## Updated documents

- `docs/lld.md`:
  - header: the date;
  - section 1, row "Evals": the library verdict;
  - 6.12 "Eval set": the domain's `metrics.yaml`;
  - 6.12 "Layers and metrics": three optional rows (planned);
  - 6.12: a new bullet, "Optional metrics" (planned);
  - 6.12 "Pass" and "Nightly run" (subset): the gated picks;
  - section 8 "Evals figures": the units and the axis;
  - section 9: the optional targets' row;
  - section 12: the judged metrics (F03-T08) and pairwise preference.
- `docs/hld.md`:
  - header: the date;
  - section 5, domain part table: "Eval datasets" becomes "Eval datasets and metrics".
- This task's `task.md`: Status "in progress", and AC4 reworded.
- `docs/features/03-evals/tasks/08-judged-answer-quality-metrics/task.md`: new.
