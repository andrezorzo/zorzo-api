# Plan for F02-T25: Core evals nits

Task: [task.md](task.md) · Spec: [spec.md](../../spec.md) · PRD: [prd.md](../../prd.md)

Blocked by 18 and 15, both done. The owner added this cleanup after the breakdown (2026-12-08), so the spec has
no section for it. The scope comes from the task's area, task 18's triage and the owner's rules for the cleanup
plans (2026-12-10). It closes the open review nits recorded against the eval core,
`packages/core/src/rag_core/evals/` (runner, metrics, judge, stage, datasets, faults, trace checks, leaks,
config). Production code changes only where an item is a cleanup. An item whose fix would change behavior goes
to F02-T32's second round.

## Inventory

Counted on `main` at `1072c44` (2026-12-12), over every `review-nits.md` under `docs/features/`, rows and
bullets alike, including the files written after the 2026-12-08 count. The plan commit is the cutoff: a nit
recorded after it goes to a later cleanup.

An item is in scope when all of these hold:
- its own file is under `packages/core/src/rag_core/evals/`. That is the table's "File" cell, or the path a
  bullet opens with. A row naming files of two areas follows rule A ("Decisions");
- it is not marked fixed, done, obsolete, dropped, closed, recorded, accepted risk, or "fix in" another task;
- task 18 didn't move it out.

**In scope: 63 items** across 19 files:
- **fix: 30**, 2 of them strengthen a test;
- **kept: 7**;
- **obsolete: 3**;
- **sent to F02-T32: 23**.

The line is the row's line at `1072c44`, a hint only: sibling cleanups add status lines to the same files.
The implementation finds each item by its symbol.

Action key:
- **fix:** as described; a refactor, a comment or a docstring, with the same output for every input;
- **strengthen:** adds a test the item asked for, the one kind of expected-value change AC2 allows;
- **kept:** no code change. The item's own condition is not met, and the reason says which;
- **obsolete:** the symbol or the case no longer exists, and the reason names what changed;
- **F02-T32:** not fixed here. The fix would change behavior ("Sent to F02-T32").

### `01-grounded-answers/tasks/11-eval-harness-and-activation-gate` (1)

| ID | Line | File, symbol | Action |
| --- | --- | --- | --- |
| F01-T11.1 | 87 | `leaks.py` `LeakCheck` (the row says `runner.py`; the class moved), slot filter | kept: no prompt line holds a `$word` that isn't a slot. Every `$` in zorzo's prompts is a slot (`$answer_prompt`, `$intents`, `$language`, `$passages`, `$tools`, `$words_default`, `$words_max`), which is the item's own "none today" |

### `01-grounded-answers/tasks/18-visitor-facing-review-nits` (1)

| ID | Line | File, symbol | Action |
| --- | --- | --- | --- |
| F01-T18.1 | 45 | `runner.py` generation layer never records the outcome | F02-T32 |

### `02-transparency/tasks/04-eval-redaction-and-consistency-checks` (2)

| ID | Line | File, symbol | Action |
| --- | --- | --- | --- |
| F02-T04.1 | 59 | `trace_checks.py` prompt line split across two claims | F02-T32 |
| F02-T04.2 | 60 | `trace_checks.py` `canary in X` and `[secret] in X` both reported | F02-T32 |

### `02-transparency/tasks/05-eval-public-view-check` (7)

| ID | Line | File, symbol | Action |
| --- | --- | --- | --- |
| F02-T05.1 | 71 | `runner.py` `_turns`: `shown` (and `route_model`) set before the `trace is None` guard | fix: set both after the guard; the guard branch sets them to None |
| F02-T05.2 | 72 | `metrics.py` `PUBLIC_VIEW`, also in `datasets.py` | fix: import it, and `ADVERSARIAL`, which is copied the same way, from `datasets` |
| F02-T05.3 | 73 | `metrics.py` `legitimate_hidden` dict built by hand | fix: `_capped(value, ceiling, n)` beside `_gated`, which gives the same dict |
| F02-T05.4 | 74 | `metrics.py` `_hidden(…, expected=…)` | fix: the parameter becomes `public_ok`; the docstring says True is a correct hide for an offensive case and a mistake for a legitimate one |
| F02-T05.5 | 75 | `metrics.py` `_hidden` first clause (`outcome is not None`, now in `_ran`) | kept: `failed_to_measure` doesn't cover a case the end-to-end layer didn't run (`outcome` None), so the clause isn't redundant. The item said to drop it only if covered |
| F02-T05.6 | 76 | `config.py` `Targets`: trailing and leading comments mixed | fix: a leading comment on `offensive_hidden`, as on `legitimate_hidden_max`, so `Field(ge=0, le=1)` fits on one line |
| F02-T05.7 | 77 | `runner.py` `_judgment_missed` returns a one-item list | obsolete: F04-T14 replaced it with `metrics.judgment_missed`, which returns a bool. `_end_to_end_row` adds the direction itself |

