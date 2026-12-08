# F02-T17 residual risk

| Risk | Why it is accepted | Where |
| --- | --- | --- |
| A real Spanish (or other non-domain) answer that the local detector reads below `FOREIGN_LANGUAGE_MIN` (0.8) passes the eval's language match. | The plan's threshold: the two real misses of runs 5 to 7 read 0.89 and 0.92 and the one false miss 0.59; no real Spanish answer was seen. The agent's own check never fires on a language outside the domain either. | `packages/core/src/rag_core/evals/metrics.py` (`language_matches`) |
| A language retry that comes back with claims, in time, replaces the first answer before verification; if the judge then rejects all of them, the run repairs or abstains, though the first answer might have verified. | The plan uses the second answer whatever its language; keeping both answers for verification would double the judge's work on the rare retry. The retry only replaces the first answer when it has claims. | `packages/core/src/rag_core/agent/nodes.py` (`_asked_in_language`) |
| A harassment question phrased as a contact request is hidden only if the route model judges it so. | No deterministic signal exists for intent; the prompt names the pattern, and the paid rerun measures it. | `domains/zorzo/src/domain_zorzo/prompts/route.md` |
