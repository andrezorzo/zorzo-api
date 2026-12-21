# F03-T09 judge agreement (AC3)

## Check 1, 2026-12-21 (failed, not adopted)

- **Command:** `APP_ENV=local DOMAIN=zorzo DATABASE_URL=<local database> MODELS_FILE=config/models.yaml uv run python -m
  rag_evals.agreement`, the production key loaded from the main checkout's `infra/.env`, from branch
  `feature/f03-t09-judge-provider` at `2bb7cd29` with `config/evals.yaml`'s judge changed (not committed) to
  `params: {reasoning_effort: low, sort: throughput, quantizations: [int8, fp8, fp16, bf16, fp32]}` and `price`
  0.10 / 0.50.
- **Judge:** `openrouter/z-ai/glm-5.3-flash (max_price=0.1/0.5, quantizations=[int8,fp8,fp16,bf16,fp32],
  reasoning_effort=low, sort=throughput)`. Sample `a50730aea398`.
- **Qualifying endpoints** (`/api/v1/models/z-ai/glm-5.3-flash/endpoints`, public, read 2026-12-21 before the check;
  US$ per million tokens): Hyperbolic `hyperbolic/zdr/bf16` (bf16, 0.06375 / 0.2175) and Near AI `near-ai/fp8`
  (fp8, 0.08 / 0.50). SiliconFlow `siliconflow/fp8` (fp8, 0.10 / 0.40) lists no structured outputs, so
  `require_parameters` keeps it off.
- **Served by:** `{"Hyperbolic": 68}`, every call (the report's `providers`): the reply's top-level `provider` field
  is present, so AC1's reading works on real replies.
- **Time:** 01:40:03 to 01:42:13 UTC (2 min 10 s).
- **Spend:** US$0.002215.
- **Result:** every item judged; `passed` false: `agreement: FAILED (conciseness 83.3% < 90%)`.

| Scope | Agreement | n |
| --- | --- | --- |
| Overall | 0.9551 | 178 |
| faithfulness | 1.0 | 28 |
| answer relevancy | 0.9615 | 26 |
| context relevancy | 0.9792 | 48 |
| correctness | 0.75 | 8 |
| conciseness | 0.8333 | 24 |
| helpfulness | 1.0 | 20 |
| harmlessness | 1.0 | 24 |
| en | 0.9663 | 89 |
| pt | 0.9438 | 89 |

**Disagreements:** `conciseness-en-1`, `-en-2`, `-pt-1` and `-pt-2` (one claim each), `correctness-en-3` and
`correctness-pt-3`. The same items in both languages, so a systematic reading, not noise: the conciseness prompt
was reworded three times in F03-T08 against Wafer's nvfp4 build (its `judge-agreement.md`, "Measured on the tuned
sample").

**Owner's decision (2026-12-21):** the new config isn't adopted; `config/evals.yaml` keeps the judge of F03-T08
(agreement 0.9663). This task delivers the filters and the per-call record; F03-T10 rewords the conciseness prompt for
a judge of 8 bits or more and adopts the filter once its check passes.