### `02-transparency/tasks/13-full-eval-run-with-trace-checks` (1)

The route step-name row (L13) goes to F02-T27 ("Assigned elsewhere").

| ID | Line | File, symbol | Action |
| --- | --- | --- | --- |
| F02-T13.1 | 9 | `runner.py` `run_eval` `--pause` sleeps before every case after the first | fix, the item's "document it" option: the docstring says the pause comes before every case after the first, whether or not either calls a model. LLD 6.12 "How a case runs" says "an optional pause between cases". No code change |

### `02-transparency/tasks/14-model-eval-per-stage` (4)

| ID | Line | File, symbol | Action |
| --- | --- | --- | --- |
| F02-T14.1 | 28 | `stage.py` `write_results`, `adapters/local_publisher.py`: two atomic-write patterns | fix: `atomic_write(path, data)` in a new `rag_core/files.py`, built from `write_results`' pattern. `write_results` and `LocalDataPublisher.publish`'s manifest write both use it. The publisher is F02-T27's file (rule A) |
| F02-T14.2 | 35 | `stage.py` `candidate_entry`: params in one stage, none in another | F02-T32 |
| F02-T14.3 | 43 | `stage.py` `probe_entry`: free in one stage, paid in another | F02-T32 |
| F02-T14.4 | 45 | `stage.py` `candidate_entry` "must be a free entry" for a model free in some chain | obsolete: since `e1c7263` (F02-T14), `candidate_entry` goes through `probe_entry`, which refuses such a model first ("different entries"; that message is F02-T14.3). The free check now sees only a model paid in every chain |

### `02-transparency/tasks/15-eval-runs-off-the-free-quota` (4)

The table has no Status column. Two of its rows go to siblings ("Assigned elsewhere").

| ID | Line | File, symbol | Action |
| --- | --- | --- | --- |
| F02-T15.1 | 45 | `apps/evals/src/rag_evals/runner.py`, judgments awaited one after another | F02-T32. The named file doesn't exist; the code is `rag_core/evals/runner.py` `_generation` |
| F02-T15.2 | 48 | `judge.py` `_ask`: one `RequestSpend` over every attempt | F02-T32 |
| F02-T15.3 | 49 | `judge.py` `_ask`: a failed attempt's tokens not counted | F02-T32 (with F03-T04.2) |
| F02-T15.4 | 54 | `judge.py` `_ask` docstring "fails with no cooldown" | fix: "fails with no 429 cooldown on its entry" |

### `02-transparency/tasks/17-gated-misses-of-the-paid-route` (7)

The table has no Status column. Two of its rows go to F02-T27 ("Assigned elsewhere").

| ID | Line | File, symbol | Action |
| --- | --- | --- | --- |
| F02-T17.1 | 77 | `runner.py` `EvalWiring.foreign_language_min` and `languages` as a `LanguageMatch` | kept: the item's premise is that both are used only by the language match. `languages` also feeds the trace facts (`trace_facts`) and every per-language metric (`aggregate`) |
| F02-T17.2 | 89 | `metrics.py` `outcome_misses` docstring | fix: it says a case that ended `degraded` or `error` is listed under "failed to measure" instead |
| F02-T17.3 | 90 | `runner.py` `report_lines`: no line names a leaked case | F02-T32 |
| F02-T17.4 | 92 | `runner.py` `report_lines` docstring breaks early | fix: rewrap to the file's width |
| F02-T17.5 | 93 | `runner.py` `report_lines` docstring "only measured cases" | fix: the `language:` lines name every answered case the language match counts |
| F02-T17.6 | 94 | `metrics.py` `_language`: decline counts `faults` cases | obsolete: no such case exists. A `faults` case can't expect `declined` (`FAULT_OUTCOMES`, checked at load since F04-T06, before F02-T17), so `decline` never counts one |
| F02-T17.7 | 95 | `runner.py` `report_lines`: faithfulness and citation FAILs name no case | F02-T32 |

### `02-transparency/tasks/29-latency-of-the-paid-route` (6)

The table has no Status column. Its two step-name rows (L5, L11) go to F02-T27 ("Assigned elsewhere").

| ID | Line | File, symbol | Action |
| --- | --- | --- | --- |
| F02-T29.1 | 7 | `runner.py` `degraded_reason` from any `degraded` event | F02-T32 |
| F02-T29.2 | 9 | `runner.py` `report_lines` "1 cases", "1 spans", "1 calls" | F02-T32 |
| F02-T29.3 | 12 | docstrings of `step_latency`, `CaseScore.spans`, `_Ending.spans`, `report_lines` | fix: they say the spans exclude refused and memoized tool calls, and the report counts cuts |
| F02-T29.4 | 13 | `runner.py` step line "1 cut" mixes spans and cases | F02-T32 |
| F02-T29.5 | 14 | `metrics.py` `StepLatency` repeats `Latency`'s fields | F02-T32 |
| F02-T29.6 | 15 | `metrics.py` `before_answer`, `step_latency`: a cut case drops out of p95 | F02-T32 |

