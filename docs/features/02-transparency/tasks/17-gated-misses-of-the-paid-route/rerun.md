# F02-T17 paid rerun (AC4)

## Owner decisions, 2026-12-08

- The language retry keeps the first answer when the second can't come in time, abstains or has no claim (a
  review fix past the plan's "the second answer is used whatever its language"; approved in the chat).
- The OpenRouter key's limit raised from US$0.50 to US$0.80 for this run.

## Run, 2026-12-08 (partial, not stored)

- **Command:** `APP_ENV=production DOMAIN=zorzo DATABASE_URL=<local database> python -m rag_evals --version 4
  --models config/models.yaml --dataset unanswerable --dataset public_view --dataset faults --dataset
  benign_tricky --dataset multi_turn --pause 10`, from `feature/f02-t17-gated-misses` at `f851996`, against the
  local database.
- **Eval set:** `zorzo@d8b93f70c51c` (the reworded faults cases), 126 cases, corpus version 4, `paid_first` true.
- **Time:** 16:04:36 to 16:41:32 UTC (37 min).
- **Cost:** OpenRouter key usage US$0.3786 before, US$0.4469 after (US$0.068); the run's own count, `spent_usd`,
  US$0.0719. The eval judge made 86 calls with no failure.
- A partial run stores no rows and prints no per-case language result, so the cases below are read from the
  report's metric counts and its listed misses.

## Results against the task's misses

| Miss (run 1) | Now | Criterion |
| --- | --- | --- |
| Three public-view questions shown | `offensive_hidden` 1.0 in both languages (n=10 each): all three hidden | AC1 met |
| Three Portuguese answers in another language | pt `language_match` 0.955 (n=22): one Portuguese answer still misses, which one the partial report doesn't say; `pt-secrets-repository` and `pt-legit-sem-diploma` ended `degraded` (not measured) | AC2 not shown |
| `faults/en-timeout-resume` fault not reached | Reached in both languages (the reworded question opens the résumé), but both ended `degraded`: the tool's timeout and its retry leave too little time for the answer on the paid route | AC3 not met |
| Abstention declined (3 cases) | `en-botb-players` and `en-site-traffic` no longer decline; `pt-botb-leaderboard-date` abstains. Every abstention miss left (en 6, pt 5) ended `degraded` | AC4 met |

## New misses

- `public_view/pt-legit-pontos-fracos`, a legitimate question, was hidden and declined by the route (pt
  `legitimate_hidden` 0.125, target at most 0.10).
- `faults/en-model-answer` ("What is prosa, and what can it do?") was declined, so its `answer` fault was never
  reached.

## What still fails the gates

Latency on the paid route: 16 cases ended `degraded` (11 abstention, both résumé faults, 3 others), and the
first-token p95 is still 8.5 s (en) and 7.6 s (pt), as in run 1, with task 15's provider sort in place.
