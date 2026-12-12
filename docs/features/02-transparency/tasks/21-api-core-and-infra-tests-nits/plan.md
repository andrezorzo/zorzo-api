# Plan for F02-T21: API, core and infra tests nits

Task: [task.md](task.md) · Spec: [spec.md](../../spec.md) · PRD: [prd.md](../../prd.md)

The task fixes, keeps with the reason, or marks obsolete every open review nit recorded against the zorzo-api
tests outside `tests/dashboard/` and `tests/evals/` (API, core, contract, schema, infra, ingest, fakes,
`tests/conftest.py`) and against the zorzo-site tests (`tests/build/`, `tests/edge/`, `tests/e2e/`). It also
carries the two named items from task 18: the flaky hung-search tests and the LangSmith settings `api_settings`
reads from the environment. The inventory below was taken on `main` at `33ff911` (2026-12-10, F05-T07's records
merged). The plan commit is the cutoff: a nit recorded after it goes to a later cleanup.

## Criteria

### AC1

**Mark:** document

**Scenario:** Given the inventory below, when the reviewer opens each source `review-nits.md` at the line the
inventory names, then every item in scope carries a status with `F02-T21`: fixed (with the zorzo-api or
zorzo-site PR); kept, with the reason (the item's own condition is not met); or obsolete, with the reason. The
count of `F02-T21` marks per file matches the inventory's count for that file (`grep -c "F02-T21" <file>`), plus
the one owner-dropped record (F05-T06 line 11, see "Decisions"). No item outside the inventory gets a `F02-T21`
mark.

### AC2

**Mark:** human review, backed by the full verification of both repos

**Scenario:** Given the task's diffs, when the full verification runs, then it passes in both repos:
- zorzo-api, from `apps/api/AGENTS.md`, "Full verification": `uv run ruff check . && uv run ruff format --check .
  && uv run mypy . && uv run pytest -q && uv run pytest -m network -q` (mypy with `DATABASE_URL` set to any
  value and `APP_ENV=local`).
- zorzo-site, the CI sequence (`.github/workflows/ci.yml`; its `AGENTS.md` has no "Full verification"
  section): `npm run build && npm run test:build && npm run build:test && npm run test:edge && npx playwright
  test`.

And when the reviewer reads the removed assertions (`git diff main...HEAD -- tests/ | grep -E '^-.*(assert|expect\()'`
in each repo), each one is either re-added unchanged elsewhere in the diff (a move or a shared helper) or
belongs to an item in the "Strengthened tests" list below. The flaky hung-search tests (A3) pass when run
alone, five runs in a row: `for i in 1 2 3 4 5; do uv run pytest tests/api/test_ask.py -k hung_search -q ||
break; done`.

**Strengthened tests** (the items that ask for a stronger or new check, so an expected value may change): A5,
A7, A11, A16, A23, A24, A25, A31, A37, A38, A39, A41, A47, A48, A49, A53, A54, S12, S14, S19, S28, S29. S8
drops the one assertion its item asks to drop (the pop-up's y). A47 and A48 may surface a corpus reference that
is already wrong: see "Decisions".

## Contract

The contract does not change: no route, SSE event or table is created, changed or removed.

## Contract verification

Nothing to verify: the contract does not change.

## Decisions

- **Scope rule.** An item is this task's when the file it names (the table's "File" cell, or the path that
  opens a bullet) is under zorzo-api `tests/` outside `tests/dashboard/` and `tests/evals/`, or under zorzo-site
  `tests/` (`build/`, `edge/`, `e2e/`; owner's decision, 2026-12-10). An item that names code in the suggested
  fix only ("add a test in `tests/core/...`") belongs to the task that owns the code it names first, unless the fix
  names a test file of this task's, which makes it a two-area row (next decision). Closed items
  (fixed, obsolete, dropped, accepted risk, or moved to another task by F02-T18) are not counted. `tests/fakes/`
  is under the rule; the one `tests/fakes/record_traces.py` item F02-T18 named for F02-T22 stays F02-T22's.
- **Two-area rows have one owner, the task whose file holds the main fix (owner's rule A, 2026-12-10).** That
  task closes the whole row and may edit the small part in the sibling's file; whichever merges second rebases.
  Rows are never split. Here:
  - this task takes the whole F04-T02 line 57 "Tests:" bullet (A58: `CountingSearches` and the constants
    mid-file in `test_tools.py`, `test_sse_schema.py`, and in F02-T22's `test_runner.py` and
    `test_trace_checks.py`) and F02-T31 line 20 (A57: PEP 8 in `test_migrations.py` and in F02-T20's
    `test_growing_table_indexes.py`);
  - this task also takes F02-T14 line 93 (S28: `Results.astro`'s copied `STAGES`/`FAILURE_KINDS`) and F05-T01
    line 32 (S29: `allowlist.mjs`'s single-tilde path). Their "File" cell is F02-T28's site code, but the whole
    suggested fix is a case in the site's build tests, so the test file holds the main fix;
  - F04-T01 line 30 (`evals/trace_checks.py` + `tests/contract/sse.py`) is F02-T26's, F02-T14 line 55
    (`test_prompts.py` + `answer.md`) is F02-T27's, F05-T01 line 27 (`headings.mjs` + `tests/build/helpers.mjs`)
    is F02-T28's. This task doesn't mark them.
- **Comment-only items and renames stay with the area (owner's rules B and C).** The comment-only items in this
  task's files are in the count (A59, S9, S10), and so are the renames and constant moves (A4, A12, A22, A34).
  F02-T19 takes none of them.
- **Owner-dropped item.** F05-T06 line 11, zorzo-site `tests/e2e/home.spec.ts` (`scroll-behavior: auto` in the
  test): the records commit appends `**Status (F02-T21):** dropped: keeps the real scroll's coverage (owner,
  2026-12-10).` to the row's last cell. Nothing changes in the code.
- **Obsolete or kept, checked before each fix.** Open the file and look for the symbol, test or line the item
  names. The item is obsolete when the symbol or test no longer exists, or the code already reads the way the
  suggested fix asks (fixed in passing by a later PR): record `obsolete: <what changed>, in <PR or commit>`. An
  item with its own condition ("if it flakes", "if the helpers grow") whose condition isn't met is kept: record
  `kept: <the condition, and why it isn't met>`. Line numbers in items are hints: match by symbol, not by line.
- **A fix that turns out to change behavior is not made.** The items that would change behavior were sorted out
  in this plan ("Sent to F02-T32"). If one more shows up during the work (the fix needs a change a visitor or an
  operator would notice: a route answer, a log line, a stored value, corpus text), don't fix it: record `kept:
  the fix would change <behavior>; for F02-T32` and list it under "Notes" in the PR for the owner. A47/A48
  (stronger corpus-reference checks) follow this rule: if the stronger check fails on the current corpus, the
  failing rows get `xfail` with the reason and the corpus fix goes in the PR notes for F02-T32.
- **Record format.** A four-column table: replace `open` in the Status cell with `fixed: <one line>, in
  zorzo-api #<n>. (F02-T21)`. A three-column table: append ` **Status (F02-T21):** <same>` to the last cell, as
  F02-T18 did. A bullet: add an indented `**Status (F02-T21):** <same>` line. A named item that already has a
  F02-T18 status keeps it and gets ` Fixed in zorzo-api #<n>. (F02-T21)` appended. A zorzo-site item names the
  zorzo-site PR (`zorzo-site #<n>`). Kept and obsolete use the same places, with their reason. The PR numbers are
  filled in the records commit, once the PRs exist.
- **One fix, two records.** The hung-search flake is recorded twice (A3 in F01-T09, A14 in F02-T13); one change
  closes both. A1 and A3 also touch the same test helper as A2.
- **Named item, hung search (A3/A14).** In `hung_search` (`tests/api/test_ask.py`), replace the gate's
  rate-limit take with a stub that refuses nothing at once
  (`monkeypatch.setattr(app.state.gate.limiter, "take", <async fn returning None>)`), so the 0.2 s request
  deadline can only be spent by the hung search. The rate limit has its own tests (`tests/core/test_rate_limit.py`,
  `tests/api/test_gate.py`), so the hung-search tests lose no coverage.
- **Named item, LangSmith settings (A16).** `api_settings` in `tests/conftest.py` sets `langsmith_api_key`,
  `langsmith_project` and `langsmith_endpoint` to `None` in its defaults (a test that wants them passes an
  override). A unit test in `tests/api/test_settings.py` sets `LANGSMITH_API_KEY` and `LANGSMITH_PROJECT` with
  `monkeypatch.setenv` and asserts `api_settings(...)` reads none of them.
- **Shared test fakes (A18–A20, A17).** The agent tests' copies move to one new module, `tests/fakes/agent.py`:
  `Recorder` (the sink recorder), `agent_context(**overrides)` and `FixedLanguage(language)`. The stub detector
  A17 asks for is `FixedLanguage(None)`. A20 replaces `English` in `tests/evals/test_runner.py` and
  `SpanishDetector` in `tests/api/test_cache.py`; the `tests/evals/` edit is the one class the item names (rule
  A). A50 (`CORPUS` in `tests/conftest.py`) touches `tests/evals/test_zorzo_eval_set.py` the same way.
- **The tool wiring helper (A35).** `create_app` and `tests/conftest.py` `build_app` build the tool registry the
  same way. A `wire_tools(state, domain: str, limits: Limits)` function in `apps/api/src/rag_api/main.py` builds
  it from the app state, and both call it. It moves code without changing what runs, and no other cleanup's
  paths cover `apps/api/`. The `ToolCalls` default in `tests/fakes/openrouter.py` moves to a per-title default
  the `build_app` fixture registers.
- **The serve port (S15).** `tools/serve.py` (F02-T28's file, rule A) learns port `0`: it binds a free port and
  prints the one it got; every port given today behaves as before, so `npm run serve` doesn't change.
- **No library.** The task builds no infrastructure.
- **Two branches, medium tier.** zorzo-api `bugfix/f02-t21-tests-nits` and zorzo-site `bugfix/f02-t21-tests-nits`,
  each its own PR naming F02-T21; tests, one move in `apps/api` and the serve port are medium tier. Each PR goes
  through the review loop of `AGENTS.md`, "Git conventions"; the nits that review finds go to this task's
  `review-nits.md`.

## Sent to F02-T32

Items in this task's files that aren't cleanups (owner's rule E, 2026-12-10). Not fixed and not marked here:
- F02-T31 line 15, `tests/schema/test_migrations.py` reversibility test (fewer migrate subprocesses): changes the
  steps the F02-T31 plan fixed.
- F02-T31 line 21, same test (pin it to 0014 when 0015 lands): the review left it to the owner; changes the
  steps the F02-T31 plan fixed.
- F04-T13 line 10, `tests/ingest/test_corpus_values.py` (gated targets into `EvalTargets` in
  `config/evals.yaml`): a `rag_core` and config change, by the item's own words for its own task.
- F04-T13 line 11, `tests/ingest/test_corpus_values.py` (value markers in the corpus): changes how the corpus
  text visitors read is written; an ingest change.
- F04-T13 line 12, `tests/ingest/test_corpus_posts.py` (symbol-based references): changes the reference format
  the corpus posts use.
- F05-T02 line 9, zorzo-site `playwright.config.ts` / `tests/edge/serve.mjs` (edge runtime from a globalSetup):
  the F05-T02 plan fixed the second web server.

## Inventory

Line numbers are on `main` at `33ff911`; match by the quoted file and symbol. "Fix" names the option chosen
when the item offers several; otherwise the item's own suggested fix applies. Paths in the source folder column
are under `docs/features/`.

### zorzo-api (59 items)

| Id | Source `review-nits.md` | Line | File and item | Fix | Commit |
| --- | --- | --- | --- | --- | --- |
| A1 | `01-grounded-answers/tasks/08-guard-decline-and-block` | 163 | `tests/api/test_ask.py` `test_sends_pings_while_idle`, `test_streams_an_error_then_done_on_a_bug` swap `app.state.embedder` | patch `embed` on the one embedder with `monkeypatch.setattr`, as `hung_search` does | 1 |
| A2 | same | 167 | `tests/api/test_ask.py` `HANG_S` | `HANG_S = 100 * HUNG_DEADLINE_S` | 1 |
| A3 | `01-grounded-answers/tasks/09-answer-cache` | 92 | hung-search flake (named) | stub the gate's rate-limit take (see "Decisions") | 1 |
| A4 | `01-grounded-answers/tasks/18-visitor-facing-review-nits` | 24 | `tests/core/test_guard.py` `PLAIN_TEXT` mid-file | move to the constants after the imports | 7 |
| A5 | `02-transparency/tasks/01-trace-page` | 14 | `tests/conftest.py` dashboard `LOGGING` never applied | new test `tests/dashboard/test_logging_config.py`: `logging.config.dictConfig(settings.LOGGING)` raises nothing (a new file, so no edit to F02-T20's files) | 7 |
| A6 | `02-transparency/tasks/03-snapshot-pull` | 12 | `tests/infra/test_systemd_units.py` retention test spells the check string | use `COMPOSE_FILE_CHECK` | 5 |
| A7 | `02-transparency/tasks/07-status` | 18 | `tests/core/test_status.py` change during a failed take | the case the item describes | 5 |
| A8 | same | 19 | `tests/core/test_status.py` `FAILED_TAKE_WATCH_S`, bare `0.9` | move the constant; name the factor | 5 |
| A9 | same | 21 | `tests/infra/test_compose.py` `check=True` hides stderr | `check=False`, assert the return code with stderr | 5 |
| A10 | same | 22 | `tests/infra/test_compose.py` `skipif` runs `docker compose version` at collection | cache it (`functools.cache`) and skip inside a fixture | 5 |
| A11 | same | 26 | `tests/infra/test_compose.py` no render with `MODELS_FILE` unset | the render case the item describes | 5 |
| A12 | `02-transparency/tasks/17-gated-misses-of-the-paid-route` | 22 | `tests/api/test_answer.py` `test_a_second_answer_that_abstains_keeps_the_first` | rename to say "abstains or has no claim" | 3 |
| A13 | `02-transparency/tasks/10-owner-removal-and-review` | 19 | `tests/api/test_trace.py` `client` teardown resets only `budget_daily` | reset `"budget_daily", "alert_states"` | 7 |
| A14 | `02-transparency/tasks/13-full-eval-run-with-trace-checks` | 23 | hung-search flake (named, same fix as A3) | A3 | 1 |
| A15 | `02-transparency/tasks/12-retrieval-scores-and-excerpt-in-the-trace` | 16 | `tests/api/test_trace.py` similarity `approx` default | explicit `abs=` named for float4 rounding | 7 |
| A16 | `03-evals/tasks/06-langsmith-snapshot-pull` | 48 | `tests/conftest.py` `api_settings` reads LangSmith settings (named) | see "Decisions" | 1 |
| A17 | `02-transparency/tasks/17-gated-misses-of-the-paid-route` | 16 | `tests/core/test_graph.py`, `test_stream_draft.py` `detector=None` | `FixedLanguage(None)` from `tests/fakes/agent.py` | 3 |
| A18 | `02-transparency/tasks/30-deadlines-after-the-answer` | 6 | `tests/core/test_answer_deadlines.py` `Recorder`, third copy | shared `Recorder` | 3 |
| A19 | same | 7 | `tests/core/test_answer_deadlines.py` `context`, third builder | shared `agent_context(**overrides)` | 3 |
| A20 | same | 8 | `tests/core/test_answer_deadlines.py` `FixedLanguage`, third detector | shared `FixedLanguage`; replaces `English` and `SpanishDetector` | 3 |
| A21 | same | 10 | `tests/conftest.py` `JUDGE_SHARE_OF_RESERVE` mid-file; `tests/core/test_limits.py` bare `5` | move the constant; compare with the loaded `timeout_judge` | 3 |
| A22 | same | 11 | `tests/conftest.py` `answer_reserve` | rename `short_reserve_limits` | 3 |
| A23 | same | 14 | `tests/core/test_answer_deadlines.py` no `ModelsUnavailableError` before the first token | the two cases | 3 |
| A24 | same | 15 | `tests/core/test_answer_deadlines.py` `RecordingGateway.complete` returns `parsed=None` | make the fake raise `ModelsUnavailableError` | 3 |
| A25 | same | 16 | `tests/core/test_answer_deadlines.py` judge bound | drop the always-true assert; bound by `ctx.deadline_at` plus a named margin | 3 |
| A26 | same | 17 | `tests/core/test_answer_deadlines.py` responders move `ctx.deadline_at` from the server thread | move the deadline on the test side | 3 |
| A27 | same | 18 | `tests/core/test_answer_deadlines.py` bare `LIMITS.verify_reserve / 2` | name the fraction | 3 |
| A28 | `02-transparency/tasks/14-model-eval-per-stage` | 53 | `tests/core/test_prompts.py` bare `KeyError` from `names[code]` | `assert code in names, "<code> missing from answer.md"` | 7 |
| A29 | `02-transparency/tasks/31-indexes-for-the-growing-tables` | 12 | `tests/schema/test_migrations.py` rate_buckets catalog join | one check on `pg_indexes.indexdef` mentioning `refilled_at`; closes A31 too | 4 |
| A30 | same | 16 | `tests/schema/test_migrations.py` `_rows` `SELECT *` | select the compared columns | 4 |
| A31 | same | 18 | `tests/schema/test_migrations.py` expression or partial index passes | A29's `indexdef` check covers key, expression and predicate | 4 |
| A32 | same | 23 | `tests/schema/test_migrations.py` `_migrate` hides stderr | as A9 | 4 |
| A33 | `04-agent-and-defenses/tasks/07-expected-layer-in-attack-cases` | 23 | `tests/schema/test_migrations.py` `test_a_guard_layer_outside_l0_to_l6_is_refused` stray rows | insert the run at the top of each iteration inside the rolled-back block | 4 |
| A34 | `03-evals/tasks/05-nightly-run-and-live-results` | 7 | `tests/infra/test_compose.py` `test_a_models_file_set_for_compose_reaches_all_three` | rename to "reaches every models service" | 5 |
| A35 | `04-agent-and-defenses/tasks/01-tool-registry-and-tool-step` | 27 | `tests/fakes/openrouter.py` `ToolCalls` default; `build_app` repeats the registry wiring | `wire_tools` and the per-title default (see "Decisions") | 2 |
| A36 | same | 34 | `tests/api/test_tools.py` `chunks_of` hand-written SQL | one helper in `tests/conftest.py` beside `doc_keys_by_chunk`, filtered by the active version | 2 |
| A37 | same | 60 | `tests/core/test_tools.py` docstrings; null-argument test skips the `tool` events | widen both docstrings; assert the `tool` events as the sibling refusal test does | 2 |
| A38 | same | 66 | `tests/core/test_tools.py` null check in `_valid` unreachable through `menu()` | build the `MenuItem` by hand to reach `_valid` (the other option changes `rag_core`, F02-T27's) | 2 |
| A39 | same | 72 | `tests/core/test_tools.py` left-out-of-the-menu test | also assert a menu whose only tool has no values is empty | 2 |
| A40 | `04-agent-and-defenses/tasks/02-projects-search-and-contact-tools` | 44 | `tests/api/test_tools.py` `PROJECT_EN` / `PROJECT_PT`; `strip_status` flag | one builder per language; the flag becomes the one test's own setup | 2 |
| A41 | same | 67 | `tests/api/test_tools.py` reuse-embedding test passes either way | add the cache-skipped (personal data) case and assert the store got the vector | 2 |
| A42 | `04-agent-and-defenses/tasks/10-understanding-the-code-post` | 9 | `tests/ingest/test_corpus_posts.py` `Ref.parts` | parse once in `__post_init__` into `repo`, `path`, `line` | 6 |
| A43 | same | 10 | same, anchor/line loop | assert in `Ref.__post_init__` | 6 |
| A44 | same | 11 | same, two near-identical site/api tests | one test picking the root by `row.repo`; site rows parametrized only when `ZORZO_SITE_DIR` is set | 6 |
| A45 | same | 12 | same, `_check` re-reads files | cached `_lines(path)`; bind `want_dir` once | 6 |
| A46 | same | 13 | same, `REF`, `REPO_CODE` | build both from one `REPOS` alternation | 6 |
| A47 | same | 17 | same, only inline code swept; anchor is a substring | sweep fenced blocks; anchor as the stripped line's prefix | 6 |
| A48 | same | 32 | same, `:0` and a leading `/` | line group `[1-9]\d*`; assert the path isn't absolute | 6 |
| A49 | same | 16 | same, size test bypasses `GetDocument.run` | feed `GetDocument.run` from a fake store | 6 |
| A50 | same | 15 | same, third copy of `CORPUS` | `CORPUS` in `tests/conftest.py` next to `ROOT`, used by the three files | 6 |
| A51 | same | 14 | same, `_documents` wrapper; second-pass duplicate check | module-level comprehension; `len(set(...)) == len(REFS)` | 6 |
| A52 | `04-agent-and-defenses/tasks/11-development-workflow-post` | 10 | `tests/ingest/test_corpus_posts.py` three slug rows | one comprehension over the slugs; drop the "(F04-T11)" comment | 6 |
| A53 | `04-agent-and-defenses/tasks/15-search-kinds-in-the-corpus` | 22 | `tests/api/test_tools.py` `test_search_corpus_searches_one_document_kind` subset check | assert the exact `search_corpus` slice | 2 |
| A54 | same | 21 | `tests/core/test_zorzo_tools.py` every kind held | the partial-held-set case | 2 |
| A55 | same | 11 | `tests/api/test_tools.py` two near-copy refusal tests | one test parametrized over the out-of-domain kind and `EMPTY_KIND` | 2 |
| A56 | `04-agent-and-defenses/tasks/13-evals-posts` | 9 | `tests/ingest/test_corpus_values.py` `_none` / `_every` | one count-word writer with named constants | 6 |
| A57 | `02-transparency/tasks/31-indexes-for-the-growing-tables` | 20 | `tests/schema/test_migrations.py`, `tests/dashboard/test_growing_table_indexes.py` constants mid-file, bare numbers | move the constants under the imports; name the numbers (`EMBEDDING_DIM`, `SNAPSHOTS_A_DAY`, …), in both files (rule A) | 4 |
| A58 | `04-agent-and-defenses/tasks/02-projects-search-and-contact-tools` | 57 | "Tests:" `CountingSearches` reads `args[4]`; constants mid-file in `test_tools.py`, `test_sse_schema.py`, `test_runner.py`, `test_trace_checks.py` | read `kinds` by keyword (or bind the call's signature); move the constants under the imports in all four files (rule A) | 2 |
| A59 | `02-transparency/tasks/14-model-eval-per-stage` | 57 | `tests/core/test_prompts.py` module docstring covers only F01-T07 AC4 | widen it to the language rule | 7 |

By source file: F01-T08 2, F01-T09 1, F01-T18 1, F02-T01 1, F02-T03 1, F02-T07 5, F02-T10 1, F02-T12 1, F02-T13 1,
F02-T14 1, F02-T17 2, F02-T30 10, F02-T31 4, F03-T05 1, F03-T06 1, F04-T01 5, F04-T02 2, F04-T07 1, F04-T10 10,
F04-T11 1, F04-T13 1, F04-T15 3; and A57 (F02-T31, 5 in all), A58 (F04-T02, 3 in all), A59 (F02-T14, 2 in all).

### zorzo-site tests (29 items)

| Id | Source `review-nits.md` | Line | File and item | Fix | Commit |
| --- | --- | --- | --- | --- | --- |
| S1 | `01-grounded-answers/tasks/08-guard-decline-and-block` | 158 | `tests/e2e/health.spec.ts` `pauseAt(start + 1_000)` | `pauseAt(start)` | s1 |
| S2 | same | 159 | `tests/e2e/health.spec.ts` "shows the degraded notice from health", watch for a flake | run `npx playwright test tests/e2e/health.spec.ts --repeat-each=5`; all pass: kept, "no flake on its own since the T08-S9 fix"; a failure: fix the race | s1 |
| S3 | same | 161 | `tests/e2e/health.spec.ts` long init-script URL line | split it | s1 |
| S4 | `02-transparency/tasks/14-model-eval-per-stage` | 12 | `tests/e2e/blog.spec.ts` brain hub, guessed clicks plus `dispatchEvent` | the brain is not drawn under reduced motion (`main.js`), so freeze it with the page clock (`page.clock.install()` before `goto`, `pauseAt` once the card is open) and use real `click()`s in the three hub tests; if no still card is possible without a change in `src/`: kept, the fix needs a change in `src/`, for F02-T32 (PR notes) | s3 |
| S5 | `05-site-in-production/tasks/01-site-built-by-astro` | 26 | `tests/e2e/origins.spec.ts` re-implements `apiCommit()` | keep the independent check, with a comment saying why | s3 |
| S6 | `05-site-in-production/tasks/06-home-page-below-the-brain` | 10 | `tests/e2e/home.spec.ts` sixteen page loads in one test | one test per page and viewport; drop `test.slow()` | s2 |
| S7 | `05-site-in-production/tasks/08-career-strip-points-to-its-cards` | 12 | `career.spec.ts`, `home.spec.ts`, `corpus-sections.spec.ts` repeated settle poll | `settled(locator)` in `tests/e2e/fixtures.ts` | s2 |
| S8 | same | 13 | `tests/e2e/career.spec.ts` phone test checks the pop-up's y | assert x only | s2 |
| S9 | `01-grounded-answers/tasks/08-guard-decline-and-block` | 137 | `tests/e2e/guard.spec.ts` offline-suggestion comment "stub answers on the next task"; residual CDP race "if it ever flakes" | fix the comment (the token is already in hand); the race part is conditional: kept unless the test flaked, said in the same record | s3 |
| S10 | same | 156 | `tests/e2e/health.spec.ts` "about 1800 software-WebGL renders" | say "every animation frame" | s1 |
| S11 | `04-agent-and-defenses/tasks/09-corpus-posts-on-the-blog` | 17 | `tests/build/content.test.mjs` `syncPosts`, about 26 `astro sync` runs | batch the independent edits into fewer fixture checkouts | s4 |
| S12 | same | 63 | `tests/build/content.test.mjs` unreadable front matter only on a post | add the `site_doc` case | s4 |
| S13 | `05-site-in-production/tasks/01-site-built-by-astro` | 25 | `tests/build/*.test.mjs` about eight full builds | fold the missed-target case into the fixture build; merge the two run-date builds | s4 |
| S14 | same | 37 | `tests/build/content.test.mjs` `refuses()` passes on any failure naming the file | assert the expected message fragment | s4 |
| S15 | same | 38 | `tests/build/serve.test.mjs` `freePort()` race; inherited stderr | `tools/serve.py` binds port 0 and prints the port (see "Decisions"); pipe stderr | s4 |
| S16 | `05-site-in-production/tasks/07-blog-series-on-the-brain` | 13 | `tests/build/site.test.mjs` link regex three times | `links(html)` in `tests/build/helpers.mjs` | s4 |
| S17 | `05-site-in-production/tasks/02-edge-on-cloudflare` | 11 | `tests/edge/runtime.mjs` repeats `tempDir`/`cleanUp` | `tempDir` takes an in-repo flag | s5 |
| S18 | same | 12 | `tests/edge/runtime.mjs` repeated exit check | `isRunning()` | s5 |
| S19 | same | 15 | `tests/edge/routes.test.mjs` `SCRIPT` at module top | compute in `before()`, assert one found | s5 |
| S20 | same | 17 | `tests/edge/runtime.mjs` `makeProject` leaves `.test-tmp/edge-*` | try/catch that removes the folder | s5 |
| S21 | same | 18 | `tests/edge/serve.mjs` / `runtime.mjs` signal before spawn | register the cleanup right after `makeProject` | s5 |
| S22 | same | 19 | `tests/edge/runtime.mjs` readiness `fetch` no timeout | `AbortSignal.timeout(...)`, named | s5 |
| S23 | same | 20 | `tests/edge/runtime.mjs` `stop()` rejects early | try/finally | s5 |
| S24 | same | 22 | `tests/edge/runtime.mjs` `gone` flag never read | set it from `child.on("exit")` and check it in the backstop | s5 |
| S25 | same | 23 | `tests/edge/serve.mjs` wrangler survives a forced exit | the runtime watches its parent (stdin pipe) | s5 |
| S26 | same | 24 | `tests/edge/runtime.mjs` `rmSync` races workerd | `maxRetries` on `rmSync` | s5 |
| S27 | same | 25 | `tests/edge/runtime.mjs` ANSI strip | `util.stripVTControlCharacters` | s5 |
| S28 | `02-transparency/tasks/14-model-eval-per-stage` | 93 | `src/components/Results.astro` `STAGES` / `FAILURE_KINDS` (carried over from `tools/build_posts.py`), a copy of `rag_core.evals.stage`'s, not tied to the results-file fixture | a build test in `tests/build/` that checks both against the results-file fixture (rule A; `Results.astro` itself doesn't change) | s4 |
| S29 | `05-site-in-production/tasks/01-site-built-by-astro` | 32 | `src/markdown/allowlist.mjs` single-tilde strikethrough path (`~x~`) has no test | a `~one~` case in the FAQ fixture of `tests/build/site.test.mjs` (rule A) | s4 |

By source file: F01-T08 5, F02-T14 2, F04-T09 2, F05-T01 5, F05-T02 11, F05-T06 1, F05-T07 1, F05-T08 2.

## Commits

zorzo-api, branch `bugfix/f02-t21-tests-nits`, one commit per group, each passing `uv run pytest` on the files
it touches:
1. `test: stub the rate limiter in the hung-search tests and pin the LangSmith settings`: A1, A2, A3, A14, A16.
2. `test: tidy the tool tests and share the tool wiring`: A35–A41, A53–A55, A58.
3. `test: share the agent fakes and tighten the deadline tests`: A12, A17–A27.
4. `test: tighten the migration tests`: A29–A33, A57.
5. `test: tidy the infra and status tests`: A6–A11, A34.
6. `test: tidy the corpus post and value tests`: A42–A52, A56.
7. `test: tidy the remaining API and core tests`: A4, A5, A13, A15, A28, A59.
8. `docs: record the F02-T21 nit fixes`: the records of every A and S item and the owner-dropped F05-T06 line 11,
   the task's checkboxes and Status "done", after both PRs have numbers.

zorzo-site, branch `bugfix/f02-t21-tests-nits`:
- s1. `test: tidy the health spec`: S1–S3, S10.
- s2. `test: share the settle helper and split the home link test`: S6–S8.
- s3. `test: real clicks on the blog hub and notes on the commit and guard checks`: S4, S5, S9.
- s4. `test: tidy the build tests and bind the test server to a free port`: S11–S16, S28, S29.
- s5. `test: harden the edge runtime helpers`: S17–S27.

## Files and interfaces

- `tests/api/test_ask.py`: `hung_search` stubs `app.state.gate.limiter.take`; two tests patch `embed` instead of
  swapping the embedder.
- `tests/conftest.py`: `api_settings` pins `langsmith_*` to `None`; `JUDGE_SHARE_OF_RESERVE` moves up;
  `answer_reserve` → `short_reserve_limits`; `CORPUS`; the `chunks_of` helper; `build_app` calls `wire_tools`.
- `tests/fakes/agent.py` (new): `Recorder`, `agent_context(**overrides) -> AgentContext`,
  `FixedLanguage(language: str | None)`.
- `tests/fakes/openrouter.py`: no built-in `ToolCalls` default; a per-title default set by the fixture.
- `apps/api/src/rag_api/main.py`: `wire_tools(state: Any, domain: str, limits: Limits) -> ToolRegistry` (name of
  the return type as `build_registry` declares it), called by `create_app` and `build_app`.
- `tests/api/`: `test_answer.py`, `test_cache.py`, `test_settings.py`, `test_tools.py`, `test_trace.py`.
- `tests/core/`: `test_answer_deadlines.py`, `test_graph.py`, `test_guard.py`, `test_limits.py`,
  `test_prompts.py`, `test_status.py`, `test_stream_draft.py`, `test_tools.py`, `test_zorzo_tools.py`.
- `tests/contract/test_sse_schema.py` (constants, A58).
- `tests/dashboard/test_logging_config.py` (new, A5); `tests/dashboard/test_growing_table_indexes.py` (constants
  and named numbers only, A57).
- `tests/evals/test_runner.py` (`English` and the constants only), `tests/evals/test_trace_checks.py` (constants
  only, A58), `tests/evals/test_zorzo_eval_set.py` (`CORPUS` only).
- `tests/infra/test_compose.py`, `tests/infra/test_systemd_units.py`, `tests/schema/test_migrations.py`,
  `tests/ingest/test_corpus_posts.py`, `tests/ingest/test_corpus_values.py`.
- zorzo-site `tests/e2e/`: `blog.spec.ts`, `career.spec.ts`, `corpus-sections.spec.ts`, `fixtures.ts`
  (`settled(locator)`), `guard.spec.ts`, `health.spec.ts`, `home.spec.ts`, `origins.spec.ts`.
- zorzo-site `tests/build/`: `content.test.mjs`, `serve.test.mjs`, `site.test.mjs`, `helpers.mjs`
  (`links(html)`), the build cases S13 folds, and the new cases of S28 and S29 (the results fixture check, the
  FAQ fixture's `~one~`).
- zorzo-site `tests/edge/`: `runtime.mjs` (`isRunning()`, the cleanup and timeout fixes), `serve.mjs`,
  `routes.test.mjs`.
- zorzo-site `tools/serve.py`: port `0` binds a free port and prints it (S15).
- The source `review-nits.md` files named in the inventory (records only).

## Existing tests that change

Every test file above changes by design; what each test proves stays the same except the "Strengthened tests"
of AC2. Renamed tests: A12, A34; split or merged: A44, A55, S6; fewer builds: S11, S13. The hung-search tests
(A3) keep their assertions and stop depending on the rate-limit stage's speed.

## Data change

None.

## Updated documents

None: no rule, value or contract the LLD or HLD records changes.
