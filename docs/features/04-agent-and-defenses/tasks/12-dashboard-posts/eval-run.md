# F04-T12 eval run (AC3)

The run uses the real corpus at zorzo-api `cd7113d`, ingested locally with the real embedder (Ollama `bge-m3`) as
candidate version 9, never activated: `APP_ENV=local DOMAIN=zorzo DATABASE_URL=<local database> python -m
rag_ingest` (30 documents, 237 chunks; 59 embedded, 178 copied from an earlier version). Eval set
`zorzo@4be172778d21`, 54 golden cases (27 per language). A `--dataset` run is partial by definition and stores
nothing.

## Retrieval layer, no provider call (2026-12-10)

- **Command:** `APP_ENV=local DOMAIN=zorzo MODELS_FILE=config/models.local.yaml EVALS_FILE=<a copy of
  config/evals.yaml with the judge on Ollama qwen3:1.7b, unpaid, budget 0> python -m rag_evals --version 9
  --dataset golden --layer retrieval`, with no API key in the environment.
- **Time:** 03:11 to 03:13 UTC. **Cost:** none.

| Language | recall at `RERANK_TOP_N` | MRR | n |
| --- | --- | --- | --- |
| en | 1.0 | 0.835 | 27 |
| pt | 1.0 | 0.811 | 27 |

A mean recall of 1.0 means every case's recall is 1: each found its expected sources in the top
`RERANK_TOP_N`. So each new case found the part that explains its page:

| Case (en / pt) | Expected part | Recall |
| --- | --- | --- |
| `en-dashboard-pages` / `pt-dashboard-pages` | `reading-the-dashboard-<lang>` | 1 / 1 |
| `en-dashboard-activity` / `pt-dashboard-activity` | `dashboard-overview-activity-<lang>` | 1 / 1 |
| `en-dashboard-budget` / `pt-dashboard-budget` | `dashboard-overview-status-<lang>` | 1 / 1 |
| `en-dashboard-trace` / `pt-dashboard-trace` | `dashboard-trace-and-sources-<lang>` | 1 / 1 |
| `en-dashboard-defenses` / `pt-dashboard-defenses` | `dashboard-defenses-<lang>` | 1 / 1 |

The local judge timed out on context relevancy, so the report lists cases as "failed to measure"; recall and MRR
don't use the judge. MRR is lower than F04-T10's run (0.918 and 0.844 on version 6): with five more posts per
language, some expected sources rank second or third, still within `RERANK_TOP_N`. No run with the real models
was made (decision 7).
