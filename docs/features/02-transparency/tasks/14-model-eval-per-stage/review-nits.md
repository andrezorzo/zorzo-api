# Review nits — F02-T14

Nits from the simplify and code-review rounds of zorzo-api `feature/f02-t14-model-eval` and zorzo-site
`feature/f02-t14-blog`, kept for a later cleanup task (AGENTS.md, "Review findings").

| File | Problem | Suggested fix |
| --- | --- | --- |
| zorzo-site `tools/build_posts.py` validator (`_optional`, `_one_of`, `where.rstrip('.')`) | path built by string surgery in three places | pass the path as a list and join once at raise time **Status (F02-T18):** obsolete: F05-T01 retired the file. |
| zorzo-site `tools/build_posts.py` `_page()` / index | `<tag class="{lang}" lang="{attr}">` repeated ~5 times; `title_en`/`title_pt` identical in the index | a `_lang_tag` helper; one title argument when both match **Status (F02-T18):** obsolete: F05-T01 retired the file. |
| zorzo-site `tools/build_posts.py` language switch | the lang/localStorage contract is written in index.html, i18n.js and the generated pages | extract a small `assets/js/lang.js` both load **Status (F02-T18):** obsolete: F05-T01 retired the file and the in-place language switch (one language per page). |
| zorzo-site `tools/docgen.py` `read_reviewed` / `read_link_hosts` | second parse path for front matter with no body; `TypeError` raised to jump to `except` | append "\n" before the partition; validate after the load **Status (F02-T18):** obsolete: F05-T01 retired the file. |
| zorzo-site `tests/e2e/blog.spec.ts` brain hub | `toPass` loop of guessed clicks plus `dispatchEvent` for the moving card | freeze the sway in the test (reduced motion, if the brain honours it) and use real clicks **Status (F02-T18):** re-checked after F05-T01: `blog.spec.ts` was kept with the same brain-hub steps; still open. **Status (F02-T21):** fixed: the hub tests freeze the brain with the page clock (`openStillCard`) and use real `click()`s; no change in `src/`, in zorzo-site #<n>. |
| zorzo-site `tests/tools/test_build_posts.py` `_drop`/`_set`, `set_front`/`edit_results` | variadic path-plus-value helper; two read-change-write near-duplicates | per-case lambdas; one `edit(path, fn)` **Status (F02-T18):** obsolete: F05-T01 retired the file. |
| zorzo-site `.github/workflows/corpus-sections.yml` | `cache-dependency-glob` lists the tool files, so any edit misses the cache | narrow the glob to the dependency pins **Status (F02-T18):** obsolete: F05-T01 retired the file. |
| zorzo-site `tools/build_posts.py` `_number` / `read_results` | a huge JSON int (OverflowError in `math.isfinite`) or deep nesting (RecursionError) crashes with exit 1, which `--check` reads as "stale" | check ints without `math.isfinite`, catch RecursionError, map to RefusedError (exit 2) **Status (F02-T18):** obsolete: F05-T01 retired the file. |
| zorzo-site `tools/build_posts.py` TEXT | the blog's interface text lives in Python, not i18n.js (site AGENTS.md "Code practices"); the blurb copies i18n.js's; "p50 / p95 ms" and "ok" in one form | record generated pages as an exception in the LLD, or take the strings from one source **Status (F02-T18):** obsolete: F05-T01 retired the file; the blog's text is in `src/i18n/en.json` / `pt.json`. |
| zorzo-site `tools/build_posts.py` provenance line | the round's distinct commits and config hashes are one flat list, not tied to rows | show commit and config per row or per stage **Status (F02-T18):** F05-T01 retired the file but carried the behavior over to zorzo-site `src/components/Results.astro`; still open there. **Status (F02-T28):** sent to F02-T32: the results table would show commit and config per row **Status (F02-T32):** fix in F02-T37 **Status (F02-T37):** fixed in zorzo-site #34 |
| zorzo-site `tools/build_posts.py` index order | same-date rounds sort by slug in reverse, not by publication | an order key in front matter, or document the tie-break **Status (F02-T18):** F05-T01 retired the file but carried the behavior over to zorzo-site `src/lib/blog.mjs`; still open there. **Status (F02-T28):** fixed in zorzo-site #32 (tie-break documented in `src/lib/blog.mjs` and `docs/lld.md` "Blog") |
| zorzo-site `tools/build_posts.py` `build_pages` | a stray dot-directory in blog/rounds/ (e.g. `.ipynb_checkpoints`) stops the build | skip dot-directories or names not matching ROUND_NAME, with a warning **Status (F02-T18):** obsolete: F05-T01 retired the file; the content collections' glob skips dot-directories. |
| zorzo-site `tests/e2e/data.spec.ts` › "keeps the question box when the published data fails" | failed once in a full Playwright run during F02-T14, then passed 3/3 (file untouched by the branch) | look for a race in the published-data failure path **Status (F02-T18):** accepted risk, see `residual-risk.md`; look again if it recurs after F05-T01. |
| zorzo-site `tools/build_posts.py` run-date check | only an upper bound: a results file from an older round copied into a newer folder validates | a lower bound (round within N days before the post), or accept **Status (F02-T18):** F05-T01 retired the file but carried the behavior over to zorzo-site `src/content.config.ts`; still open there. **Status (F02-T28):** sent to F02-T32: the build would refuse a results file older than the round **Status (F02-T32):** accepted risk (residual-risk.md) |
| zorzo-site `tools/build_posts.py` `_metric_cell` | differences under ~5e-7 still print equal after MAX_DECIMALS; extra digits also apply to passing values while the LLD says "misses" | a marker when the cap is hit; align LLD wording with the loop **Status (F02-T18):** F05-T01 retired the file but carried the behavior over to zorzo-site `src/components/Results.astro` `metricCell`; still open there. **Status (F02-T28):** sent to F02-T32: `metricCell` would mark the decimal cap, and the LLD wording would change **Status (F02-T32):** accepted risk (residual-risk.md) |
| zorzo-site `docs/lld.md` "Blog" | restates zorzo-api's results-file contract (eval_set shape, hash, types) against the site AGENTS.md rule | point to zorzo-api LLD "6.12 Eval run" / `StageResults` **Status (F02-T18):** re-checked after F05-T01: the rewritten LLD "Blog" still lists the results-file fields; still open. **Status (F02-T28):** fixed in zorzo-site #32 (points to zorzo-api LLD "6.12 Eval run", "Stage-candidate run") |
| zorzo-site `tools/build_posts.py` `_number_text` | a tiny negative value prints "-0" | normalize "-0" to "0" or refuse negative metric values **Status (F02-T18):** F05-T01 retired the file but carried the behavior over to zorzo-site `src/components/Results.astro` `float`; still open there. **Status (F02-T28):** sent to F02-T32: "-0" would print as "0" **Status (F02-T32):** accepted risk (residual-risk.md) |
| `packages/core/src/rag_core/agent/graph.py` `run_steps`, `nodes.answer_contract_step` | probe-only entry points live in production core (kept there because the import contract keeps langgraph inside `rag_core.agent`) | revisit if the contract allows an evals-side runner **Status (F02-T27):** obsolete: they moved to `apps/evals` `probe.py` (`_run_steps`, `_answer_contract_step`) in `287c88b`; only `answer_prompt`, which `answer_step` uses, stays in core. |
| `packages/core/src/rag_core/services/gateway.py` call recording | recording threaded through the gateway behind `record_calls`, not a `RecordingModels` decorator | a decorator for latency/429/timeout plus one miss hook from the gateway **Status (F02-T27):** sent to F02-T32: a `RecordingModels` decorator measures the Router call alone, so the recorded latencies of an eval run (the stage results files) would change. |
| `apps/evals/src/rag_evals/probe.py` gate in stage mode | the probe keeps asking after the candidate failed, and its cases are asked again by the datasets run | stop at the first failed call when used as a gate; skip probe cases already in the run **Status (F02-T26):** sent to F02-T32: the probe would stop at the first failed call, and the stage run would skip the probe's cases, which changes the calls made, the results file's `probe` and `calls`, and the stage's metrics (changes an eval run's result). |
| `packages/core/src/rag_core/evals/stage.py` `write_results` / `adapters/local_publisher.py` | two ad-hoc atomic-write patterns | one `atomic_write(path, data)` helper **Status (F02-T25):** fixed: `atomic_write` in `rag_core/files.py`, used by `write_results` and the publisher's manifest write. |
| `tests/evals/conftest.py` `Ran.line` | fourth copy of the `{"summary"` JSON-line scan (tests/conftest.py, test_harness.py, test_ingest.py) | one `json_line(stdout, key)` helper **Status (F02-T22):** fixed. |
| `tests/evals/test_probe.py`, `test_stage_candidate.py` | each subprocess test creates, migrates and ingests its own DB | a module-scoped ingested DB for the read-only runs **Status (F02-T22):** fixed. |
| zorzo-site `tools/build_posts.py` run-date limit | a folder dated 9999-12-31 overflows `date + timedelta` with a traceback (exit 1 read as stale) | catch OverflowError and refuse **Status (F02-T18):** obsolete: F05-T01 retired the file. |
| zorzo-site `tools/build_posts.py` / `docs/lld.md` run-date comment | says a next-day run is "the same evening", but any next-UTC-day run is accepted | soften the wording, or store a UTC timestamp **Status (F02-T18):** F05-T01 retired the file but carried the behavior over to zorzo-site `src/content.config.ts` and `docs/lld.md` "Blog" ("a run late in his evening"); still open there. **Status (F02-T28):** fixed in zorzo-site #32 |
| zorzo-site `tools/build_posts.py` `_stage_table` | the run date has no UTC label and can read as after the post | label the column UTC **Status (F02-T18):** F05-T01 retired the file but carried the behavior over to zorzo-site `src/components/Results.astro` (the run column); still open there. **Status (F02-T28):** sent to F02-T32: the run column would get a UTC label **Status (F02-T32):** fix in F02-T37 **Status (F02-T37):** fixed in zorzo-site #34 |
| zorzo-site `tools/build_posts.py` refusal text | "at most N day" not pluralized; same text when round isn't a date | word it "no later than <date>" **Status (F02-T18):** F05-T01 retired the file but carried the behavior over to zorzo-site `src/content.config.ts` `checkResults`; still open there. **Status (F02-T28):** sent to F02-T32: the build's refusal text would change, and since F02-T21 `tests/build/content.test.mjs` pins it **Status (F02-T32):** accepted risk (residual-risk.md) |
| `packages/core/src/rag_core/evals/stage.py` `candidate_entry` | same provider/model with params in one stage and none in another refuses to start, though the candidate is pinned to one stage | prefer the pinned stage's entry's params **Status (F02-T25):** sent to F02-T32: a candidate whose entries differ only by params would start with the pinned stage's params. Today it is refused. |
| `apps/evals/src/rag_evals/probe.py` `_main` | broad `except Exception` swallows `ConfigError` from `open_run`, so the refusal reason isn't printed | `except ConfigError: raise` before it, as `__main__` does **Status (F02-T26):** fixed. |
| `packages/core/src/rag_core/services/gateway.py` recorded latency | includes `_note_cooldowns`, the paid settle and, for streams, the consumer's time between chunks | take the end time right after the provider await or the last chunk **Status (F02-T27):** sent to F02-T32: ending the measure at the Router call would change the recorded latencies of an eval run. |
| `packages/core/src/rag_core/services/gateway.py` `_relay` | a stream closed by its consumer (GeneratorExit/cancel) after it started is not recorded | record it as `other` before re-raising **Status (F02-T27):** sent to F02-T32: recording a consumer-closed stream as `other` would add rows to the eval call records. |
| `apps/evals/src/rag_evals/probe.py` `_line` | the probe line has no separate `answered` field (plan: answered, valid, tokens, seconds) | print `answered=yes/no` **Status (F02-T26):** sent to F02-T32: each probe line would gain `answered=yes/no`, which changes the line format `apps/evals/AGENTS.md` documents ("Commands"), a high-tier edit. |
| `packages/core/src/rag_core/services/gateway.py` `FailureKind`, `FAILURE_KINDS`, `Outcome` | module constants defined after `Why`/`_reason`, not after the imports; `Outcome` repeats "ok" instead of `OK` | move them up next to `STREAM_CALL`/`OK` **Status (F02-T27):** fixed in zorzo-api #254: they sit with the constants after the imports, and `OK` is typed `Outcome`. |
| `apps/evals/src/rag_evals/__main__.py` `_stage_run` | the budget check comes before the probe verdict, so a real candidate failure is discarded when another stage's paid fallback was refused during the probe | write the failed-probe results when the candidate's own calls already failed **Status (F02-T26):** sent to F02-T32: a probe the budget stopped would write a results file when the candidate's own calls failed; today it writes none and prints the stopped summary. |
| `packages/core/src/rag_core/services/gateway.py` `schema_missed` | trusts that `Completion.record` indexes this gateway's list; a Completion from another recording gateway would re-tag an unrelated record | carry an owner token with the index **Status (F02-T18):** dropped: fixed by c9c0451 (the back-channel is gone; the caller's `valid` callback records a schema miss). |
| `packages/core/src/rag_core/evals/stage.py` `probe_entry` | a model free in one stage and paid in another is refused with "different entries" (unclear) | probe it as paid; clearer message **Status (F02-T25):** sent to F02-T32: a model free in one stage and paid in another would be probed as paid. Today it is refused, and the message would change. |
| `apps/evals/src/rag_evals/probe.py` source check | the probe command checks every golden/multi_turn case's sources, not only the four PROBE_CASES; the test name says "a probe case" | filter to PROBE_CASES, or rename the test **Status (F02-T26):** fixed. |
| `packages/core/src/rag_core/evals/stage.py` `candidate_entry` | a candidate paid in another stage gets the "must be a free entry" message, though it is free in some chain | its own message: "is paid in some stage of the models config" **Status (F02-T25):** obsolete: since `e1c7263` (F02-T14), `candidate_entry` goes through `probe_entry`, which refuses such a model first ("different entries"; that message is F02-T14.3). The free check now sees only a model paid in every chain. |
| `tests/evals/test_stage_candidate.py` mixed free/paid test | builds the config with `model_copy`/`with_stage`, skipping the ModelsConfig validators | build with `Stage(...)` or re-validate the dump **Status (F02-T22):** fixed. |

