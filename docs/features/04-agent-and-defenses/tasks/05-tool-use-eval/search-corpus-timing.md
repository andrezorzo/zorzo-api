# `search_corpus` timing (F04-T05, plan decision 3)

What the plan asked: one partial run on the development machine, on the local profile (Ollama for every stage,
no external call), `--dataset tools --dataset golden --layer end_to_end`, to time `search_corpus` against
`TIMEOUT_SEARCH_CORPUS` (1.5 s) from the per-tool latency lines.

## Development machine, 2026-12-07: no measurement

- Machine: Intel Core i5-12450H (12 threads), NVIDIA GeForce RTX 2050; Ollama in the compose `ollama` service.
- Corpus: a fresh local ingest, version 3 (24 documents, 181 chunks), after migrations up to `0013`.
- Eval config: `config/evals.yaml` with the judge moved to Ollama `qwen3:1.7b` and `run_budget_usd: 0` (a copy
  outside the repo), so nothing could call a paid or external model.
- Run 1, `config/limits.yaml` as is: every `route` call timed out at `TIMEOUT_ROUTE` (3 s), so no case reached
  the tool step: 56 cases, all failed to measure.
- Run 2, a copy of `limits.yaml` with only the model timeouts and the request deadline raised (`timeout_route`
  120 s, `timeout_answer` 300 s, `request_deadline` 600 s; `timeout_search_corpus` left at 1.5 s): `qwen3:1.7b`
  answered the `route` stage empty 107 times and off-schema 8 times, and the one tool step that ran ended with
  no call. 56 cases, all failed to measure; no `search_corpus` call, so no latency line.

The local profile's `route` model can't drive the tool step on this machine, so this run gives no figure.

## Where the figure comes from

- The owner-approved partial real run after merge (plan decision 4: `--dataset tools --layer end_to_end`, no
  store, no judge) prints the same per-tool latency lines with a real `route` model choosing tools; its
  `search_corpus` line is added here.
- The target CPU, the cold start and the concurrent load stay with the publish step on the VPS (F04-T02
  `residual-risk.md`).
