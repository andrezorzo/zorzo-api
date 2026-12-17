# F02-T26 review nits

Found by the reviews of the branch; never fixed in this task (AGENTS.md, "Review findings").

## Simplify (2026-12-12)

| File | Problem | Suggested fix |
| --- | --- | --- |
| `apps/evals/src/rag_evals/__main__.py` `_check_results_path` | Repeats the setup steps of `write_results` (`mkdir`, `mkstemp` with the same prefix), so the pre-check and the real write can drift apart. The plan's "Results path" decision puts the check in the app, because `stage.py` is F02-T25's. | A `check_writable(path)` next to `write_results` in `rag_core.evals.stage`, which `write_results` also uses for its setup. **Status (F05-T17):** fixed in zorzo-api #298 |
| `packages/core/src/rag_core/adapters/run_budget.py` | Still rounds the spend with the literal `round(self.spent, 6)`, while `SPENT_DECIMALS` now lives in `rag_evals/wiring.py`. | One constant or rounding helper next to `RunBudget`, used by both. **Status (F05-T17):** fixed in zorzo-api #298 |
| `apps/evals/src/rag_evals/probe.py` `probe_candidate` | After the sources check moved to the commands, it is a thin pass-through (`candidate_key` plus `run_probe`). | Callers use `run_probe` directly. **Status (F05-T17):** fixed in zorzo-api #298 |
| `apps/evals/src/rag_evals/probe.py` `run_probe` | `selected` and `singles` are two parallel lists over the same cases. | One list of `(name, case, single)`. **Status (F05-T17):** fixed in zorzo-api #298 |
| `apps/evals/src/rag_evals/__main__.py` `main` | An `OSError` is wrapped in a `ValueError` only to fit `refuse`'s message. | Let `refuse` take a message, or raise a dedicated error type from `_check_results_path`. **Status (F05-T17):** fixed in zorzo-api #298 |
| `packages/core/src/rag_core/evals/runner.py` `run_eval(langs=...)` | Nothing checks that `langs` covers the selected cases. | A value type returned by `check_sources` that `run_eval` accepts; or a `KeyError` guard. **Status (F05-T17):** dropped (owner, 2026-12-17): a coverage check adds a refusal `run_eval` doesn't make today. One decision with A62 |
| `packages/core/src/rag_core/services/gateway.py` `wait_out_cooldown` | `_warn_tries_ended` reads `gateway.cooldowns()` again for the cooldown's end. | `wait_out_cooldown` returns the end (or None) instead of a bool (F02-T27's file). **Status (F05-T17):** dropped (owner, 2026-12-17): returning the end changes the `probe_tries_ended` log line (`cooldown_until`). One decision with A64 |

## Code review high, round 1 (2026-12-12)

| File | Problem | Suggested fix |
| --- | --- | --- |
| `apps/evals/src/rag_evals/__main__.py` `_check_results_path` | `exc.strerror` drops the cause: a parent that is a regular file prints `File exists`; a read-only folder prints `Permission denied`. It also leaves new empty folders when the run is refused later. | Build the message from the exception's class and `filename`; move the probe next to `write_results`. **Status (F05-T17):** dropped (owner, 2026-12-17): a message from the exception's class and file name changes the refusal text an operator reads |
| `apps/evals/src/rag_evals/probe.py` `_main` | The `ConfigError` refusal (plan-approved, F02-T14 L36) has no test. | A probe test with `EMBEDDER=fake` outside `APP_ENV=local`. **Status (F05-T17):** fixed in zorzo-api #298 |
| `packages/core/src/rag_core/evals/runner.py` `run_eval(langs=...)` | A `langs` that doesn't cover the selected cases fails with a `KeyError` after model calls started. | Validate coverage and raise `MissingSourcesError`, or a value type from `check_sources`. **Status (F05-T17):** dropped (owner, 2026-12-17): as A58 |
| `apps/evals/src/rag_evals/agreement.py` `summary` | It now takes the spend already rounded, so another caller passing `budget.spent` prints float noise. | Round inside `summary`, or pass the budget. **Status (F05-T17):** fixed in zorzo-api #298 |
| `apps/evals/src/rag_evals/probe.py` `_warn_tries_ended` | Re-reads the cooldown after `wait_out_cooldown` said False, so it can print `cooldown_until=None`; the `PROBE_FORCE_ATTEMPTS` end logs nothing. | `wait_out_cooldown` returns the end it used (F02-T27's file); log both end reasons in one place. **Status (F05-T17):** dropped (owner, 2026-12-17): as A59; logging both end reasons adds a line |
| `apps/evals/src/rag_evals/__main__.py` `RunOptions`, `_run_options`, `_layers` | Indirection that exists for the test (plan-fixed). | Drop it if the pause test is rebuilt over the stubbed `_main`. **Status (F05-T17):** kept: the item says it is plan-fixed and stays while the pause test is built this way. |
| `packages/core/src/rag_core/evals/agreement.py` `Share.rounded`, `Share.percent` | Output formatting in the core dataclass (plan-fixed, F02-T15 L9, rule A). | Keep the helpers in `rag_evals.agreement`. **Status (F05-T17):** kept: plan-fixed (F02-T15 L9, rule A), as the item says. |

## Code review high, round 2 (2026-12-12, the `**vars(options)` fix)

| File | Problem | Suggested fix |
| --- | --- | --- |
| `apps/evals/src/rag_evals/__main__.py` `_main` | `**vars(options)` ties each `RunOptions` field to a `run_eval` keyword by name only; a field `run_eval` lacks fails at run time with `eval_failed error=TypeError`. | A test that every `RunOptions` field is a `run_eval` parameter, or explicit keywords. **Status (F05-T17):** fixed in zorzo-api #298 |
