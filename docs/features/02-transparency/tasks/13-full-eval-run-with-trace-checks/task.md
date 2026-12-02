# 13: Full eval run with the trace checks

**Status:** to do

**What to build:** A real eval run of the whole eval set on the real corpus, with the trace checks of task 04, reports zero trace leaks and full trace consistency in each language, and the result is recorded. Task 04's two runs (2026-12-02) stopped after a few cases: first because OpenRouter removed a free model, then because the account's free-tier quota (about 50 free requests a day, shared with visitors) ran out. The run needs either partial `--dataset` runs spread over several days on the free quota, or a decision by the owner to fund the run or the account. Moved here from task 04's AC4 (owner's decision, 2026-12-02).

**Decisions owned:**
- How the run gets enough model calls (partial free runs over days, or a funded run), decided by the owner.

**Decisions consumed from other tasks:**
- The trace checks and their reasons (04).

**Blocked by:** 04 Eval redaction and consistency checks.

- [ ] **AC1** · A real eval run of every case of every dataset, possibly as partial `--dataset` runs, reports `trace_leaks` 0 and `trace_consistency` 1.0 in each language; the result is recorded in the task folder, in the format of task 04's `eval-run.md`.
