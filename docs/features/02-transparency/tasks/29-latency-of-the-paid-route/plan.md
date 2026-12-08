# Plan for F02-T29: Latency of the paid route

Task: [task.md](task.md) · Spec: [spec.md](../../spec.md) · PRD: [prd.md](../../prd.md)

Blocked by task 17, merged in PR #149. The F02 spec predates this task (opened by the owner on 2026-12-08); the
task's "Decisions owned" are what this plan executes.

## What is known before measuring

From `limits.yaml` and task 17's `rerun.md`, at no cost:

- **The time budget.** `REQUEST_DEADLINE` is 20 s and `answer` needs `ANSWER_RESERVE` (12 s) left to start, so every
  step before it (route, retrieve and rerank, tool step, assess, reformulate) shares 8 s. A step that takes it
  sends the run search-only, `degraded {reason: deadline}`.
- **The paid route's model calls are slow.** First-token p95 of 7.6 to 8.6 s across task 15's run 1 and task 17's
  reruns. `route` timed out at `TIMEOUT_ROUTE` (3 s) in the rerun, and tool steps ended by the deadline.
- **The paid entry sorts by `throughput`** (`config/models.yaml`, LLD 4.x "Model chains"). OpenRouter's other order,
  `latency`, picks the provider with the lowest time to first token. The steps before `answer` return short JSON,
  where time to first token is most of the call.

What is not known: how the 8 s splits between steps on the paid route. An eval run keeps each turn's spans in
memory (`StoredTrace.spans`, with step, model and `latency_ms`), but the report only prints tool latency.

## Criteria

### AC1

**Mark:** unit test, plus a paid measurement run recorded in the task folder.

**Scenario:** Given an eval run's cases with their spans, when the report is printed, then it has one line per
step with its span count, p50, p95 and max in ms, the time before `answer` started (p50, p95), and the count of
cases per `degraded` reason. `faults` cases are left out, as in tool latency (a hung call isn't a slow step).
Then the paid measurement run (`unanswerable` and `faults`, about US$0.04) is recorded in `stage-time.md` with
its command, commit, time and cost, and names where the time goes.

**Planned test:** unit, `tests/evals/test_metrics.py`, "step latency is per step over the cases' spans, without
faults cases"; `tests/evals/test_runner.py`, "the report lists each step's latency and the degraded reasons".

### AC2

**Mark:** paid rerun, recorded in the task folder; unit or integration test for any code the fix changes.

**Scenario:** Given the fix, when `unanswerable` reruns on the paid route, then no abstention case ends
`degraded {reason: deadline}`, and the record gives the run's cost and its step latency next to AC1's.

**Planned test:** depends on the fix (decision below): a config change is proved by the rerun and by the
config-loading tests that already hold its rules; a value change in `limits.yaml` by the existing startup check
of `ANSWER_RESERVE` < `REQUEST_DEADLINE`.

### AC3

**Mark:** paid rerun (AC2's run, with `faults`).

**Scenario:** Given the fix, when `faults/en-timeout-resume` and `faults/pt-timeout-resume` rerun, then each reaches
its tool timeout and recovers; or, if the measurement shows the case can't recover within `REQUEST_DEADLINE` by
design (a 1.5 s tool timeout, its retry and the answer), the case is corrected with the reason recorded.

### AC4

**Mark:** document.

**Scenario:** Given `docs/lld.md`, when the reviewer reads 6.12 "Eval run" and the values table, then the step
latency lines of the report are there, and any value or rule the fix changed is recorded.

## Contract

The contract doesn't change: the step latency is a report line and a summary field of a run, never stored.

## Contract verification

None.

## Decisions

- **Measure before fixing.** The fix is chosen from AC1's run, not from the first-token p95 alone: the same p95
  could come from `route`, from the tool step's two model calls or from `answer` itself, and each has a different
  fix.
- **Step latency comes from the spans the run already keeps**, not from new timing code: the trace recorder
  measures every step for the trace page, so the report and the trace page can't disagree.
- **No library:** this is a report over data in memory. LangSmith already gets the same spans in production, but
  eval runs don't send to it, and the free plan's retention isn't a record.
- **Open: what the fix may change inside this task.** Recommended: the fix stays in configuration, chosen
  with the owner in the chat from AC1's record and recorded in the LLD through the `lld` skill's update mode:
  the paid entry's `sort` per stage (`latency` for `route`, whose outputs are short), the stage timeouts,
  `ANSWER_RESERVE`, or another paid model for a stage. A fix that needs agent-flow code (skipping `assess` or
  `reformulate` on the paid route, a different tool-step budget) becomes a new task, because it changes rules
  of LLD 6.3 that the free route also follows.

## Files and interfaces

- `packages/core/src/rag_core/evals/runner.py`: `RunResult` (or the case's ending) keeps the last turn's spans;
  `report_lines` prints step latency and degraded reasons; `RunReport.summary()` adds `step_latency`.
- `packages/core/src/rag_core/evals/metrics.py`: `CaseScore.spans: tuple[StepTime, ...]` (step, ms, offset from the
  turn's first span); `step_latency(scores) -> dict[str, Latency]`, sharing `ToolLatency`'s shape (renamed
  `Latency`); `degraded_reasons(scores) -> Counter[str]`.
- `docs/features/02-transparency/tasks/29-latency-of-the-paid-route/stage-time.md` and `rerun.md`: the records.
- The fix's files, once chosen: `config/models.yaml` and/or `config/limits.yaml`.

## Existing tests that change

Tests that build `ToolLatency` by name follow its rename to `Latency`.

## Data change

None.

## Documents updated

- `docs/lld.md`, 6.12 "Eval run": the report lists each step's latency (count, p50, p95, max), the time before
  `answer` started and the count of cases per `degraded` reason, without `faults` cases.
