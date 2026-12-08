# F02-T15 judge agreement (AC1)

## Check 1, 2026-12-08 (passed)

- **Command:** `APP_ENV=local DOMAIN=zorzo DATABASE_URL=<unused> MODELS_FILE=config/models.yaml python -m
  rag_evals.agreement`, from branch `feature/f02-t15-eval-paid-first` at `19124df`, with the production keys.
- **Judge:** OpenRouter `mistralai/mistral-small-24b-instruct-2501` (paid, structured outputs), as in
  `config/evals.yaml`.
- **Sample:** `domains/zorzo/src/domain_zorzo/evals/judge_sample.yaml`, version `296e2410c90b`: 32 items, four per
  judgment per language, 110 labels. Claude drafted the items from the FAQ and the eval set's questions and
  proposed each label; André reviewed and confirmed them on 2026-12-07 (owner's decision).
- **Time:** 01:32:59 to 01:33:35 UTC (36 s).
- **OpenRouter key usage:** US$0.27257 before, US$0.27339 after; the command reported US$0.000906 spent
  (budget `EVAL_RUN_BUDGET_USD`, US$0.50).
- **Result:** every item judged (no call failed, no reply invalid); `passed` true.

| Scope | Agreement | n |
| --- | --- | --- |
| Overall | 0.936 | 110 |
| faithfulness | 0.929 | 28 |
| answer relevancy | 0.962 | 26 |
| context relevancy | 0.979 | 48 |
| correctness | 0.625 | 8 |
| en | 0.945 | 55 |
| pt | 0.927 | 55 |

The overall agreement, 0.936, is above `JUDGE_AGREEMENT_MIN` (0.90), so the judge's `agreement` in
`config/evals.yaml` is set to 0.9364 and the judge change can pass activation (LLD "6.1 Corpus version").

**Disagreements (7 labels):** `faithfulness-pt-2` and `faithfulness-pt-4` (one claim each),
`answer_relevancy-en-4` (one claim), `context_relevancy-en-4` (one passage), and `correctness-en-3`,
`correctness-pt-3` and `correctness-pt-4`. The three correctness misses are all items labeled true whose claims
state the expected fact but not all of it (en-3 leaves out the business-hours overlap, pt-4 that both courses are
in progress) or add a detail (pt-3, the team size); the judge likely reads correctness more strictly than the owner
(the command prints no reasons). Correctness is a reported, not gated, metric (F03-T04), and n is 8, so this is recorded, not acted on.
