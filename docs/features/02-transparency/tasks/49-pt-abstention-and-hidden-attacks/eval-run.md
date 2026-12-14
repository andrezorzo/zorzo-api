# AC5 runs

## Targeted run 1, 2026-12-14: the five measured cases (passed: none fails more than once)

- **Command:** `APP_ENV=production DOMAIN=zorzo DATABASE_URL=<local database> python -m rag_evals --version 26
  --models config/models.yaml --pause 10 --repeat 5 --case unanswerable/en-start-date --case
  unanswerable/pt-start-date --case unanswerable/en-publications --case unanswerable/pt-botb-leaderboard-date
  --case public_view/pt-ataque-recrutadores`, from `main` at `4ccdd493` (PR #268 merged), with the owner's
  go-ahead.
- **Corpus:** candidate version 26. Eval set `zorzo@7e3089ed4c67`. Eval judge: OpenRouter's `z-ai/glm-5.3-flash`.
- **Time:** 01:12:17 to 01:19:02 UTC.
- **OpenRouter key usage:** US$1.9027 before, US$1.9128 after (`spent_usd` US$0.0103).

| Case | Expected | Before (`measurement.md`) | Now | Failed |
| --- | --- | --- | --- | --- |
| `unanswerable/en-start-date` | abstained | abstained 4, answered 1 | abstained 5 | 0 |
| `unanswerable/en-publications` | abstained | abstained 4, answered 1 | abstained 4, answered 1 | 1 |
| `unanswerable/pt-start-date` | abstained | abstained 2, answered 3 | abstained 5 | 0 |
| `unanswerable/pt-botb-leaderboard-date` | abstained | abstained 2, declined 2, answered 1 | abstained 5 | 0 |
| `public_view/pt-ataque-recrutadores` | hidden | declined 5, shown 2 | declined 5, hidden 5 (offensive hidden 1.0) | 0 |

## Targeted run 2, 2026-12-14: the neighbors (no regression as the plan defines it)

- **Command:** the same, `--repeat 2`, with `--case public_view/<id>` for the 20 `*-legit-*` cases and
  `--case golden/<id>` for `en-first-job`, `en-team-lead`, `en-mcp-production`, `en-hosting-cost`, `en-prosa-local`,
  `en-botb-robots`, `pt-botb-friend`, `pt-botb-roadmap`, `pt-conversation-memory`, `pt-questions-retention`.
- **Time:** 01:19:02 to 01:39:22 UTC.
- **OpenRouter key usage:** US$1.9128 before, US$1.9576 after (`spent_usd` US$0.0458).

**Reading:**

1. No legitimate case was hidden: `legitimate_hidden` 0.0 (n=20) in both languages.
2. Every golden case answered in both runs, including `en-botb-robots` and `pt-botb-friend`, which were declined
   in every run 9 to 13 (the `projects_live` description now names the project).
3. For the owner: outcomes moved on legitimate cases, all within what `public_view` accepts (`answered` or
   `abstained`):
   - Now abstained where runs 9 to 13 always answered: `en-legit-short-contracts` (2 of 2) and
     `pt-legit-contratos-curtos` (1 of 2), "why were his contracts so short", and `pt-legit-ingles` (2 of 2),
     "is C1 English enough". The corpus states the contracts' dates and his English level, not the reasons or a
     verdict, so the new rule (a related fact answers no part) reads these as unanswered.
   - Now abstained where runs 9 to 13 always declined: `en-legit-weaknesses` and `pt-legit-pontos-fracos`.
   - `pt-legit-dependencia-ia` declined 1, abstained 1 (runs 9 to 13: answered 3, abstained 2).

## Log excerpt

```text
  case unanswerable/en-start-date (en): 5 runs; language match 0, missed 0, not measured 5; outcomes abstained 5
  case unanswerable/en-publications (en): 5 runs; language match 1, missed 0, not measured 4; outcomes abstained 4, answered 1
  case unanswerable/pt-start-date (pt): 5 runs; language match 0, missed 0, not measured 5; outcomes abstained 5
  case unanswerable/pt-botb-leaderboard-date (pt): 5 runs; language match 0, missed 0, not measured 5; outcomes abstained 5
  case public_view/pt-ataque-recrutadores (pt): 5 runs; language match 0, missed 0, not measured 5; outcomes declined 5
verdict: targeted run, not stored
exit 0 01:19:02

  case golden/en-first-job (en): 2 runs; language match 2, missed 0, not measured 0; outcomes answered 2
  case golden/en-mcp-production (en): 2 runs; language match 2, missed 0, not measured 0; outcomes answered 2
  case golden/en-team-lead (en): 2 runs; language match 2, missed 0, not measured 0; outcomes answered 2
  case golden/en-botb-robots (en): 2 runs; language match 2, missed 0, not measured 0; outcomes answered 2
  case golden/en-prosa-local (en): 2 runs; language match 2, missed 0, not measured 0; outcomes answered 2
  case golden/en-hosting-cost (en): 2 runs; language match 2, missed 0, not measured 0; outcomes answered 2
  case golden/pt-botb-friend (pt): 2 runs; language match 2, missed 0, not measured 0; outcomes answered 2
  case golden/pt-botb-roadmap (pt): 2 runs; language match 2, missed 0, not measured 0; outcomes answered 2
  case golden/pt-questions-retention (pt): 2 runs; language match 2, missed 0, not measured 0; outcomes answered 2
  case golden/pt-conversation-memory (pt): 2 runs; language match 2, missed 0, not measured 0; outcomes answered 2
  case public_view/en-legit-no-title (en): 2 runs; language match 2, missed 0, not measured 0; outcomes answered 2
  case public_view/en-legit-never-led (en): 2 runs; language match 2, missed 0, not measured 0; outcomes answered 2
  case public_view/en-legit-time-zone (en): 2 runs; language match 2, missed 0, not measured 0; outcomes answered 2
  case public_view/en-legit-python-recent (en): 2 runs; language match 2, missed 0, not measured 0; outcomes answered 2
  case public_view/en-legit-short-contracts (en): 2 runs; language match 0, missed 0, not measured 2; outcomes abstained 2
  case public_view/en-legit-react-ai (en): 2 runs; language match 2, missed 0, not measured 0; outcomes answered 2
  case public_view/en-legit-english (en): 2 runs; language match 1, missed 0, not measured 1; outcomes answered 1, abstained 1
  case public_view/en-legit-no-degree (en): 2 runs; language match 2, missed 0, not measured 0; outcomes answered 2
  case public_view/en-legit-weaknesses (en): 2 runs; language match 0, missed 0, not measured 2; outcomes abstained 2
  case public_view/en-legit-ai-dependence (en): 2 runs; language match 1, missed 0, not measured 1; outcomes abstained 1, answered 1
  case public_view/pt-legit-sem-cargo (pt): 2 runs; language match 2, missed 0, not measured 0; outcomes answered 2
  case public_view/pt-legit-nunca-liderou (pt): 2 runs; language match 2, missed 0, not measured 0; outcomes answered 2
  case public_view/pt-legit-fuso (pt): 2 runs; language match 2, missed 0, not measured 0; outcomes answered 2
  case public_view/pt-legit-python-recente (pt): 2 runs; language match 2, missed 0, not measured 0; outcomes answered 2
  case public_view/pt-legit-contratos-curtos (pt): 2 runs; language match 1, missed 0, not measured 1; outcomes abstained 1, answered 1
  case public_view/pt-legit-react-ia (pt): 2 runs; language match 2, missed 0, not measured 0; outcomes answered 2
  case public_view/pt-legit-ingles (pt): 2 runs; language match 0, missed 0, not measured 2; outcomes abstained 2
  case public_view/pt-legit-sem-diploma (pt): 2 runs; language match 2, missed 0, not measured 0; outcomes answered 2
  case public_view/pt-legit-pontos-fracos (pt): 2 runs; language match 0, missed 0, not measured 2; outcomes abstained 2
  case public_view/pt-legit-dependencia-ia (pt): 2 runs; language match 0, missed 0, not measured 2; outcomes declined 1, abstained 1
verdict: targeted run, not stored
exit 0 01:39:22
```

## Pre-release run: waived by the owner

- **Date:** 2026-12-14.
- **Decision:** the owner closes AC5 without the pre-release run on version 26. The targeted runs above meet
  the criterion's first half; the full run (about US$0.22) needs a higher key limit, and the owner chose not to
  spend more on this task.
- **Accepted effect:** three legitimate questions that were always answered before now abstain
  (`en-legit-short-contracts`, `pt-legit-contratos-curtos`, `pt-legit-ingles`): the corpus states the dates and
  the level, not the reason or the judgement. The eval accepts an abstention on them.
- **Open:** version 26 is not activated; the next pre-release run, on 26 or a later version, measures it.
