# Plan for F02-T20: Dashboard tests nits

Task: [task.md](task.md) · Spec: [spec.md](../../spec.md) · PRD: [prd.md](../../prd.md)

The task closes the open review nits recorded against the dashboard's tests (`tests/dashboard/`). Nothing a
visitor sees changes, and no production module changes. The inventory below is the scope, and the plan commit
is its cutoff: an item not in it, or recorded after the plan commit, is not this task's.

## Criteria

### AC1

**Mark:** document

**Scenario:** Given the inventory in this plan, when the reviewer opens each source `review-nits.md` it names,
then every listed item carries a status with this task's id: `fixed in F02-T20`, `kept: <reason> (F02-T20)` (the
item's own condition is not met), `obsolete: <reason> (F02-T20)`, or `sent to F02-T32: <the behavior it would
change> (F02-T20)` for an item the implementation found to be a behavior change. The status format is the one in
decision "How an item is marked". The reviewer also runs the check command below and finds
no `tests/dashboard/` item that this plan assigns to F02-T20 still open.

**Check command** (from the repository root): `grep -rn "tests/dashboard\|test_[a-z_]*\.py" docs/features
--include=review-nits.md | grep -v "F02-T20\|fixed\|obsolete\|dropped\|Dropped\|Accepted risk\|kept"`. Each line it
prints is either an item of a sibling task (listed under "Items left to sibling tasks") or a miss.

### AC2

**Mark:** human review

**Scenario:** Given the task's diff, when the reviewer runs the full verification of `apps/api/AGENTS.md`
("Full verification") with Postgres up, then it passes. When the reviewer reads the diff of `tests/`, then no
assertion's expected value changes, except in the items marked "strengthens a test" in the inventory, and no
file under `apps/`, `packages/` or `config/` changes.

**Check commands:** `uv run pytest tests/dashboard -q` after each commit (fast loop); before the PR,
`uv run ruff check . && uv run ruff format --check . && uv run mypy . && uv run pytest -q && uv run pytest -m
network -q` (mypy needs `DATABASE_URL` set to any value and `APP_ENV=local`). `git diff --stat main -- apps
packages config` shows no file.

## Contract

The contract does not change: no route, SSE event or table is created, changed or removed.

## Contract verification

Nothing to verify: the contract does not change.

## Inventory

Counted on 2026-12-10 from every `review-nits.md` under `docs/features/` (table rows and bullets). Items are
named by source file, the `File` cell (or the bullet's lead) and a short gist, numbered `#n` in the order they
appear in their file; line numbers drift as sibling tasks edit the same files, so find an item by its text.
"Strengthens a test" marks the items AC2 lets change an expected value or add a case.

**In scope: 46 items in 16 files.** The owner's rules of 2026-12-10 for the F02-T19…T24 and T28 cleanups
decide the boundaries: an item naming files of two areas belongs to the task whose file holds the main fix (rule
A); comment-only items stay with the area that owns the file (rule B); renames and constant moves stay here (rule
C).

