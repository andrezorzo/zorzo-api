# F02-T30 residual risk

| Risk | Why it is accepted | Where |
| --- | --- | --- |
| An answer stage that fails because its models fail slowly (entries hanging until their timeouts) with no more than `VERIFY_RESERVE` left is labelled `degraded {reason: deadline}`, not `models_unavailable`. | The reason is read from the time left, as `unavailable()` does before `answer` (owner's decision, 2026-12-08); a slow outage that leaves no time is also out of time. `faults` cases fail fast, with time left, so they keep `models_unavailable`. | `packages/core/src/rag_core/agent/nodes.py` (`_no_answer`) |
