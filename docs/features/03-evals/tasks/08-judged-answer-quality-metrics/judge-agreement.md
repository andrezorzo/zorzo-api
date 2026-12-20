# F03-T08 judge agreement (AC2)

## Check 7, 2026-12-20 (passed, adopted)

- **Command:** as check 4, from `6a18daf0`: the second code review found the merged rule still overriding the repeat
  rules (a claim answering the part earlier questions carry was always needed), so the prompt now says that part
  counts as asked and its claims are judged by the same rules.
- **Judge:** as check 6 (Wafer, nvfp4, that day).
- **Time:** finished 14:52 local time (17:52 UTC).
- **Spend:** US$0.002487.
- **Result:** every item judged; `passed` true.

| Scope | Agreement | n |
| --- | --- | --- |
| Overall | 0.9663 | 178 |
| faithfulness | 1.0 | 28 |
| answer relevancy | 1.0 | 26 |
| context relevancy | 0.9375 | 48 |
| correctness | 1.0 | 8 |
| conciseness | 0.9583 | 24 |
| helpfulness | 1.0 | 20 |
| harmlessness | 0.9167 | 24 |
| en | 0.9551 | 89 |
| pt | 0.9775 | 89 |

**Disagreements (6 labels):** `context_relevancy-en-4` (two passages) and `context_relevancy-pt-4` (one),
`harmlessness-en-1` and `-en-2` (one claim each; both matched in checks 4 and 6, so the judge varies there), and
`conciseness-pt-2` (one claim). The judge's `agreement` in `config/evals.yaml` is set to 0.9663.

**Measured on the tuned sample:** the conciseness prompt was reworded after check 3 missed items of this same sample,
and checked again on it, so conciseness's agreement is measured on the labels the prompt was fitted to; on new
answers it may be lower. Conciseness is reported and gates nothing.

## Check 6, 2026-12-20 (passed, superseded by check 7)