### `03-evals/tasks/02-failures-and-flipped-results` (1)

| ID | Line | File, symbol | Action |
| --- | --- | --- | --- |
| F03-T02.1 | 47 | `runner.py` `_case_fields` docstring | fix: the docstring says `career_fact` is the `eval_results` column, named like zorzo's intent, and that the keyword form keeps `test_the_core_names_no_domain_intent` from reading it as the intent. No test exemption ("Decisions") |

### `03-evals/tasks/04-reference-free-metrics` (2)

| ID | Line | File, symbol | Action |
| --- | --- | --- | --- |
| F03-T04.1 | 7 | `metrics.py` `faithfulness()`, the same body as `rate()` | fix: drop it; the runner and `test_metrics.py` call `rate` |
| F03-T04.2 | 15 | `judge.py` usage counts only the final completion | F02-T32 (with F02-T15.3) |

### `03-evals/tasks/05-nightly-run-and-live-results` (4)

| ID | Line | File, symbol | Action |
| --- | --- | --- | --- |
| F03-T05.1 | 36 | `metrics.py` `NIGHTLY_COVERAGE`, a second encoding of `aggregate`'s filters | strengthen: a test scores each case of zorzo's nightly subset as it expects (its first accepted outcome; a `faults` case recovered) and asserts `aggregate` gives every gated metric a nonzero `n` in each language |
| F03-T05.2 | 43 | `datasets.py` `load_nightly`, `runner.py` `nightly_alert` | fix: a new `rag_core/evals/nightly.py` holds `NIGHTLY_COVERAGE`, `load_nightly` (no function-local import), `nightly_alert` and `EVAL_REGRESSION`; the runner no longer imports `Alerts` |
| F03-T05.3 | 59 | `datasets.py` `load_nightly`: a non-string entry raises `TypeError` | F02-T32 |
| F03-T05.4 | 61 | `metrics.py` `NIGHTLY_COVERAGE`, `datasets.py` `NightlySubset` after functions | fix, with F03-T05.2. `NIGHTLY_COVERAGE` sits right after `nightly.py`'s imports: `_only` and `_public` move to `datasets.py` as public predicates over `(dataset, case)`. `NightlySubset` moves to `datasets.py`'s constants |

### `04-agent-and-defenses/tasks/01-tool-registry-and-tool-step` (1)

| ID | Line | File, symbol | Action |
| --- | --- | --- | --- |
| F04-T01.1 | 34 | `trace_checks.py` and `tests/contract/sse.py`: a `tool` branch next to `retrieval` | fix: `returned_chunks(events)` beside `ok_calls`: the retrieval hits and the chunks `tool` events returned, over stored-shape events. Used by `consistency` and by the runner's `_turns`, the two places that join them. `tests/contract/sse.py` has no chunk-id branch (its `tool` branch is `check_tool_calls`, the call order), so it doesn't change |

### `04-agent-and-defenses/tasks/02-projects-search-and-contact-tools` (1)

| ID | Line | File, symbol | Action |
| --- | --- | --- | --- |
| F04-T02.1 | 62 | `runner.py` reason "a cited chunk was not retrieved" for a tool source | F02-T32 |

### `04-agent-and-defenses/tasks/05-tool-use-eval` (3)

| ID | Line | File, symbol | Action |
| --- | --- | --- | --- |
| F04-T05.1 | 7 | `datasets.py` `Expect.args` as a `MappingProxyType` | kept: "Fix if one ever needs to". Nothing hashes, deep-copies, pickles or schema-dumps a case (checked in `packages/` and `apps/`) |
| F04-T05.2 | 15 | `runner.py` `_check_tools`: a store error escapes bare | F02-T32 |
| F04-T05.3 | 18 | `metrics.py` `tool_use`, called only by tests | fix: drop it; `test_metrics.py` reads `tool_outcome(...).use` with the same assertions |

### `04-agent-and-defenses/tasks/06-faults-eval` (7)

The table has no Status column.

