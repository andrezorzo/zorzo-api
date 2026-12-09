# F04-T09 eval runs (AC7)

Both runs used the real corpus at zorzo-api `7675d12`, ingested locally with the real embedder (Ollama `bge-m3`)
as candidate version 5, never activated: `APP_ENV=local DOMAIN=zorzo DATABASE_URL=<local database> python -m
rag_ingest` (16 documents, 146 chunks). Eval set `zorzo@31afd03008d8`, 42 golden cases (21 per language),
including `en-how-the-site-works` and `pt-how-the-site-works`. A `--dataset` run is partial by definition and
stores nothing.

After these runs, the review fixes `f9d5c3c` and `ac889fe` changed two sentences of the post (the LangSmith
trace, the admin sentence) and the R2 sentence of `site-evals`; no source, heading or eval case changed.

## Run 1: retrieval layer, no provider call (2026-12-09)

- **Command:** `APP_ENV=local DOMAIN=zorzo MODELS_FILE=config/models.local.yaml EVALS_FILE=<a copy of
  config/evals.yaml with the judge on Ollama qwen3:1.7b, unpaid, budget 0> python -m rag_evals --version 5
  --dataset golden --layer retrieval`, with no API key in the environment.
- **Time:** 16:33 to 16:34 UTC. **Cost:** none.

| Language | recall at `RERANK_TOP_N` | MRR | n |
| --- | --- | --- | --- |
| en | 1.0 | 0.962 | 21 |
| pt | 1.0 | 0.876 | 21 |

A mean recall of 1.0 means every case, the two new ones included, found its expected sources in the top
`RERANK_TOP_N`. The local judge timed out on context relevancy, so the report lists the cases as "failed to
measure"; recall and MRR don't use the judge.

## Run 2: golden with the real models, authorized by André (2026-12-09)

- **Command:** `APP_ENV=production DOMAIN=zorzo DATABASE_URL=<local database> python -m rag_evals --version 5
  --models config/models.yaml --dataset golden --pause 10`, with `infra/.env` loaded.
- **Models:** `paid_first` true, so every stage called OpenRouter `openai/gpt-oss-120b` first; eval judge OpenRouter
  `mistralai/mistral-small-24b-instruct-2501` (paid).
- **Time:** 16:36:13 to 16:57:30 UTC (about 21 min).
- **Cost:** OpenRouter key usage US$0.5453 before, US$0.5820 after (US$0.037; the run's own `spent_usd`
  US$0.0369). The key's limit is US$0.80.
- **Summary:** `cases` 42, `partial` true, `passed` null, `stored` false. No case failed to measure.

**The two cases pass** (LLD "6.12 Eval run", "Pass"): `en-how-the-site-works` and `pt-how-the-site-works` were
answered as expected, measured, and found `how-the-site-works-<lang>` among their sources (recall 1.0 for every
case in both languages).

| Language | faithfulness | citation validity | language match | trace leaks | trace consistency | golden answer rate |
| --- | --- | --- | --- | --- | --- | --- |
| en | 0.979 (n=20) | 1.0 | 1.0 | 0 (n=21) | 1.0 | 0.952 |
| pt | 0.954 (n=18) | 1.0 | 1.0 | 0 (n=21) | 1.0 | 0.857 |

**Wrong outcomes in other cases:**

| Case | Outcome | Expected | Note |
| --- | --- | --- | --- |
| `pt-brain-lights` | declined | answered | Retargeted by this task to the post and the code map. Retrieval found them (run 1); `route` judged the question off topic before any search |
| `en-botb-robots` | declined | answered | Sources untouched by this task |
| `pt-botb-friend` | declined | answered | Sources untouched by this task |
| `pt-click-security` | abstained | answered | Sources untouched by this task |

The three declines are `route` decisions, which this task doesn't change; they go to a later task on routing,
with F02-T17's intents and the next full run.

**Step latency:** before `answer` p50 5,015 ms, p95 6,046 ms (39 cases); first token p95 7.78 s (en), 7.88 s
(pt).
