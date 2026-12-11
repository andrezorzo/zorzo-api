# Residual risk (F02-T14)

| Risk | Why it is accepted | What would show it |
| --- | --- | --- |
| zorzo-site `tests/e2e/data.spec.ts` "keeps the question box when the published data fails" failed once in a full run, then passed 3/3. | One failure with no recurrence; F05-T01 moves the browser suite to a built site, which changes the timing. (F02-T18, owner, 2026-12-09) | The same test failing again in CI or a full local run. |
| No test covers a probe cooldown past `PROBE_COOLDOWN_WAIT_MAX_S` ending the tries: the probe runs as a subprocess, and its wait and cap are not injectable (T32-09). | A heuristic coverage gap in owner-only eval tooling; a test needs a seam in `probe.py`. | F02-T26 (evals app nits) touching `probe.py`'s wiring, or a probe run that ends its tries with no reason. (F02-T32) |
| zorzo-site's `checkResults` has only an upper bound on a run's date, so a results file from an older round copied into a newer folder validates (T32-56). | It guards only against the owner copying an old file into a new round. | A published round whose results come from an older run. (F02-T32) |
| `metricCell` stops adding decimals at `MAX_DECIMALS`, so a value within ~5e-7 of its target still prints equal to it, and the LLD's "misses" wording doesn't match the loop (T32-57). | Such a close miss is very unlikely in the published metrics. | A results table printing a miss as equal to its target. (F02-T32) |
| `Results.astro` prints a tiny negative value as "-0" (T32-58). | No published metric is negative (no `"value": -` in `src/content/rounds`). | A metric that can be negative. (F02-T32) |
| `checkResults`' refusal says "at most N day", not pluralized (T32-74). | `MAX_RUN_DAYS_AFTER = 1`, so the text is grammatical today; `tests/build/content.test.mjs` pins it. | `MAX_RUN_DAYS_AFTER` set above 1. (F02-T32) |
