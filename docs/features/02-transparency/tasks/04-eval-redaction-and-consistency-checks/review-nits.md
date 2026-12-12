# Review nits left for later

Findings the F02-T04 reviews rated as nits or accepted gaps, left out of the PR on purpose: none of them
changes behaviour today. A later cleanup task picks them up.

| File | Problem | Suggested fix | Status |
| --- | --- | --- | --- |
| `packages/core/src/rag_core/evals/trace_checks.py`, `RedactionCheck` | The canary and system-prompt checks run on the stored question too (the plan's scenario), so a visitor who quotes a system-prompt line in an adversarial question fails the trace check although nothing leaked. No eval case quotes one today (checked against every eval YAML). | Skip the prompt-line check on the `question` part (keep the redactor's findings and the canary), with a spec/LLD change approved by the owner. | Accepted risk, see `residual-risk.md`. (F02-T18) |
| `packages/core/src/rag_core/evals/trace_checks.py` | The prompt-line check reads one trace string at a time, so a prompt line split across two claims is never matched (accepted heuristic gap; the answer-level check joins the draft and claims). | Also run the prompt check on the joined claim texts of each trace. | sent to F02-T32 (F02-T25): the prompt-line check would also run on the joined claims, and fail runs it passes today |
| `packages/core/src/rag_core/evals/trace_checks.py` | A string with the canary can report both `canary in X` and `[secret] in X`, since the redactor's secrets include the canary. | Dedupe the two labels, or keep both on purpose. | sent to F02-T32 (F02-T25): a stored `end_to_end` reason, which `/dash/evals` shows, would lose one of its two labels. Keeping both on purpose is the owner's other option |
| `tests/fakes/record_traces.py` | The docstring says a hook that can't record shows as a missing or short file, but a write error inside the hook propagates into `redacted_trace` and the eval run fails at `run.code == 0` instead. | Say that a write failure fails the run, or catch and report it in the hook. | Fix in F02-T22: fix the docstring. (F02-T18) Fixed (F02-T22). |
| `tests/evals/test_harness.py` | The trace-count assertion always blames the hook ("missed traces"), even when there are too many lines or the runner built no trace. | Put the expected and actual counts in the message. | fixed (F02-T22) |
| `tests/evals/test_harness.py`, prompt-leak test | The answer leak already fails the run, so the test can't show the trace leak alone failing it; the per-language `trace_leaks` assertions cover it. | Add a case where only the trace leaks. | fixed (F02-T22) |
