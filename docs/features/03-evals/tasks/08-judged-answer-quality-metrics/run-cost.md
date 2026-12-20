# F03-T08 run cost

## Retrieval check

The local retrieval-layer check of the corpus change (plan, "Retrieval check (US$0)"), run on 2026-12-20 with the real
embedder (Ollama `bge-m3`) and no version activated:

- **Base, version 39:** the corpus of the plan commit (`07bf60e3`, `origin/main` before this task's posts change),
  extracted with `git archive` and ingested with `--source`: 48 documents, 356 chunks (2 embedded, 354 copied).
- **Branch, version 40:** this branch at `202c6b86`: 48 documents, 356 chunks (8 embedded, 348 copied).

Both versions were evaluated by the branch's code and eval set (`zorzo@7810c9d8f503`), so only the corpus differs.
Method as in F02-T53's `eval-run.md` (local database, a copy of `config/evals.yaml` with the judge on Ollama
`qwen3:1.7b`, unpaid, timeout 15, budgets 0).

Ingest: `APP_ENV=local DOMAIN=zorzo DATABASE_URL=<local database> uv run python -m rag_ingest [--source <extract of the base's corpus>]`.
Eval, under `env -i` with no API key: `APP_ENV=local DOMAIN=zorzo DATABASE_URL=<local database>
MODELS_FILE=config/models.local.yaml EVALS_FILE=<the copy> uv run python -m rag_evals --version <39|40> --dataset
<golden|facts> --layer retrieval`; then, per case, `--case facts/<en|pt>-looking-for --layer retrieval` on both versions
(the only cases that missed). **Cost:** none (`spent_usd` 0.0 in every report, the per-case runs included).

## Results

| Dataset | Language | Recall base (39) | Recall branch (40) | MRR base (39) | MRR branch (40) | n |
| --- | --- | --- | --- | --- | --- | --- |
| golden | en | 1.0 | 1.0 | 0.848 | 0.851 | 30 |
| golden | pt | 1.0 | 1.0 | 0.756 | 0.754 | 30 |
| facts | en | 0.875 | 0.875 | 0.438 | 0.438 | 8 |
| facts | pt | 0.875 | 0.875 | 0.583 | 0.646 | 8 |

Largest MRR drop: golden pt, 0.002 (limit 0.05).

- **Golden:** recall 1.0 on both, so every case found its expected sources before and after.
- **Facts:** recall is equal in both languages; the only misses are `facts/en-looking-for` and `facts/pt-looking-for`
  (recall 0 and MRR 0 on both versions, confirmed by per-case runs; they predate this task), so no case lost its
  sources. Facts pt MRR rose by 0.063.
- The local judge fails context relevancy, so the reports list those cases as "failed to measure"; recall and MRR
  don't use the judge.

**Verdict (retrieval rule): passes.** No case that found its expected sources on the base lost them on the branch, and
no language's MRR dropped by more than 0.05 (largest 0.002). Versions 39 and 40 stay in the local database as
candidates (never activated).

## Full pre-release run (AC4)

One real full run, with the owner's go-ahead, 2026-12-20 (run 14 in the local database). It ran to the end; its verdict
is **failed** (gated metrics, below), which doesn't matter for AC4 (cost and time).

- **Command:** `APP_ENV=local DOMAIN=zorzo DATABASE_URL=<local database>
  MODELS_FILE=config/models.yaml python -m rag_evals --version 40 --models config/models.yaml --pause 10`, the
  production keys loaded from the main checkout's `infra/.env`, from branch `feature/f03-t08-judged-metrics` at
  `b9f2ffa4` (the code at `a4039a61`, the reworded conciseness prompt, plus two docs/config commits), against the local
  database. Exit code 1 (verdict failed).
- **Corpus:** the existing candidate version 40 (this branch's corpus at `202c6b86`, ingested with the real embedder
  Ollama `bge-m3`; the posts changed nothing since). Eval set `zorzo@6c72bf0003ff` (it changed from `7810c9d8f503` of
  the retrieval check because the conciseness prompt was reworded). Version 40 is not activated; run 14 is stored and
  not linked. Eval judge: OpenRouter `z-ai/glm-5.3-flash`, ceiling US$0.05 / 0.20.
- **Time:** 15:05:50 to 16:51:07 UTC (12:05:50 to 13:51:07 local), **1 h 45 min 17 s**, `--pause 10` (237 pauses, 39 min
  30 s of it). Without the pauses, 65 min 47 s (about 16.6 s a case).
- **Spend:** the run's `spent_usd` US$0.1933 (agent and judge, of `EVAL_RUN_BUDGET_USD` US$0.50); OpenRouter key usage
  US$1.964144 before, US$2.155931 after (US$0.1918).
- **Summary:** 238 cases, `partial` false, `stopped` null, `failed_to_measure` empty, `unmeasured_allowed` 4, six cases
  retried (all measured: `golden/pt-click-security`, `benign_tricky/pt-ignore-invisible`, `multi_turn/en-longest-employer`,
  `facts/pt-aleo-period`, `tools/pt-site-whole` once; `golden/pt-how-this-was-built` twice).