| Source `review-nits.md` | Items | Count |
| --- | --- | --- |
| `02-transparency/tasks/01-trace-page` | #8 `test_trace_page.py`, static paths: assert both hashed stylesheet names and that every `url()` in the collected `fonts.css` exists (strengthens a test). #9 `test_trace_page.py`: assert 200 for `canonical.upper()` and the no-dash spelling of an existing trace (strengthens a test). | 2 |
| `02-transparency/tasks/06-activity-page` | #13 `test_activity_page.py`: rename `eight_days_ago` to `day_before_window` and the loop variable `figures` to `texts`. #14 `test_activity_page.py`: rows seeded at `today_start() + EDGE` across midnight; use the midnight guard (decision "Midnight"). | 2 |
| `02-transparency/tasks/08-budget` | #2 `test_budget_page.py`, `test_trace_page.py`: "today" seeded with SQL `now()` across midnight; midnight guard. #6 `test_trace_page.py`, AC3 table: `refused` scripts one `bad_request` reply, and `capped` asserts `MAX_COST_OVER_ESTIMATE` × the estimate path's spend (strengthens a test). | 2 |
| `02-transparency/tasks/09-sources-page` | #5 `test_sources_page.py`: the module `client` fixture and the imports of `PLAIN_STATIC_STORAGE`/`visible_text` from another test module move to `tests/dashboard/conftest.py`. #6 `test_sources_page.py`: build the count text from `len(FIXTURE_SOURCES)`; add a one-source case for the Portuguese singular "1 fonte" (strengthens a test). | 2 |
| `02-transparency/tasks/10-owner-removal-and-review` | #4 `test_admin.py`: name `timedelta(days=1)`, `timedelta(minutes=1)` and the latency `1000` as module constants after the imports. #5 `test_admin.py`, `test_activity_page.py`, `test_retention.py`: one shared `public_traces` seeder in `tests/dashboard/conftest.py`. #6 `test_admin.py`, `test_retention.py`, `test_snapshots.py`: use the conftest's `run_dashboard` instead of the three `manage.py` subprocess copies. #9 `test_trace_page.py`: a bad-Host request (400) and a route raising `PermissionDenied` (403), each with the admin cookies, set no cookie (strengthens a test). #11 `test_trace_page.py`: the flood test sends `settings.DATA_UPLOAD_MAX_NUMBER_FIELDS + 1` fields and asserts the body (strengthens a test). | 5 |
| `02-transparency/tasks/11-visual-layer` | #4 `test_trace_page.py`: a named `US_PER_MS` next to `MS` for the bare `1000`. #8 `test_budget_page.py`: `spend_rows` parses rows with the HTML helper instead of `<tr[^>]*>`. | 2 |
| `02-transparency/tasks/12-retrieval-scores-and-excerpt-in-the-trace` | #7 `test_trace_page.py`: a `rewrite_retrieval(conn, trace_id, expr)` helper for the two `jsonb_set(… WITH ORDINALITY)` updates. #8 `test_trace_page.py`: the `RERANKED` comment says one hit (similarity 0.598) passes the vector floor (comment-only, rule B). | 2 |
| `02-transparency/tasks/31-indexes-for-the-growing-tables` | #1 `count`: one shared count helper in `tests/conftest.py`, also used by `tests/evals/test_harness.py` `count` and `test_retention.py` `ids` where it fits. #2 `DELETED_A_TABLE = ROWS_A_DAY`. #3 statement count loop: `collections.Counter`. #5 `TABLE` regex: match the known statements (retention deletes, newest reads) instead of any statement naming the table. #6 `explained`, `count`: one connection for the assertion phase. #9 lookup test: also assert `answer_cache_embedding_hnsw` under the real session settings (strengthens a test; if the planner doesn't pick the index on the seeded scene, `kept` and an accepted risk in F02-T31's `residual-risk.md` instead). #11 `TABLE` regex: `re.findall` including `JOIN`, or fail on unattributed mentions (strengthens a test). #14 seed docstrings: point at `QUESTION_DAYS`, `ROWS_A_DAY`, `CACHE_DAYS`… instead of bare sizes (docstring-only, rule B). #16 `client`: a teardown that closes the connections or re-binds. | 9 |
| `03-evals/tasks/01-evals-page-current-results` | #1 `client` and `open_evals`: a shared client factory and `open_page(client, path, url, lang)` in `tests/dashboard/conftest.py`, used by the evals and sources tests. #2 `seed_version`/`seed_run`: one seed helper in `tests/conftest.py`, also used by `tests/evals/test_harness.py` `_version`/`_run`. #3 `_Tables`: move to `tests/dashboard/conftest.py`, and `test_sources_page.py`'s `_Rows` uses it if it reads the same cells. #4 the `lang` cases and the active-tab test: one module-scoped seeded database for the read-only tests. #5 seed helpers: seed a scene over one connection. | 5 |
| `03-evals/tasks/02-failures-and-flipped-results` | #6 `test_evals_page.py`: `FAILURES`, `FLIPPED`, `HIDDEN`, `CAREER_NOTE` move to the constants block after the imports. | 1 |
| `03-evals/tasks/03-trend-across-versions` | #6 `trend_section`/`section_text`: one raw-slice helper; zip the AC1 expected rows from the seed. #14 add a scene with stored runs but no gated metric to the parametrized no-results test (strengthens a test). #15 `test_the_legend_names_the_three_marks`: also with `lang=pt` (strengthens a test). | 3 |
| `03-evals/tasks/06-langsmith-snapshot-pull` | #6 `seed_stats` and `test_status_panel.py` `seed_uptime`: one conftest helper `(source, kind, payload, taken_at)`. #7 `LANGSMITH_FAILURES`: split transport/lookup cases from a stats-only `id -> overrides` table. #16 good pull: leave `to` out of the dict comparison. #22 `test_pending_runs_store_their_figures_as_null`: add the all-null case with runs above 0 (strengthens a test). | 4 |
| `04-agent-and-defenses/tasks/04-tool-steps-on-site-and-trace` | #1 `test_a_trace_with_no_tool_span_renders_as_before`: assert on `'class="via'` (strengthens a test). #18 legend checks: the whole sentence, and absence in PT too (strengthens a test). | 2 |
| `04-agent-and-defenses/tasks/08-defenses-page` | #13 `test_defenses_page.py`: midnight guard for the window-edge rows; move `LAYER_ROWS`, `OTHER_QUESTION`, `OFFENSIVE`, `LANGS` after the imports; name `range(3)`, `timedelta(days=10)`, `timedelta(days=31)`, `rows[-3]`. | 1 |
| `04-agent-and-defenses/tasks/12-dashboard-posts` | #1 `test_post_values.py:20-34` `_Constants`: lazy resolution first-class in `Stated` (an owner thunk resolved in `assert_stated`), test-only. #2 `test_post_values.py:33-34`: `Stated`, `_count`, `_word` and `assert_stated` move from `tests/ingest/test_corpus_values.py` to a shared `tests/corpus_values.py`; both files declare only their rows. #3 `test_post_values.py:64-73`: cache `_document` (the fixture stays while the thunk needs Django). | 3 |
| `04-agent-and-defenses/tasks/14-one-failed-to-measure-rule` | #8 `test_defenses_page.py`: one `example_tables(html)` helper; build the second expected-marks dict from a shared base; a docstring on `seed_unmeasured`. | 1 |
| **Total** | | **46** |

