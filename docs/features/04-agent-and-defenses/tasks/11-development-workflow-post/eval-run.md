# F04-T11 eval run (AC3)

The run uses the real corpus at zorzo-api `7d9f5bb`, ingested locally with the real embedder (Ollama `bge-m3`) as
candidate version 7, never activated: `APP_ENV=local DOMAIN=zorzo DATABASE_URL=<local database> python -m
rag_ingest` (26 documents, 218 chunks; 42 embedded, 176 copied from the earlier version). Eval set
`zorzo@57952410f167`, 46 golden cases (23 per language), including `en-how-this-was-built` and
`pt-how-this-was-built`. A `--dataset` run is partial by definition and stores nothing.

## Retrieval layer, no provider call (2026-12-10)

- **Command:** `APP_ENV=local DOMAIN=zorzo MODELS_FILE=config/models.local.yaml EVALS_FILE=<a copy of
  config/evals.yaml with the judge on Ollama qwen3:1.7b, unpaid, budget 0> python -m rag_evals --version 7
  --dataset golden --layer retrieval`, with no API key in the environment.
- **Time:** 02:55 to 02:57 UTC. **Cost:** none.

| Language | recall at `RERANK_TOP_N` | MRR | n |
| --- | --- | --- | --- |
| en | 1.0 | 0.922 | 23 |
| pt | 1.0 | 0.819 | 23 |

A mean recall of 1.0 means every case found its expected sources in the top `RERANK_TOP_N`: the two new cases
found `how-this-was-built-idea-to-spec-<lang>`. The local judge timed out on context relevancy, so the report
lists every case as "failed to measure"; recall and MRR don't use the judge.

**The cases part 1 could compete with** (code review, round 1, in `review-nits.md`): `en-ai-written-code`,
`pt-claude-code` and `pt-built-alone` still find their expected sources, since recall is 1.0 for every case in
both languages, as in F04-T10's run on version 6. No recall was lost. MRR moved from 0.918 to 0.922 (en) and
from 0.844 to 0.819 (pt): with three more posts per language, some expected sources rank lower, still within
`RERANK_TOP_N`.

No golden run with the real models was made: the plan's decision "The eval run is free" leaves it to André.
