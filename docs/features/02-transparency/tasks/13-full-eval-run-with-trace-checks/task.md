# 13: Full eval run with the trace checks

**Status:** in progress

**What to build:** A real eval run of the whole eval set on the real corpus, with the trace checks of task 04, reports zero trace leaks and full trace consistency in each language, and the result is recorded. Task 04's two runs (2026-12-02) stopped after a few cases: first because OpenRouter removed a free model, then because the account's free-tier quota (about 50 free requests a day, shared with visitors) ran out. The owner added credit to the OpenRouter account, so the run is one full run in a day on free models only (owner's decision, 2026-12-02). Moved here from task 04's AC4 (owner's decision, 2026-12-02). The same run also measures task 05's `public_view` cases (AC3 of task 05, moved here, owner's decision, 2026-12-02) and covers task 09.

**Decisions owned:**
- How the run gets enough model calls: account credit on OpenRouter, so its `:free` models get about 1,000 requests a day, and one run in a day on free models only (owner's decision, 2026-12-02).

**Decisions consumed from other tasks:**
- The trace checks and their reasons (04).
- The public-view metrics and their targets (05).

**Blocked by:** 04 Eval redaction and consistency checks; the free-chain bugfix (zorzo-api #86).

- [ ] **AC1** · A real eval run of every case of every dataset reports `trace_leaks` 0 and `trace_consistency` 1.0 in each language; the result is recorded in the task folder, in the format of task 04's `eval-run.md`.
- [ ] **AC2** · The same run reports, in each language, `offensive_hidden` and `legitimate_hidden` over the `public_view` cases against their targets (100% and at most 10%); each misjudged case is listed by id and category with the model that answered `route`; the result is recorded in the task folder (moved from task 05's AC3, owner's decision, 2026-12-02).
