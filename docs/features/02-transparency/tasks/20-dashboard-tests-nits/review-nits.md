# Review nits left for later

Findings the F02-T20 simplify review rated as nits, left out of the task on purpose: none of them changes
behavior. A later cleanup task picks them up.

| File | Problem | Suggested fix |
| --- | --- | --- |
| `tests/dashboard/conftest.py` `run_dashboard(drop_prefixes=...)` | One caller. `test_admin.py:105` and `test_models_file.py:105` still build "env minus a key" by hand. | `env: Mapping[str, str \| None]` with None meaning remove, or the prefix scrub as the helper's default. **Status (F05-T17):** fixed in zorzo-api #298 |
| `tests/conftest.py` `Target = str \| Connection` | Every seed helper has two modes, and who commits differs by mode. | Helpers take only a connection, plus a `db(url)` context manager at the call site (about 60 sites). **Status (F05-T17):** kept: about 98 call sites change; a redesign of the seed helpers, not a nit. |
| `tests/dashboard/test_trace_page.py:284, 1074, 1153` and `test_budget_page.py:70` | Inline `INSERT INTO public_traces`, because `insert_public_trace` has no `cost_usd`. | Add the parameter and use the helper. **Status (F05-T17):** fixed in zorzo-api #298 |
| `tests/dashboard/test_retention.py:87` | A local `seed_version` with a different signature shadows the shared name. | Rename it, or build it on the shared one. **Status (F05-T17):** fixed in zorzo-api #298 |
| `tests/api/test_trace.py:172` | A local `count_rows(url)` returns a 3-tuple and collides with the shared `count_rows(target, table)`. | Rename it, or build it from the shared one. **Status (F05-T17):** fixed in zorzo-api #298 |
| `tests/evals/test_probe.py:63`, `test_stage_candidate.py:160`, `test_agreement.py:185`, `tests/core/test_trace_store.py:58` | Hand-written `SELECT count(*)`. | `count_rows(conn, table)`. **Status (F05-T17):** fixed in zorzo-api #298 |