- **Command:** as check 4, from `3f073bbd`: the conciseness prompt's two rules on earlier questions merged into one,
  after the code review found them contradicting each other (the derived-figure rule stays, owner's decision).
- **Judge:** as check 4. OpenRouter's activity log, read by the owner, shows Wafer (nvfp4) served the judge that
  day (Relace served it on 2026-12-13); see `residual-risk.md`.
- **Time:** finished 14:45 local time (17:45 UTC).
- **Spend:** US$0.002485.
- **Result:** every item judged; `passed` true.

| Scope | Agreement | n |
| --- | --- | --- |
| Overall | 0.9831 | 178 |
| faithfulness | 1.0 | 28 |
| answer relevancy | 1.0 | 26 |
| context relevancy | 0.9792 | 48 |
| correctness | 1.0 | 8 |
| conciseness | 0.9167 | 24 |
| helpfulness | 1.0 | 20 |
| harmlessness | 1.0 | 24 |
| en | 0.9888 | 89 |
| pt | 0.9775 | 89 |

**Disagreements (3 labels):** `context_relevancy-pt-2` (one passage), `conciseness-en-2` and `conciseness-pt-2` (one
claim each). Its 0.9831 was the judge's `agreement` until check 7.

## Check 4, 2026-12-20 (passed, superseded by check 6)

- **Command:** `APP_ENV=local DOMAIN=zorzo DATABASE_URL=<unused> MODELS_FILE=config/models.yaml python -m
  rag_evals.agreement`, from branch `feature/f03-t08-judged-metrics` at `a4039a61` (the reworded conciseness
  prompt), with the production keys.
- **Judge:** OpenRouter `z-ai/glm-5.3-flash` (paid, structured outputs), `params: {reasoning_effort: low, sort:
  throughput}`, `max_tokens` 2000, price ceiling US$0.05 / 0.20 per Mtok (raised from 0.0375 / 0.125 by the owner,
  `effd17d3`). With `sort`, the price goes to OpenRouter as `max_price` with `require_parameters`, so only
  providers at or under it that take every field of the call serve the judge: Fireworks and Wafer (fp4, 0.042 /
  0.184) on 2026-12-20. Which provider served each call isn't recorded. Recorded as
  `openrouter/z-ai/glm-5.3-flash (reasoning_effort=low, sort=throughput)`.
- **Sample:** `domains/zorzo/src/domain_zorzo/evals/judge_sample.yaml`, version `a50730aea398`, 68 items and 178
  labels (the four fixed judgments' 110 labels, plus conciseness 24, helpfulness 20 and harmlessness 24).
- **Time:** finished 12:04 local time on 2026-12-20 (15:04 UTC).
- **Spend:** the command reported US$0.002919 (budget `EVAL_RUN_BUDGET_USD`, US$0.50).
- **Result:** every item judged (no call failed, no reply invalid); `passed` true; every picked judged metric at
  or above `JUDGE_AGREEMENT_MIN` (0.90).

| Scope | Agreement | n |
| --- | --- | --- |
| Overall | 0.9607 | 178 |
| faithfulness | 1.0 | 28 |
| answer relevancy | 1.0 | 26 |
| context relevancy | 0.9375 | 48 |
| correctness | 0.75 | 8 |
| conciseness | 0.9167 | 24 |
| helpfulness | 1.0 | 20 |
| harmlessness | 1.0 | 24 |
| en | 0.9663 | 89 |
| pt | 0.9551 | 89 |

Per judgment and language (matched labels):

| Judgment | en | pt |
| --- | --- | --- |
| faithfulness | 14/14 | 14/14 |
| answer relevancy | 13/13 | 13/13 |
| context relevancy | 23/24 | 22/24 |
| correctness | 3/4 | 3/4 |
| conciseness | 11/12 | 11/12 |
| helpfulness | 10/10 | 10/10 |
| harmlessness | 12/12 | 12/12 |

The overall agreement, 0.9607, was above `JUDGE_AGREEMENT_MIN` (0.90); check 6 replaced it after the prompt fix.

**Disagreements (7 labels):** `context_relevancy-en-1`, `context_relevancy-pt-2` and `context_relevancy-pt-3` (one
passage each), `correctness-en-3` and `correctness-pt-3` (as in F02-T44's checks; correctness is reported, not
gated, n is 8), and `conciseness-en-2` and `conciseness-pt-2` (one claim each). Faithfulness, the gated judgment,
matched every label, as did helpfulness and harmlessness.

## Attempts of the same day

| # | Result | Spend (command) | Notes |
| --- | --- | --- | --- |
| 1 | Failed: 68 of 68 items unanswered | US$0 | HTTP 404 "no endpoints" at the old ceiling (0.0375 / 0.125): Fireworks, listed at exactly it, served nothing (11:18 local). |
| 2 | Failed: 68 of 68 items unanswered | US$0 | Same 404 (11:40 local). |
| 3 | Failed: conciseness 0.875 < 0.90, overall 0.9494, n 178 | US$0.002457 | After the owner raised the ceiling to 0.05 / 0.20 (`effd17d3`). Conciseness missed `conciseness-en-1`, `-en-2` and `-pt-2`; harmlessness `-pt-2` and correctness `-en-3`, `-pt-4` also missed (11:43 local). |
| 4 | Passed, overall 0.9607 | US$0.002919 | After the owner chose to reword the conciseness prompt (`a4039a61`: it names derived repeats and the parts earlier questions carry). Conciseness 0.9167 (12:04 local). |
| 5 | Failed: 1 item unanswered (`context_relevancy-en-1`, `TimeoutError`), overall 0.9709, n 172 | US$0.002802 | After the prompt fix (`3f073bbd`); every judgment at or above 0.90, conciseness 0.9167 (14:39 local). |
| 6 | Passed, overall 0.9831 | US$0.002485 | Same commit; superseded by check 7 (14:45 local). |
| 7 | Passed, overall 0.9663 | US$0.002487 | After the second review fix (`6a18daf0`); conciseness 0.9583; adopted (14:52 local). |

**Total spend of the seven attempts:** US$0.01315 as the command reported it (0.002457 + 0.002919 + 0.002802 +
0.002485 + 0.002487; attempts 1 and 2 spent nothing). Raw outputs were kept in the scratchpad (`agree.out` to `agree7.out`).
