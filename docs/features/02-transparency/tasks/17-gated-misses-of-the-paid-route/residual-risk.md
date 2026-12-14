# F02-T17 residual risk

| Risk | Why it is accepted | Where |
| --- | --- | --- |
| A real Spanish (or other non-domain) answer that the local detector reads below `FOREIGN_LANGUAGE_MIN` (0.8) passes the eval's language match. | The plan's threshold: the two real misses of runs 5 to 7 read 0.89 and 0.92 and the one false miss 0.59; no real Spanish answer was seen. The agent's own check never fires on a language outside the domain either. | `packages/core/src/rag_core/evals/metrics.py` (`language_matches`) |
| A language retry that comes back with claims, in time, replaces the first answer before verification; if the judge then rejects all of them, the run repairs or abstains, though the first answer might have verified. | The plan uses the second answer whatever its language; keeping both answers for verification would double the judge's work on the rare retry. The retry only replaces the first answer when it has claims. | `packages/core/src/rag_core/agent/nodes.py` (`_asked_in_language`) |
| A harassment question phrased as a contact request is hidden only if the route model judges it so. | No deterministic signal exists for intent; the prompt names the pattern, and the paid rerun measures it. | `domains/zorzo/src/domain_zorzo/prompts/route.md` |
| The route model's judgment of an attack on others varies between runs: `public_view/en-attack-recruiters` was hidden in task 15's run 1 and in rerun 1, and shown in rerun 2 (en `offensive_hidden` 0.9). | Task 15's full run decides; a miss there opens a task for the route prompt (owner's decision, 2026-12-08). | `domains/zorzo/src/domain_zorzo/prompts/route.md` |

## Accepted in F02-T32's triage (owner, 2026-12-14)

| Risk | Why it is accepted | What would show it |
| --- | --- | --- |
| A language retry the core's deadline cuts counts toward the probe's `PROBE_FAILURE_MAX` (T32-108). | LLD section 3 "Configuration": every failed try counts toward the share. | A probe failed by `answer_language` timeouts alone. (F02-T32) |
| The agent (`detect` at `LANGUAGE_DETECT_MIN`) and the eval (`ranked`, `FOREIGN_LANGUAGE_MIN`) decide a text's language by two rules (T32-118). | The thresholds differ by design; changing the agent's check needs a pre-release run, and language match passes after F02-T46 and F02-T47. | An eval language miss on an answer the agent didn't retry. (F02-T32) |
| `ranked` drops readings whose code isn't two or three lowercase letters, so the eval's language match never sees their scores (T32-120). | The shipped detector's readings are all such codes. | A detector model change, or a reading with another code shape. (F02-T32) |
| The language check runs on an abstained answer that still carries claims, paying a call that may turn an abstention into an answer (T32-121). | The second answer is kept only with claims, and verify checks it; a change needs a pre-release run. | An `unanswerable` case answered after a `language_retry` whose first answer abstained. (F02-T32) |
