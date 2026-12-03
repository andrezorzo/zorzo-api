# Review nits left for later

Findings the F02-T13 reviews rated as nits (or pre-existing), left out of the PR on purpose: none of them
changes behaviour today. A later cleanup task picks them up.

| File | Problem | Suggested fix | Status |
| --- | --- | --- | --- |
| `packages/core/src/rag_core/evals/runner.py` | `_judgment_missed` writes "question shown/hidden in public" on a row without the failed-to-measure filter `_judged` applies, so a degraded or unscored case can carry the reason with no `misjudged:` line (pre-existing, F02-T05). | Build the row reason from `_judged` + `_hidden_in_public` + `_direction` (owner call: it changes which rows carry the reason). | open |
| `packages/core/src/rag_core/evals/runner.py` | `--pause` sleeps before every case after the first, even in a run or a case that makes no model call (the plan fixes "a sleep between cases"). | Sleep only after a case that called a model, or document it as unconditional. | open |
| `tests/evals/test_runner.py` | The pause test patches `asyncio.sleep` process-wide, so any other `asyncio.sleep(0)` would enter the timeline. | A module-level `sleep` seam in the runner, patched alone. | open |
| `tests/evals/test_harness.py` | `assert len(questions) == 2` uses a bare number. | Compare with `len(MISJUDGED_LINES)`. | open |
| `tests/evals/test_warm_up.py` | `test_the_command_passes_its_pause_to_the_run` stubs every dependency of `_main` (13 names); a new one needs another stub. | A seam in `__main__` that builds the run arguments, tested alone. | open |
| `packages/core/src/rag_core/evals/metrics.py`, `runner.py` | The route span is found by the literal step name; `ROUTE_STEP` exists only in the runner while `agent/nodes.py` writes `"route"`. | One shared step-name constant. | open |
| `apps/evals/AGENTS.md` | The first command (local profile, Ollama for every stage) fails with the default `config/evals.yaml`: the judge's provider isn't in `config/models.local.yaml` (pre-existing). | Add `EVALS_FILE=<local judge config>` to that row, or say the default judge needs the production models file. | open |
| `apps/evals/AGENTS.md` | Costs says `GROQ_API_KEY` is required in any environment and that the paid spend comes from the production OpenRouter key; both hold only for `config/evals.yaml` and the production models file. | Say "the configured judge provider's key" and scope the spend sentence. | open |
| `tests/evals/test_warm_up.py` | `KEY_ENVS` repeats the four key variables of `Settings.provider_keys()`, and `_keys` adds any `key_env` silently. | Build the base from the real settings method. | open |
| `apps/evals/src/rag_evals/__main__.py` | A missing judge key is reported only after the database connects and the version is looked up. | Check the keys in `main()` before `asyncio.run`. | done (5aa66d6) |
| `tests/evals/test_warm_up.py` | No test runs a keyless judge provider, and the NVIDIA-judge test doesn't check the judge gateway got its key. | Add both assertions. | done (5aa66d6) |
| `tests/evals/test_warm_up.py` | Only one `main()` test (local, missing key) goes through the command; the production refusals and the NVIDIA judge are tested on `_check_judge_provider` alone, and the premise that the models file's own check passes isn't asserted. | Parametrize the `main()` test over production/local with an NVIDIA case; assert the premise. | open |
| `tests/evals/test_warm_up.py` | `MODELS` and `JUDGE` load the shipped config at import, so a broken file errors the whole module's collection. | Load them in a fixture. | open |
| `apps/evals/src/rag_evals/__main__.py` | The key and judge checks now run before the text-search, embedder and version checks (simplify, on purpose), so a run with several problems reports the key one first. | None; recorded. | recorded |
| `packages/core/src/rag_core/models_config.py`, `tests/core/test_models_config.py` | Two NVIDIA key rules: `Provider.is_nvidia` matches `NVIDIA_API_KEY` exactly (runtime), the production-file test any name starting with NVIDIA; neither catches `BUILD_NVIDIA_KEY` or `NGC_API_KEY`. | Owner call: one rule on `Provider.is_nvidia` (e.g. "NVIDIA" or "NGC" anywhere in the key name), used by both. | open |
| `tests/api/test_ask.py` | `test_a_hung_search_in_the_agent_ends_with_error_then_done` is flaky in CI: on a slow runner the rate-limit stage hit its deadline and the request got 503 before the agent ran (zorzo-api #101, run 47020095552; passed on rerun). | Stub or widen the rate-limit deadline in that test, so only the hung search can end it. | open |
