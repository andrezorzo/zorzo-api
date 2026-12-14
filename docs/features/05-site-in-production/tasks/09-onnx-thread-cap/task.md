# 09: The reranker's threads fit the machine

**Status:** to do

**What to build:** Nothing a visitor sees changes, except that one visitor's question no longer slows down the
others on a small server. The ONNX reranker (`packages/core/src/rag_core/adapters/onnx_model.py`) opens one thread
per core in each session, and onnxruntime doesn't read `OMP_NUM_THREADS`, so `tools/verify.sh`'s one-thread cap
leaves it out (its own comment says so). On the VPS, the reranker shares a few cores with Postgres and the API, so
an uncapped rerank competes for CPU with every other request. Found when a verification run froze the
development machine (2026-12-12); the run itself is capped by `tools/verify.sh` since then. Added after the
breakdown (owner's decision, 2026-12-14).

**Decisions owned:**
- How the session's thread counts (`intra_op_num_threads`, `inter_op_num_threads`) are set: a setting with a
  default, its name, and its value on the VPS, which depends on the machine F05-T03 hires.
- The value tests and `tools/verify.sh` use (one thread, matching the other libraries' cap).

**Decisions consumed from other tasks:**
- The VPS and its core count (F05-T03 Backend behind the tunnel).

**Blocked by:** F05-T03 Backend behind the tunnel (the machine whose cores set the value).

- [ ] **AC1** · The reranker's ONNX session uses the configured thread counts, and a run of the tests under
  `tools/verify.sh` loads it with one thread (test).
- [ ] **AC2** · The VPS value is set for its core count, and `docs/lld.md` records the setting and why
  (document).
