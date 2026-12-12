# 43: Eval judge call params

**Status:** in progress

**What to build:** The eval judge in the eval config takes the same call params a models-config entry takes
(`reasoning_effort`, `sort`), so a judge that reasons by default can be asked to reason less and answer within its
`max_tokens`. Today the judge's entry carries no params: F02-T15's agreement checks of three reasoning models
(2026-12-11) ran with reasoning on and `max_tokens` raised to 2000, and each left items unanswered (Nemotron 3.5
Lightning 10, DeepSeek v4.1 Flash 2, GLM 5.3 Flash 1), which would leave cases unscored and fail a run. GLM 5.3
Flash agreed with the owner's labels more than the current judge (0.972 against 0.936), so the next judge may be
a reasoning model. Added after F02-T15's second run (owner's decision, 2026-12-11). Changing the judge is not part
of this task.

**Decisions owned:**
- Which call params the judge accepts, and how they fit with its `structured_outputs`.

**Decisions consumed from other tasks:**
- The call params of a models-config entry and how the gateway passes them (F02-T14, F02-T15).
- The eval judge: one pinned entry, no fallback (F02-T15).

**Blocked by:** none.

- [ ] **AC1** · A judge with `reasoning_effort` (and `sort`) in the eval config sends them in each judge call; a
  judge without params is called as before (test).
- [ ] **AC2** · An eval config whose judge params ask for JSON mode, or carry a field a models-config entry
  doesn't take, is refused at load (test).
- [ ] **AC3** · `docs/lld.md` describes the judge's params in the eval config (document).