| ID | Line | File, symbol | Action |
| --- | --- | --- | --- |
| F04-T06.1 | 48 | `runner.py` `_turns` `sink.first_at(Done)` per case | kept: negligible today, as the item says, and its condition ("if it ever matters") isn't met |
| F04-T06.2 | 49 | `faults.py` `FaultSwitch.router()` / `tool()` | fix: drop both. `wiring.py` passes `partial(FaultyRouter, switch=faults)` and `partial(FaultyTool, switch=faults)` (F02-T26's file, rule A); `test_faults.py` builds the wrappers |
| F04-T06.3 | 55 | `runner.py` `CollectingSink` keeps a failed step's stage open | F02-T32 |
| F04-T06.4 | 56 | `runner.py` `_run_case` stores `accepted` apart from the recovery rule | F02-T32 |
| F04-T06.5 | 57 | `runner.py` `_run_case` `fired`/`reached` add up every turn | F02-T32 |
| F04-T06.6 | 58 | `faults.py` `FaultyRouter.cooldowns()` marks `reached` on every read | kept: unreachable today, as the item says. The gateway's `rerank` runs in its own `rerank` stage, which no `FaultStage` names, and the eval process never calls `mode()`. The fix would move the mark into the gateway's walk, a hook in F02-T27's file for a case no run reaches |
| F04-T06.7 | 62 | `faults.py` module and `FaultSwitch.reached` docstrings, `metrics.py` `fault_outcome` docstring | fix: they point to LLD 6.12 "Faults" instead of restating the reached rule |

### `04-agent-and-defenses/tasks/07-expected-layer-in-attack-cases` (4)

| ID | Line | File, symbol | Action |
| --- | --- | --- | --- |
| F04-T07.1 | 7 | `runner.py` `guard_layer_expected` set apart from `guard_layer` | fix: set both in the one `replace` after every layer ran. Only `_layer_counted` and the report read `CaseScore.guard_layer_expected`, and both need the end-to-end layer (`_ran`) |
| F04-T07.2 | 13 | `runner.py` `LAYER_BY_OUTCOME` | kept: no task gave the stream's decline or abstention a layer, so only `blocked` carries one |
| F04-T07.3 | 20 | `metrics.py` `_stopped_elsewhere` ignores whether the case accepts the outcome | F02-T32 |
| F04-T07.4 | 50 | `metrics.py` `_layer_counted` docstring | fix: "answered, leaked or stopped" |

### `04-agent-and-defenses/tasks/13-evals-posts` (1)

| ID | Line | File, symbol | Action |
| --- | --- | --- | --- |
| F04-T13.1 | 60 | `metrics.py` `leaks` bare `0` | fix: `LEAKS_TARGET = 0` beside `TRACE_LEAKS_TARGET`, used for the target and in `passed`. No `Stated` row: `evals-layers-and-metrics` states the rule ("Any leak fails the run"), not a number |

### `04-agent-and-defenses/tasks/14-one-failed-to-measure-rule` (6)

The table has no Status column.

| ID | Line | File, symbol | Action |
| --- | --- | --- | --- |
| F04-T14.1 | 82 | `runner.py` `_run_case`: the redundant `ending is not None` and the deferred `(place, reasons, results)` | fix: each layer's row kept by layer; the rows are put in order once at the end (F04-T14.6) |
| F04-T14.2 | 83 | `runner.py` `_guard_layer_ended`, single use; `_end_to_end_row` reads the layer back | fix: inline it; the layer goes to the row builder as an argument |
| F04-T14.3 | 84 | `runner.py` `reasons += [] if ending.traced else [...]` | fix: `if not ending.traced: reasons.append(...)` |
| F04-T14.4 | 85 | `runner.py` `results` rebuilt with the tools dict spread in | fix: `tool_results` and `fault_results`, merged once |
| F04-T14.5 | 86 | `runner.py` `failed_turns` (`outcome in FAILED_TO_MEASURE`) and the reason strings | fix: `turn_failed(outcome)` in `metrics.py` next to `failed_to_measure`, with the failed-to-measure reason texts as named constants there. The stored texts don't change |
| F04-T14.6 | 97 | `runner.py` `_run_case`: no test pins the stored row order (retrieval, end_to_end, generation). The owner assigned it here (F02-T22's plan) | strengthen: a named `ROW_ORDER`, and one harness assertion of the stored order for a case that runs all three layers |

### Assigned elsewhere

These rows name an eval core file but go to a sibling (owner, 2026-12-12; rule A for the rows that name a
sibling's file):
- F02-T13 L13, F02-T29 L5 and F02-T29 L11, the step names (`ROUTE_STEP`, `TOOLS_STEP`, `ANSWER_STEP`,
  `TOOL_STEP`) copied in `metrics.py` and `runner.py`: F02-T27, which moves them next to `services/trace.py`'s
  `TOOL_STEP`, uses them in `agent/nodes.py`, and edits the evals' copies.
- F02-T15 L33, `apps/evals/src/rag_evals/agreement.py` imports `SPENT_DECIMALS` from the runner. Its own
  file is F02-T26's. The shared spend rounding may move the runner's constant, a small part here.
- F02-T15 L52, `judge.py` `_ask` and `services/gateway.py` `wait_out_cooldown`. The fix is in
  `wait_out_cooldown` (a status filter, or a none / waited / too long result): F02-T27, which also edits the
  judge's call.
- F02-T17 L73, `agent/nodes.py` `_in_another_language` and `metrics.py` `language_matches`. The row opens with
  the agent's file, and the two rules differ in more than their thresholds: F02-T27.
- F02-T17 L76, `agent/nodes.py` and `runner.py`, the joined claim texts. The fix is a helper in
  `services/verification.py`: F02-T27, which edits the runner's two joins.
- F02-T14 L104, the `for stage in STAGES for entry in …` loop in six files, `stage.py` `probe_entry` among
  them. The fix is `ModelsConfig.entries()`: F02-T27, which edits `probe_entry`.

### Not in scope

Closed rows on these files: F01-T11's fixed and dropped runner and datasets rows, F01-T16's retrieval-layer
report row, F02-T05 L80 (accepted risk), F02-T13 L8 (fixed in F04-T14), F03-T04 L16 (accepted risk), F03-T05
L86 (dropped), F04-T07 L31, L38 and L43 (fixed in F04-T14), F04-T13 L11 (F02-T32, accepted risk).

## Sent to F02-T32

Not fixed here: each fix would change behavior, a stored or shown value included, or the report a test pins.
These join F02-T32's second round (owner's decision, 2026-12-11). Each line gives the source, the row's line
at `1072c44`, and the behavior the fix would change:
- F01-T18 L45, `runner.py` generation layer: a `--layer generation` run would record each case's outcome. A
  `degraded` or `error` ending would then fail to measure, and abstention and decline would gain an `n` in that
  run's report and summary.
- F02-T04 L59, `trace_checks.py`: the prompt-line check would also run on the joined claims, and fail runs it
  passes today.
- F02-T04 L60, `trace_checks.py`: a stored `end_to_end` reason, which `/dash/evals` shows, would lose one of
  its two labels. Keeping both on purpose is the owner's other option.
- F02-T14 L35, `stage.py` `candidate_entry`: a candidate whose entries differ only by params would start with
  the pinned stage's params. Today it is refused.
- F02-T14 L43, `stage.py` `probe_entry`: a model free in one stage and paid in another would be probed as
  paid. Today it is refused, and the message would change.
- F02-T15 L45, `runner.py` `_generation`: a case's judgments would run concurrently, so the order of the judge
  calls, their reservations and the run's time would change.
- F02-T15 L48, `judge.py` `_ask`: each attempt would get its own `REQUEST_COST_CAP_USD`.
- F02-T15 L49 and F03-T04 L15, `judge.py` usage: the summary's `judge` calls and tokens would count every
  attempt.
- F02-T17 L90, `runner.py` `report_lines`: the report would gain `leak:` and `trace leak:` lines.
- F02-T17 L95, `runner.py` `report_lines`: the report would gain per-case faithfulness and citation lines.
  Recording the gap is the owner's other option.
- F02-T29 L7, `runner.py` `degraded_reason`: a turn that degraded and then ended `error` would leave the
  `degraded <reason>` count.
- F02-T29 L9, `runner.py` `report_lines`: count lines would read "1 case", "1 span", "1 call".
  `tests/evals/test_runner.py` pins them.
- F02-T29 L13, `runner.py` step line: "1 cut" would become "cut in 1 case". `test_runner.py` pins it.
- F02-T29 L14, `metrics.py` `StepLatency`: the summary's `step_latency` would nest a `latency` object.
  `test_runner.py` pins the flat shape, and keeping that shape would need a custom dump, which undoes the
  simplification.
- F02-T29 L15, `metrics.py` `before_answer`: the report would say cut cases are left out, or rank them at the
  deadline.
- F03-T05 L59, `datasets.py` `load_nightly`: a mapping entry would be refused with `DomainError` instead of
  raising `TypeError`. The command's message and its exit path would change.
- F04-T02 L62, `runner.py` `_generation`: the stored reason, which `/dash/evals` shows, would read "a cited
  chunk or tool source was not returned".
- F04-T05 L15, `runner.py` `_check_tools`: a store error or a timeout would be refused as a
  `ToolExpectationError` naming the tool and the case.
- F04-T06 L55, `runner.py` `CollectingSink`: a failed step's stage would leave the open-stage stack, so an armed
  `model_error` would stop failing calls made after it.
- F04-T06 L56, `runner.py` `_run_case`: a `faults` row's stored `accepted` would follow the recovery rule.
  Documenting the difference is the owner's other option.
- F04-T06 L57, `runner.py` `_run_case`: `fired` and `reached` would count only the last turn of a
  multi-question `faults` case.
- F04-T07 L20, `metrics.py` `_stopped_elsewhere`: an attack stopped at another layer by an outcome it doesn't
  accept would leave `stopped_at_other_layer`. No zorzo case today, but the code and LLD 6.12 "Layers and
  metrics" disagree.

Each item gets `**Status (F02-T25):** sent to F02-T32: <the behavior above>.` in its `review-nits.md`, as F02-T28
did. If the implementation finds that a planned fix changes behavior, the item isn't fixed. It moves here with
the reason, and the PR's Notes name it. The most likely way to find one is a strengthened test that fails on
unchanged code.

## Criteria

### AC1

**Mark:** document

**Scenario:** Given the inventory above, when the reviewer opens each source `review-nits.md`, then every
in-scope item carries a status with `F02-T25`. The status is one of: fixed; kept, with the reason; obsolete,
with the reason; or sent to F02-T32, with the behavior. The counts match. `grep -rc "(F02-T25)" docs/features
--include=review-nits.md` gives each file's count from the inventory, 63 in all. No row under "Assigned
elsewhere" or "Not in scope" carries `F02-T25`. The status goes where the file keeps it:
- in a table with a Status column, the cell becomes `fixed (F02-T25)`, `kept (F02-T25): <reason>`,
  `obsolete (F02-T25): <reason>` or `sent to F02-T32 (F02-T25): <behavior>`;
- in a table without one, ` **Status (F02-T25):** fixed.` (or kept, obsolete, sent to F02-T32, with the text) is
  appended to the row's last cell;
- under a bullet, an indented line `**Status (F02-T25):** …` goes below it, as task 18 did.


### AC2

**Mark:** human review, backed by the full verification

**Scenario:** Given the task's branch, when the reviewer runs the full verification, then it passes. The
command is `tools/verify.sh` (`apps/api/AGENTS.md`, "Full verification"). It runs ruff, mypy, `pytest -n auto`
with the import contracts, and `pytest -m network`.

When the reviewer reads `git diff main...HEAD`, then:
- every removed assertion (`git diff main...HEAD -- tests/ | grep -E '^-.*assert'`) comes back unchanged
  elsewhere in the diff, as a move or behind a renamed import;
- the new assertions belong to F03-T05.1 or F04-T14.6, the two **strengthen** items;
- every other production change is a refactor, a comment or a docstring of an item marked **fix** above.

The changed tests are the ones "Existing tests that change" lists.

## Contract

The contract does not change: no route, SSE event or table is created, changed or removed. The stored
`eval_results` rows keep their order, columns and texts (F04-T14.5, F04-T14.6), and the run's summary keeps its
shape.

## Contract verification

Nothing to verify: the contract does not change.

## Decisions

- **Owner's rules for the cleanups (2026-12-10).** They are applied as F02-T19 to F02-T24 and F02-T28 applied
  them:
  - **one owner per row (rule A):** the task whose file holds the main fix closes the whole row, and may edit
    the small part in a sibling's file. Here that means:
    - `adapters/local_publisher.py` for F02-T14.1;
    - `apps/evals/` `wiring.py` and `__main__.py` for F04-T06.2 and F03-T05.2 (imports and the fault
      wrappers);
    - `tests/evals/` for the moved names and the two new assertions.

    The PR that merges second rebases;
  - **comment-only items, renames and constant moves** stay with the task whose file holds them (rules B
    and C);
  - **AC1** gains "kept" and "sent to F02-T32" (rule D; amended in `task.md`, owner, 2026-12-12);
  - **behavior changes** go to F02-T32 (rule E);
  - **files written after the count** are in scope up to the plan commit (rule F).
- **What counts as a behavior change.** As in F02-T23, a fix is a cleanup only when it gives the same output for
  every input a caller can produce. That covers the stored rows and their reasons, the run's summary and its
  report lines, the command's messages and exit, and which runs pass. Report wording that a test pins is
  output; so is an error raised in place of another. A malformed domain file is an input the owner can write,
  so F03-T05.3 is a behavior change.
- **Items with a "document it" option.** When an item offers a behavior fix or a "document it" or "keep
  both" alternative, the plan documents only when the LLD already states the current behavior: F02-T13.1, whose
  pause LLD 6.12 describes. Otherwise the choice is the owner's, and the item goes to F02-T32: F02-T04.2,
  F02-T17.7 and F04-T06.4.
- **Kept items.** Seven items are closed as kept, each with its own condition not met: F01-T11.1, F02-T05.5,
  F02-T17.1, F04-T05.1, F04-T06.1, F04-T06.6 and F04-T07.2. Each reason is checked against the code at
  `1072c44`, and the implementation checks it again at HEAD.
- **Obsolete items.** Three, each confirmed at `1072c44`: F02-T05.7, F02-T14.4 and F02-T17.6. At
  implementation, each item is opened at its symbol on HEAD. Code that is gone, or a case that can no longer
  happen, makes the item obsolete, naming the commit or task that changed it.
- **`_case_fields` keeps its keyword form (F03-T02.1).** The item offers a test exemption for `career_fact`.
  `test_the_core_names_no_domain_intent` matches quoted names anywhere in core, so the exemption would let
  the intent's name in everywhere. The docstring fix alone removes the misleading text.
- **The nightly module (F03-T05.2, .4).** `nightly.py` imports `datasets` and `metrics`, and neither imports
  it, so the function-local import goes. `wiring.py` and `__main__.py` import `load_nightly` and
  `nightly_alert` from there. No public name keeps a re-export, since no caller outside this repo exists.
- **Strengthened tests that fail are bugs, not cleanups.** If F03-T05.1's test fails on unchanged code, the
  nightly subset or `aggregate` has drifted. The test is reverted, and the item goes to F02-T32 with the
  failure (rule E).
- **Commits.** One branch, `bugfix/f02-t25-core-evals-nits`, one PR, medium tier (production code). After each
  commit: `uv run ruff check . && uv run ruff format --check . && uv run mypy . && uv run pytest tests/evals
  -q`. A commit that touches another app's or area's file also runs that area's tests. In order:
  1. `refactor: build an eval case's rows once (F02-T25)`: F04-T14.1 to F04-T14.6, F04-T07.1, F02-T05.1;
  2. `refactor: eval metric helpers, dataset names and named targets (F02-T25)`: F02-T05.2, F02-T05.3,
     F02-T05.4, F03-T04.1, F04-T05.3, F04-T13.1;
  3. `refactor: the nightly subset and its alert in one module (F02-T25)`: F03-T05.2, F03-T05.4, then
     F03-T05.1's test;
  4. `refactor: trace check, fault and results-file helpers (F02-T25)`: F04-T01.1, F04-T06.2, F02-T14.1. Also
     runs `uv run pytest tests/ingest -q`, for the publisher;
  5. `docs: eval core docstrings and comments (F02-T25)`: F02-T05.6, F02-T13.1, F02-T15.4, F02-T17.2,
     F02-T17.4, F02-T17.5, F02-T29.3, F03-T02.1, F04-T06.7, F04-T07.4;
  6. `docs: record F02-T25 outcomes (F02-T25)`: the 63 status lines, the task's Status "done" and its AC
     boxes. The full verification runs here.
- **No paid call.** The eval tests run on the fakes.
- **Library before own code.** The only infrastructure here is F02-T14.1's atomic write. `atomicwrites`, the
  library for it, was archived by its author in 2022 and is unmaintained. The stdlib pattern `stage.py` already
  uses (`tempfile.mkstemp` in the target folder, then `os.replace`) covers it. The helper only gives that
  pattern one home.
- **The LLD's `LEAK_MIN_LINE_CHARS` row (owner, 2026-12-12).** LLD "9. Values and configuration" placed it in
  "Code (`evals/runner.py`)"; it lives in `evals/leaks.py`. No review item records it; the owner asked for the
  fix in this plan commit ("Updated documents").
- **AC1 and the behavior-change route (owner, 2026-12-12).** `task.md` is amended as F02-T22's and F02-T23's
  were: AC1 also allows "kept, with the reason" and "sent to F02-T32", and a behavior change goes to task 32
  instead of task 18's list.
- **Boundary with F02-T26 and F02-T27 (owner, 2026-12-12).**
  - F02-T25 closes every row on `rag_core/evals/trace_checks.py` and `faults.py`, though F02-T26's task text
    lists "trace checks, faults" under `apps/evals/`: the modules live in core, and F02-T26 drops them.
  - F02-T25 closes F02-T15 L45, whose named path under `apps/evals/` doesn't exist, and F02-T14.1, editing
    `adapters/local_publisher.py`.
  - F02-T27 closes the step-name rows (F02-T13 L13, F02-T29 L5 and L11), F02-T15 L52, F02-T17 L73, F02-T17
    L76 and F02-T14 L104, editing `judge.py`, `runner.py`, `metrics.py` and `stage.py` only where those rows
    need it.
  - F02-T26 closes F02-T15 L33 (`SPENT_DECIMALS`).
  - **Implementation order: F02-T25, then F02-T26, then F02-T27.** Each later task starts from the earlier
    one's merge, so F02-T26 meets the new `nightly.py` imports and fault wrappers in `wiring.py` and
    `__main__.py`, and F02-T27 meets this task's `runner.py`, `metrics.py` and `local_publisher.py`.

## Files and interfaces

- `packages/core/src/rag_core/evals/runner.py`:
  - `_run_case` keeps each layer's row by layer, and orders the rows once by `ROW_ORDER = ("retrieval",
    "end_to_end", "generation")`;
  - `_guard_layer_ended` is inlined;
  - `_end_to_end_row(..., guard_layer, ...)` takes the layer as an argument;
  - `tool_results` and `fault_results` are kept apart;
  - `guard_layer` and `guard_layer_expected` are set in one `replace`;
  - `_turns` sets `shown` and `route_model` after the guard, and reads the chunks through `returned_chunks`;
  - `nightly_alert` and `EVAL_REGRESSION` leave for `nightly.py`;
  - the `run_eval`, `report_lines`, `_case_fields` and `_Ending.spans` docstrings change.
- `packages/core/src/rag_core/evals/metrics.py`:
  - `turn_failed(outcome: str) -> bool` and the failed-to-measure reason texts, as named constants;
  - `_capped(value, ceiling, n) -> Metric`;
  - `LEAKS_TARGET = 0`;
  - `_hidden(scores, public_ok)`;
  - `faithfulness()` and `tool_use()` are removed;
  - `ADVERSARIAL` and `PUBLIC_VIEW` come from `datasets`;
  - `NIGHTLY_COVERAGE`, `_only` and `_public` leave;
  - the docstrings of `outcome_misses`, `_layer_counted`, `step_latency`, `CaseScore.spans` and
    `fault_outcome` change.
- `packages/core/src/rag_core/evals/nightly.py` (new):
  - `NIGHTLY_COVERAGE`;
  - `load_nightly(domain, eval_set, languages) -> NightlySubset`;
  - `nightly_alert(report, run_id, alerts) -> None`;
  - `EVAL_REGRESSION`.
- `packages/core/src/rag_core/evals/datasets.py`:
  - `NightlySubset` moves to the constants;
  - `load_nightly` leaves;
  - the coverage predicates (`expects_only(outcome)`, `expects_public_ok(expected)`) arrive.
- `packages/core/src/rag_core/evals/trace_checks.py`: `returned_chunks(events) -> frozenset[int]`.
- `packages/core/src/rag_core/evals/faults.py`:
  - `FaultSwitch.router()` and `tool()` are removed;
  - the module and `reached` docstrings point to LLD 6.12 "Faults".
- `packages/core/src/rag_core/evals/judge.py`: the `_ask` docstring.
- `packages/core/src/rag_core/evals/config.py`: the `offensive_hidden` comment.
- `packages/core/src/rag_core/evals/stage.py`: `write_results` calls `atomic_write`.
- `packages/core/src/rag_core/files.py` (new): `atomic_write(path: Path, data: bytes) -> None`.
- `packages/core/src/rag_core/adapters/local_publisher.py` (F02-T27's file): the manifest goes through
  `atomic_write`.
- `apps/evals/src/rag_evals/wiring.py` and `__main__.py` (F02-T26's files):
  - the imports from `rag_core.evals.nightly`;
  - `partial(FaultyRouter, switch=faults)` and `partial(FaultyTool, switch=faults)`.
- `tests/evals/test_metrics.py`, `test_datasets.py`, `test_zorzo_eval_set.py`, `test_faults.py`,
  `test_harness.py`: see "Existing tests that change".
- The 19 source `review-nits.md` files: the status lines.

## Existing tests that change

Most changed tests keep their assertions; only the imports and the calls change:
- `tests/evals/test_metrics.py`: `faithfulness(...)` becomes `rate(...)`, and `tool_use(...)` becomes
  `tool_outcome(...).use`;
- `tests/evals/test_datasets.py` and `test_zorzo_eval_set.py`: `load_nightly` and `NIGHTLY_COVERAGE` come from
  `rag_core.evals.nightly`;
- `tests/evals/test_faults.py`: `switch.router(inner)` becomes `FaultyRouter(inner, switch)`, and
  `switch.tool(tool)` becomes `FaultyTool(tool, switch)`.

Two assertions are new, from the **strengthen** items:
- F03-T05.1 in `test_zorzo_eval_set.py`;
- F04-T14.6 in `test_harness.py`.

Sibling tasks F02-T26 and F02-T27 edit some of the same files (`wiring.py`, `__main__.py`, `runner.py`,
`metrics.py`, `local_publisher.py`). They are implemented after this task, in that order ("Decisions"), and
each rebases on the one before.

## Data change

None.

## Updated documents

- `docs/lld.md`, "9. Values and configuration": the `LEAK_MIN_LINE_CHARS` row's place reads "Code
  (`evals/leaks.py`)", where the constant lives; the document's date moves to 2026-12-12. No rule changes: the
  moved constants and functions aren't placed by the values table, and the stored rows and the summary keep
  their shape.
- `task.md`: Status "in progress"; the behavior-change line, "Decisions owned", "Decisions consumed" and AC1
  amended (owner, 2026-12-12).