## bugfix/answer-language-names (simplify, 2026-12-03)

- `domains/zorzo/src/domain_zorzo/prompts/answer.md`: the language names (`en` English, `pt` Brazilian
  Portuguese) are written into the domain's prompt text. Suggested fix, when a second domain or language
  appears: a `name` per entry of `languages` in `domain.yaml`, passed to the answer prompt as a slot.
  **Status (F02-T27):** kept: its condition ("when a second domain or language appears") isn't met: zorzo still has one domain and two languages.
- `tests/core/test_prompts.py`: a language the domain adds fails the new test with a bare `KeyError` from
  `names[code]`. Suggested fix: assert `code in names` with a message naming `answer.md`.
  **Status (F02-T21):** fixed: `assert code in names` with a message before `names[code]`, in zorzo-api #<n>.
- `tests/core/test_prompts.py` and `answer.md`: the code-to-name mapping is written in both. Suggested fix: the
  domain-level `name` above, which the test then reads.
  **Status (F02-T27):** kept: its fix is the `name` of the language-names item above, whose condition isn't met.
  **Status (F02-T46):** fixed: `domain.yaml` names each language in `language_names`, which the test reads
  instead of its own map (`answer.md` keeps its names, the item above stays kept), in zorzo-api #<n>.
- `tests/core/test_prompts.py`: the module docstring covers only F01-T07 AC4 (length). Suggested fix: widen it
  to the language rule.
  **Status (F02-T21):** fixed: the docstring covers the language rule, in zorzo-api #<n>.
