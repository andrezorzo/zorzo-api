# F02-T19 retrieval run (AC3)

The run uses the corpus of this branch at zorzo-api `2ea6b6e`, ingested locally with the real embedder (Ollama
`bge-m3`) as candidate version 21, never activated: `APP_ENV=local DOMAIN=zorzo DATABASE_URL=<local database>
python -m rag_ingest` (48 documents, 349 chunks; 1 embedded, 348 copied from earlier versions). Eval set
`zorzo@7e3089ed4c67`, 60 golden cases (30 per language). A `--dataset` run is partial by definition and stores
nothing.

## Retrieval layer, no provider call (2026-12-10)

- **Command:** `APP_ENV=local DOMAIN=zorzo MODELS_FILE=config/models.local.yaml EVALS_FILE=<a copy of
  config/evals.yaml with the judge on Ollama qwen3:1.7b, unpaid, budget 0> python -m rag_evals --version 21
  --dataset golden --layer retrieval`, with no API key in the environment (none of `OPENROUTER_API_KEY`,
  `GROQ_API_KEY`, `GOOGLE_API_KEY` or `LANGSMITH_API_KEY` was set), as F04-T13's run did.
- **Time:** 22:03 to 22:05 UTC. **Cost:** none (`spent_usd` 0.0).

| Language | recall at `RERANK_TOP_N` | MRR | n |
| --- | --- | --- | --- |
| en | 1.0 | 0.847 | 30 |
| pt | 1.0 | 0.755 | 30 |

Every case in both languages has recall 1.0, as in F04-T13's last run. The same command on `main` (candidate
version 11, same eval set) read en 1.0 / MRR 0.847 and pt 1.0 / MRR 0.768, so the edits moved no expected source
out of the top `RERANK_TOP_N`; the small MRR change in Portuguese is from chunk text that now ranks a little lower.

The local judge timed out on context relevancy, so the report lists every case as "failed to measure"; recall and MRR
don't use the judge.

## How one sentence was held back

A first run on all the series (candidate version 10) read pt recall 0.967: `pt-distributed` found `narrative-pt` and
`resume-pt` but not its expected `faq-pt`, which sat at the sixth slot of the top six on `main`. Rerunning one
variant at a time showed that the sentence "Most steps are run by a skill" of `how-this-was-built-idea-to-spec` caused
it, so F04-T11 L21 is "kept" and waits for the next corpus task (see `corpus-review.md`). That run's other candidate
versions (10 to 20) are local only.
