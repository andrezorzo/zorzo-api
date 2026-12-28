# Swap check: F05-T43

The ollama container on the VPS (Ollama 0.40.21, Docker 29.10.2, cgroup v2). AC1 and AC2 are added after the
deploy, as the plan decides.

## Before (2026-12-27, no limit)

- `llama-server` (the `bge-m3:567m` runner, `--load-mode none`): 823 MB resident, 469 MB swapped (`VmSwap`).
- Container: 847 MB anonymous memory in RAM, 671 MB in swap (`memory.swap.current`); `memory.max` and
  `memory.swap.max` both `max`; `memory.peak` 2.88 GB.
- VPS: 3.2 GB RAM free, 893 MB of swap used, `vm.swappiness` 10.
- Embedding latency: warm p50 192 ms, first call after a pause 831 ms; the cache step in production 0.1 to 3.6 s.

## Load check before the merge (2026-12-27)

A throwaway container (`t43-ollama-check`) of the same pinned image, with `--memory 3g --memory-swap 3g`, the
production model volume mounted read-only (`volume-subpath=models`) and its own localhost port; the production
container was not touched, and the throwaway one was removed. It answers the code review's question whether Ollama
refuses to load the model when the page cache of the model file counts against the container's limit.

- The model blob read first, so the page cache was full: `file` 1.25 GB in `memory.stat`.
- `memory.max` 3221225472, `memory.swap.max` 0.
- Three embeddings: HTTP 200 in 6.48 s (the model's load), 0.14 s, 0.11 s.
- After: anonymous 1.41 GB, file 1.26 GB, `memory.peak` 2.68 GB, `oom_kill` 0.
- With `OLLAMA_CONTEXT_LENGTH=4096`, `OLLAMA_NUM_PARALLEL=1` and `OLLAMA_MAX_LOADED_MODELS=1` set, the runner
  started with `-c 4096 -np 1` and answered HTTP 200.
