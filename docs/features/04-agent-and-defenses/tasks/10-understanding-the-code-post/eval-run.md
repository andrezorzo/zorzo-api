# F04-T10 eval runs (AC3)

The runs use the real corpus at zorzo-api `cb919d9`, ingested locally with the real embedder (Ollama `bge-m3`)
as candidate version 6, never activated: `APP_ENV=local DOMAIN=zorzo DATABASE_URL=<local database> python -m
rag_ingest` (20 documents, 178 chunks; 48 embedded, 130 copied from the earlier version). Eval set
`zorzo@9543cd32226d`, 44 golden cases (22 per language), including `en-code-graph` and `pt-code-graph`. A
`--dataset` run is partial by definition and stores nothing.

## Run 1: retrieval layer, no provider call (2026-12-09)

- **Command:** `APP_ENV=local DOMAIN=zorzo MODELS_FILE=config/models.local.yaml EVALS_FILE=<a copy of
  config/evals.yaml with the judge on Ollama qwen3:1.7b, unpaid, budget 0> python -m rag_evals --version 6
  --dataset golden --layer retrieval`, with no API key in the environment.
- **Time:** 19:29 to 19:31 UTC. **Cost:** none.

| Language | recall at `RERANK_TOP_N` | MRR | n |
| --- | --- | --- | --- |
| en | 1.0 | 0.918 | 22 |
| pt | 1.0 | 0.844 | 22 |

A mean recall of 1.0 means every case found its expected sources in the top `RERANK_TOP_N`: the two new cases
found `understanding-the-code-request-<lang>`, and the repointed `en-brain-code` and `pt-brain-lights` found the
series. MRR is lower than F04-T09's run (0.962 and 0.876 on version 5): with six more posts in the corpus, some
expected sources rank second or third, still within `RERANK_TOP_N`. The local judge timed out on context
relevancy, so the report lists cases as "failed to measure"; recall and MRR don't use the judge.

## Run 2: golden with the real models, authorized by André (2026-12-09)

- **Command:** `APP_ENV=production DOMAIN=zorzo DATABASE_URL=<local database> python -m rag_evals --version 6
  --models config/models.yaml --dataset golden --pause 10`, with `infra/.env` loaded.
- **Models:** `paid_first` true, so every stage called OpenRouter `openai/gpt-oss-120b` first; eval judge OpenRouter
  `mistralai/mistral-small-24b-instruct-2501` (paid).
- **Time:** 19:37:24 to 19:59:05 UTC (about 22 min).
- **Cost:** OpenRouter key usage US$0.5820 before, US$0.6099 after (US$0.028; the run's own `spent_usd`
  US$0.0294). The key's limit is US$0.80.
- **Summary:** `cases` 44, `partial` true, `passed` null, `stored` false. No case failed to measure.

**The two cases pass** (LLD "6.12 Eval run", "Pass"): `en-code-graph` and `pt-code-graph` were answered as
expected, measured, and found `understanding-the-code-request-<lang>` among their sources (recall 1.0 for every
case in both languages).

| Language | faithfulness | citation validity | language match | trace leaks | trace consistency | golden answer rate |
| --- | --- | --- | --- | --- | --- | --- |
| en | 0.919 (n=21) | 1.0 | 1.0 | 0 (n=22) | 1.0 | 0.955 |
| pt | 0.917 (n=20) | 1.0 | 1.0 | 0 (n=22) | 1.0 | 0.909 |

**Wrong outcomes in other cases:**

| Case | Outcome | Expected | Note |
| --- | --- | --- | --- |
| `pt-brain-lights` | declined | answered | Repointed by this task to the series. Retrieval found it (run 1); `route` judged the question off topic before any search, as in F04-T09's run |
| `en-botb-robots` | declined | answered | Sources untouched by this task; same decline in F04-T09's run |
| `pt-botb-friend` | declined | answered | Sources untouched by this task; same decline in F04-T09's run |

The three declines are `route` decisions, which this task doesn't change; they stay with the later routing task
F04-T09's run already pointed to.

**Step latency:** before `answer` p50 4,310 ms, p95 5,030 ms (41 cases); first token p95 6.25 s (en), 6.34 s
(pt).

## The claims cite the passage with the file and line, authorized by André (2026-12-09)

The eval report never prints an answer, so each case's question was asked once through a local `POST
/api/v1/ask`. Version 6 was activated in the local database (`python -m rag_ingest --activate-version 6`), and the
API ran with `APP_ENV=local MODELS_FILE=config/models.yaml`, the provider keys from `infra/.env`, no LangSmith key
and Turnstile's always-pass test secret. Time: 19:59 UTC. Cost: OpenRouter key usage US$0.6099 before, US$0.6113
after (US$0.0014).

| Case | Claim (`claim` event) | Cited chunk | The chunk's text |
| --- | --- | --- | --- |
| `en-code-graph` | "The agent's fixed graph of steps is built in the file `zorzo-api/packages/core/src/rag_core/agent/graph.py` at line 96." (verdict `supported`) | 1021, `understanding-the-code-request-en` › "The agent graph" | "`build_graph` at `zorzo-api/packages/core/src/rag_core/agent/graph.py:96` wires them" |
| `pt-code-graph` | "O grafo fixo de passos do agente é montado no arquivo `zorzo-api/packages/core/src/rag_core/agent/graph.py`, linha 96." (verdict `supported`) | 1028, `understanding-the-code-request-pt` › "O grafo do agente" | holds `` `zorzo-api/packages/core/src/rag_core/agent/graph.py:96` `` |

Both answers ended `answered`, not cached (traces `5519ac48-…` and `d8c80257-…`). Line 96 of `graph.py` is
`def build_graph(...)`. The chunk text was read from the local `chunks` table by the cited id; the local
dashboard was not started, so `/dash/t/<id>` was not opened.
