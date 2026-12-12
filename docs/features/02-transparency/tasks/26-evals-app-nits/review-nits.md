# F02-T26 review nits

Found by the reviews of the branch; never fixed in this task (AGENTS.md, "Review findings").

## Simplify (2026-12-12)

| File | Problem | Suggested fix |
| --- | --- | --- |
| `apps/evals/src/rag_evals/__main__.py` `_check_results_path` | Repeats the setup steps of `write_results` (`mkdir`, `mkstemp` with the same prefix), so the pre-check and the real write can drift apart. The plan's "Results path" decision puts the check in the app, because `stage.py` is F02-T25's. | A `check_writable(path)` next to `write_results` in `rag_core.evals.stage`, which `write_results` also uses for its setup. |
| `packages/core/src/rag_core/adapters/run_budget.py` | Still rounds the spend with the literal `round(self.spent, 6)`, while `SPENT_DECIMALS` now lives in `rag_evals/wiring.py`. | One constant or rounding helper next to `RunBudget`, used by both. |
| `apps/evals/src/rag_evals/probe.py` `probe_candidate` | After the sources check moved to the commands, it is a thin pass-through (`candidate_key` plus `run_probe`). | Callers use `run_probe` directly. |
| `apps/evals/src/rag_evals/probe.py` `run_probe` | `selected` and `singles` are two parallel lists over the same cases. | One list of `(name, case, single)`. |
| `apps/evals/src/rag_evals/__main__.py` `main` | An `OSError` is wrapped in a `ValueError` only to fit `refuse`'s message. | Let `refuse` take a message, or raise a dedicated error type from `_check_results_path`. |
| `packages/core/src/rag_core/evals/runner.py` `run_eval(langs=...)` | Nothing checks that `langs` covers the selected cases. | A value type returned by `check_sources` that `run_eval` accepts; or a `KeyError` guard. |
| `packages/core/src/rag_core/services/gateway.py` `wait_out_cooldown` | `_warn_tries_ended` reads `gateway.cooldowns()` again for the cooldown's end. | `wait_out_cooldown` returns the end (or None) instead of a bool (F02-T27's file). |