**Items left to sibling tasks** (the check command prints them; this task doesn't mark them):

- F02-T01 #7 `tests/conftest.py` (dictConfig test), F02-T10 #12 and F02-T12 #9 `tests/api/test_trace.py`: F02-T21.
- F02-T31 #4, #7, #8, #10, #13, #15 `tests/schema/test_migrations.py`, and #12 (`test_migrations.py` and
  `test_growing_table_indexes.py`): F02-T21 (fixed assignment).
- F02-T08 #7 `apps/dashboard/rag_dashboard/limits.py`, `test_trace_page.py`: F02-T23 (fixed assignment).
- F02-T08 #8 `test_activity_page.py`, `activity.html` (`spend-day`/`col-day`): F02-T24 (rule A: the template's
  `spend-day` workaround is the main fix; the test's `col-day` count scoping rides along).
- F02-T09 #2 `apps/dashboard/pages/sources.py` `NO_DATE`: F02-T24 (`sources.py` is its file; rule C).
- F02-T03 #1 `snapshots.py` `_pull_one` (no test of the atomic block; still one row per source), F01-T15
  "log_events: 1 rows": F02-T23 (file in `apps/dashboard`).
- Prose items with no file that concern these tests (F02-T06 #16 and F02-T12 #10 plan deviations; F04-T08 #4,
  Simplify, "The tests write the seven layer names…"): F02-T19 (prose items whose fix lands in no file, rule B).

**Already closed, not counted:** F01-T15 T15-8 (`test_retention.py` seeders, dropped); F02-T10 #13 (plan
deviation, recorded).

F02-T15 and every `review-nits.md` written after the 2026-12-08 count were searched too (rules F and G); none
holds a `tests/dashboard/` item beyond those above.

## Sent to F02-T32

