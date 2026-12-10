# F04-T13 eval run (AC3)

The run uses the real corpus at zorzo-api `d991bb9` (the reviewed text with the review flag set; later commits
change only records), ingested locally with the real embedder (Ollama `bge-m3`) as candidate version 8, never
activated: `APP_ENV=local DOMAIN=zorzo DATABASE_URL=<local database> python -m rag_ingest` (32 documents, 250
chunks; 82 embedded, 168 copied from an earlier version). Eval set `zorzo@3e91c4fcdf0d`, 48 golden cases (24 per
language). A `--dataset` run is partial by definition and stores nothing.

## Retrieval layer, no provider call (2026-12-10)

- **Command:** `APP_ENV=local DOMAIN=zorzo MODELS_FILE=config/models.local.yaml EVALS_FILE=<a copy of
  config/evals.yaml with the judge on Ollama qwen3:1.7b, unpaid, budget 0> python -m rag_evals --version 8
  --dataset golden --layer retrieval`, with no API key in the environment, as F04-T09's run 1 did.
- **Time:** 03:09 to 03:11 UTC. **Cost:** none.

| Language | recall at `RERANK_TOP_N` | MRR | n |
| --- | --- | --- | --- |
| en | 1.0 | 0.890 | 24 |
| pt | 1.0 | 0.784 | 24 |

A mean recall of 1.0 means every case's recall is 1: each found its expected sources in the top
`RERANK_TOP_N`. So each new or retargeted case found its part:

| Case | Expected part | Recall |
| --- | --- | --- |
| `en-how-the-site-is-evaluated` (new) | `evals-the-eval-set-en` | 1 |
| `en-eval-judge` (new) | `evals-the-eval-judge-en` | 1 |
| `pt-evals-page` (new) | `evals-reading-the-evals-page-pt` | 1 |
| `pt-nightly-run` (new) | `evals-pre-release-and-nightly-runs-pt` | 1 |
| `pt-corpus-activation` (retargeted from `site-evals-pt`) | `evals-the-activation-gate-pt` | 1 |

The local judge timed out on context relevancy, so the report lists cases as "failed to measure"; recall and MRR
don't use the judge. MRR is lower than F04-T10's run (0.918 and 0.844 on version 6): with the seven parts in
place of one post per language, some expected sources rank second or third, still within `RERANK_TOP_N`. A run
with the real models is not part of this task (decision 3).
