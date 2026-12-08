# F02-T29 step latency on the paid route (AC1)

## Run, 2026-12-08 (partial, not stored)

- **Command:** `APP_ENV=production DOMAIN=zorzo DATABASE_URL=<local database> python -m rag_evals --version 4
  --models config/models.yaml --dataset unanswerable --dataset faults --pause 10`, from
  `feature/f02-t29-paid-latency` at `d935d67`, against the local database, `paid_first` true.
- **Eval set:** `zorzo@d8b93f70c51c`, 56 cases (40 `unanswerable`, 16 `faults`), corpus version 4.
- **Time:** 19:27:17 to 19:41:20 UTC (14 min).
- **Cost:** OpenRouter key usage US$0.4803 before, US$0.4995 after (US$0.019); `spent_usd` US$0.0212.

## Step latency (40 `unanswerable` cases; `faults` left out)

| Step | Spans | p50 ms | p95 ms | Max ms | Cut |
| --- | --- | --- | --- | --- | --- |
| guard | 40 | 426 | 489 | 519 | 0 |
| route | 40 | 1007 | 1367 | 1860 | 0 |
| retrieve | 40 | 55 | 85 | 95 | 0 |
| rerank | 40 | 968 | 1540 | 1717 | 0 |
| tools | 14 | 2031 | 2711 | 2711 | 0 |
| tool (calls) | 9 | 225 | 959 | 959 | 0 |
| assess | 20 | 921 | 1116 | 1294 | 0 |
| reformulate | 20 | 921 | 1431 | 1532 | 0 |
| answer | 13 | 1018 | 1334 | 1334 | 0 |

- **Before `answer`:** 13 cases reached it, p50 5408 ms, p95 7869 ms, max 7869 ms.
- **Degraded:** 7 cases, all `deadline`; abstention en 0.7, pt 0.6.
- `faults/en-timeout-resume` ended `degraded` again; `pt-timeout-resume` recovered.

The percentiles rank only steps that ended; no step was cut in this run, so the 7 degraded cases are the ones that
ran out of the window before `answer` started rather than inside a step (`review-nits.md`).

## Where the time goes

1. **No single step is slow.** Every model call of the paid route (route, assess, reformulate) takes about 1 s
   (p95 1.1 to 1.4 s), well under `TIMEOUT_ROUTE` (3 s). The remote rerank takes as long. The 7.6 to 8.6 s
   first-token p95 of the earlier runs is the sum of the steps before `answer`, not a slow answer.
2. **The steps before `answer` add up past their window.** A weak retrieval runs guard, route, retrieve, rerank,
   assess, reformulate, then retrieve, rerank and assess again: about 6 to 8 s, with the tool step adding 2 s when it
   runs. `REQUEST_DEADLINE` (20 s) minus `ANSWER_RESERVE` (12 s) leaves 8 s, so the slowest of these cases go
   search-only before `answer` starts.
3. **`answer` itself is short here:** p95 1.3 s for these abstentions. `ANSWER_RESERVE` keeps 12 s for it. Whether
   a full answer with claims, its verification and a repair fit in less is not measured by this run: abstentions
   skip verification.
