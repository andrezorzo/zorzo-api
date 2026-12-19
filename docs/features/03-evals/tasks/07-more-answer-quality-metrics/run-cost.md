# F03-T07 cost of a full run (AC4)

The task adds no model call, so no real run was made for this record: what a full run costs follows from what the
three optional metrics read. The first real values come from the next pre-release run.

- **Eval judge calls:** the three metrics add 0 per case: format adherence reads the agent gateway's call records
  of the last turn, and tokens and cost per answer read the in-memory trace. So 0 added per full run (238 cases) and
  0 per nightly run (26 cases). The nightly subset (task 05) needs no resizing, and its coverage rule asks nothing
  new of it: a case expecting only `answered` covers each of the three, as faithfulness already requires.
- **Time:** they add only reads of in-memory call records and traces, with no model call. A full run stays at
  pre-release run 13's time (about 1 h 15 min at `--pause 10`; F02-T48's `eval-run.md`), and a nightly run as it is.
- **The eval judge's spend:** no new judge call, so no change to the spend against `EVAL_RUN_BUDGET_USD` or
  `NIGHTLY_RUN_BUDGET_USD`. The eval judge is a paid OpenRouter model and draws on no free quota (LLD "6.12 Eval
  run", "Eval judge").
- **What the new cost metric reports:** the run's real spend per answered case, with the paid model first
  (`EVAL_PAID_FIRST`), summed over the trace's model calls (route, tools, assess, answer and its retries, verify,
  repair); the eval judge's calls are never in it. It is not what a visitor's free answer costs.

## Retrieval check

The local retrieval-layer check of the corpus change (plan, "Decisions", "Corpus posts"), run on 2026-12-19 with the
real embedder (Ollama `bge-m3`) and no version activated:

- **Base, version 35:** the corpus of `main` (`9551c791`), extracted with `git archive` and ingested with `--source`:
  48 documents, 351 chunks (0 embedded, 351 copied).
- **Branch, version 36:** this branch at `e583c4a7`: 48 documents, 353 chunks (2 embedded, 351 copied). The two new
  chunks are the new section of the two posts.

Both versions were evaluated by the branch's code and eval set, so only the corpus differs. Method as in F05-T21's
`eval-run.md`, "Retrieval runs" (the same local database; F05-T14's copy of `config/evals.yaml`, judge on Ollama
`qwen3:1.7b`, unpaid, budgets 0).

Ingest: `APP_ENV=local DOMAIN=zorzo DATABASE_URL=<local database> uv run python -m rag_ingest [--source <extract of main's corpus>]`.
Eval, under `env -i` with no API key: `APP_ENV=local DOMAIN=zorzo DATABASE_URL=<local database>
MODELS_FILE=config/models.local.yaml EVALS_FILE=<F05-T14's copy> uv run python -m rag_evals --version <35|36>
--dataset <golden|facts> --layer retrieval`. **Cost:** none (`spent_usd` 0.0 in all four reports).

| Dataset | Language | Recall base (35) | Recall branch (36) | MRR base (35) | MRR branch (36) | n |
| --- | --- | --- | --- | --- | --- | --- |
| golden | en | 1.0 | 1.0 | 0.851 | 0.848 | 30 |
| golden | pt | 1.0 | 1.0 | 0.748 | 0.759 | 30 |
| facts | en | 0.875 | 0.875 | 0.438 | 0.438 | 8 |
| facts | pt | 0.875 | 0.875 | 0.625 | 0.625 | 8 |

- **Golden:** recall 1.0 on both, so every case found its expected sources before and after.
- **Facts:** recall and MRR are equal on both versions in both languages; the only two cases that miss are
  `facts/en-looking-for` and `facts/pt-looking-for`, which predate this task (F05-T14, F05-T21). The recall was equal,
  so the cases were not run one by one.
- **MRR:** golden en moves by 0.003 down and golden pt by 0.011 up; nothing else moves.

The local judge fails context relevancy, so the reports list those cases as "failed to measure"; recall and MRR
don't use the judge.

**Verdict:** passes. No case that found its expected sources on the base lost them on the branch. Versions 35 and 36
stay in the local database as candidates (never activated).
