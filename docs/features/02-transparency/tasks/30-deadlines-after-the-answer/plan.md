# Plan for F02-T30: Deadlines after the answer

Task: [task.md](task.md) · Spec: [spec.md](../../spec.md) · PRD: [prd.md](../../prd.md)

Blocked by task 29, merged in PR #151. The F02 spec predates this task (added from task 29's review, owner's
decision, 2026-12-08); the task's "Decisions owned" are what this plan executes.

## What is known

- **The calls after `answer` starts** (`packages/core/src/rag_core/agent/nodes.py`):
  - the streamed draft runs to the request's deadline;
  - the contract fallback (`_ask_contract`, when the draft isn't the contract) runs to the request's deadline;
  - the language retry (`_asked_in_language`, F02-T17) runs to `deadline − TIMEOUT_JUDGE`;
  - `verify` gives the judge `min(TIMEOUT_JUDGE, time left)`;
  - `repair` runs to the request's deadline, then a second `verify`.
- **What a call past its deadline does:** the gateway skips every entry whose time is gone and raises
  `ModelsUnavailableError`, so `ctx.call` returns None without a model call: `repair` then abstains, the
  fallback leaves no answer (`_no_answer`), and the language retry keeps the first answer.
- **The measured times** (task 29, `facts` at 9 s): `verify` p95 1.8 s, `answer` p95 2.3 s; `TIMEOUT_JUDGE` is
  5 s, a cap rather than what the judge takes.
- **No case is lost to time today in the runs measured:** `answer` started with at least 14 s left. The squeeze
  is when `answer` starts near `ANSWER_RESERVE` (9 s): a 3 s draft and a 1.5 s verify leave 4.5 s for the
  repair and its verification.

## Criteria

### AC1

**Mark:** unit test.

**Scenario:** Given a run whose time left is set by its deadline, when `repair` or the contract fallback calls
the model, then the call's deadline is the request's deadline less the verification's reserve (decision
below, `VERIFY_RESERVE`); and when that time is already gone, the step makes no model call and the run abstains (repair) or
ends with no answer (fallback), as when the chain can't answer.

**Planned test:** unit, `tests/core/test_answer_deadlines.py` (new), with a gateway fake that records each
call's `deadline_at` and an `AgentContext` built as in `tests/core/test_stream_draft.py`: "repair keeps the
verification's time", "the contract fallback keeps the verification's time", "a repair with no time left for
its verification makes no call and abstains". The language retry's existing deadline is asserted in the same
file, so the three calls are held to one rule.

### AC2

**Mark:** unit test.

**Scenario:** Given `limits.yaml` with `answer_reserve` not greater than `timeout_judge`, or `verify_reserve`
greater than `timeout_judge`, when the limits load, then loading fails with a message naming the values.

**Planned test:** unit, `tests/core/test_limits.py`: "the answer reserve must hold the judge's timeout", next
to `test_the_answer_reserve_must_leave_time_before_the_answer`.

### AC3

**Mark:** document.

**Scenario:** Given `docs/lld.md`, when the reviewer reads 6.3 "Deadlines propagate", 6.4 "Language check" and
the values table, then the deadline of `repair`, of the contract fallback and of the language retry is the one
rule, and the startup check is listed with `ANSWER_RESERVE`.

## Contract

The contract doesn't change: no route, event or table. The `repair` and `answer` spans, the outcomes and the
`degraded` reasons stay as they are.

## Contract verification

None.

## Decisions

- **One rule for the three calls after the draft.** `repair`, the contract fallback and the language retry all
  run to `deadline − <verification reserve>`, so the judge after them gets its time or the step gives up
  before paying for a call whose answer couldn't be verified. Today only the language retry does.
- **The streamed draft stays on the request's deadline.** A draft cut early ends the same way as one whose
  verification runs out of time (abstention after the draft), and it is the call most likely to finish; capping
  it would cut drafts that today verify in the time left.
- **No library:** this is a deadline passed to the gateway, which already enforces it per entry.
- **The verification reserve is a new value, `VERIFY_RESERVE` 2 s**, from task 29's `verify` p95 (1.8 s) (owner's
  decision, 2026-12-08). It keeps the judge its measured time without cutting repairs that fit: in the squeezed
  case the repair gets 2.5 s (`answer` p50 1.1 s). `TIMEOUT_JUDGE` (5 s) was the other choice, with no new
  value, but the judge takes 1.8 s at p95, so it would cut repairs that verify with 2 to 5 s left, and in the
  squeezed case no repair would run. The judge's own timeout stays `min(TIMEOUT_JUDGE, time left)`.
- **Task 17's language retry moves to the same rule**, from `deadline − TIMEOUT_JUDGE` to
  `deadline − VERIFY_RESERVE`, so the three calls share one deadline; AC1 and AC2 were reworded for the new value
  (owner's decision, 2026-12-08).

## Files and interfaces

- `packages/core/src/rag_core/agent/nodes.py`: `repair_step` and `_ask_contract` pass
  `deadline_at=ctx.after_answer`; `_asked_in_language` uses it too.
- `packages/core/src/rag_core/agent/context.py`: `AgentContext.after_answer: float` (property), the request's deadline
  less the verification reserve (next to `before_answer`).
- `packages/core/src/rag_core/limits.py`: `Limits.verify_reserve: float = Field(gt=0)` and the validator for the
  reserves.
- `config/limits.yaml`: `verify_reserve: 2`.

## Existing tests that change

Tests that build `Limits` by hand get `verify_reserve` (`tests/core/test_gateway.py` `LIMITS` and the API
fixtures that pass their own limits).

## Data change

None.

## Documents updated

- `docs/lld.md`, 6.3 "Agent run", "Deadlines propagate": `repair`, the contract fallback and the language retry
  run to the request's deadline less `VERIFY_RESERVE`, or make no call when that time is gone; the streamed
  draft runs to the request's deadline.
- `docs/lld.md`, 6.4 "Language check": the retry leaves the judge `VERIFY_RESERVE`, pointing to 6.3.
- `docs/lld.md`, values table: `ANSWER_RESERVE` must be longer than `TIMEOUT_JUDGE`; new row `VERIFY_RESERVE` 2 s,
  at most `TIMEOUT_JUDGE`, both checked at startup.
