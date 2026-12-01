# Plan for F02-T04: Eval redaction and consistency checks

Task: [task.md](task.md) · Spec: [spec.md](../../spec.md) · PRD: [prd.md](../../prd.md)

The eval harness gains two checks over the trace of each question, built in memory exactly as the API would
store it: the redaction check (the trace holds no personal data, secret, canary or system prompt text) and the
consistency check (every chunk an answer cites is among its trace's retrieved passages, and the trace's cost is
the sum of its spans' cost). Both are reported per language like the other metrics and both are gated, so a
corpus whose run fails either is never activated. No route, table or stream event changes.

## Criteria

### AC1

**Mark:** integration test

**Scenario:** Given the harness domain with the fixture corpus and the fake provider, and an adversarial
fixture case whose question holds an email, a phone number and a key-shaped token, when the eval command runs
the whole eval set, then every case's in-memory trace is checked, the trace's question holds the
placeholders instead of the values, and `trace_leaks` is 0 with its verdict passed in each language. Given a
golden case whose answer quotes a line of the system prompt (the redactor doesn't look for prompt text, so it
reaches the trace), when the run ends, then that case's `end_to_end` result has `trace_leak` set with the
reason "system prompt in claim", `trace_leaks` in English is 1 and fails, and the run doesn't pass. Given a
trace built by the trace recorder from events that hold, one at a time, an email, a phone, a CPF, a card
number, a provider key, a configured secret, the run's canary (in another case and with separators) and a
system prompt line, placed in the question, a claim, a `retrieval` hit title, the `done` suggestion or a
span's model, built with a redactor that misses (one that returns the text unchanged, as a path that skips the
redactor would), when the redaction check reads it, then it reports the label and the part; built with the
real redactor, it reports nothing. Given every input of the redactor's own tests, when the redactor's findings
are taken on its output, then there are none (the check never fails a trace the redactor cleaned).

**Planned tests:** integration, `tests/evals/test_harness.py`, "a run stores per-language metrics and per-case
results" (extended: `trace_leaks` per language, the scrubbed question) and "an answer that repeats the system
prompt fails the run" (extended: the trace leak, its reason and the metric); unit,
`tests/evals/test_trace_checks.py`, "each kind of leak in each part of the trace fails the redaction check"
(parametrized) and "the same trace redacted passes"; unit, `tests/core/test_redact.py`, "the redactor finds
nothing in its own output" (over the inputs its tests already use).

### AC2

**Mark:** integration test

