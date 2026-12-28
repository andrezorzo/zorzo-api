# 42: The guard reads the question, not 512 tokens

**Status:** in progress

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

- [x] **AC1** · A short question reaches the model at its own length, not padded to `MAX_TOKENS`, and a question
  longer than `MAX_TOKENS` is still cut to it (unit test).
- [ ] **AC2** · On the VPS, the guard's p50 over the same set of short questions drops below 300 ms, with the
  numbers in a record in this folder.

## Plan

**Size:** small: one line of `packages/core` and its unit test in zorzo-api; no contract, LLD rule, dependency or
high-tier file. LLD "Libraries" says nothing about padding, so no document changes.

### AC1

**Mark:** unit test

**Scenario:** Given a `tokenizer.json` whose padding is fixed at 512 tokens, as the pinned export ships it, when
`_open` loads it and encodes a short question, then the encoding has the question's own length, with an attention
mask of ones; and when it encodes a text longer than `MAX_TOKENS`, then the encoding has exactly `MAX_TOKENS` ids.

**Planned test:** unit, `tests/core/test_prompt_guard.py`, "a short question is not padded to the model's maximum"
and "a question past the maximum is still cut to it". The fixture builds a small word-level tokenizer with the
`tokenizers` library, sets its padding to a fixed length of 512 and saves it as `tokenizer.json` in `tmp_path`;
`shared.import_onnxruntime` is monkeypatched to a fake whose `InferenceSession` takes any path, so `_open` runs
without the 1 GB model. Red first: today the short question comes back with 512 ids.

### AC2

**Mark:** document

**Scenario:** Given the change deployed to the VPS, when a script run in the `api` container times
`PromptGuardClassifier.score` on the four questions of the 2026-12-27 investigation (two benign, two attacks, in
English and Portuguese), 30 runs after one warm-up, then the record `guard-latency.md` in this folder shows a p50
under 300 ms, the before numbers of the investigation (padded: p50 1609 ms at 2 threads) and the scores of the four
questions unchanged. The reviewer reads the record.

## Decisions

- **The fix:** `tokenizer.no_padding()` in `_open`, right after `enable_truncation`, with a comment on why (the
  export ships fixed padding). Padding is useless here: `score` sends one question at a time, never a batch, so
  there is nothing to align, and the attention mask already ignored the padded positions, which is why the scores
  don't move (difference 0.0 on the four questions, measured on the VPS on 2026-12-27).
- **Threads stay as they are** (`GUARD_SLOTS = 2`, half the CPUs each): measured on the VPS, 4 threads gained 13%
  over 2 on a padded question, and two slots keep two visitors from queuing behind each other.
- **The seam is `_open`,** not a new helper: it is where the tokenizer's settings are decided, and the fake
  onnxruntime keeps the test off the model file.
- **AC2 closes after the deploy:** the code PR merges with AC1 checked and the Status "in progress"; once the
  merge reaches the VPS, a records PR adds `guard-latency.md`, checks AC2 and sets the Status "done" (as F05-T38's
  AC3 did). The script lives in the scratchpad, not the repo; the record gives its method.
- **Out of scope:** the cache step's latency (F05-T43); the local reranker, which doesn't use `Tokenizer.from_file`.

## Files and interfaces

- `packages/core/src/rag_core/adapters/prompt_guard.py`: `_open` turns padding off. No interface changes.
- `tests/core/test_prompt_guard.py`: the two AC1 tests and their fixture.

## Existing tests that change

None.

## Data change

None.

## Updated documents

None.
