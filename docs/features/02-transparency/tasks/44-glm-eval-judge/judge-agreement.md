# F02-T44 judge agreement (AC1)

## Check 2, 2026-12-11 (passed, adopted)

- **Command:** `APP_ENV=local DOMAIN=zorzo DATABASE_URL=<unused> MODELS_FILE=config/models.yaml python -m
  rag_evals.agreement`, from branch `feature/f02-t44-glm-judge` at `ecbfc83` plus the judge below (the config
  this task ships, `agreement` aside), with the production keys.
- **Judge:** OpenRouter `z-ai/glm-5.3-flash` (paid, structured outputs), `params: {reasoning_effort: low, sort:
  throughput}`, `max_tokens` 2000, price US$0.0375 / 0.125 per Mtok. With `sort`, the price goes to OpenRouter as
  `max_price` with `require_parameters` (`rag_core/adapters/litellm_models.py`, `_params`), so only providers at
  or under it that take every field of the call serve the judge: Relace (fp4, 0.0356 / 0.0784) and Fireworks
  (0.0375 / 0.125) on 2026-12-11. The ceiling admits any provider listed under it, later ones too, and doesn't pin
  these two; `throughput` sends most calls to the fastest, and the spend (US$0.00065) is near Fireworks' price, so
  most of this check was likely Fireworks. Which provider served each call isn't recorded. Recorded as `openrouter/z-ai/glm-5.3-flash (reasoning_effort=low,
  sort=throughput)`.
- **Sample:** `domains/zorzo/src/domain_zorzo/evals/judge_sample.yaml`, version `296e2410c90b`, 32 items and 110
  labels, as in F02-T15's check.
- **Time:** 22:21:46 to 22:24:08 local time on 2026-12-11 (01:21:46 to 01:24:08 UTC on 2026-12-12, 2 min 22 s).
- **OpenRouter key usage:** US$0.774816 before, US$0.775469 after (US$0.00065); the command reported
  US$0.000699 spent (budget `EVAL_RUN_BUDGET_USD`, US$0.50).
- **Result:** every item judged (no call failed, no reply invalid); `passed` true.

| Scope | Agreement | n |
| --- | --- | --- |
| Overall | 0.955 | 110 |
| faithfulness | 1.0 | 28 |
| answer relevancy | 1.0 | 26 |
| context relevancy | 0.917 | 48 |
| correctness | 0.875 | 8 |
| en | 0.927 | 55 |
| pt | 0.982 | 55 |

The overall agreement, 0.9545, is above `JUDGE_AGREEMENT_MIN` (0.90), so the judge's `agreement` in
`config/evals.yaml` is set to 0.9545 and the change of judge can pass activation (LLD "6.1 Corpus version").
F02-T15's Mistral Small 24B scored 0.936 on the same sample (faithfulness 0.929, pt 0.927).

**Disagreements (5 labels):** `context_relevancy-en-1` (two passages), `context_relevancy-en-2` and
`context_relevancy-pt-2` (one passage each), and `correctness-en-3`, one of Mistral's three correctness misses
(it leaves out the business-hours overlap). Context relevancy and correctness are reported, not gated (F03-T04).
Faithfulness, the gated judgment, matched every label.

**Why a second check (plan decisions changed, owner's decision, 2026-12-11).** The plan set no `sort` and
`max_tokens` 1000, on the belief that the price alone is OpenRouter's `max_price`. The code review found that the
adapter sends `max_price` only with `sort`, so check 1 ran with OpenRouter's default routing over all of GLM's
providers, which ones answered unknown, and its 0.973 describes no fixed set of providers. The owner chose
`sort: throughput`, so the ceiling holds, and `max_tokens` 2000, since the sample's prompts are shorter than a
real run's and a cut reply fails the run; then this check. The plan stays frozen as the record of what was
approved.

## Check 1, 2026-12-11 (passed, not adopted)

- **Command:** `APP_ENV=local DOMAIN=zorzo DATABASE_URL=<unused> MODELS_FILE=config/models.yaml
  EVALS_FILE=<config/evals.yaml with the judge below> python -m rag_evals.agreement`, from `main` at `fd9ce63`
  (F02-T43 merged), with the production keys. The eval config differed from `main`'s only in its `judge`.
- **Judge:** OpenRouter `z-ai/glm-5.3-flash` (paid, structured outputs), `params: {reasoning_effort: low}`,
  `max_tokens` 1000, price US$0.0375 / 0.125 per Mtok, no `sort`: no `max_price` was sent, so OpenRouter's
  default routing chose among all of GLM's providers (which ones answered is unknown). Recorded as
  `openrouter/z-ai/glm-5.3-flash (reasoning_effort=low)`.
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

The overall agreement, 0.9727, is above `JUDGE_AGREEMENT_MIN` (0.90), but the check doesn't describe the judge
this task ships (check 2).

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
