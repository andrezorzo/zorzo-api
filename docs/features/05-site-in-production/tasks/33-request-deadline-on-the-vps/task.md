# 33: Answers within the request deadline on the VPS's CPU

**Status:** in progress

**What to build:** the first production pre-release run of corpus version 2 (2026-12-23, F05-T03, run with the API
stopped, no OOM) failed. Faithfulness, citations, language, declines and leaks passed; abstention (EN 0.4, PT 0.3,
target 0.9) and recovered (EN 0.875, PT 0.75, target 1.0) failed, and 23 of 238 cases went unmeasured, all as
"degraded deadline", against 4 allowed (`EVAL_UNMEASURED_MAX`). No corpus version is active, so the site's RAG has
nothing to answer from until one passes.

The likely cause is the VPS's CPU (4 vCPU, no GPU): `REQUEST_DEADLINE` is 20 s with `ANSWER_RESERVE` 9 s kept for
the answer, so about 11 s are left for guard, route, retrieval and rerank. On the VPS the run measured rerank at
p50 3.5 s and p95 5.8 s a call, guard at p50 1.7 s, and the time before the answer at p50 7.9 s, max 11.0 s; the
unanswerable cases, which reformulate and retrieve again, are the ones that ran out. Not yet confirmed case by case.

**Owner's decision (2026-12-23):** investigate first, on the VPS, with targeted runs of the failed cases and their
step timings, then choose the fix.

**Decisions owned:**
- The cause of each failed and unmeasured case (deadline, model, or retrieval), recorded in this task folder.
- The fix: a cheaper rerank on CPU (fewer candidates, ONNX thread settings, a quantized model), a longer
  `REQUEST_DEADLINE` in production, a bigger VPS, or a mix, with what each costs in latency and quality.

**Decisions consumed from other tasks:** F05-T30's swap (a run beside the API); LLD section 6.12's gated metrics and
`EVAL_UNMEASURED_MAX`; F05-T31's short run, which this task does not replace.

**Blocked by:** none. **Blocks:** the activation of corpus version 2 or its successor in production.

- [ ] **AC1** · Each failed and unmeasured case of the 2026-12-23 run has its cause recorded, from a targeted run on
  the VPS with its step timings (`investigation.md` in this task folder).
- [ ] **AC2** · A pre-release run on the VPS passes, with no case unmeasured for the deadline beyond
  `EVAL_UNMEASURED_MAX`, and the visitor's time to the first token is recorded before and after the fix.
