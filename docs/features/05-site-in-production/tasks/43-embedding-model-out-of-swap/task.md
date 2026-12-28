# 43: The embedding model stays out of swap

**Status:** in progress

**What to build:** The cache step, one embedding call to Ollama's `bge-m3`, took 0.1 to 3.6 s in production
(questions 1 to 6 of `questions_log`, 2026-12-27), while a warm call on the VPS takes about 0.2 s (p50 192 ms;
the first call after a pause 831 ms). On 2026-12-27 Ollama's `llama-server` process had 469 MB of its 1.3 GB in
swap while the VPS had 3.2 GB of RAM free and `vm.swappiness` was already 10 (F05-T30): pages pushed out under an
earlier memory peak (an eval run, the provision) stay in swap until a question touches them. Find why they go out
and keep the model in RAM without starving the API or the eval run that F05-T30 sized the swap for.

**Decisions owned:** how the model is held in RAM (Ollama's `use_mlock`, a memory reservation in the compose
file, or another way) and what it costs the rest of the VPS.

**Decisions consumed from other tasks:** the swap file and `vm.swappiness` (F05-T30); `OLLAMA_KEEP_ALIVE` (LLD
"Environment variables").

**Blocked by:** none.

- [ ] **AC1** · After an eval run on the VPS, the `llama-server` process has no pages in swap, with the before and
  after in a record in this folder.
- [ ] **AC2** · The cache step's latency on the first question after an hour idle is within 2x of a warm call,
  measured on the VPS and recorded in this folder.