- `docs/lld.md` 6.3: the rule "an answer only in the run's language, whatever the passages' or question's" lives
  only in the prompt and its test. Suggested fix: one line in 6.3 through the lld skill.
  **Status (F02-T19):** fixed: LLD 6.3 has an "Answer language" line.
- `domains/zorzo/src/domain_zorzo/prompts/answer.md`: "whatever language the passages use" and the superlatives
  rule ("quoted word for word") pull apart in a cross-lingual answer. Suggested fix: allow a translated
  superlative, or drop it when it can't be quoted in `$language`.
  **Status (F02-T27):** sent to F02-T32: the answer prompt's text would change, and with it the answers.

## Probe tolerance (simplify, 2026-12-03)

- `apps/evals/src/rag_evals/probe.py` `ask_all`: a kind that ran in the cases but failed is forced again in the
  same pass (one more chain per language), on a rate-limited entry likely another 429. Kept: the rule needs a
  valid answer per kind and language, and the re-ask is the only way to get one.
  **Status (F02-T26):** kept: the item records the decision ("Kept: the rule needs a valid answer per kind and language").
- `tests/evals/test_probe.py` `_asked`: the `type: ignore[arg-type]` on `outcome` could go with the triple typed
  as `Outcome`.
  **Status (F02-T22):** fixed.
