# 06: Faults eval

**Status:** in progress

**What to build:** A technical evaluator sees the agent recover from faults: a new `faults` dataset whose cases inject a tool timeout, an empty result or a model error on a named stage, and an eval run that passes a case only when it ends in an accepted outcome within the deadline, with no loop past the caps. The recovered rate is gated at 100% (spec "Eval harness changes", faults dataset).

**Decisions consumed from other tasks:**
- How the harness records tool calls (05).

**Blocked by:** 05 Tool use eval.

- [ ] **AC1** · The `faults` dataset names one fault per case (`tool_timeout`, `empty_result`, `model_error` with its stage; `github_down` removed: owner decision 2026-12-05); the harness injects it in its own process, never on a real provider.
- [ ] **AC2** · A case passes when the run ends answered from the passages it has, abstained or degraded, within `REQUEST_DEADLINE` and the tool caps; otherwise it fails with the reason.
- [ ] **AC3** · The recovered rate is reported per language and gated at 100%; a failing case fails the run.
- [ ] **AC4** · LLD "6.12 Eval run" records the dataset, the metric and its gate; LLD "9" records the target.