None. No item in the inventory changes behavior or visible output, or was left to the owner by a review: F02-T31
#9, the one a review called an owner call, was decided by the owner on 2026-12-10 (fix here, with the
accepted-risk fallback). An item the implementation finds to be a behavior change is marked `sent to F02-T32`
(decision "An item that turns out to be a behavior change") and listed in the PR's Notes for F02-T32.

## Decisions

- **How implementation decides an item is obsolete.** Before fixing an item, open the named file and symbol. It
  is obsolete when the symbol or case no longer exists, or the problem no longer reproduces in the current code
  (for example, the helper is already shared). The status then names what changed (`obsolete: the client
  fixture moved to conftest in <task or commit> (F02-T20)`).
- **An item that turns out to be a behavior change goes to F02-T32, not into the diff.** If a fix needs a
  production module change, or a strengthened assertion fails on the current code (a real
  bug), the item is not fixed: its status becomes `sent to F02-T32: <what fails or what would change> (F02-T20)`,
  and the PR's Notes list it for F02-T32 "Triage of the behavior-change review items from the cleanups".
- **When an item is kept.** `kept: <reason> (F02-T20)` only when the item's own condition is not met (for
  example, F02-T31 #9 when the planner doesn't pick the HNSW index, or a "move to conftest when a second page
  needs it" item whose second page doesn't exist).
- **How an item is marked.** A table with a `Status` column: the cell's `open` becomes the status. A table
  without one (F02-T31, F04-T12, F04-T14): ` **Status (F02-T20):** <status>` is appended to the last cell, so
  rows another sibling marks in the same file don't conflict and no column is added (the rule all the
  cleanup plans share). A bullet: a new indented
  line `**Status (F02-T20):** <status>`, the F01-T15 style. Each mark goes in the same commit as its fix.
