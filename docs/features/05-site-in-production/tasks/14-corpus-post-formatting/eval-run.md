# F05-T14 retrieval runs (AC2 step 2)

Two local candidates, ingested with the real embedder (Ollama `bge-m3`) and never activated, on 2026-12-15:

- **Base, version 27:** zorzo-api `85497c8e` (`origin/main`), 48 documents, 349 chunks (6 embedded, 343 copied).
- **Branch, version 28:** zorzo-api `727b93b6`, 48 documents, 349 chunks (158 embedded, 191 copied): the
  reformatted sections are new chunk hashes, so they were embedded again.
- **Branch, version 29:** zorzo-api `937d9098`, after the owner asked, while reading the posts, for the
  `reading-the-dashboard` data-sources table to become a list (2 chunks embedded, 347 copied). This is the
  branch's final corpus, and the results below are its own.

Ingest: `APP_ENV=local DOMAIN=zorzo DATABASE_URL=<local database> uv run python -m rag_ingest`, from a checkout of
each commit. Eval set `zorzo@7e3089ed4c67`: 60 golden cases and 16 facts cases, half per language.

## Command

`APP_ENV=local DOMAIN=zorzo MODELS_FILE=config/models.local.yaml EVALS_FILE=<a copy of config/evals.yaml with the
judge on Ollama qwen3:1.7b, unpaid, budgets 0> uv run python -m rag_evals --version <N> --dataset <golden|facts>
--layer retrieval`, with no API key in the environment (`env -i`), as F04-T13's `eval-run.md` did. Time: 14:00 to
14:10 UTC for versions 27 and 28, 14:38 to 14:43 UTC for version 29, then the facts cases one by one
(`--case`) on each version. **Cost:** none (`spent_usd` 0.0 in every report).

## Results

Recall at `RERANK_TOP_N` and MRR, per language:

| Dataset | Language | Recall base (27) | Recall branch (29) | MRR base (27) | MRR branch (29) | n |
| --- | --- | --- | --- | --- | --- | --- |
| golden | en | 1.0 | 1.0 | 0.847 | 0.847 | 30 |
| golden | pt | 1.0 | 1.0 | 0.733 | 0.749 | 30 |
| facts | en | 0.875 | 0.875 | 0.344 | 0.333 | 8 |
| facts | pt | 0.875 | 0.875 | 0.500 | 0.562 | 8 |

- **Golden:** recall 1.0 on both candidates means every case found its expected sources in the top
  `RERANK_TOP_N`, before and after.
- **Facts:** run case by case on every version, the same two cases miss on both, `facts/en-looking-for` and
  `facts/pt-looking-for` (recall 0). Every other facts case has recall 1 on both. So the misses predate this task,
  and no case that found its sources on the base lost them on the branch.
- **MRR:** no language drops by more than 0.05. The largest drop is facts en, 0.011; facts pt gains 0.062
  (`facts/pt-contract-type` went from rank 2 to rank 1).

The local judge timed out on context relevancy, so the reports list the cases as "failed to measure". Recall and
MRR don't use the judge.

**Verdict:** passes. Every case that found its expected sources on the base candidate still finds them on the
branch's.

## The gate in production

Delivery (F05-T05) is still in progress, so the corpus job isn't live at merge. The first production ingest of
this corpus runs the full pre-release run before activation, as for any corpus change (`docs/lld.md`, "6.1 Corpus
version").