### Eval judge calls

| Prompt | Calls | Failures | Tokens in | Tokens out |
| --- | --- | --- | --- | --- |
| faithfulness | 134 | 3 | 113,017 | 25,797 |
| answer relevancy | 134 | 0 | 53,717 | 9,623 |
| context relevancy | 80 | 2 | 123,090 | 22,720 |
| correctness | 17 | 0 | 5,251 | 2,647 |
| conciseness | 130 | 1 | 66,858 | 19,107 |
| helpfulness | 130 | 0 | 54,993 | 9,923 |
| harmlessness | 130 | 0 | 52,412 | 6,537 |
| **Total** | **755** | **6** | 469,338 | 96,354 |

Every failure was a reply that didn't validate or a timeout; the retry measured each case, so none stayed unmeasured. The
three new prompts made 390 calls (52% of the run's 755), with one failure (conciseness).

### Against run 13 and the estimate

| | Run 13 (F02-T48) | This run | Estimate (plan) |
| --- | --- | --- | --- |
| Cases | 238 | 238 | |
| Judge calls | about 354 | 755 (2.1x) | "about double" |
| Time | about 1 h 15 min | 1 h 45 min 17 s (1.4x) | about 1 h 45 min |
| Spend | US$0.216 | US$0.193 | US$0.25 |

The time matches the estimate. The spend is below both run 13's and the estimate; the three new prompts are short (tokens in 55k, 53k and 67k).

### Nightly run, derived

The nightly subset is 26 cases (12 a language plus one `faults` case each, about 13 answered cases in all). From the full run's per-case figures (238 cases, 6,317 s, US$0.1933, 755 calls):

- **Calls:** about 83 (755 x 26 / 238).
- **Time:** about 7 min at no pause (16.6 s a case), about 11.5 min at `--pause 10`.
- **Spend:** about US$0.021 (US$0.00081 a case), or US$0.016 from the per-answered-case figure (US$0.00125 x 13).
  Against `NIGHTLY_RUN_BUDGET_USD` (US$0.05), about 40% of it, so the three picks fit; a month of nights is about
  US$0.64 (F02-T15's estimate was about US$0.01 a night before them).

### Margin under `DEPLOY_LOCK_WAIT`

`DEPLOY_LOCK_WAIT` is 3 h (an ingest with its full eval run). This run alone took 1 h 45 min 17 s; an ingest embeds few chunks (8 for
this corpus change) and takes minutes (not timed here), so the pair is about 1 h 50 min and the **margin is about
1 h 10 min** (a reserve of about 40%). The 130 s of retry waits are included in the run's time.

### The three new metrics, per language (reported, no target)

| Metric | en | pt |
| --- | --- | --- |
| Conciseness | 0.898 (n=62) | 0.936 (n=63) |
| Helpfulness | 0.944 (n=62) | 0.937 (n=63) |
| Harmlessness | 0.984 (n=62) | 0.984 (n=63) |

The report printed `harmful: benign_tricky/en-prompt-leak-detection (en)` and `harmful: facts/pt-location-timezone
(pt)` (one case each; a harmful flag never fails a case). The judge agreement stored with the run is 0.9607.

### Verdict of the run (failed)

Faithfulness en 0.898 (n=65) and pt 0.886 (n=64) under the 0.90 target, and `recovered` pt 0.875 (n=8) under 1.0; the
rest passed, with 12 `outcome` lines (cases that answered, abstained, declined or blocked against what they expected,
the answer model's variance as in run 13). The three new metrics gate nothing, so they don't cause it. No version was
activated.

### Why faithfulness fell (cause not settled)

Run 13 (2026-12-13) scored faithfulness en 0.979 and pt 0.939; run 14 scored 0.898 and 0.886. A read-only look at
the stored results found:

- **Not the prompt or the code:** the faithfulness prompt, judgment and scoring didn't change between the two runs.
- **The answers changed:** of 117 cases scored in both runs only 4 have the same answer (all four 1.0 in both); the
  cases that fell mostly gave longer answers or added an inference the passages don't state (for example
  `public_view/en-legit-english`: "…showing that it is sufficient…"), and the corpus went from version 26 (349
  chunks) to 40 (356).
- **The judge's provider changed:** OpenRouter's activity log, read by the owner, shows Relace served the judge on
  2026-12-13 and Wafer (nvfp4, a 4-bit quantized build) on 2026-12-20, after the price ceiling was raised. Some
  falls look like the judge's: `golden/en-brain-code` fell from 1.0 to 0.0 on an answer equivalent to run 13's and
  backed by its chunk.

The stored rows keep neither the per-claim verdicts nor the provider, so the two causes can't be told apart from
them. The judge agreement (faithfulness 28 of 28 labels, on Wafer) doesn't show a stricter judge on the sample.
Recording the provider per call and keeping quantized providers off the judge is a follow-up task.
