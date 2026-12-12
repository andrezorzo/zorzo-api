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

## Code review high, round 1 (2026-12-12)

| File | Problem | Suggested fix |
| --- | --- | --- |
| `apps/evals/src/rag_evals/__main__.py` `_check_results_path` | `exc.strerror` drops the cause: a parent that is a regular file prints `File exists`; a read-only folder prints `Permission denied`. It also leaves new empty folders when the run is refused later. | Build the message from the exception's class and `filename`; move the probe next to `write_results`. |
| `apps/evals/src/rag_evals/probe.py` `_main` | The `ConfigError` refusal (plan-approved, F02-T14 L36) has no test. | A probe test with `EMBEDDER=fake` outside `APP_ENV=local`. |
| `packages/core/src/rag_core/evals/runner.py` `run_eval(langs=...)` | A `langs` that doesn't cover the selected cases fails with a `KeyError` after model calls started. | Validate coverage and raise `MissingSourcesError`, or a value type from `check_sources`. |
| `apps/evals/src/rag_evals/agreement.py` `summary` | It now takes the spend already rounded, so another caller passing `budget.spent` prints float noise. | Round inside `summary`, or pass the budget. |
| `apps/evals/src/rag_evals/probe.py` `_warn_tries_ended` | Re-reads the cooldown after `wait_out_cooldown` said False, so it can print `cooldown_until=None`; the `PROBE_FORCE_ATTEMPTS` end logs nothing. | `wait_out_cooldown` returns the end it used (F02-T27's file); log both end reasons in one place. |
| `apps/evals/src/rag_evals/__main__.py` `RunOptions`, `_run_options`, `_layers` | Indirection that exists for the test (plan-fixed). | Drop it if the pause test is rebuilt over the stubbed `_main`. |
| `packages/core/src/rag_core/evals/agreement.py` `Share.rounded`, `Share.percent` | Output formatting in the core dataclass (plan-fixed, F02-T15 L9, rule A). | Keep the helpers in `rag_evals.agreement`. |

## Code review high, round 2 (2026-12-12, the `**vars(options)` fix)

| File | Problem | Suggested fix |
| --- | --- | --- |
| `apps/evals/src/rag_evals/__main__.py` `_main` | `**vars(options)` ties each `RunOptions` field to a `run_eval` keyword by name only; a field `run_eval` lacks fails at run time with `eval_failed error=TypeError`. | A test that every `RunOptions` field is a `run_eval` parameter, or explicit keywords. |
