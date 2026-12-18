# F05-T21 retrieval runs and narrative sizes

## Retrieval runs

Two local candidates, ingested with the real embedder (Ollama `bge-m3`) and never activated, on 2026-12-18:

- **Base, version 30:** the corpus of the plan commit's parent (`df65b16d`, same as `origin/main`'s), ingested with
  `--source` from an extract of that commit: 48 documents, 349 chunks (6 embedded, 343 copied).
- **Branch, version 31:** zorzo-api `c5185e1d`: 48 documents, 351 chunks (28 embedded, 323 copied).

Both versions were evaluated by the branch's code and eval set (`zorzo@3c70d7ba5f0a`), so only the corpus differs.
Facts and golden retrieval don't use the changed `unanswerable` cases.

Ingest: `APP_ENV=local DOMAIN=zorzo DATABASE_URL=<local database> uv run python -m rag_ingest [--source <folder>]`.
Eval: `APP_ENV=local DOMAIN=zorzo MODELS_FILE=config/models.local.yaml EVALS_FILE=<F05-T14's copy of
config/evals.yaml, judge on Ollama qwen3:1.7b, unpaid, budgets 0> uv run python -m rag_evals --version <N> --dataset
<golden|facts> --layer retrieval`, with no API key in the environment (`env -i`); then every facts case one by one
(`--case facts/<id> --layer retrieval`) on each version. **Cost:** none (`spent_usd` 0.0 in every report).

## Results

Recall at `RERANK_TOP_N` and MRR, per language:

| Dataset | Language | Recall base (30) | Recall branch (31) | MRR base (30) | MRR branch (31) | n |
| --- | --- | --- | --- | --- | --- | --- |
| golden | en | 1.0 | 1.0 | 0.847 | 0.851 | 30 |
| golden | pt | 1.0 | 1.0 | 0.722 | 0.746 | 30 |
| facts | en | 0.875 | 0.875 | 0.333 | 0.427 | 8 |
| facts | pt | 0.875 | 0.875 | 0.562 | 0.583 | 8 |

- **Golden:** recall 1.0 on both candidates: every case found its expected sources, before and after.
- **Facts, case by case:** the same two cases miss on both versions, `facts/en-looking-for` and
  `facts/pt-looking-for` (recall 0; they predate this task, as F05-T14's run recorded). Every other facts case has
  recall 1 on both. So no case that found its sources on the base lost them on the branch.
- **MRR:** no language drops. By case, `facts/en-contract-type` rose from rank 4 to rank 1, `facts/pt-aleo-period`
  and `facts/pt-study-dates` rose, and `facts/pt-years-experience` fell from rank 1 to rank 2 (recall still 1); the
  rest are equal.

The local judge fails context relevancy, so the reports list the cases as "failed to measure". Recall and MRR don't
use the judge.

**Verdict:** passes. Every case that found its expected sources on the base candidate still finds them on the
branch's, and no language's MRR dropped by more than 0.05.

## The gate in production

Delivery (F05-T05) is still in progress, so the corpus job isn't live at merge. The first production ingest of this
corpus runs the full pre-release run before activation (`docs/lld.md`, "6.1 Corpus version"), and that run measures
the gated metrics and the abstention of the two new `unanswerable` cases (`en-azure`, `pt-kubernetes`).

## Narrative sizes

`get_document` opens a document whole only while its chunks fit `CONTEXT_MAX_TOKENS` (2500). Method of
`tests/ingest/test_corpus_posts.py`: the ingest's own chunker with `config/limits.yaml`, each chunk's tokens estimated
by `rag_core.services.prompts.estimate_tokens` and summed in order (`fitting_count`):

| Narrative | Tokens before | Tokens after | Chunks kept after | Within the cap |
| --- | --- | --- | --- | --- |
| en | 2176 | 2406 | 8 of 8 | yes |
| pt | 2304 | 2576 | 7 of 8 | **no** |

The Portuguese narrative was within the cap and the approved text (N1 to N4, as written) takes it 76 tokens over, so
`get_document` would drop its last chunk (`pt-narrative-whole` in the `tools` cases opens it whole). The plan says the
new text is then trimmed and the owner reads the trim; the approved text is left as written for the owner to decide
what to cut. A trial that cut the new N4 text only (the dashboards clause and the workflow's detail, with other
shortenings) still left it at 2522, 22 tokens over, so the trim needs about 90 characters beyond that, or a cut
elsewhere in the narrative.
