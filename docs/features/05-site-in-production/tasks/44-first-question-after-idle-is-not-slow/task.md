# 44: The first question after a long idle is not slow

**Status:** to do

**What to build:** On 2026-12-29 the first question after 39 h without one (questions_log id 9, trace
`7c06242e`) took 24.7 s and ran out of time, so it got a search-only answer. The guard took 7.5 s (85 ms warm
since F05-T42) and the question's embedding took 8.5 s in Ollama (about 0.2 s warm); the cache lookup timed out
waiting for it, and rerank was skipped. A minute later the same question took about 4.5 s, with guard 465 ms and
retrieve 51 ms. In that window the guest showed no swap-in, no disk reads above an idle window, no CPU steal and no
OOM, and Ollama's model was loaded (`OLLAMA_KEEP_ALIVE=-1`, no reload in the log). So F05-T43 (Ollama out of guest
swap) does not cover this case, and its AC2 fails on it. The working hypothesis is that the host pages out the VM's
memory that stays untouched for hours, which the guest cannot see. A probe started on the VPS on 2026-12-29
(mlocked, no-swap memory regions each touched again only after 5 min, 1 h, 3 h, 6 h, 12 h and 24 h) tests it.
Keep the guard, the embedding model and the rest of the question's path warm, so a visitor never pays that first
touch.

**Decisions owned:** what the warm-up exercises (the guard, the embedding call, the database search; never a paid
model), how often, where it runs (inside the API process, a timer on the VPS, or a compose service), and that it
writes nothing a visitor's question writes (`questions_log`, the semantic cache, the dashboard's numbers).

**Decisions consumed from other tasks:** Ollama's memory limit and `OLLAMA_KEEP_ALIVE` (F05-T43, LLD "Values and
configuration" and "Environment variables"); the guard's slots and deadline (F05-T42 and the LLD).

**Blocked by:** none. The probe's result goes into the plan.

- [ ] **AC1** · The probe's result (first-touch and warm time for each idle interval) is recorded in this folder,
  with the cause it points to.
- [ ] **AC2** · On the VPS, after at least 12 h without a visitor's question, the guard and the cache step each take
  within 2x of a warm call on the first question, recorded in this folder.
- [ ] **AC3** · A warm-up run adds no row to `questions_log` or the semantic cache and makes no paid model call.
