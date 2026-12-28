# Plan for F05-T43: The embedding model stays out of swap

Task: [task.md](task.md) · Spec: [spec.md](../../spec.md) · PRD: [prd.md](../../prd.md)

**Size: not small** (a `plan.md`). It changes `infra/compose.production.yaml`, in the high risk tier, so the owner
names the pull request, and it sets a value in LLD section 9 and qualifies the rule "no service has a memory
limit" (F05-T30). One repository (zorzo-api), no package dependency, no route, event, table or environment variable.

## What is known

Measured on the VPS on 2026-12-27 (Ollama 0.40.21, Docker 29.10.2, cgroup v2 mounted with `memory_recursiveprot`):

- Ollama runs `bge-m3:567m` in its `llama-server` runner with `--load-mode none`: the weights are read into the
  process's anonymous memory, not memory-mapped, so under pressure the kernel can only swap them out, not drop them.
- The `ollama` container held 847 MB of anonymous memory in RAM and 671 MB in swap (`memory.swap.current`), with
  3.2 GB of RAM free and `vm.swappiness` 10; its `memory.peak` was 2.88 GB (page cache of the model file included),
  and it had no memory or swap limit (`memory.max` and `memory.swap.max` both `max`).
- A warm embedding takes p50 192 ms; the first after a pause 831 ms; the cache step in production 0.1 to 3.6 s.

## Criteria

### AC1

**Mark:** document

**Scenario:** Given the change deployed and a pre-release eval run on the VPS beside the API (the run F05-T33's AC2
needs; it calls billable models, so it runs only with the owner's go), when the run ends, then the record
`swap-check.md` in this folder shows, for the `ollama` container, `memory.swap.current` 0 and `memory.swap.max` 0,
`memory.events` with `oom_kill` 0, its `memory.peak` during the run, and the before numbers above. The reviewer reads
the record.

### AC2

**Mark:** document

**Scenario:** Given the change deployed and no question for at least an hour, when a script in the `api` container
times one embedding call and then 20 warm ones, then `swap-check.md` shows the first call within 2x of the warm p50.

### Compose check (no AC of its own; part of the code PR)

**Mark:** unit test

**Scenario:** Given `infra/compose.production.yaml`, when it is read, then the `ollama` service has `mem_limit` equal
to `memswap_limit` (no swap) at `OLLAMA_MEMORY_LIMIT`, and no other service has a memory or swap limit.

**Planned test:** unit, `tests/infra/test_compose.py`, "only ollama has a memory limit, and it allows no swap".

## Contract

None: no route, event or table.

## Contract verification

None.

## Decisions

- **How the model is held in RAM:** `mem_limit` and `memswap_limit` set to the same value on the `ollama` service.
  Docker writes `memory.swap.max = 0` for the container, so the kernel never swaps its memory; under pressure it
  takes pages from the other services (the eval run first, by `EVAL_OOM_SCORE_ADJ`) and the swap file F05-T30 sized
  stays for them. Discarded:
  - Ollama's `use_mlock`: no environment variable sets it in 0.40.21; it is a per-request or Modelfile option,
    `langchain-ollama`'s `OllamaEmbeddings` has no field for it, a Modelfile means a derived model and a new tag,
    and the container would also need `ulimits.memlock` raised. More pieces, and whether the runner maps it to
    `--load-mode mlock` can't be read from the binary.
  - `mem_reservation` (cgroup `memory.low`): a soft protection that the parent `system.slice` (`memory.low` 0)
    caps, so on this VPS it would protect nothing unless provisioning also set the slice's protection.
  - A periodic warm-up call: it pages the model back in after the fact and costs CPU every few minutes; the first
    question after a pressure peak still pays.
- **`OLLAMA_MEMORY_LIMIT` = 3 GiB:** the container's anonymous memory in RAM and swap was 1.52 GB (847 + 671 MB)
  with the model loaded and the context fixed at 4096 tokens with one slot (`-c 4096 -np 1`), so its memory is
  bounded by the model, not by traffic; 3 GiB leaves about twice that for a batch of the ingest's embeddings and
  for the page cache the cgroup also counts (which the kernel drops at the limit before it kills). If the limit is
  ever hit, the cgroup's OOM killer stops the runner, not the API; Ollama loads the model again on the next call.
  AC1's record shows the peak, so the value is checked on the VPS.
- **The rule "no service has a memory limit" is qualified, not dropped:** its reason, a peak of the API turned into
  an outage, holds for the API, Postgres and the eval run, whose memory grows with traffic or the run; Ollama's
  doesn't.
- **Pages already in swap:** the deploy recreates the container, which loads the model fresh into RAM; nothing to
  move back by hand.
- **AC1 and AC2 close after the deploy,** as F05-T42's AC2 does: the code PR merges with the compose check, and a
  records PR adds `swap-check.md`, checks the ACs and sets the Status "done". AC1 waits for the eval run the owner
  approves for F05-T33; no run is started for this task alone.

## Files and interfaces

- `infra/compose.production.yaml`: the `ollama` service gets `mem_limit: 3g` and `memswap_limit: 3g`, with a
  comment pointing at LLD section 9 `OLLAMA_MEMORY_LIMIT`; the `evals` comment "No service has a memory limit" says
  "No service but Ollama".
- `tests/infra/test_compose.py`: the compose check above.

## Existing tests that change

None.

## Data change

None.

## Documents updated

- `docs/lld.md`, section 9 "Values and configuration": a new row `OLLAMA_MEMORY_LIMIT` (3 GiB, its reason and the
  no-swap rule); the `EVAL_OOM_SCORE_ADJ` row's last sentence says no service but Ollama has a memory limit, and why
  Ollama's is safe.
