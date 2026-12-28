# 42: The guard reads the question, not 512 tokens

**Status:** to do

**What to build:** On the VPS the guard step takes 1.4 to 8.3 s per question (questions 1 to 6 of the production
`questions_log`, 2026-12-27), most of a 10 s answer. The cause, measured on the VPS on 2026-12-27: the Prompt Guard
model's `tokenizer.json` ships with padding to a fixed length of 512, and `_open` in
`packages/core/src/rag_core/adapters/prompt_guard.py` turns truncation on but never turns padding off, so a
12-token question runs through the model as 512 tokens. With `no_padding()` the scores of four questions (two
benign, two attacks) were identical (difference 0.0) and the guard took 60 to 271 ms instead of 1.6 to 2.3 s (p50
77 ms over 30 runs at 2 threads; a 481-token question took 1354 ms). Turn padding off and prove it.

**Decisions owned:** none beyond the fix.

**Decisions consumed from other tasks:** the guard's classifier layer (F01-T08, LLD "Guard").

**Blocked by:** none.

- [ ] **AC1** · A short question reaches the model at its own length, not padded to `MAX_TOKENS`, and a question
  longer than `MAX_TOKENS` is still cut to it (unit test).
- [ ] **AC2** · On the VPS, the guard's p50 over the same set of short questions drops below 300 ms, with the
  numbers in a record in this folder.
