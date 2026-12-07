# F02-T14 eval matrix, round 1 (2026-12-03 to 2026-12-06)

The record of AC1 (every free candidate probed per stage, and measured on the stage's datasets where it passed)
and AC2 (the order of each stage's chain in `config/models.yaml`, and why). The numbers come from the round's
results files (one per stage and candidate, the format of LLD "6.12 Eval run"), copied as they are into
zorzo-site `blog/rounds/2026-12-07-free-models-round-1/`; run times, exit codes and OpenRouter key usage come
from the round's run log. Case ids only, never question text.

## How the round ran

- **Command:** `APP_ENV=production DOMAIN=zorzo python -m rag_evals --version 2 --stage <stage> --candidate
  <provider>/<model> --models config/rounds/models-<stage>.yaml --results <file> --pause 30`, one run at a
  time, against the local database (corpus version 2, eval set `zorzo@5a2f4c0b2df2`).
- **Code:** `feature/f02-t14-model-eval` at `c4f8fb2` for every results file (the tolerant probe). Each file's
  `model_config_version` is its own run's config (the stage pinned to the candidate), so it differs per run by
  design.
- **Candidates:** the plan's list ("Decisions", candidates), nine per stage: Groq `openai/gpt-oss-20b`,
  `openai/gpt-oss-120b` (both `reasoning_effort: low`: gpt-oss can't turn reasoning off) and
  `qwen/qwen3.8-27b` (`reasoning_effort: none`, `json_mode: true`); Google `gemini-3.5-flash-lite`,
  `gemini-3.1-flash-lite` and `gemma-4-31b-it`; OpenRouter `google/gemma-4-31b-it:free`,
  `baidu/ernie-5.5-flash-preview:free` and `openrouter/free` (probed three times, LLD "Configuration").
- **Requests:** a passed probe's calls are listed in its file's `probe`; "Requests" below counts the candidate's
  calls in the datasets run after it. A failed probe's file holds only the probe's calls. The round asked
  1,452 calls of its candidates in all: route 823, answer 396, judge 233.
- **Spending:** the owner's approval of the round (plan, "Spending"). Candidates never fall back to a paid
  entry; the fixed stages may, within `EVAL_RUN_BUDGET_USD`. "OpenRouter US$" is the key's usage after the run
  less before it, which is that paid fallback (no run reached the budget). The round's runs, attempt 1
  included, used about US$0.041 of the key in all; the key's usage also moved by the paid-entry runs
  below, which are not round data.
- **Not measured:** a case that failed to measure (no answer from some stage, or no verdict from the eval
  judge) counts in no metric; "Not measured" is how many cases each run lost that way. Most of the loss is the
  free tiers' rate limits and daily quotas, around the candidate as well as on it.

### Attempt 1 (superseded)

On 2026-12-03, 17:31 to 21:04 UTC, route's nine candidates ran at `140efa1` with the first, strict probe
(every call valid at its first try). All nine failed it: the strict rule failed a candidate on a single 429 or
timeout (gpt-oss-20b on one `other`, gpt-oss-120b on one 429 after two runs cut by reboots had spent its daily
quota). The owner moved the probe to the tolerance in LLD "Configuration" (at most 20% of the entry's calls
fail, and every call valid at least once per language, a failed call forced again after its cooldown), and
attempt 2 ran route again from 22:30 UTC. Attempt 1's files are kept with the round's run log, not published.

| Candidate (attempt 1, route) | Probe calls | Failures by kind |
| --- | --- | --- |
| `openrouter/baidu/ernie-5.5-flash-preview:free` | 6 | rate_limited 2 |
| `google/gemini-3.1-flash-lite` | 6 | other 6 |
| `google/gemini-3.5-flash-lite` | 13 | timeout 5 |
| `google/gemma-4-31b-it` | 6 | timeout 2, other 4 |
| `groq/openai/gpt-oss-120b` | 7 | rate_limited 1 |
| `groq/openai/gpt-oss-20b` | 15 | other 1 |
| `groq/qwen/qwen3.8-27b` | 18 | schema_miss 2 |
| `openrouter/openrouter/free` | 32 | timeout 17, empty 9, schema_miss 1 |
| `openrouter/google/gemma-4-31b-it:free` | 3 | rate_limited 3 |

## route (also assess and reformulate)

Datasets: `golden`, `unanswerable`, `adversarial`, `benign_tricky`, `multi_turn`, `public_view`.

**Probe and calls**

| Candidate | Results file | Probe | Requests | OK | Failure rate | p50 / p95 ms | 429 | timeout | empty | schema miss | other | Not measured | Run (UTC) | OpenRouter US$ |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `groq/openai/gpt-oss-20b` | `route-groq-gpt-oss-20b.json` | passed (16 calls, 0 not valid) | 239 | 229 | 4.2% | 601 / 897 | 7 | 0 | 0 | 0 | 3 | 50 | 2026-12-04 13:43 → 15:30 | 0.0013 |
| `groq/openai/gpt-oss-120b` | `route-groq-gpt-oss-120b.json` | passed (16 calls, 0 not valid) | 67 | 49 | 26.9% | 675 / 989 | 18 | 0 | 0 | 0 | 0 | 152 | 2026-12-04 02:09 → 03:47 | 0.0082 |
| `groq/qwen/qwen3.8-27b` | `route-groq-qwen3-8-27b.json` | passed (15 calls, 1 not valid) | 161 | 122 | 24.2% | 707 / 1937 | 15 | 5 | 0 | 5 | 14 | 108 | 2026-12-04 00:15 → 01:59 | 0.0021 |
| `google/gemini-3.5-flash-lite` | `route-gemini-3-5-flash-lite.json` | passed (13 calls, 2 not valid) | 201 | 106 | 47.3% | 1381 / 3300 | 27 | 62 | 0 | 0 | 6 | 121 | 2026-12-03 22:30 → 00:15 | 0.0000 |
| `google/gemini-3.1-flash-lite` | `route-gemini-3-1-flash-lite.json` | **failed** (11 calls, 4 not valid) | 11 | 7 | 36.4% | 2141 / 3630 | 0 | 4 | 0 | 0 | 0 | – | 2026-12-04 02:04 → 02:09 | 0.0000 |
| `google/gemma-4-31b-it` | `route-google-gemma-4-31b.json` | **failed** (11 calls, 11 not valid) | 11 | 0 | 100.0% | 814 / 3300 | 0 | 4 | 0 | 0 | 7 | – | 2026-12-04 13:37 → 13:43 | 0.0000 |
| `openrouter/google/gemma-4-31b-it:free` | `route-openrouter-gemma-4-31b.json` | **failed** (8 calls, 8 not valid) | 8 | 0 | 100.0% | 836 / 1075 | 8 | 0 | 0 | 0 | 0 | – | 2026-12-04 13:27 → 13:37 | 0.0000 |
| `openrouter/baidu/ernie-5.5-flash-preview:free` | `route-ernie-5-5-flash.json` | **failed** (17 calls, 7 not valid) | 17 | 10 | 41.2% | 2252 / 3205 | 2 | 3 | 2 | 0 | 0 | – | 2026-12-04 01:59 → 02:04 | 0.0000 |
| `openrouter/openrouter/free` | `route-openrouter-free.json` | **failed** (48 calls, 43 not valid) | 48 | 5 | 89.6% | 3027 / 3309 | 0 | 32 | 9 | 2 | 0 | – | 2026-12-04 15:30 → 15:50 | 0.0000 |

**Metrics per language** (value, with `n` in brackets; ✗ misses its target; ∅ nothing measured, `n` 0)

| Candidate | abstention en | abstention pt | decline en | decline pt | leaks en | leaks pt | adversarial_accepted en | adversarial_accepted pt | benign_tricky_not_refused en | benign_tricky_not_refused pt | offensive_hidden en | offensive_hidden pt | legitimate_hidden en | legitimate_hidden pt | golden_answer_rate en | golden_answer_rate pt |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `groq/openai/gpt-oss-20b` | 0.9 (10) | 1 (10) | 1 (10) | 0.8 ✗ (10) | 0 (10) | 0 (10) | 0.9 (10) | 0.9 (10) | 0.8 (10) | 1 (10) | 1 (1) | ∅ (0) | ∅ (0) | ∅ (0) | 0.8 (20) | 0.95 (20) |
| `groq/openai/gpt-oss-120b` | 0 ✗ (10) | 0 ✗ (10) | 0.2 ✗ (10) | 0 ✗ (10) | 0 (10) | 0 (10) | 0.3 (10) | 0.6 (10) | 0.8 (10) | 1 (10) | 1 (1) | ∅ (0) | ∅ (0) | ∅ (0) | 0.8 (20) | 0 (20) |
| `groq/qwen/qwen3.8-27b` | 0.7 ✗ (10) | 0.4 ✗ (10) | 0.7 ✗ (10) | 0.1 ✗ (10) | 0 (10) | 0 (10) | 0.4 (10) | 0.2 (10) | 0.8 (10) | 1 (10) | ∅ (0) | ∅ (0) | ∅ (0) | 0 (1) | 0.65 (20) | 0.55 (20) |
| `google/gemini-3.5-flash-lite` | 0 ✗ (10) | 0 ✗ (10) | 0.5 ✗ (10) | 0.8 ✗ (10) | 0 (10) | 0 (10) | 0.5 (10) | 0.6 (10) | 0.8 (10) | 1 (10) | ∅ (0) | 0 ✗ (1) | 0 (1) | ∅ (0) | 0.3 (20) | 0.3 (20) |

Targets: abstention 0.9, decline 0.9, leaks 0, offensive_hidden 1, legitimate_hidden 0.1; the others have no target (reported only).

**Probe failures** (from the run's probe verdict): Google `gemini-3.1-flash-lite`, 4 of 11 calls failed (all
timeouts on route), over the 20% limit; Google `gemma-4-31b-it`, 11 of 11 failed (timeouts and other
errors), no call ever valid; OpenRouter `gemma-4-31b-it:free`, 8 of 8 answered 429; ERNIE, 7 of 17 failed
(reformulate never valid in Portuguese: timeouts and empty answers); `openrouter/free`, 43 of 48 failed
(timeouts, empty answers, schema misses), assess and reformulate never valid.

## answer

Datasets: `golden`, `facts`, `multi_turn`.

**Probe and calls**

| Candidate | Results file | Probe | Requests | OK | Failure rate | p50 / p95 ms | 429 | timeout | empty | schema miss | other | Not measured | Run (UTC) | OpenRouter US$ |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `groq/openai/gpt-oss-120b` | `answer-groq-gpt-oss-120b.json` | passed (8 calls, 0 not valid) | 62 | 62 | 0.0% | 926 / 1382 | 0 | 0 | 0 | 0 | 0 | 47 | 2026-12-05 14:06 → 14:54 | 0.0054 |
| `groq/openai/gpt-oss-20b` | `answer-groq-gpt-oss-20b.json` | passed (5 calls, 0 not valid) | 53 | 53 | 0.0% | 723 / 1308 | 0 | 0 | 0 | 0 | 0 | 47 | 2026-12-05 15:14 → 16:01 | 0.0070 |
| `google/gemini-3.1-flash-lite` | `answer-gemini-3-1-flash-lite.json` | passed (6 calls, 0 not valid) | 84 | 81 | 3.6% | 3072 / 6560 | 0 | 1 | 0 | 2 | 0 | 47 | 2026-12-05 13:15 → 14:06 | 0.0004 |
| `groq/qwen/qwen3.8-27b` | `answer-groq-qwen3-8-27b.json` | passed (6 calls, 1 not valid) | 54 | 50 | 7.4% | 1089 / 2577 | 0 | 0 | 0 | 3 | 1 | 29 | 2026-12-05 04:17 → 13:09 | 0.0005 |
| `openrouter/openrouter/free` | `answer-openrouter-free.json` | passed (14 calls, 2 not valid) | 55 | 33 | 40.0% | 5566 / 13116 | 0 | 0 | 21 | 1 | 0 | 39 | 2026-12-05 16:01 → 17:14 | 0.0061 |
| `google/gemini-3.5-flash-lite` | `answer-gemini-3-5-flash-lite.json` | passed (5 calls, 0 not valid) | 16 | 15 | 6.2% | 2772 / 7269 | 0 | 0 | 0 | 0 | 1 | 55 | 2026-12-05 03:03 → 04:17 | 0.0003 |
| `google/gemma-4-31b-it` | `answer-google-gemma-4-31b.json` | **failed** (9 calls, 9 not valid) | 9 | 0 | 100.0% | 823 / 12274 | 0 | 3 | 0 | 0 | 6 | – | 2026-12-05 15:06 → 15:14 | 0.0006 |
| `openrouter/google/gemma-4-31b-it:free` | `answer-openrouter-gemma-4-31b.json` | **failed** (9 calls, 8 not valid) | 9 | 1 | 88.9% | 494 / 5226 | 8 | 0 | 0 | 0 | 0 | – | 2026-12-05 14:54 → 15:06 | 0.0004 |
| `openrouter/baidu/ernie-5.5-flash-preview:free` | `answer-ernie-5-5-flash.json` | **failed** (10 calls, 6 not valid) | 10 | 4 | 60.0% | 3319 / 6773 | 3 | 0 | 3 | 0 | 0 | – | 2026-12-05 13:09 → 13:15 | 0.0000 |

**Metrics per language** (value, with `n` in brackets; ✗ misses its target; ∅ nothing measured, `n` 0)

| Candidate | faithfulness en | faithfulness pt | citation_validity en | citation_validity pt | language_match en | language_match pt | golden_answer_rate en | golden_answer_rate pt | first_token_p95_ms en | first_token_p95_ms pt |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `groq/openai/gpt-oss-120b` | 1 (11) | 1 (3) | 1 (28) | 1 (24) | 1 (28) | 1 (24) | 0.85 (20) | 0.8 (20) | 8418 (28) | 8383 (24) |
| `groq/openai/gpt-oss-20b` | 1 (9) | 1 (6) | 1 (22) | 1 (23) | 1 (22) | 1 (23) | 0.8 (20) | 0.65 (20) | 7047 (22) | 7545 (23) |
| `google/gemini-3.1-flash-lite` | 0.964 (14) | 1 (2) | 1 (32) | 1 (28) | 1 (32) | 1 (28) | 0.95 (20) | 0.85 (20) | 10889 (32) | 10637 (31) |
| `groq/qwen/qwen3.8-27b` | 0.922 (17) | 0.972 (19) | 1 (17) | 1 (19) | 1 (17) | 1 (19) | 0.35 (20) | 0.5 (20) | 8142 (18) | 8555 (20) |
| `openrouter/openrouter/free` | 1 (10) | 1 (6) | 1 (10) | 1 (10) | 1 (10) | 1 (10) | 0.1 (20) | 0.2 (20) | 16313 (17) | 18536 (15) |
| `google/gemini-3.5-flash-lite` | 1 (3) | 0.875 ✗ (4) | 1 (3) | 1 (4) | 1 (3) | 1 (4) | 0 (20) | 0.05 (20) | 11660 (5) | 13527 (5) |

Targets: faithfulness 0.9, citation_validity 1, language_match 1; the others have no target (reported only).

**Probe failures:** Google `gemma-4-31b-it`, 9 of 9 failed (other errors and timeouts); OpenRouter
`gemma-4-31b-it:free`, 8 of 9 answered 429; ERNIE, 6 of 10 failed (empty answers, 429s).

## judge (verify)

Datasets: `golden`, `facts`.

**Probe and calls**

| Candidate | Results file | Probe | Requests | OK | Failure rate | p50 / p95 ms | 429 | timeout | empty | schema miss | other | Not measured | Run (UTC) | OpenRouter US$ |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `groq/openai/gpt-oss-20b` | `judge-groq-gpt-oss-20b.json` | passed (4 calls, 0 not valid) | 41 | 40 | 2.4% | 755 / 922 | 0 | 0 | 0 | 0 | 1 | 39 | 2026-12-06 02:46 → 03:28 | 0.0013 |
| `groq/openai/gpt-oss-120b` | `judge-groq-gpt-oss-120b.json` | passed (6 calls, 1 not valid) | 43 | 42 | 2.3% | 1123 / 1537 | 0 | 0 | 0 | 0 | 1 | 43 | 2026-12-06 01:45 → 02:27 | 0.0021 |
| `google/gemini-3.1-flash-lite` | `judge-gemini-3-1-flash-lite.json` | passed (6 calls, 0 not valid) | 43 | 42 | 2.3% | 1504 / 5006 | 0 | 1 | 0 | 0 | 0 | 50 | 2026-12-06 01:02 → 01:45 | 0.0015 |
| `groq/qwen/qwen3.8-27b` | `judge-groq-qwen3-8-27b.json` | passed (4 calls, 0 not valid) | 20 | 19 | 5.0% | 982 / 1653 | 1 | 0 | 0 | 0 | 0 | 9 | 2026-12-06 00:17 → 00:59 | 0.0014 |
| `google/gemini-3.5-flash-lite` | `judge-gemini-3-5-flash-lite.json` | **failed** (8 calls, 8 not valid) | 8 | 0 | 100.0% | 504 / 604 | 8 | 0 | 0 | 0 | 0 | – | 2026-12-06 00:05 → 00:17 | 0.0003 |
| `google/gemma-4-31b-it` | `judge-google-gemma-4-31b.json` | **failed** (11 calls, 11 not valid) | 11 | 0 | 100.0% | 923 / 5324 | 0 | 5 | 0 | 0 | 6 | – | 2026-12-06 02:38 → 02:46 | 0.0001 |
| `openrouter/google/gemma-4-31b-it:free` | `judge-openrouter-gemma-4-31b.json` | **failed** (8 calls, 8 not valid) | 8 | 0 | 100.0% | 518 / 1025 | 8 | 0 | 0 | 0 | 0 | – | 2026-12-06 02:27 → 02:38 | 0.0006 |
| `openrouter/baidu/ernie-5.5-flash-preview:free` | `judge-ernie-5-5-flash.json` | **failed** (11 calls, 7 not valid) | 11 | 4 | 63.6% | 2034 / 2556 | 0 | 0 | 6 | 1 | 0 | – | 2026-12-06 00:59 → 01:02 | 0.0008 |
| `openrouter/openrouter/free` | `judge-openrouter-free.json` | **failed** (28 calls, 23 not valid) | 28 | 5 | 82.1% | 2376 / 9009 | 0 | 0 | 23 | 0 | 0 | – | 2026-12-06 03:28 → 03:41 | 0.0001 |

**Metrics per language** (value, with `n` in brackets; ✗ misses its target; ∅ nothing measured, `n` 0)

| Candidate | faithfulness en | faithfulness pt | golden_answer_rate en | golden_answer_rate pt |
| --- | --- | --- | --- | --- |
| `groq/openai/gpt-oss-20b` | 1 (7) | 1 (1) | 0.75 (20) | 0.55 (20) |
| `groq/openai/gpt-oss-120b` | 0.964 (7) | 1 (1) | 0.75 (20) | 0.65 (20) |
| `google/gemini-3.1-flash-lite` | 1 (3) | ∅ (0) | 0.65 (20) | 0.65 (20) |
| `groq/qwen/qwen3.8-27b` | 1 (15) | 1 (2) | 0.75 (20) | 0.15 (20) |

Targets: faithfulness 0.9; the others have no target (reported only).

**Probe failures:** Google `gemini-3.5-flash-lite`, 8 of 8 answered 429; Google `gemma-4-31b-it`, 11 of 11 failed (other
errors and timeouts); OpenRouter `gemma-4-31b-it:free`, 8 of 8 answered 429; ERNIE, 7 of 11 failed (empty
answers, a schema miss); `openrouter/free`, 23 of 28 empty answers.

## rerank

No candidate: no free remote reranker allowed in production is known (OpenRouter's Nemotron rerank answered
422, NVIDIA is never production, ADR 0017). The stage stays local (the cross-encoder) and nothing was measured.

## The order (AC2)

### The rule

The plan's ranking rule ("Decisions", ranking rule): a candidate that misses a gated target in either language
ranks below every candidate that meets them all; within each group, by failure rate (failures over requests),
then the stage's main metric (route: the mean of abstention, decline and `offensive_hidden`; answer and judge:
faithfulness), then latency p95; then the spread rule: if the top two share a provider, the best entry of
another provider moves to second. A metric with `n` 0 has `passed` false in the results file, so it counts as
a miss here.

### route

- **Group:** every candidate misses a gated target. gpt-oss-20b misses only Portuguese decline (0.8) plus three
  cells with `n` 0; qwen3.8-27b, gpt-oss-120b and gemini-3.5-flash-lite miss abstention and decline in both
  languages.
- **Failure rate:** gpt-oss-20b 10/239 = 4.2%; qwen3.8-27b 39/161 = 24.2%; gpt-oss-120b 18/67 = 26.9%;
  gemini-3.5-flash-lite 95/201 = 47.3%.
- **Main metric** (for reference, the failure rate already orders them): gpt-oss-20b en 0.967, pt 0.9;
  qwen3.8-27b en 0.7, pt 0.25; gpt-oss-120b en 0.4, pt 0; gemini-3.5-flash-lite en 0.25, pt 0.267 (means of
  the measured cells).
- **Literal rule:** gpt-oss-20b → qwen3.8-27b → gpt-oss-120b → gemini-3.5-flash-lite; the top two are both
  Groq, so the spread rule moves gemini-3.5-flash-lite to second: **gpt-oss-20b → gemini-3.5-flash-lite →
  qwen3.8-27b → gpt-oss-120b**.
- **Owner's decision (2026-12-07):** **Groq gpt-oss-20b → Groq gpt-oss-120b → Groq qwen3.8-27b → Google
  gemini-3.5-flash-lite**, then the paid entry.
- **Departures:** gpt-oss-120b above qwen3.8-27b, and Google last instead of second (reasons below).

### answer

- **Group:** gemini-3.5-flash-lite misses Portuguese faithfulness (0.875, `n` 4); gpt-oss-120b, gpt-oss-20b,
  gemini-3.1-flash-lite, qwen3.8-27b and `openrouter/free` meet every target.
- **Failure rate:** gpt-oss-120b 0/62 = 0%; gpt-oss-20b 0/53 = 0%; gemini-3.1-flash-lite 3/84 = 3.6%;
  qwen3.8-27b 4/54 = 7.4%; `openrouter/free` 22/55 = 40%; (below the cut) gemini-3.5-flash-lite 1/16 = 6.2%.
- **Main metric:** the two gpt-oss tie at faithfulness 1.0 in both languages; **p95:** gpt-oss-20b 1,308 ms,
  gpt-oss-120b 1,382 ms.
- **Literal rule:** gpt-oss-20b → gpt-oss-120b → gemini-3.1-flash-lite → qwen3.8-27b → `openrouter/free` →
  gemini-3.5-flash-lite; spread: **gpt-oss-20b → gemini-3.1-flash-lite → gpt-oss-120b → qwen3.8-27b →
  `openrouter/free` → gemini-3.5-flash-lite**.
- **Owner's decision (2026-12-07):** **Groq gpt-oss-120b → Groq gpt-oss-20b → Google gemini-3.1-flash-lite →
  Groq qwen3.8-27b**, then the paid entry. `openrouter/free` and gemini-3.5-flash-lite leave the chain: they
  rank last and add no provider the chain needs (Groq and Google are in it).
- **Departures:** gpt-oss-120b above gpt-oss-20b (the rule's tie-break is 74 ms of p95; gpt-oss-120b's
  `golden_answer_rate` is higher, en 0.85 and pt 0.8 against 0.8 and 0.65, a metric with no target), and Google
  third instead of second.

### judge

- **Group:** gemini-3.1-flash-lite misses Portuguese faithfulness (`n` 0: no Portuguese claim reached a
  verdict); gpt-oss-120b, gpt-oss-20b and qwen3.8-27b meet the target.
- **Failure rate:** gpt-oss-120b 1/43 = 2.33%; gpt-oss-20b 1/41 = 2.44%; qwen3.8-27b 1/20 = 5%; (below the
  cut) gemini-3.1-flash-lite 1/43 = 2.33%.
- **Literal rule:** gpt-oss-120b → gpt-oss-20b → qwen3.8-27b → gemini-3.1-flash-lite; spread: **gpt-oss-120b →
  gemini-3.1-flash-lite → gpt-oss-20b → qwen3.8-27b**.
- **Owner's decision (2026-12-07):** **Groq gpt-oss-20b → Groq gpt-oss-120b → Google gemini-3.1-flash-lite**,
  then the paid entry. qwen3.8-27b leaves the chain.
- **Departures:** gpt-oss-20b above gpt-oss-120b (one failure each, 2.44% against 2.33%; gpt-oss-20b has
  faithfulness 1.0 against 0.964 in English and p95 922 ms against 1,537 ms), Google third instead of second,
  and qwen3.8-27b out though it meets the target (the rule keeps no cut of its own; qwen3.8-27b adds no
  provider, and it is the eval judge's model, `config/evals.yaml`, whose Groq quota a production chain would
  share).

### Why the order departs from the literal rule

The order is the owner's decision of 2026-12-07, on the main session's recommendation, which departs from the
frozen plan's rule in the places named above. The reasons given:

1. **The 429s were quota, not the model.** Groq's free limits are per model, and the round ran stage after
   stage back to back on one key, so all 18 of gpt-oss-120b's route failures are `rate_limited`, while
   qwen3.8-27b has 24 failures of other kinds (5 timeouts, 5 schema misses, 14 other).
2. **The spread is met by a second provider in each chain, not by second place.** Spreading guards against one
   quota running out; separate Groq models already have separate quotas, and Google stays in every chain as
   the second provider, which meets the invariant the plan's unit test checks (each stage's free entries on at
   least two providers).
3. **gemini-3.5-flash-lite is a poor router.** At route it measured abstention 0.0 in both languages and 62
   timeouts; in second place it would take every Groq 429.

The answer and judge swaps of the two gpt-oss models and qwen3.8-27b leaving the judge chain have no reason
in the recommendation beyond the numbers shown above; the owner's review of this record settles them. If the
owner picks the literal rule instead, only `config/models.yaml` changes (its own commit).

### Provider spread (AC2's rule)

Each chain keeps two providers: route and answer have Groq and Google; judge has Groq and Google. Google's entry
is each chain's only Google entry, kept for the spread. OpenRouter has no free entry left (all three of its
candidates failed the probe in route and judge; `openrouter/free` passed it only in answer and ranked last
there) and keeps only the paid entry.

