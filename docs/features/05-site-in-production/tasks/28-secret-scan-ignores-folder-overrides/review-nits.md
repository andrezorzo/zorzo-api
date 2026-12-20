# Review nits — F05-T28

Nits from the review rounds of the code (simplify, code-review high, security), for a later cleanup task.

## zorzo-api

| File | Problem | Suggested fix |
| --- | --- | --- |
| `packages/core/src/rag_core/adapters/gitleaks.py`, `tests/ingest/test_gate.py` | `--gitleaks-ignore-path` points at the shared `adapters/` folder, kept free of a `.gitleaksignore` only by a test | Move `gitleaks.toml` to a folder of its own (`adapters/gitleaks/`) and point the ignore path there |
| `tests/ingest/test_ingest.py` | The four "not a corpus document" cases each run the ingest subprocess and a fresh database | One `check(...)` test in `tests/ingest/test_gate.py` per entry, keeping one ingest test for the end-to-end refusal |
