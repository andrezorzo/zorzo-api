# 27: Gateway, config and agent nits

**Status:** in progress

**What to build:** Nothing a visitor sees changes: the code of the model gateway, its config and the agent gets
the review nits recorded against it fixed, so later tasks start from code that reads the way the reviews asked.
The items come from every `review-nits.md` under `docs/features/` (table rows and bullets alike) whose file is
under:

- `packages/core/src/rag_core/services/`, `adapters/`, `models_config.py`, `limits.py`, the agent's nodes,
  tool loop, trace, stream and search-only path, and `config/models.yaml` and `config/limits.yaml`.

An item marked fixed, obsolete or dropped is already closed. An item task 18 moved out is not this task's. A nit
is a cleanup: if fixing one would change behavior, or a review left it to the owner, it goes to F02-T32 instead
(owner's decision, 2026-12-10; approved for this task, 2026-12-12). Added after the breakdown, from the count of
2026-12-08 (about 520 live items across 38 files; owner's decision, 2026-12-08).

**Named items from task 18** (owner's decision, 2026-12-09; behavior changes approved):
- F02-T07: core applies `blank_is_unset` to `models_file`, so a blank `MODELS_FILE=` means unset everywhere
  (behavior change).
- F02-T07 `services/gateway.py`: in search-only mode `providers_down` is never cleared; evaluate it before the
  `budget_exhausted` return (behavior change).
- F02-T13: one NVIDIA key rule on `Provider.is_nvidia`, used by the production-file test.
- F04-T02: `search_corpus` with a null argument returns the hits `retrieve` already has instead of searching again
  (behavior change).
- F02-T17 `repair_step`: a repaired answer gets the same language check and single retry as `answer_step` (behavior
  change; one more model call accepted).

**Decisions owned:**
- For each item: fix it; keep it, with the reason (its own condition is not met); mark it obsolete, with the reason
  (the code moved, the case no longer exists); or send it to F02-T32.

**Decisions consumed from other tasks:**
- Which items are not cleanup (bugs, behavior changes, items a plan left to the owner) and leave the cleanups (18,
  then 32).

**Blocked by:** 18 Triage of the review items that aren't nits. 15 Eval runs off the free quota (its items on the
gateway and the models config). Last of the cleanups: it carries the most behavior risk.

- [ ] **AC1** · Every open item in scope is fixed; kept, with the reason (the item's own condition is not met);
  marked obsolete, with the reason; or marked sent to F02-T32, with the behavior its fix would change, in the
  `review-nits.md` it came from, each with this task's id (owner's decision, 2026-12-12).
- [ ] **AC2** · No behavior changes: the full verification passes with no test's expected value changed, except
  a test the item itself asked to strengthen or one a named item's approved behavior change needs (owner's
  decision, 2026-12-12).
- [ ] **AC3** · A blank `MODELS_FILE` means unset in core, as in the dashboard: the models file is the `APP_ENV`
  default (LLD "9. Values and configuration").
- [ ] **AC4** · In search-only mode the gateway still evaluates `providers_down`, so the alert closes when a free
  `answer` entry is back (LLD "6.10 Alerts").
- [ ] **AC5** · One NVIDIA rule: `Provider.is_nvidia` matches a base URL naming NVIDIA or a key variable whose name
  holds NVIDIA or NGC (any case), and the production-file test uses it (LLD "3", "Configuration").
- [ ] **AC6** · `search_corpus` with a null argument returns the hits `retrieve` already ranked for the request,
  without searching again (LLD "6.5 Tools").
- [ ] **AC7** · A repaired answer gets the same language check and single retry as the first answer, within the
  time that leaves the judge `VERIFY_RESERVE` (LLD "6.4 Answer contract and verification", "Language check").
