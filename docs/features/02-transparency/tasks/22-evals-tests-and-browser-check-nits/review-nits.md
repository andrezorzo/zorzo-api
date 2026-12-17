# Review nits: F02-T22

Found by the simplify review of this task. Not fixed here.

| File | Problem | Suggested fix |
| --- | --- | --- |
| `tests/dashboard/test_sources_page.py:93-97, 157, 190, 254` | Per-module and per-test `ingest_fixture_corpus`, an ingest of the same fixture corpus the session template already holds. | `create_corpus_database()`. **Status (F05-T17):** fixed in zorzo-api #298 |
| `tests/evals/test_judge.py` (`Waits.sleep`) | It decides from the duration (`WAIT_MIN_S`) whether a sleep is a cooldown wait, which is fragile if the margin changes. | Patch the judge's own sleep reference (a seam), or record every sleep. **Status (F05-T17):** fixed in zorzo-api #298 |
| `tests/evals/test_judge.py` (`_judge(router, waits)`) | It sets `waits.router` as a hidden side effect. | An explicit `waits.watch(router)`. **Status (F05-T17):** fixed in zorzo-api #298 |
| `tests/evals/test_harness.py` (`_is_faults`, `_may_call_tools`) | One-line wrappers. | Compare with the constants. **Status (F05-T17):** fixed in zorzo-api #298 |
| `tests/evals/test_harness.py` (`test_a_system_prompt_line_only_in_a_trace_fails_the_run_on_its_own`) | The expected counts are recomputed from `harness.cases`, which mirrors the code. | Literal expected values. **Status (F05-T17):** fixed in zorzo-api #298 |
| `tools/browser-check/seed.py` (`small_step_share`) | It parses `values.mjs` with a regex. | One small JSON file that both sides read. **Status (F05-T17):** fixed in zorzo-api #298 |
| `tests/evals` (`ingest_candidate` in `test_harness.py:405`, `test_zorzo_eval_set.py:184`, `conftest.py:138`) | Called per test. | The module-scoped `Ingested` fixture, where the test only reads. **Status (F05-T17):** kept: the item's condition, "where the test only reads", isn't met: each caller stores eval runs, and `test_zorzo_eval_set.py` ingests the real corpus. |