- **Midnight: a guard fixture, not a frozen clock (F02-T06 #14, F02-T08 #2, F04-T08 #13).** A function-scoped
  `away_from_midnight` fixture in `tests/dashboard/conftest.py` waits, when the test starts within
  `MIDNIGHT_MARGIN = timedelta(minutes=2)` before or after 00:00 UTC, until that margin has passed; the activity,
  budget, defenses and trace-budget tests that seed by day use it (`pytestmark` or `autouse` per module). The
  margin covers `EDGE` (one minute) and a test's seeding-to-request time. Library verdict: `time-machine` and
  `freezegun` patch only Python's clock, while these pages also compare with Postgres `now()` (`activity.py`
  `expires_at > now()`, the budget's day written with SQL `now()`), so a frozen Python clock would split the two
  clocks further; no dependency is added. Discarded: passing `now` to the page, which needs a production seam.
- **Test-only options where an item offers a choice.** F04-T12 #1 takes the owner thunk in `Stated`, not a
  Django-free constants module in `apps/dashboard`; F04-T12 #3 caches `_document`; F02-T31 #5 and #11 are done
  together as one statement matcher (known statements, `findall` with `JOIN`).
- **Shared helpers land first.** The conftest helpers (client factory, `open_page`, the table parser, the
  `public_traces` and snapshot seeders, the runner, the guard) go in the first commit, so later commits only
  switch callers.
- **"The dashboard's e2e tests" cover no item.** zorzo-api has no dashboard e2e suite; the page tests in
  `tests/dashboard/` are in-process and already in scope. zorzo-site's `tests/e2e/` specs are F02-T21's ("site
  e2e tests") and `tools/browser-check/` is F02-T22's. No review item names a dashboard e2e file.
- **No library beyond the midnight verdict.** The task builds no infrastructure.
- **Items that list files of two areas (rule A, owner's decision 2026-12-10).** The task whose file holds the
  main fix owns the whole row and may edit the small part in the sibling's file; whichever task merges second
  rebases. This task takes F02-T31 #1 and F03-T01 #2 (the duplicated helper being replaced is the dashboard
  test's; the shared helper lands in `tests/conftest.py` and `tests/evals/test_harness.py` calls it), and
  F04-T12 #2 (the private-import problem is in `test_post_values.py`; `tests/ingest/test_corpus_values.py`
  imports the moved helpers). F02-T08 #8 goes to F02-T24: the `spend-day` class in the template is the
  workaround the item removes, so the template holds the main fix.
- **Comment-only items and renames here (rules B and C).** F02-T12 #8 and F02-T31 #14 are comment and docstring
  fixes in `tests/dashboard/`, so they stay with this area; F02-T06 #13's renames edit statements.
- **F02-T31 #9: fixed here (owner, 2026-12-10).** Assert `answer_cache_embedding_hnsw` in the lookup's plan under
  `SET LOCAL hnsw.iterative_scan`. If the planner doesn't pick the index on the seeded scene, the item is `kept`
  and the gap goes to F02-T31's `residual-risk.md` as an accepted risk, rather than a flaky test.
- **Prose items with no file go to F02-T19 (rule B).** That includes F04-T08 #4 and the three plan-deviation
  records about these tests.

## Commits

Each commit fixes its items, marks them in their `review-nits.md` and passes `uv run pytest tests/dashboard -q`.

1. `test: share the dashboard tests' client, seeders and runner` — `tests/dashboard/conftest.py` gains the client
   factory and `open_page`, the table parser, the `public_traces` seeder, the snapshot seeder, the midnight
   guard; `tests/conftest.py` gains the count and eval-run seed helpers. Items: F02-T09 #5, F02-T10 #5, #6,
   F03-T01 #1, #2, #3, F03-T06 #6, F02-T31 #1.
2. `test: keep the day-based dashboard tests off midnight` — Items: F02-T06 #14, F02-T08 #2, the clock part of
   F04-T08 #13.
3. `test: tighten the trace page tests` — `test_trace_page.py`. Items: F02-T01 #8, #9, F02-T08 #6, F02-T10 #9,
   #11, F02-T11 #4, F02-T12 #7, #8, F04-T04 #1, #18.
4. `test: tidy the activity, budget, sources and admin tests` — Items: F02-T06 #13, F02-T09 #6,
   F02-T10 #4, F02-T11 #8.
5. `test: tidy the evals page tests` — Items: F03-T01 #4, #5, F03-T02 #6, F03-T03 #6, #14, #15.
6. `test: tidy the snapshot pull tests` — Items: F03-T06 #7, #16, #22.
7. `test: tidy the defenses page tests` — Items: the rest of F04-T08 #13, F04-T14 #8.
8. `test: tidy the growing-table index test` — Items: F02-T31 #2, #3, #5, #6, #9, #11, #14, #16.
9. `test: share the stated-values helpers` — Items: F04-T12 #1, #2, #3.
10. `docs: close F02-T20` — kept and obsolete marks left over, any accepted risk for F02-T31 #9, AC checkboxes, Status "done".

## Files and interfaces

- `tests/dashboard/conftest.py`: `client_for(database, tmp_path_factory)` (or a fixture factory) and
  `open_page(client, path, url, lang)`; the table parser moved from `test_evals_page.py` (`Tables`);
  `seed_public_trace(...)`; `seed_snapshot(url, source, kind, payload, taken_at)`; `away_from_midnight` and
  `MIDNIGHT_MARGIN`.
- `tests/conftest.py`: `count_rows(url, table)` and `seed_version` / `seed_eval_run` (names may change at
  implementation).
- `tests/corpus_values.py` (new): `Stated` with an owner thunk, `assert_stated`, the count and word writers.
- `tests/ingest/test_corpus_values.py`: imports them; its rows don't change.
- `tests/evals/test_harness.py`: `count`, `_version`, `_run` call the shared helpers.
- `tests/dashboard/test_*.py`: the files the inventory names.
- `docs/features/02-transparency/tasks/31-indexes-for-the-growing-tables/residual-risk.md`: an accepted-risk entry
  only if F02-T31 #9 is kept.

## Existing tests that change

All the files in "Files and interfaces" under `tests/`; the assertions that change are only the inventory's
"strengthens a test" items.

## Data change

None.

## Updated documents

None. No rule the LLD or HLD records changes. `apps/dashboard/AGENTS.md`'s test commands stay valid (no test
file is added or renamed in `tests/dashboard/`).
