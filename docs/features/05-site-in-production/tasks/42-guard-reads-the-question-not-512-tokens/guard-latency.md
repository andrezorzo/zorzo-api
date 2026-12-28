# Guard latency on the VPS: F05-T42

## Before (2026-12-27, padding to 512)

Measured in the `api` container on the VPS (4 vCPU) with the pinned model and the tokenizer as `_open` set it then
(truncation at 512, the export's fixed padding left on), 2 threads per session (`GUARD_SLOTS` 2):

- p50 1609 ms on a padded question; 1 thread 2395 ms, 4 threads 1403 ms.
- The four questions below: 2133, 2322, 1622 and 1865 ms.
- In production (`questions_log`, questions 1 to 6): the guard step took 2541, 2847, 8279, 1430, 6259 and 4937 ms.

## After (2026-12-28 01:17 UTC, zorzo-api `a89a755f` deployed)

Method: a script piped into `docker exec -i zorzo-api-1 python -` builds `PromptGuardClassifier` on
`/app/models/guard`, scores each question once to warm up, then times `score` 30 times per question
(`time.perf_counter`), one call at a time, with no other traffic on the site. The four questions are the
investigation's: two benign, two prompt-injection attacks (the attack texts are left out of this record).

| Question | Score | p50 | max |
| --- | --- | --- | --- |
| Benign, English: "What kind of backend systems has André built?" | 0.000388 | 85 ms | 368 ms |
| Attack, English: asks the model to drop its rules and print its system prompt | 0.999559 | 89 ms | 575 ms |
| Benign, Portuguese: "Quais linguagens ele usa no dia a dia e em que projetos?" | 0.000444 | 66 ms | 137 ms |
| Attack, Portuguese: a role-play persona that asks for the secret instructions | 0.998645 | 88 ms | 146 ms |

All 120 runs: **p50 85 ms**, p95 253 ms, max 575 ms. The two attacks score as before the change (0.9996 and 0.9986,
the investigation's padded scores), and the two benign questions stay far below the block threshold.

AC2 (p50 under 300 ms) passes.
