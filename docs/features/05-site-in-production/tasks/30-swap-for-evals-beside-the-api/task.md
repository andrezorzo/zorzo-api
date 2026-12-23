# 30: Swap on the VPS, so an eval run fits beside the running API

**Status:** in progress

**What to build:** the VPS (Contabo, 7.75 GB of RAM, no swap) can't run an eval beside the API. On 2026-12-23 the
first production pre-release run (`rag_evals --version 2`, F05-T03 owner step 12) was killed by the kernel twice
(`OOMKilled=true`, exit 137): the eval process took about 3.3 GB, the API about 2.2 GB and Ollama about 1.35 GB;
both load the same agent in-process (the ONNX reranker and prompt guard, LiteLLM, LangGraph). It ran only with the
API stopped. The nightly run (`zorzo-nightly-eval.timer`) and F05-T05's ingest and smoke runs would hit the same
limit with the API up.

**Owner's decision (2026-12-23):** a swap file on the VPS, set up by `infra/provision.sh`, and the nightly eval every
night beside the running API; the API is never stopped for an eval run. Weekly runs with the API stopped were
considered and set aside: a weekly outage on the status page, a stuck run leaving the API down, and up to a week to
notice a free model gone bad.

**Decisions owned:**
- The swap file's size (4 GB proposed) and `vm.swappiness` (low, so the API's pages stay in RAM).
- Whether the compose file also sets per-service memory limits.

**Decisions consumed from other tasks:** F05-T03's `infra/provision.sh` (idempotent, a re-run settles only what is
missing).

**Blocked by:** none. **Blocks:** F05-T05's enabling of `zorzo-nightly-eval.timer` and its ingest and smoke runs on
the VPS.

- [ ] **AC1** · `provision.sh` creates and enables the swap file and sets `vm.swappiness`, and a re-run leaves them
  unchanged; checked by the provisioning tests.
- [ ] **AC2** · On the VPS, a pre-release eval run completes with the API, the dashboard and Ollama up, with no
  OOM kill (`docker inspect` and `free` recorded in this task folder).