- `apps/evals/src/rag_evals/probe.py` `probe_problems`: re-asks add to the share's denominator, so failed first
  tries are diluted (2 of 8 fail, both re-asks valid: 2 of 10 passes). Kept per the LLD wording ("every failed
  try counts toward the share"); revisit if the share should count first tries only.
  **Status (F02-T26):** kept: the item keeps it per LLD section 3 "Configuration" ("Every failed try counts toward the share"); its condition, "if the share should count first tries only", is not met.
- `apps/evals/src/rag_evals/probe.py` `_cooled_down`: rebuilds the entry id from `ActiveCooldown` fields by hand
  (`entry_id` takes an `Entry`). Suggested fix: an `ActiveCooldown.entry_id` property.
  **Status (F02-T26):** obsolete: `_cooled_down` is gone. F02-T15 moved the wait to `rag_core.services.gateway.wait_out_cooldown`, which matches each cooldown's own `entry` id.
- `tests/evals/test_probe.py` `test_a_forced_call_that_fails_once_is_asked_again`: sleeps through the fake's
  1 s cooldown, and no test covers a cooldown past `PROBE_COOLDOWN_WAIT_MAX_S` ending the tries. Suggested fix:
  monkeypatch the wait and add a 30 s `rate_limited` case with the cap lowered.
  **Status (F02-T22):** sent to F02-T32: the probe runs as a subprocess and its wait and cap are not injectable; a test needs a seam in production code.
  **Status (F02-T32):** accepted risk (residual-risk.md)
- `apps/evals/src/rag_evals/probe.py` `ask_all`: when `_cooled_down` returns False (a cooldown past the cap) the
  tries end with no line saying why. Suggested fix: a probe line or warning naming the cooldown's end.
  **Status (F02-T26):** fixed.
- `tests/evals/test_probe.py`: no test makes the first forced try wait out a cooldown left by the case runs.
  **Status (F02-T22):** fixed.
- `apps/evals/src/rag_evals/probe.py` constants comment and `docs/lld.md` values row: still say "a new try"
  waits; every forced try does. Also the cap is checked before `COOLDOWN_MARGIN_S` (up to 121 s), the wait and
  `pause_s` add up, and a 401/404 cooldown is waited out three times per language. `docs/lld.md` line 404 needs
  a rewrap.
  **Status (F02-T19):** fixed: the `probe.py` comment and the LLD `PROBE_COOLDOWN_WAIT_MAX_S` row say every forced try waits, the cap is checked before the 1 s margin, the wait adds to `--pause`, and a 401 or 404 cooldown is waited out on each try; the LLD paragraph is rewrapped.

## Simplify pass (2026-12-07)

| File | Problem | Suggested fix |
| --- | --- | --- |
| zorzo-site `tools/build_posts.py` `_page` | copies the language scripts of `index.html`, `i18n.js` and `intro.js` and the inline favicon by hand, held together by "keep in sync" comments | one shared script under `assets/js/` that both the site and the generated pages load, and a favicon file **Status (F02-T18):** obsolete: F05-T01 retired the file. |
| zorzo-site `tools/build_posts.py` `STAGES` / `FAILURE_KINDS` | a copy of `rag_core.evals.stage`'s stages and failure kinds, not tied to the fixture test the plan names | check them against the results-file fixture (or a copied field list) in `tests/tools/test_build_posts.py` **Status (F02-T18):** F05-T01 retired the file but carried the behavior over to zorzo-site `src/components/Results.astro`; still open there. **Status (F02-T21):** fixed: a build test checks `STAGES` and `FAILURE_KINDS` of `Results.astro` against the results-file fixture, in zorzo-site #<n>. |
| zorzo-site `tools/build_posts.py` `stale()` | re-tests `exists()` that `changed()` already did | let `stale()` take `changed()`'s result, or fold the two **Status (F02-T18):** obsolete: F05-T01 retired the file. |
| `config/rounds/models-*.yaml` header | says "other stages keep config/models.yaml's chains", but the files hold the pre-T14 chains (round 1's frozen inputs) | reword: the other stages hold the chains `config/models.yaml` had when round 1 ran **Status (F02-T28):** fixed in zorzo-api #208. |
| `adapters/litellm_models.py` (83, 97), `services/gateway.py` (`cooldowns`), `models_config.py` (137), `adapters/factory.py` (69), `evals/stage.py` (`probe_entry`) | `for stage in STAGES for entry in config.stage(stage).chain` repeated six times | a `ModelsConfig.entries()` yielding `(stage, entry)` **Status (F02-T27):** fixed in zorzo-api #254: `ModelsConfig.entries()`, used by those loops and `evals/stage.py`'s. |
| `apps/evals/src/rag_evals/probe.py` `ask_all` | each case's `run_eval` re-runs `check_sources`; the one-case eval set is rebuilt on every pass; `_valid(asked[this_pass:], lang)` is recomputed per call kind | check sources once and pass a flag to skip; build the one-case sets once; compute the valid set once per language and try **Status (F02-T26):** fixed. |
| `apps/evals/src/rag_evals/__main__.py` `_stage_run` | the stage's datasets' sources are checked by `probe_candidate`, then again by `run_eval` | let `run_eval` skip a check its caller already made **Status (F02-T26):** fixed. |

## code-review high (2026-12-07)

The direct `langgraph` import in `rag_evals.probe` (logged above as a packaging nit) broke the import-linter contract and was fixed in the task; the row was removed.

| File | Problem | Suggested fix |
| --- | --- | --- |
| `apps/evals/src/rag_evals/__main__.py` `_stage_run` | `--results` is first touched after the probe and the whole run: an unwritable path loses a run that already spent the day's free quota | check the results folder is writable before `open_run`, and name the path in the error **Status (F02-T18):** fix in F02-T26: check the results path is writable before `open_run`. **Status (F02-T26):** fixed. |
| `packages/core/src/rag_core/services/gateway.py` `_relay` | `valid(result.text)` runs on every production streamed answer though the API gateway never records | compute the outcome only when `self._calls is not None` **Status (F02-T27):** fixed in zorzo-api #254: `_relay` calls `valid` only when the gateway records calls. |
| `packages/core/pyproject.toml` | `Field(exclude_if=...)` (models_config.py) needs pydantic 2.12; rag-core declares `>=2.8`, and an older pydantic would put `params: null` in `config_version` | raise the bound to `pydantic>=2.12` **Status (F02-T28):** fixed in zorzo-api #208. |
| `packages/core/src/rag_core/models_config.py` `EntryParams.reasoning_effort` | any string passes; a typo loads and then fails every call to the entry | a `Literal` of the accepted values **Status (F02-T27):** sent to F02-T32: a `Literal` would make a models file that loads today stop the app, and the accepted values are a new config rule (LLD "Configuration"). |
| `config/models.yaml` / `config/evals.yaml` | the eval judge (Groq Qwen 3.8) is an entry of all three chains on one key and quota (LLD open question) | separate key or another judge model before production **Status (F02-T26):** obsolete: since F02-T15 and F02-T44 the eval judge is OpenRouter's GLM 5.3 Flash, a paid model no chain of `config/models.yaml` holds (`config/evals.yaml` header). **Status (F02-T27):** obsolete, as F02-T26 also found: the judge is OpenRouter's GLM, pinned and held by no chain (`config/evals.yaml`, F02-T44 `a944353`). |
| `packages/core/src/rag_core/services/gateway.py` `_skip` | calls skipped while the lone candidate cools down aren't recorded, so the failure rate understates a used-up quota | record skips as their own outcome, or add the skip count to the results file **Status (F02-T27):** sent to F02-T32: recording skipped calls would give the eval stats a new outcome. |
| `apps/evals/src/rag_evals/__main__.py` | stage runs pass every layer, so retrieval/generation judge calls run for metrics the results file never keeps, on the Qwen candidate's quota | pick the layers per stage **Status (F02-T26):** sent to F02-T32: a stage-candidate run would run only the stage's layers, which changes the judge calls, the spend, and the report and summary lines (changes an eval run's output). |
| `apps/evals/src/rag_evals/probe.py` `PROBE_CASES` | zorzo case ids hard-coded in the generic evals app | mark probe cases in the domain's datasets or config **Status (F02-T26):** sent to F02-T32: marking the probe cases in the domain's datasets changes the eval set version (LLD 6.12), so the next activation needs a new pre-release run (changes the eval set). |
| `apps/evals/src/rag_evals/wiring.py` `open_run` (pre-existing, merge review) | the agent gateway joins `gateways` (closed in `finally`) only after the judge gateway is built; if that build raises, the first gateway is never closed | append each gateway right after building it **Status (F02-T26):** fixed. |
