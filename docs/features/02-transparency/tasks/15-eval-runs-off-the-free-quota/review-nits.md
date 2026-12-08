# F02-T15 review nits

Recorded from the simplify review (2026-12-07), for a later cleanup task.

| File | Problem | Suggested fix |
| --- | --- | --- |
| `packages/core/src/rag_core/settings.py`, `apps/evals/src/rag_evals/agreement.py` | `python -m rag_evals.agreement` never opens the database, but it reuses `start`, whose `EvalSettings` requires `DATABASE_URL`, so the owner must set a variable the command doesn't use. | Split the eval settings: a base without `database_url` for the agreement command, and the current class for the run and the probe. |
| `tests/evals/test_agreement.py`, `tests/evals/test_harness.py` | Two fake eval judges build the same reply shapes (`checks`/`backed`, `labels`/`relevant`, `stated`), one keyed on the system prompt, one on the payload keys. A judge contract change must be made in both. | Shared reply builders in `tests/evals/conftest.py`, each taking a per-claim verdict predicate. |
| `apps/evals/src/rag_evals/agreement.py` | `_value`, `_shares` and `_percent` are three small formatters over `Share`. | Methods on `Share` in core (`rounded()`, `percent()`). |
| `apps/evals/src/rag_evals/agreement.py` | The command imports `SPENT_DECIMALS` from `rag_core.evals.runner`, a presentation constant owned by the runner. | Host the spend rounding in one shared helper both use. |
| `packages/core/src/rag_core/services/gateway.py` | `complete` and `stream` each have a paid-first block and a paid-last block around the free loop. | One ordered walk, if a later change to the walk makes it worth the callback-style refactor. |
| `apps/evals/src/rag_evals/agreement.py` | The failure line rounds the agreement to `.1%` but the minimum to `.0%`, so 0.8996 against 0.90 prints "90.0% < 90%". (code-review) | Format both with the same precision. |
| `tests/evals/test_zorzo_eval_set.py`, `tests/evals/test_harness.py` | New module constants (`JUDGMENTS`, `SAMPLE_ITEMS_PER_JUDGMENT_AND_LANGUAGE`, `CONTEXT_PASSAGES`, `MIN_CLAIMS`/`MAX_CLAIMS`, `PAID_FIRST_MODELS`/`PAID_ENTRIES`/`FREE_ENTRIES`) sit between test functions, not after the imports. (code-review) | Move them to each module's constants block. |
