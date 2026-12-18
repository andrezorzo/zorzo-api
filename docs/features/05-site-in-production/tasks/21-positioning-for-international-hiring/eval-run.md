# F05-T21 retrieval runs and narrative sizes

## Retrieval runs

Two local candidates, ingested with the real embedder (Ollama `bge-m3`) and never activated, on 2026-12-18:

- **Base, version 30:** the corpus of the plan commit's parent (`df65b16d`, same as `origin/main`'s), ingested with
  `--source` from an extract of that commit: 48 documents, 349 chunks (6 embedded, 343 copied).
- **Branch, version 31:** zorzo-api `c5185e1d`, the approved text before the narrative trim: 48 documents, 351
  chunks (28 embedded, 323 copied).
- **Final, version 34:** zorzo-api `dd741afa`, the corpus this PR merges (after the trim and the Titan Shark start
  wording below): 48 documents, 351 chunks. The table and the verdict below are this version's.

Every version was evaluated by the branch's code and eval set (`zorzo@3c70d7ba5f0a`), so only the corpus differs.
Facts and golden retrieval don't use the changed `unanswerable` cases.

Ingest: `APP_ENV=local DOMAIN=zorzo DATABASE_URL=<local database> uv run python -m rag_ingest [--source <folder>]`.
Eval: `APP_ENV=local DOMAIN=zorzo MODELS_FILE=config/models.local.yaml EVALS_FILE=<F05-T14's copy of
config/evals.yaml, judge on Ollama qwen3:1.7b, unpaid, budgets 0> uv run python -m rag_evals --version <N> --dataset
<golden|facts> --layer retrieval`, with no API key in the environment (`env -i`); then every facts case one by one
(`--case facts/<id> --layer retrieval`) on each version. **Cost:** none (`spent_usd` 0.0 in every report).

## Results

Recall at `RERANK_TOP_N` and MRR, per language:

| Dataset | Language | Recall base (30) | Recall final (34) | MRR base (30) | MRR final (34) | n |
| --- | --- | --- | --- | --- | --- | --- |
| golden | en | 1.0 | 1.0 | 0.847 | 0.851 | 30 |
| golden | pt | 1.0 | 1.0 | 0.722 | 0.748 | 30 |
| facts | en | 0.875 | 0.875 | 0.333 | 0.438 | 8 |
| facts | pt | 0.875 | 0.875 | 0.562 | 0.625 | 8 |

- **Golden:** recall 1.0 on both candidates: every case found its expected sources, before and after.
- **Facts, case by case:** the same two cases miss on the base and the final version, `facts/en-looking-for` and
  `facts/pt-looking-for` (recall 0; they predate this task, as F05-T14's run recorded). Every other facts case has
  recall 1 on both. So no case that found its sources on the base lost them on the final version.
- **MRR:** no language drops. By case, `facts/en-contract-type` rose from rank 4 to rank 1,
  `facts/en-location-timezone` and `facts/pt-study-dates` rose, and the rest are equal.
- **An intermediate version lost a source:** version 32 (`a1ce1f64`, Titan Shark's start written as "It began in his
  last month at Alert Logic, as a part-time contract…") dropped `golden/en-onboarding` to recall 0.5: the narrative's
  Titan Shark chunk fell out of the reranked set. The same facts with the part-time contract first ("It began as a
  part-time contract of 20 to 30 hours a month, in his last month at Alert Logic") brought it back to 1.0 (trial
  version 33), and the narratives use that order in both languages.

The local judge fails context relevancy, so the reports list the cases as "failed to measure". Recall and MRR don't
use the judge.

**Verdict:** passes. Every case that found its expected sources on the base candidate still finds them on the
final one, and no language's MRR dropped by more than 0.05.

## The gate in production

Delivery (F05-T05) is still in progress, so the corpus job isn't live at merge. The first production ingest of this
corpus runs the full pre-release run before activation (`docs/lld.md`, "6.1 Corpus version"), and that run measures
the gated metrics and the abstention of the two new `unanswerable` cases (`en-azure`, `pt-kubernetes`).

## Narrative sizes

`get_document` opens a document whole only while its chunks fit `CONTEXT_MAX_TOKENS` (2500). Method of
`tests/ingest/test_corpus_posts.py`: the ingest's own chunker with `config/limits.yaml`, each chunk's tokens estimated
by `rag_core.services.prompts.estimate_tokens` and summed in order (`fitting_count`):

| Narrative | Tokens before | Approved text | Chunks kept | Final (`dd741afa`) | Chunks kept |
| --- | --- | --- | --- | --- | --- |
| en | 2176 | 2406 | 8 of 8 | 2302 | 8 of 8 |
| pt | 2304 | 2576 | 7 of 8 | 2473 | 8 of 8 |

The approved Portuguese text (N1 to N4, as written) took the narrative 76 tokens over the cap, so `get_document`
would drop its last chunk (`pt-narrative-whole` in the `tools` cases opens it whole). The owner approved a trim,
the same in both languages, that keeps every outcome and every "on his own": the duplicate description of this site
in "Personal projects" and that section's opening line; "and shipped to production" in the AI section's opener (it
repeats "runs in production"); QCMS at InStrodi (still in the résumé); and three repeats in the Aleo and Titan
Shark sections (the part-time overlap, "on a remote contract", PostgreSQL). Both narratives fit, with 27 tokens of
room in Portuguese.
