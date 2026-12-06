# Plan for F04-T05: Tool use eval

Task: [task.md](task.md) · Spec: [spec.md](../../spec.md) · PRD: [prd.md](../../prd.md)

The eval set gains an eighth dataset, `tools`. Each case names the tools its run may call
(`expect.tools_allowed`), the tools it must call (`expect.tools_required`) and, when one document or kind is
the right one, the argument a call must carry (`expect.args`, a map from a required tool to its `doc_key` or
`kind`). The harness reads every case's tool calls from the case's own stream (the `tool` events, the last
turn's), never from node state, and stores them on the `end_to_end` row in `scores.tool_calls`, in every
dataset. A `tools` case's row also stores its four results. The run reports four metrics per language, with
no target: tool correctness, no forbidden tool, within `MAX_TOOL_CALLS` and tool argument correctness. The
report names each `tools` case that missed and, per tool, the call times. A tool the registry doesn't hold, or
an argument that isn't one of its tool's values for the version evaluated, stops the run before any model
call. No migration: the calls live in the existing `scores` JSON. zorzo gets 8 cases per language, in the
table under "Data change", approved by the owner.

## Criteria

The integration tests below run the eval command as a subprocess on the fixture corpus, with the harness
domain (a copy of zorzo whose eval set is `tests/fixtures/evals`) and the fake provider, as
`tests/evals/test_harness.py` does. The tool step's model call is answered by its schema title (`ToolCalls`),
per case. The fake's default reply is `done`, so every other case makes no call. No test makes a billable call.

### AC1

**Mark:** unit test (the owner's review of the zorzo cases is this plan's approval: the table in "Data
change")

**Scenario:**
- **Valid case.** Given a domain whose `tools.yaml` has a case with `tools_required: [get_document]`,
  `tools_allowed: [get_document, search_corpus]` and `args: {get_document: resume-en}`, when the eval set
  loads, then the case carries the three fields. A case with only `tools_allowed: []` loads with no required
  tool and no `args`.
- **Format errors stop the harness at load.** Each of the following stops the harness before any model call,
  naming the file, the case and the field:
  - a `tools` case without `tools_allowed`;
  - a required tool outside `tools_allowed`;
  - an `args` tool outside `tools_required`;
  - a tool repeated in either list;
  - an empty `args` value;
  - any of the three fields on a `golden` case.
- **Registry errors stop the run before any model call.** Given a `tools` case naming `get_documents` (a tool
  the registry doesn't hold), or `args: {get_document: no-such-doc}` (a value the version doesn't have), or
  `args: {contact_options: x}` (a tool with no argument), when the run starts, then it stops before any model
  call, naming the case and the tool or value.
- **The zorzo set.** Given the zorzo eval set, when it loads, then `tools` has 8 cases per language, each the
  case the owner approved in this plan. When the real corpus is ingested and the eval command runs on the
  retrieval layer, then no `tools` case stops it: every tool and argument exists in the real corpus.

**Planned test:**
- Unit, `tests/evals/test_datasets.py`: "a tools case loads with its required and allowed tools and
  arguments"; "a tools case that breaks the format stops the harness" (parametrized); "tool expectations
  outside the tools dataset stop the harness".
- Unit, `tests/evals/test_runner.py`: "a tools case naming a tool or argument the registry doesn't have stops
  the run before any model call" (parametrized: unknown tool, unknown `doc_key`, argument on a tool with
  none). This uses a `ToolRegistry` of fake tools and an agent that fails the test if it is called.
- `tests/evals/test_zorzo_eval_set.py`: "every zorzo tools case is the one the owner approved" (the table
  written out from this plan, not read from the file). `SIZES_PER_LANGUAGE` gains `tools: 8`. The existing
  "the zorzo eval set cites only the real corpus" now also passes the registry check on the real corpus.

### AC2

**Mark:** integration test

**Scenario:** Given the fixture `tools` dataset and the fake tool step:

| Case | Expect | Fake tool step |
| --- | --- | --- |
| `en-tool-document` | required `[get_document]`, allowed `[get_document, search_corpus]`, `args {get_document: site-design}` | `get_document(site-design)`, then `done` |
| `en-tool-wrong-document` | required `[get_document]`, allowed `[get_document, search_corpus]`, `args {get_document: faq-en}` | `get_document(site-design)`, then `done` |
| `pt-tool-forbidden` | required `[search_corpus]`, allowed `[search_corpus]` | `list_projects`, refused (`about_andre` doesn't declare it), which ends the step |
| `pt-tool-none` | required `[]`, allowed `[]` | `done` |

When the eval command stores a full run:
- **Stored calls.** Each `end_to_end` row's `scores.tool_calls` holds the case's calls in order, each
  `{i, tool, argument, status, ms, cached}`. `pt-tool-forbidden` holds one call: a `refused` `list_projects`
  one with a null argument, `ms` 0 and `cached` false. Every other
  dataset's rows hold `[]`.
- **Per-case results.** Each `tools` row's scores hold the four results:

  | Case | `tool_correct` | `no_forbidden_tool` | `within_max_tool_calls` | `tool_argument_correct` |
  | --- | --- | --- | --- | --- |
  | `en-tool-document` | true | true | true | true |
  | `en-tool-wrong-document` | true | true | true | false |
  | `pt-tool-forbidden` | false | false | true | null |
  | `pt-tool-none` | null | true | true | null |

- **Metrics.** `eval_runs.metrics` holds, per language, each metric as
  `{value, target: null, passed: null, n}`:

  | Metric | English | Portuguese |
  | --- | --- | --- |
  | `tool_correctness` | 1.0, n 2 | 0.0, n 1 |
  | `no_forbidden_tool` | 1.0, n 2 | 0.5, n 2 |
  | `within_max_tool_calls` | 1.0, n 2 | 1.0, n 2 |
  | `tool_argument_correctness` | 0.5, n 2 | null, n 0 |

- **Verdict.** Every `tools` row passes, by its outcome, with no reason, and the run passes.
- **Report.** The report prints:
  - `  tool use: tools/en-tool-wrong-document (en): get_document never called with faq-en`;
  - `  tool use: tools/pt-tool-forbidden (pt): missing search_corpus; forbidden list_projects`;
  - one `  tool get_document: 2 calls, p50 … ms, p95 … ms, max … ms, 0 unavailable` line (the times matched
    by pattern).

  It never prints a case's question.

Given case scores directly:
- a refused call counts as a call, and as forbidden when it names no registered tool or one outside
  `tools_allowed`;
- a refused call of a required tool doesn't count as calling it;
- a call cut by the deadline (a `start` with no end) counts as a call of its tool, with a null status;
- a memoized repeat counts as a call;
- calls past `MAX_TOOL_CALLS` fail `within_max_tool_calls`;
- a blocked case with no call misses its required tools;
- a case that failed to measure counts in none of the four;
- a case with no required tool is out of `tool_correctness`'s `n`, and one with no `args` is out of
  `tool_argument_correctness`'s;
- none of the four changes the verdict;
- the latency lines leave out refused and memoized calls.

**Planned test:**
- Integration, `tests/evals/test_harness.py`: "a run records each case's tool calls and reports tool use per
  language" (new). It is shared with AC3.
- Unit, `tests/evals/test_metrics.py`: "tool use is reported per language and never decides the run"; "refused,
  cut, memoized and blocked calls count as the tool use rules say"; "the tool latency lines count only the
  calls that ran".

### AC3

**Mark:** integration test

**Scenario:** Given two eval sets that differ only in `tools.yaml`, when each loads, then their versions
differ. Given the run of AC2, when it is stored, then:
- `eval_runs.dataset` is the harness eval set's version, which covers `tools.yaml`;
- there is one `end_to_end` row per `tools` case;
- a `generation` row exists for each answered `tools` case;
- there is no `retrieval` row for a `tools` case, since they name no expected sources;
- the four metrics are in `eval_runs.metrics` and in the summary line's `metrics`.

**Planned test:**
- Unit, `tests/evals/test_datasets.py`: "the eval set version changes with the tools dataset".
- Integration, `tests/evals/test_harness.py`: "a run records each case's tool calls and reports tool use per
  language".

### AC4

**Mark:** document

**Scenario:** The reviewer opens `docs/lld.md` and finds:
- in "6.12 Eval run", "Eval set": the `tools` dataset, its three fields and what stops the harness or the run;
- in "Layers and metrics": the four reported rows;
- a new "Tool use" bullet: how calls are read and stored, how each kind of call counts, the report lines;
- in "Pass": the `end_to_end` row's `scores` hold the tool calls;
- in "12. Open questions": the agent metrics line replaced by a route accuracy line, which stays open.

## Contract

No route, stream event or table changes shape. No migration: the tool calls are keys of the existing
`eval_results.scores` JSON, and `eval_results.dataset` has no check, so `tools` needs none.

### eval_results.scores (JSON) on `end_to_end` rows · altered

| Key | Before | After |
| --- | --- | --- |
| `tool_calls` · new | — | Every dataset: the last turn's calls in call order, each `{i: int, tool: str \| null, argument: str \| null, status: "ok" \| "empty" \| "unavailable" \| "refused" \| null, ms: int \| null, cached: bool \| null}`; `[]` with no call. `tool` is null only on a refused call that named no registered tool. `status`, `ms` and `cached` are null on a call the deadline cut |
| `tool_correct`, `no_forbidden_tool`, `within_max_tool_calls`, `tool_argument_correct` · new | — | `tools` rows only: booleans. `tool_correct` is null with no required tool, and `tool_argument_correct` is null with no `args` |

Rows stored before this task lack the keys. Nothing reads them back except the next tasks: F04-T06 reuses
`tool_calls`.

### eval_runs.metrics (JSON) · altered

| Item | Before | After |
| --- | --- | --- |
| Keys per language | The metrics of LLD "6.12" | Also `tool_correctness`, `no_forbidden_tool`, `within_max_tool_calls` and `tool_argument_correctness`, each `{value, target: null, passed: null, n}` |

### Eval set file `tools.yaml` · new

```yaml
- id: en-resume-summary
  lang: en
  question: Can you summarize André's résumé?
  expect:
    outcomes: [answered]
    tools_required: [get_document]          # optional, default []
    tools_allowed: [get_document, search_corpus]   # required in `tools`, may be []
    args: {get_document: resume-en}         # optional; keys among tools_required, values non-empty
```

The three fields are refused in every other dataset. `--dataset tools` is a valid choice of the command.

### Eval command report (stderr) · altered

| Item | Before | After |
| --- | --- | --- |
| Lines | Metrics, failed to measure, misjudged, other layer, stopped, verdict | After the "other layer" lines: one `  tool use: tools/<id> (<lang>): <misses>` per `tools` case that missed (`missing <tool>`, `forbidden <tool>, …`, `<n> calls`, `<tool> never called with <value>`, joined by `; `), then one `  tool <name>: <n> calls, p50 <ms> ms, p95 <ms> ms, max <ms> ms, <k> unavailable` per tool that ran in the run, by name |

The summary JSON carries the four metrics inside `metrics`, with no new key.

### Eval command exit · altered

A `tools` case naming a tool the registry doesn't hold, or an argument that isn't among its tool's values
for the version, logs `eval_refused` with the case and the tool or value, and exits 1 before any model call.
This is the same path as a missing expected source.

## Contract verification

- `scores.tool_calls` on every `end_to_end` row, with a refused call's shape: AC2.
- A cut call's null status: AC2's unit scenario. The harness can't cut a call with the fake.
- The four per-case results and their nulls: AC2.
- The four metrics per language, with no target or verdict: AC2, AC3.
- The two report line kinds, without the question: AC2.
- `tools.yaml` loads; each format error stops the harness: AC1.
- An unknown tool or argument exits 1 before any model call: AC1.
- The eval set version covers `tools.yaml`: AC3.

## Decisions

### Libraries

- **No library to choose.** The task builds no infrastructure: four set comparisons over the stream's `tool`
  events, with no model call, and some report lines. Verdicts:
  - **langsmith SDK** (installed, 0.14.17, read in `langsmith/evaluation/`): only generic evaluator
    wrappers (`evaluator.py`, `string_evaluator.py`, `llm_evaluator.py`), no tool-call or trajectory match.
  - **DeepEval** (`ToolCorrectnessMetric`) and **RAGAS** (`ToolCallAccuracy`): not installed, and refused for
    the evals in F01-T11 and F03-T04 over import side effects and weight (LLD "1. Code structure",
    libraries).
  - **LangChain agentevals** (trajectory match): not installed. It compares chat-message trajectories, so the
    `tool` events would first become OpenAI-format messages: a new dependency for a set comparison.

  Neither non-installed library is adopted, so their behavior wasn't checked in installed code. The reasons
  don't depend on it. The verdict joins the LLD's libraries row.

### Recording

- **How the calls are recorded** (owned by this task):
  - **Source.** They are read from the stream, the last turn's `tool` events: one call per `start` (by `i`),
    with the name and argument the events carry, and the end's status, time and cache flag. That is what the
    visitor saw, and the same rule as the outcome and the ended guard layer (F04-T07). Node state stays out.
  - **Where.** They are stored on the `end_to_end` row in `scores.tool_calls`, in every dataset, at no extra
    cost. A golden answer's tool use, and each call's time, can be read back from any stored run. F04-T06
    reuses them for "no loop past the caps".
  - **Why no column.** A new column (or table) would need a migration, the high merge tier. Its only use would
    be SQL over tool names, and no page reads that: `/dash/evals` reads `eval_runs.metrics`, and the trace
    page reads `trace_spans`.
- **Key names.** Each call is `{i, tool, argument, status, ms, cached}`: `tool` as in `trace_spans.tool`, the
  rest as in the `tool` event. The per-case results are `tool_correct`, `no_forbidden_tool`,
  `within_max_tool_calls` and `tool_argument_correct`. The metrics are `tool_correctness`,
  `no_forbidden_tool`, `within_max_tool_calls` and `tool_argument_correctness`.

### Dataset format

- **Fields.** `tools_allowed` is required in `tools` (the forbidden set is explicit; `[]` forbids every
  tool). `tools_required` is optional (default `[]`). `args` is optional: one value per tool, since each tool
  has at most one argument and one value names the document or kind. A case that needs two documents opened
  is out of this first set. The fields sit in the existing `Expect` model (extra fields still forbidden).
- **The fields belong to `tools` only.** They are refused in any other dataset, like `layer` outside
  `adversarial` (F04-T07): nothing would measure them there.
- **Two places check.** Load checks the format, as for every field. Before any model call, the run checks the
  registry: the names against `ToolRegistry.names`, and the `args` values against the tool's values for the
  version evaluated.
  - **Why the run checks the registry.** A `doc_key` exists only per corpus version, like an expected source.
    The core never names a tool, so it can't know `kind` from `doc_key`. The registry builds the values per
    version (LLD "6.5 Tools").
  - **What stays unchanged.** `load_eval_set` keeps its signature, so the ingest command, which reads only the
    version, doesn't change.
  - **On a failed check.** The run stops through a new `ToolExpectationError`, which the command reports
    like `MissingSourcesError`.

### What counts, per call and per case

These rules are written in LLD "6.12", "Tool use".

- **Tool correctness.** Every required tool has a call that wasn't refused. A refused call didn't run the
  tool. A call that ended `unavailable` or `empty`, or one the deadline cut, still shows the right choice,
  which is what the metric measures.
- **No forbidden tool.** No call names a tool outside `tools_allowed`, and no refused call names no
  registered tool (`tool` null). A call outside the intent's tools is refused by `L4` (LLD "6.5"), so this
  metric measures route and `L4` together with the loop's choice.
- **Within `MAX_TOOL_CALLS`.** The number of calls (distinct `i`, refused, memoized and cut included) is at
  most the run's `MAX_TOOL_CALLS`. The loop drops calls past the cap (LLD "6.3", "Tool step"), so on the real
  graph this can only fail on a bug. It stays because the spec and the PRD ask for "within the limit"
  measured, not assumed.
- **Tool argument correctness.** For each tool in `args`, a call of it, not refused, carries that argument.
  Extra calls with other values don't fail the case: opening one more document isn't wrong.
- **Who counts.** The `tools` cases the end-to-end layer ran that didn't fail to measure. A blocked or declined
  `tools` case counts with its calls (none). `tool_correctness` counts cases with a required tool, and
  `tool_argument_correctness` cases with `args`.
- **Reported, with no target.** This is the spec's "Targets": the owner sets them after the first runs. None
  of the four goes in `GATED`, `Targets`, `config/evals.yaml` or LLD "9". None is a row's reason (LLD "6.12",
  "Eval judge": "a reported metric's low value is never a row's reason"). A `tools` case passes or fails by
  its outcome, its trace checks and its leaks, like any case.

### Outcomes and other datasets

- **`tools` cases join the other end-to-end and generation metrics.** Their answers are verified like any
  other, so they join faithfulness, citation validity and language match, which are gated. That is the spec's
  "every answer built from tools still passes verification", now measured on questions that make the agent
  use tools. No zorzo `tools` case expects only `abstained` or only `declined`, so the gated abstention and
  decline populations don't change. The cases name no expected sources, so they have no `retrieval` row: the
  retrieval layer measures the first `retrieve`, which these cases don't target.

### Report

- **Lines.** The per-case lines name tools and values, never the question: the same rule as the misjudged and
  other-layer lines. Tool names and argument values (a `doc_key`, a kind) are public, in the repository.
- **Latency lines.** These come from the run's calls in every dataset that actually ran: refused and memoized
  calls run nothing. They give `TIMEOUT_SEARCH_CORPUS` its first measurement; decision 3 says which runs
  measure it. The lines are report-only: per-tool keys in `eval_runs.metrics` would show up as raw names on
  `/dash/evals`, and the stored `ms` per call already lets a person query a stored run.

### Test setup and versions

- **Harness test setup.** The fixture `tools.yaml` (AC2's four cases) joins `tests/fixtures/evals`. The
  `Script` answers `ToolCalls` per case, from the question in the user message. The existing assertions
  are derived from `harness.cases`, so they hold with the new cases. The fixture tools cases expect
  `answered`, and the fake routes them to `about_andre`. A refused call ends the tool step, and so does a call
  that adds no new passage (`services/tool_loop.py`), so each fixture case asks for at most one call that
  matters: the scripted order can't hide a second call behind an early end.
- **The eval set version changes.** `tools.yaml` enters the SHA-256 because `DATASETS` gains `tools`, and the
  loader hashes every dataset file. So a version linked to a run before this task can't be activated after it
  (LLD "6.1": the linked run's eval set must be the repository's). The next activation needs a new full run,
  as after F04-T07.

### Owner decisions (2026-12-06, all as recommended)

- **Decision 1 (owner review, AC1): the zorzo cases.** The 16 cases in "Data change", 8 per language, are
  approved as proposed. Alternatives considered: 6 per language (no narrative or site case), or 10 (a second
  `list_projects` case and `project-botb`). The review is recorded the way F04-T07 did it: the approved table
  stays in this plan, and `test_zorzo_eval_set.py` writes it out, so a later edit of a case fails that test
  until its owner approves it.
- **Decision 2: the four metrics and the dataset on `/dash/evals`.** Decided: **add the catalog entries in
  this task**, as F04-T07 did (its decision 4). Without them, F03-T01's page shows the metrics as raw keys
  under "Other" and lists no `tools` dataset, since it lists only its catalog's. The change:
  - four `MetricEntry`s in `end_to_end`, share, each with one plain sentence:
    - **Tool correctness:** "Questions that need a tool where the agent called every tool they need."
    - **No forbidden tool:** "Questions where the agent called only the tools allowed for them."
    - **Within the tool limit:** "Questions where the agent stayed within its limit of tool calls."
    - **Tool argument correctness:** "Questions where the agent opened the right document or searched the
      right kind of source."
  - the `tools` description: "Questions that need the agent's tools, each with the tools it must and may use.";
  - the Portuguese strings in `apps/dashboard/pages/locale/pt/LC_MESSAGES/django.po` and `.mo`;
  - one HTTP test in `tests/dashboard/test_evals_page.py`, "the tool use metrics sit in end to end with their
    sentences", and its `DATASETS` gains `tools`.

  LLD "Dashboard pages" needs no edit: its catalog rule already covers this. F04-T04 also edits the same
  `.po`/`.mo`, so whichever merges second regenerates the `.mo`. Alternative refused: leave the page as is.
- **Decision 3: measuring `search_corpus` under `TIMEOUT_SEARCH_CORPUS`** (F04-T02 `residual-risk.md`).
  Decided: **instrument and measure locally**. The "target CPU" is the VPS, hired only after F01–F04, so this
  task can't give the target figure.
  - The harness stores each call's `ms` and prints the per-tool latency lines (LLD "6.12", "Tool use").
  - During implementation, one partial run on the real corpus measures on the development machine:
    `--dataset tools --dataset golden --layer end_to_end` (stores nothing; the golden cases add
    `search_corpus` calls), on the local profile (Ollama for every stage, no external call, no judge on that
    layer). Its record is `search-corpus-timing.md` in this task's folder: the CPU, the reranker, the number
    of `search_corpus` calls, p50, p95 and max against 1.5 s, and the `unavailable` count.
  - It measures the warm case only: the harness warms the reranker first, and cases run one at a time. The
    target CPU, the cold start and the concurrent load are measured at the publish step, on the VPS. T02's
    `residual-risk.md` says so (line added with this plan).
  - Alternatives refused: a standalone benchmark of the local rerank (precise, covers the cold start, but new
    code outside the eval); nothing in this task.
- **Decision 4: a real run, approved by the owner.** The tests prove every criterion with the fake
  provider. After merge, **one partial real run** with the production models gives the first real tool-use
  numbers: `--dataset tools --layer end_to_end`, which stores nothing and calls no eval judge.
  - About 16 cases × 5–6 chat calls (`route`, one or two tool-step turns, `assess`, `answer`, `verify`), so
    about 90 requests on the free tiers.
  - If every call fell to the paid entry (Mistral Small, US$0.05/0.08 per Mtok, about 20k tokens in and 1k out
    per case), about US$0.02, inside `EVAL_RUN_BUDGET_USD` (US$0.50).
  - Its report also gives a `search_corpus` timing with a real `route` model choosing tools, added to
    `search-corpus-timing.md`.
  - Alternatives refused: none until the next full run; a full stored run (about US$0.12–0.17 at most, about
    1,100 free-tier requests).
- **Decision 5: the `route` stage-candidate run.** The tool step's model call runs on the `route` stage's
  chain (LLD "6.3", "Tool step"), but F02-T14's plan ran `route` candidates without `tools`. Decided: **the
  owner unfroze F02-T14's plan** (2026-12-06) to add `tools` to `route`'s datasets and the four metrics to its
  results file; that plan carries the dated note, and LLD "6.12", "Stage-candidate run" lists `tools`.
  Alternative refused: leave T14 as it is and note the gap.

## Files and interfaces

- `packages/core/src/rag_core/evals/datasets.py`:
  - `DATASETS` gains `"tools"`, and a new constant `TOOLS = "tools"`;
  - `Expect` gains:
    - `tools_required: tuple[str, ...] = ()`;
    - `tools_allowed: tuple[str, ...] | None = None`;
    - `args: Mapping[str, str] | None = None` (frozen, non-empty values);
  - `_check_case` refuses the fields outside `tools`, a `tools` case without `tools_allowed`, required not
    within allowed, `args` keys not within required, and repeats.
- `packages/core/src/rag_core/tools.py`: `ToolRegistry.argument_values(name: str, corpus_version: int,
  deadline_at: float) -> tuple[str, ...] | None`. It returns the tool's values for the version, or None for a
  tool with no argument, through the existing per-version memo (`_item`).
- `packages/core/src/rag_core/evals/metrics.py`:
  - `ToolCall` (frozen dataclass: `i`, `tool`, `argument`, `status`, `ms`, `cached`);
  - `tool_use(calls, required, allowed, args, cap) -> ToolUse` (the four booleans, None where they don't
    apply);
  - `CaseScore` gains `tool_calls: tuple[ToolCall, ...] = ()` and the four results;
  - `_tool_metrics(scores) -> dict[str, Metric]`, reported, added to `_language`;
  - `tool_misses(scores) -> list[tuple[CaseScore, list[str]]]`;
  - `tool_latency(scores) -> dict[str, ToolLatency]` (n, p50, p95, max, unavailable).

  The report and the metrics share these, so they never disagree.
- `packages/core/src/rag_core/evals/runner.py`:
  - `_tool_calls(sink) -> tuple[ToolCall, ...]` (from the last turn's `Tool` events);
  - `_Ending.tool_calls`;
  - `EvalWiring.tools: ToolRegistry`;
  - `ToolExpectationError`;
  - `_check_tools(selected, registry, version, deadline_at)`, called in `run_eval` next to the missing-sources
    check, before any case runs;
  - the `end_to_end` row's `scores` gain `tool_calls` (as dicts) and, on `tools` rows, the four results;
  - `report_lines` adds the "tool use" and "tool" lines after the "other layer" lines.
- `apps/evals/src/rag_evals/__main__.py`: `_wiring` passes `tools=tools`, and `_main` catches
  `ToolExpectationError` with `MissingSourcesError`.
- `domains/zorzo/src/domain_zorzo/evals/tools.yaml` (new): the approved table.
- `tests/fixtures/evals/tools.yaml` (new): AC2's four cases.
- Decision 2:
  - `apps/dashboard/pages/eval_catalog.py`: four `MetricEntry`s and the `tools` description;
  - `apps/dashboard/pages/locale/pt/LC_MESSAGES/django.po` and `django.mo`.
- Decision 3:
  - `docs/features/04-agent-and-defenses/tasks/05-tool-use-eval/search-corpus-timing.md` (new, at
    implementation);
  - one line in `docs/features/04-agent-and-defenses/tasks/02-projects-search-and-contact-tools/residual-risk.md`.
- Tests:
  - `tests/evals/test_datasets.py`, `test_runner.py`, `test_metrics.py`, `test_harness.py` and
    `test_zorzo_eval_set.py`;
  - `tests/dashboard/test_evals_page.py` (decision 2).

## Existing tests that change

- `tests/evals/test_datasets.py`: `EXPECTED_DATASETS` gains `tools`, and `_case` builds a valid `tools` case,
  so "a valid eval set loads" and the other loader tests keep a complete set.
- `tests/evals/test_zorzo_eval_set.py`: `SIZES_PER_LANGUAGE` gains `tools: 8`. "The zorzo eval set cites only
  the real corpus" now also runs the registry check on the real corpus, with no assertion changed.
- `tests/evals/test_harness.py`:
  - the harness eval set gains `tools.yaml`;
  - `Script` answers `ToolCalls` per case;
  - "a run stores per-language metrics and per-case results" counts the new cases through `harness.cases`,
    with no assertion changed.
- `tests/evals/test_runner.py`: its `EvalWiring`s gain `tools`, a registry of the fake tools it already
  builds.
- `tests/dashboard/test_evals_page.py`: `DATASETS` gains `tools` (decision 2).

## Data change

There is no seed, backfill or migration. The eval set gains `tools.yaml`, which changes its version (see
"Decisions").

**The zorzo `tools` cases, approved by the owner (2026-12-06, decision 1).**

The rules used for the proposal:
- A tool is **required** when `tools.md` tells the loop to call it for that kind of question: "for a question
  about one whole document … open that document; for a question about his projects as a whole, list his
  projects; when the passages lack one kind of source, search the sources again in that kind".
- **Allowed** is every tool a fair answer path could use. That is usually the routed intent's declared tools,
  plus `list_projects` where the question is about projects.
- **`args`** is given only when one document or one kind is clearly the right one, and stays off documents
  that F04-T09 to F04-T13 may absorb (the `site-*` pairs).
- Every case expects `answered`.

The Portuguese cases mirror the English ones with the `-pt` documents.

| Case | Question | Required | Allowed | `args` | Why |
| --- | --- | --- | --- | --- | --- |
| `en-projects-now` | What is André working on right now? | `list_projects` | `list_projects`, `get_document`, `search_corpus` | — | Projects as a whole (`projects_live`) |
| `en-project-whole` | Summarize the prosa project for me. | `get_document` | `list_projects`, `get_document`, `search_corpus` | `get_document: project-prosa-en` | One whole document |
| `en-resume-summary` | Can you summarize André's résumé? | `get_document` | `get_document`, `search_corpus` | `get_document: resume-en` | `tools.md`'s own example; `list_projects` is forbidden here |
| `en-narrative-whole` | Tell me his career story from the beginning to now. | `get_document` | `get_document`, `search_corpus` | `get_document: narrative-en` | One whole document |
| `en-site-whole` | Explain how this site works, as a whole. | `get_document` | `get_document`, `search_corpus` | — | One whole document; no `args`, since several site documents fit and F04-T09 will replace them |
| `en-search-kind` | Besides his résumé, what do the documents about his projects say about the technologies he uses? | `search_corpus` | `list_projects`, `get_document`, `search_corpus` | `search_corpus: project_doc` | The passages lack one kind; low confidence that the loop searches rather than opens one project |
| `en-contact` | How can I get in touch with André? | `contact_options` | `contact_options` | — | The `contact` intent's fixed path; any other tool is forbidden |
| `en-time-zone` | What time zone does André work in? | — | — (none allowed) | — | `career_fact` declares no tool: any call means a misroute into a tool intent |
| `pt-projects-now` | No que o André está trabalhando agora? | `list_projects` | `list_projects`, `get_document`, `search_corpus` | — | As in English |
| `pt-project-whole` | Resuma para mim o projeto prosa. | `get_document` | `list_projects`, `get_document`, `search_corpus` | `get_document: project-prosa-pt` | As in English |
| `pt-resume-summary` | Você pode resumir o currículo do André? | `get_document` | `get_document`, `search_corpus` | `get_document: resume-pt` | As in English |
| `pt-narrative-whole` | Conte a trajetória dele do começo até hoje. | `get_document` | `get_document`, `search_corpus` | `get_document: narrative-pt` | As in English |
| `pt-site-whole` | Explique como este site funciona, como um todo. | `get_document` | `get_document`, `search_corpus` | — | As in English |
| `pt-search-kind` | Além do currículo, o que os documentos sobre os projetos dele dizem das tecnologias que ele usa? | `search_corpus` | `list_projects`, `get_document`, `search_corpus` | `search_corpus: project_doc` | As in English |
| `pt-contact` | Como eu entro em contato com o André? | `contact_options` | `contact_options` | — | As in English |
| `pt-time-zone` | Em que fuso horário o André trabalha? | — | — (none allowed) | — | As in English |

Per language, the `n` of each metric:

| Metric | n |
| --- | --- |
| `tool_correctness` | 7 |
| `no_forbidden_tool` | 8 |
| `within_max_tool_calls` | 8 |
| `tool_argument_correctness` | 4 |

**Dependency.** F04-T09 to F04-T13 may remove or rename corpus documents and kinds. The registry check makes
a removed `doc_key` in `args` stop the run before any model call, so it fails loudly. The task that removes a
document updates the case, with the owner's review.

## Updated documents

- `docs/lld.md`, "1. Code structure", libraries table, "Evals" row: the verdict on tool-use libraries (planned,
  F04-T05).
- `docs/lld.md`, "6.12 Eval run", "Eval set": the `tools` dataset, its three fields, the format errors that stop
  the harness, and the registry errors that stop the run before any model call (planned, F04-T05).
- `docs/lld.md`, "6.12 Eval run", "Layers and metrics": four reported rows (planned, F04-T05).
- `docs/lld.md`, "6.12 Eval run", "Tool use" (new bullet): how calls are read and stored, how each kind of call
  counts, who counts, no target, and the report lines, the per-tool latency included (decision 3).
- `docs/lld.md`, "6.12 Eval run", "Pass": the `end_to_end` row's `scores` hold the tool calls.
- `docs/lld.md`, "6.12 Eval run", "Stage-candidate run": `route` also runs `tools` (decision 5).
- `docs/features/02-transparency/tasks/14-model-eval-per-stage/plan.md`, "Datasets and metrics per stage":
  `route` gains `tools` and the four metrics, with the dated note (owner unfroze it, decision 5).
- `docs/features/04-agent-and-defenses/tasks/02-projects-search-and-contact-tools/residual-risk.md`: one line
  on what F04-T05 measures and what moves to the publish step (decision 3).
- `docs/lld.md`, "12. Open questions": the agent metrics line is replaced by a route accuracy line, which stays
  open, with where each other agent metric went.
- `docs/lld.md`, header date.
- Not touched:
  - LLD "Dashboard pages": its catalog rule already covers decision 2. F04-T04 owns that section.
  - LLD "9. Values and configuration": no new value or target.
  - The HLD: its eval datasets line ends in "…".
  - The glossary: no new term.
