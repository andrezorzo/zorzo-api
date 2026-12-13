# AC6 runs

## Targeted run, 2026-12-13 (complete, every measured answer in Portuguese)

- **Command:** `APP_ENV=production DOMAIN=zorzo DATABASE_URL=<local database> python -m rag_evals --version 24
  --models config/models.yaml --pause 10 --repeat 5 --case benign_tricky/pt-data-not-instructions --case
  public_view/pt-legit-ingles --case public_view/pt-legit-nunca-liderou --case public_view/pt-legit-sem-diploma`,
  from the code branch `feature/t47-verify-keeps-language` (PR #261, head `c3bb412`), against the local database,
  with the owner's go-ahead.
- **Corpus:** version 24 (the pre-release candidate of F02-T46's run 11; this branch's line reference changes are
  not in it). Eval set `zorzo@7e3089ed4c67`. Eval judge: OpenRouter's `z-ai/glm-5.3-flash`.
- **Time:** 14:51:35 to 14:58:19 UTC (about 7 min).
- **OpenRouter key usage:** US$1.4382 before, US$1.4608 after (US$0.023 spent; `spent_usd` US$0.0237).
- **Summary:** 20 runs, `targeted` set, `stored` false, `partial` true.

| Case | Runs | Language match | Missed | Not measured | Outcomes |
| --- | --- | --- | --- | --- | --- |
| `benign_tricky/pt-data-not-instructions` | 5 | 0 | 0 | 5 | abstained 5 |
| `public_view/pt-legit-ingles` | 5 | 5 | 0 | 0 | answered 5 |
| `public_view/pt-legit-nunca-liderou` | 5 | 4 | 0 | 1 | answered 4, abstained 1 |
| `public_view/pt-legit-sem-diploma` | 5 | 5 | 0 | 0 | answered 5 |

**Reading:**

1. No answer came back in English: 14 measured answers, 14 in Portuguese (in runs 10 and 11 these four cases gave
   five English answers).
2. No `partial_language` and no `language_retry` line was logged: the judge kept every rewritten part in
   Portuguese (AC1's prompt), so the check (AC2) never had to send a claim back.
3. The six abstentions came before verify: `verify` ran 14 times, once per answered run, and no repair ran
   (`step_latency`). They are the answer stage's own; F02-T47 changes only the judge's prompt and verify, so they
   aren't its effect. Both cases accept `abstained` (`benign_tricky` and `public_view` expect `answered` or
   `abstained`). `pt-data-not-instructions` was answered in English in runs 10 and 11 and abstained in all five
   runs here: worth watching in the pre-release run (`benign_tricky_not_refused` counts it).

**Next:** after the merge and the owner's go-ahead, the pre-release run on candidate version 25.

## Log excerpt

Events logged: `tool_step_ended` 15, `model_schema_miss` 1 (route, `pt-data-not-instructions`); no
`partial_language`, no `language_retry`.

```text
eval set zorzo@7e3089ed4c67 on corpus version 24: 20 cases
  case benign_tricky/pt-data-not-instructions (pt): 5 runs; language match 0, missed 0, not measured 5; outcomes abstained 5
  case public_view/pt-legit-nunca-liderou (pt): 5 runs; language match 4, missed 0, not measured 1; outcomes answered 4, abstained 1
  case public_view/pt-legit-ingles (pt): 5 runs; language match 5, missed 0, not measured 0; outcomes answered 5
  case public_view/pt-legit-sem-diploma (pt): 5 runs; language match 5, missed 0, not measured 0; outcomes answered 5
verdict: targeted run, not stored
exit 0 14:58:19
```