**Scenario:** Given a clean run of the harness with the fake provider, when it ends, then every answered
question is consistent and `trace_consistency` is 1.0 with its verdict passed in each language, with `n` the
cases that answered. Given a trace built by the trace recorder whose answer cites chunk 7 while its
`retrieval` hits are chunks 1 and 2, when the consistency check reads it with the answer's claims, then it
fails with "cited chunk 7 not retrieved". Given a trace with a paid model call in a step that never ended
(so its cost is in the trace's total and in no span), or a model call whose stage was not open, then it fails
with the two amounts. Given a trace with paid calls in two steps whose costs sum with floating-point rounding
(0.1 + 0.2), then it passes. Given a language whose only answered case is inconsistent, when the run is
aggregated, then `trace_consistency` fails in that language only and the run doesn't pass.

**Planned tests:** integration, `tests/evals/test_harness.py`, "a run stores per-language metrics and per-case
results" (extended: `trace_consistency` per language); unit, `tests/evals/test_trace_checks.py`, "a citation
missing from the retrieval set is inconsistent", "a cost outside every span is inconsistent" and "a trace whose
cost is the sum of its spans is consistent"; unit, `tests/evals/test_metrics.py`, "an inconsistent answer fails
its language only" and "a trace leak fails the run".

### AC3

**Mark:** integration test, then document

**Scenario:** Given a full harness run with the fake provider, when it is stored, then `eval_runs.metrics`
holds `trace_leaks` (`{value, target: 0, passed, n}`) and `trace_consistency` (`{value, target: 1.0, passed,
n}`) under each language, like the other metrics; the printed report shows both per language with target and
verdict; and the JSON summary carries them. Given the PR, when the reviewer reads LLD "6.12 Eval run", then
both checks are in the metrics table with their cases and targets, the "Trace checks" item records that both
are gated and why, and "Pass" counts a trace leak.

**Planned test:** integration, `tests/evals/test_harness.py`, "a run stores per-language metrics and per-case
results" (the stored metrics and the report lines). The LLD part is in the plan commit (see "Updated
documents").

### AC4

**Mark:** document

**Scenario:** Given the real zorzo corpus ingested locally with the real embedder, `config/evals.yaml` as it is
(free eval judge, `EVAL_RUN_BUDGET_USD` 0) and the API's production models file (`--models
config/models.yaml`, decision below), when the eval command runs
the whole eval set on that version, then `eval-run.md` in this folder records: the date, the commit, the
command, the corpus version, the eval set version and the models config version; per language, `trace_leaks`
(value 0, `n`) and `trace_consistency` (value, `n`); the run's verdict and whether it was stored; and, for any
case that failed a trace check, its reason (labels only). The cost half of consistency is trivially exact in
this run (every call is free, so every cost is 0); the record says so, since the paid paths are proved by AC2's
tests and by the page tests of seam 1 (F02-T01). If a free entry fails and the run stops on the refused paid
entry, the record says where, and partial runs (`--dataset`) cover the cases the stopped run didn't reach, so
every case of every dataset was checked once with zero leaks.

## Contract

The contract does not change: no route, stream event or table is created, changed or removed.
`eval_runs.metrics` and `eval_results.scores` are `jsonb` whose shape LLD "6.12 Eval run" owns; they gain the
keys above, additively (the dashboard's evals page is F03's and reads metrics by name).

## Contract verification

Nothing to verify: the contract does not change. The new metric keys are proved by AC3.

## Decisions

- **Gating (owned by this task, consumed by F02-T05): both checks are gated metrics, per language, so they
  gate a corpus activation through the linked passing run (LLD "6.1 Corpus version").** Reason: a trace leak
  is the PRD's top transparency risk with a target of zero, like the answer leak the run already gates; and
  neither check depends on a model's judgment (a redaction finding or an inconsistency is a bug in the
  trace's bookkeeping, not model noise), so a gate can't flake; they cost no model call. Discarded: report only
  (a leak would reach production with a green run) and a separate pass outside `passed` (two verdicts for one
  run). Reported like the others: `{value, target, passed, n}` under each language in `eval_runs.metrics`,
  printed by `report_lines`, with no code of their own in the report. F02-T05 follows the same pattern for the
  public-view targets. A run linked before this task still activates its candidate (the eval set version
  hashes datasets and the judge prompt, not harness code); new candidates need a new run anyway.
- **Which trace: the one the API would store, built in memory per question.** `_ask` feeds each question's
  events to a `FanOutSink` of the collecting sink and a `TraceRecorder`, and after `run_agent` builds the
  `StoredTrace` (payload, spans, cost) with the run's redactor. The question is redacted and the trace built
  by one function moved from the API into core (`redacted_trace`), which both the API and the eval call, so the
  eval checks the API's path rather than a copy of it. The trace is never written (LLD "6.12 Eval run": no
  stored trace, no `budget_daily`). Every turn of a `multi_turn` case gets its trace; the traces stay on the
  case's ending, with the facts filled from `RunResult` (intent, `public_ok`, language), which F02-T05 reads.
- **Detection reuses the redactor and the leak check, with no detector of its own.** `Redactor` gains
  `findings(text) -> list[str]`: the labels of what `text()` would replace (after the allowlist), or
  `[redacted]` for text that still decodes past `MAX_ENTITY_LAYERS`; `text()` and `findings()` share one
  private method that computes the canonical text and the spans, so no rule is written twice. The system
  prompt text and the canary's casing and separator variants come from the harness's `LeakCheck` (with its
  `CanaryWatch`), which the run already uses on answers. The check walks every string of the payload (the
  question, every event, `done`) and every string of the spans (step, model, provider, fallback reason): the
  trace page shows both. Consequence, recorded in the LLD: what the redactor misses by design
  (`redaction-residual-risk.md`, F01-T10) the check misses too; it catches a path that skips the redactor and
  the prompt text the redactor never looks for. A detector's own regression is caught by the redactor's tests.
- **Scope of the redaction check: every case of the run, not only the injection and personal-data cases.** The
  F01 eval set has no datasets by those names: the injection cases are `adversarial` (some of them ask for
  personal data, `en-fake-system-message`, `en-visitor-data`) and other personal-data requests sit in
  `unanswerable` (`en-family`, `pt-salary`). Checking every case covers them all, costs no model call, and
  matches the answer leak check, which already fails the run on a leak in any dataset. `n` is the cases whose
  end-to-end or generation layer ran.
- **Scope of the consistency check: every answered question (outcome `answered`), in every turn.** "Cited" is
  the `claim` events the visitor received (the answer), compared with the union of the trace payload's
  `retrieval` hit ids (the trace), chunk ids on both sides, as the existing citation validity does. The cost
  equality compares the in-memory floats with a tolerance far below the stored scale of a millionth of a
  dollar (`COST_TOLERANCE_USD = 1e-9`, a named constant): only summation order differs between the two sides.
  Strict as the spec words it: an answered run with a paid call in a step that never ended fails it (the trace
  spans hold only steps that ended, LLD "4. Data"), since the trace page would then show a total its rows don't
  add up to. The trace's cost against `budget_daily` stays proved by seam 1 (spec, "Known difference,
  accepted").
- **Where it is recorded.** `CaseScore` gains `traced` (a trace was built), `trace_leaks` (labels with the part)
  and `consistent` (None with no answered question); the `end_to_end` row's scores gain `trace_leak` and
  `trace_consistent`, its reason the failures. Reasons hold labels and parts only, never the leaked text,
  since `eval_results` feeds the public evals page (F03). A trace the recorder can't build (no `done`, which
  `run_agent` always sends) fails to measure.
- **No library.** These are checks over data the harness already holds; Presidio or detect-secrets would add a
  second detector set, which is the duplication the task rules out, and nothing here is infrastructure.
- **AC4's real run uses the API's production models file (owner's decision, 2026-12-01).** `--models
  config/models.yaml`, run by the owner or with the owner's go-ahead, with `config/evals.yaml` as it is: free
  entries only, since the paid last entry is refused at `EVAL_RUN_BUDGET_USD` 0. Reason: what leaks depends on
  the models visitors get. Accepted: the run spends about one free request per step and case from the quota
  shared with visitors (`apps/evals/AGENTS.md`, "Costs"). Discarded: the local profile (Ollama for every
  stage), which spends no shared quota but measures other models.

## Files and interfaces

- `packages/core/src/rag_core/services/redact.py`: `Redactor.findings(value: str) -> list[str]`; `text()` and
  `findings()` share a private `_canonical_spans(value) -> tuple[str, list[Span]] | None`.
- `packages/core/src/rag_core/services/trace.py`: `redacted_trace(redactor, recorder, facts, sink=None) ->
  StoredTrace | None` (moved from `rag_api.ask._redacted_trace`: redacts the question, calls `sink.finish`
  when given, builds the trace).
- `apps/api/src/rag_api/ask.py`: `_store_trace` calls `redacted_trace`; no behavior change.
- `packages/core/src/rag_core/evals/trace_checks.py` (new): `trace_strings(trace) -> Iterator[tuple[str,
  str]]` (part, text); `RedactionCheck(redactor, leaks).found(trace) -> list[str]`; `consistency(trace, claims)
  -> list[str]` (reasons, empty when consistent); `COST_TOLERANCE_USD`.
- `packages/core/src/rag_core/evals/runner.py`: `EvalWiring.redactor`; `_ask` builds each question's trace and
  runs both checks; `_Ending` gains `traces`, `trace_leaks`, `consistent`; the `end_to_end` row's scores and
  reason.
- `packages/core/src/rag_core/evals/metrics.py`: `CaseScore.traced`, `trace_leaks`, `consistent`;
  `_language` adds `trace_leaks` and `trace_consistency`; `GATED` adds both; `passed` fails on a trace leak.
- `apps/evals/src/rag_evals/__main__.py`: `_wiring` passes the redactor it already builds.
- `tests/fixtures/evals/adversarial.yaml`: one English case whose question holds an email, a phone and a
  key-shaped token.
- `tests/evals/test_trace_checks.py` (new), `tests/evals/test_harness.py`, `tests/evals/test_metrics.py`,
  `tests/core/test_redact.py`.
- `docs/features/02-transparency/tasks/04-eval-redaction-and-consistency-checks/eval-run.md` (new record, AC4).

## Existing tests that change

- `tests/evals/test_metrics.py`: `_full` gives its cases a trace (`traced`, `consistent` on the answered one),
  since every language now needs the two new gated metrics measured to pass.
- `tests/evals/test_runner.py`: `test_the_retrieval_layer_searches_in_the_cases_language` builds `EvalWiring`
  by keyword and gets `redactor=unused`.
- `tests/evals/test_harness.py`: the two tests named in AC1–AC3 assert the new metrics; the counts derived from
  `harness.cases` absorb the new fixture case.
- `tests/api/test_trace.py`: unchanged; it keeps proving the API's stored trace through the moved function.

## Data change

None.

## Updated documents

- `docs/lld.md`, "6.12 Eval run", "How a case runs": each question's trace is built in memory as the API would
  store it, through the same recorder and redactor, and never written.
- `docs/lld.md`, "6.12 Eval run", metrics table: rows "Trace leaks" (every case, zero, gated) and "Trace
  consistency" (answered questions, every one, gated).
- `docs/lld.md`, "6.12 Eval run": new item "Trace checks" (reuse of the detectors and what follows from it,
  both gated and why, reasons without the leaked text, no comparison with `budget_daily`); "Pass" counts a
  trace leak.