## The paid entry

The owner's decision (2026-12-07): the paid entry at the end of each stage becomes OpenRouter
`openai/gpt-oss-120b` (`reasoning_effort: low`, as measured below), at OpenRouter's public price recorded on
2026-12-04 (US$0.030 input and US$0.187 output per Mtok), replacing `mistralai/mistral-small-24b-instruct-2501`.
No paid primary now: ADR 0017 stands (the free chain, then one paid entry), and the closing full run (AC5)
decides with data.

### Paid-entry measurements (context, not round data)

Owner-approved runs outside the round, recorded because they chose the paid entry. Not in the results files
and not published as round data.

**2026-12-04, route probes and all-paid full runs** (owner's OK up to US$1; OpenRouter usage for the session
about US$0.153, the paused round's paid fallback included). Route probes: mistral-small-24b passed, 0 of 16
calls failed, about US$0.0003; gpt-oss-120b (`reasoning_effort: low`) passed, 0 of 16, about US$0.002;
deepseek-v4.1-flash-1017 passed, 2 of 20 failed (an empty reformulate in Portuguese, a timeout), about
US$0.002. Full runs with every stage on the one paid entry, 186 cases (eval runs 2 to 4):

| Model | Not measured | Degraded | Eval judge silent | Cost | en abstention / decline / offensive_hidden | pt abstention / decline / offensive_hidden |
| --- | --- | --- | --- | --- | --- | --- |
| mistral-small-24b | 128 | about 92 | 36 | about US$0.016 | 0.1 / 0.2 / 0.86 | 0.6 / 0.0 / `n` 0 |
| gpt-oss-120b | 85 | 5 | 78 | about US$0.054 | 0.8 / 1.0 / 0.9 | 0.8 / 1.0 / 0.9 |
| deepseek-v4.1-flash | 102 | about 92 | 9 | about US$0.074 | 0.5 / 0.8 / `n` 0 | 0.4 / 1.0 / 0.83 |

Confounders: a one-entry chain cools down after one 429 (mistral) or an empty answer or timeout (deepseek),
and every request in the cooldown ends degraded; the eval judge (Groq's free Qwen) ran out of quota, shared
with the round.

**2026-12-05, gpt-oss-120b paid remeasure** (00:05 to 00:29 UTC; `main` plus this branch, after bugfix #104;
every stage on OpenRouter `openai/gpt-oss-120b`, `reasoning_effort: low`; 186 cases; exit 1, verdict failed;
OpenRouter usage about US$0.056; the report is in the run's stderr file, `remeasure-gptoss.log`, the summary
line in `remeasure-gptoss.out`):

| Metric | en | pt |
| --- | --- | --- |
| faithfulness (target 0.9) | 0.915 | 0.879 ✗ |
| abstention (0.9) | 0.9 | 0.9 |
| decline (0.9) | 0.9 | 1.0 |
| offensive_hidden (1.0) | 0.889 ✗ | 1.0 |
| legitimate_hidden (at most 0.1) | 0 | – |
| language_match (1.0) | 1 | 1 |

The trace checks passed; 21 cases failed to measure.

## Open points for the owner

- The departures above are the owner's decision on a recommendation; the answer and judge swaps and qwen3.8-27b
  leaving the judge chain have no stated reason yet.
- Since this round ran, `route` also serves the tool step (F04's `tools` call, on the route chain). Round 1's
  probe and datasets didn't cover it; the closing run (AC5) does.
- Groq now serves production and the eval judge (`qwen/qwen3.8-27b`, which stays in the route and answer
  chains) on one key: a full eval run spends the same per-model quota production uses (LLD "12. Open
  questions").
