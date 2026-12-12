# F02-T44 judge agreement (AC1)

## Check 1, 2026-12-11 (passed)

- **Command:** `APP_ENV=local DOMAIN=zorzo DATABASE_URL=<unused> MODELS_FILE=config/models.yaml
  EVALS_FILE=<config/evals.yaml with the judge below> python -m rag_evals.agreement`, from `main` at `fd9ce63`
  (F02-T43 merged), with the production keys. The eval config differed from `main`'s only in its `judge`, whose
  values are the ones this task ships, `agreement` aside (it is this check's result).
- **Judge:** OpenRouter `z-ai/glm-5.3-flash` (paid, structured outputs), `params: {reasoning_effort: low}`,
  `max_tokens` 1000, price ceiling US$0.0375 / 0.125 per Mtok (OpenRouter's `max_price`: Relace fp4 at
  0.0356 / 0.0784 and Fireworks at 0.0375 / 0.125 on 2026-12-11). Recorded as `openrouter/z-ai/glm-5.3-flash
  (reasoning_effort=low)`.
- **Sample:** `domains/zorzo/src/domain_zorzo/evals/judge_sample.yaml`, version `296e2410c90b`, 32 items and 110
  labels, as in F02-T15's check.
- **Time:** 22:09:22 to 22:10:09 local time on 2026-12-11 (01:09:22 to 01:10:09 UTC on 2026-12-12, 47 s).
- **OpenRouter key usage:** US$0.773107 before, US$0.773580 after (US$0.00047); the command reported
  US$0.001709 spent (reserved at the ceiling price; budget `EVAL_RUN_BUDGET_USD`, US$0.50).
- **Result:** every item judged (no call failed, no reply invalid); `passed` true.

| Scope | Agreement | n |
| --- | --- | --- |
| Overall | 0.973 | 110 |
| faithfulness | 1.0 | 28 |
| answer relevancy | 0.962 | 26 |
| context relevancy | 1.0 | 48 |
| correctness | 0.75 | 8 |
| en | 0.982 | 55 |
| pt | 0.964 | 55 |

The overall agreement, 0.9727, is above `JUDGE_AGREEMENT_MIN` (0.90), so the judge's `agreement` in
`config/evals.yaml` is set to 0.9727 and the change of judge can pass activation (LLD "6.1 Corpus version").
F02-T15's Mistral Small 24B scored 0.936 on the same sample (faithfulness 0.929, pt 0.927).

**Disagreements (3 labels):** `answer_relevancy-pt-2` (one claim), `correctness-en-3` and `correctness-pt-3`.
The two correctness misses are two of Mistral's three on the same sample (en-3 leaves out the business-hours
overlap, pt-3 adds the team size); correctness is reported, not gated (F03-T04), and n is 8.

## Earlier checks of the same day, not adopted

Run while choosing the judge, with reasoning on by default (no params, which the judge couldn't take before
F02-T43) and `max_tokens` 2000; each left items unanswered, which fails the check:

| Judge | Agreement (judged labels) | Items unanswered | Reported spend |
| --- | --- | --- | --- |
| `nvidia/nemotron-3.5-lightning` | 0.933 (n=60) | 10 | US$0.007733 |
| `deepseek/deepseek-v4.1-flash-1017` | 0.900 (n=100) | 2 | US$0.007711 |
| `z-ai/glm-5.3-flash` | 0.972 (n=107) | 1 | US$0.006024 |

Key usage: US$0.7515 before the first two and US$0.7658 after them (US$0.0143 together), US$0.7701 after the
third (about US$0.0043).
