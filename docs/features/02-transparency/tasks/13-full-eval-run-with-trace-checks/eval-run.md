# F02-T13 eval runs

## Run 1, 2026-12-02 (stopped)

- **Command:** `APP_ENV=production DOMAIN=zorzo python -m rag_evals --version 2 --models config/models.yaml --pause 10`,
  from branch `feature/f02-t13-full-eval-run` at `8cb1f3a`, against the local database.
- **Corpus:** candidate version 2 (24 documents, 181 chunks), ingested from `main` the same day; eval set
  `zorzo@5a2f4c0b2df2`.
- **Time:** 16:51:38 to 16:52:47 UTC (about 70 seconds).
- **OpenRouter key usage:** 0 before, 0 after: no paid call.
- **Summary:** `cases` 4, `passed` false, `stopped` "the run's budget (EVAL_RUN_BUDGET_USD) was reached",
  `stored` false, `run_id` none, `linked` false. All four cases failed to measure (`golden/en-first-job`,
  `golden/en-hud-redis`, `golden/en-uk-datacenter`, `golden/en-distributed`).

**Why it stopped.** Model calls, from the run's log (labels only):

| Time (UTC) | Stage | Entry | Result |
| --- | --- | --- | --- |
| 16:51:51 | answer | OpenRouter `google/gemma-4-31b-it:free` | 429, cooldown 60 s |
| 16:51:54 | judge (eval judge) | OpenRouter `google/gemma-4-31b-it:free` | 429, cooldown 60 s |
| 16:52:46 | route | Google `gemini-3.5-flash-lite` | 429, cooldown 60 s |
| 16:52:46 | route | OpenRouter `baidu/ernie-5.5-flash-preview:free` | 429, cooldown 60 s |
| 16:52:46 | route | paid `mistral-small-24b-instruct-2501` | skipped: run budget 0 → run stops |

The eval judge's 429 left the first cases unscored (failed to measure). About a minute in, Gemini answered
429 on `route` and ERNIE answered 429 at the same moment, so the next free entry was the paid one, which the
zero budget refuses: the run stopped, as the plan's failure rule expects, and stored nothing.

The trace checks that did run held: `trace_leaks` 0 (n=4) and `trace_consistency` 1.0 (n=3), English only.
These are not AC1's result: the run is not complete.

**Next (owner's decision, 2026-12-02):** run again on a later UTC day with `--pause 30` instead of 10, to stay
under Gemini's per-minute limit (a case calls the same model in `route`, `assess`, `reformulate` and `judge`).
If the eval judge on OpenRouter's free Gemma answers 429 again, the next step is moving the eval judge to a
Google model, with its agreement check.

**Changes for run 2 (owner's decisions, 2026-12-02), departing from the frozen plan:**
- The eval judge moves from OpenRouter's free Gemma to Groq's free `qwen/qwen3.8-27b` (JSON mode, 300 tokens).
  A probe of 10 calls, EN and PT, gave valid and correct verdicts in 17-29 tokens, 0.3-1.4 s, no reasoning.
  The activation gate accepts any judge while no version is active with a linked run (LLD 6.1).
- `run_budget_usd` goes from 0 to 0.50: the chains' paid entry covers the free entries' 429s. A full run on
  the paid entry alone costs about US$0.10-0.15. The key's usage after the run may now exceed the usage
  before by at most the run's budget; the record states both.
- `--pause 30`, and the local database is migrated to `main` before the run (it was at migration 0003).
