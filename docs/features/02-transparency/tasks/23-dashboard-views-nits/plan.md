# Plan for F02-T23: Dashboard views nits

Task: [task.md](task.md) · Spec: [spec.md](../../spec.md) · PRD: [prd.md](../../prd.md)

Blocked by 18 (done). Task 18 named one item for this task, with its behavior change approved: the owner's
traces list stops loading whole payloads (`data/admin.py`). The rest is the cleanup of the open review nits on
the dashboard's Python and static files.

The inventory was counted on `main` at `33ff911` (2026-12-10). It lists 45 items in scope, each with its
outcome: fixed, kept or obsolete. The 19 items whose fix would change behavior are listed in "Sent to F02-T32",
for that task's triage. The owner's decisions of 2026-12-10, shared by the seven sibling cleanup plans, are
applied here.

## Criteria

### AC1

**Mark:** human review

**Scenario:** Given the task's diff, when the reviewer reads the 12 source `review-nits.md` files in the
inventory, then each of the 45 items in scope carries a status with `F02-T23`:
- `fixed (F02-T23)`;
- `kept (F02-T23): <reason, the item's own condition not met>`;
- `obsolete (F02-T23): <reason>`.

The per-file counts match the inventory's. `grep -c 'F02-T23' <file>` gives at least the file's count. Each
item marked fixed is in a commit of the task. No item outside the inventory, none another task owns, and none
in "Sent to F02-T32" carries `F02-T23`.

### AC2

**Mark:** unit test

**Scenario:** Given the task's commits, when the full verification runs (`apps/api/AGENTS.md`, "Full
verification": `uv run ruff check . && uv run ruff format --check . && uv run mypy . && uv run pytest -q && uv
run pytest -m network -q`), then it passes. Three human checks complete it:
- `git diff main -- tests/` changes no existing test's expected value. The test edits are the new test for the
  named item, which task 18 approved as a behavior change, and item 18's constant move in
  `test_trace_page.py`, which changes no value.
- `makemigrations data --check --dry-run` (the command in `apps/dashboard/AGENTS.md`, with `--check
  --dry-run`) reports no changes after the `data/models.py` refactors.
- The PR lists every item marked fixed whose code isn't covered by a page test, so the reviewer reads each one
  as a refactor.

**Planned test:** the existing suite, unchanged. New: integration, `tests/dashboard/test_admin.py`, "the traces
list shows the question without loading the payload, and lists a payload that isn't an object". It seeds one
trace whose payload is a JSON array, beside one with a question. The list answers 200 and shows the question,
with an empty cell for the array. The list's captured SQL reads `payload -> 'question'` and never the whole
`payload` column.

## Contract

The contract does not change: no route, SSE event or table is created, changed or removed. `/dash/admin` keeps
the columns and filters LLD "Dashboard pages" lists. The models refactors (`GATEWAY_STATE_ID`, the constraint
comprehension, the `CorpusVersion` queryset method) produce no migration (AC2).

## Contract verification

Nothing to verify: the contract does not change.

## Decisions

- **Area.** This task takes the open items whose file is under `apps/dashboard/`, Python or static:
  - the pages app: `views.py` (except its trace page), `charts.py`, `format.py`, `errors.py`, `urls.py`,
    `http.py`, `language.py`, `budget.py`, `status.py`, `evals.py`, `eval_catalog.py`, `defenses.py`,
    `defense_catalog.py`, and `static/pages/js/*.js`;
  - the `data` app (models, admin, snapshots, retention, the management commands);
  - `rag_dashboard/`.

  `data/` is in because the task's named item is in `data/admin.py`, and no other cleanup names that app. The
  following go to their siblings:
  - task 24: templates (`*.html`, `templates/admin/` included), `trace_tools.py`, `styles.css`,
    `activity.py`, `sources.py`, and `views.py`'s trace page (owner, 2026-12-10). That covers seven items: the
    expiry text, `detailed_sources`, the timeline tie-break, `chunk_marks`, `_Row`, the `_Source`/`ToolPassage`
    merge and `has_tool_passages`. F04-T04's `_Source.marks` comment and `trace_tools.py` docstring row
    (line 29) is task 24's too, since both files are in its trace area;
  - task 20: `tests/dashboard/`;
  - task 19: `AGENTS.md`, and the records whose fix lands in no file (F04-T08's "no server-side cache"
    note, line 11);
  - task 28: `infra/`.
- **A row has one owner** (owner, 2026-12-10). A row that names files of two cleanups belongs to the task whose
  file holds the main fix. That task closes the whole row and may edit the small part in the sibling's file.
  Here that means:
  - item 05: `charts.py`, plus `activity.html`;
  - item 18: `limits.py`, plus the AC3 constants in `test_trace_page.py`;
  - item 43: `render_public`, plus its call in `sources.py`.

  Whichever task merges second rebases.
- **Comment-only items, renames and constant moves stay with this task** (owner, 2026-12-10), when they are in
  its files. That covers items 22 and 28, and the PEP 8 moves of items 13, 18 and 29.
- **Closed items stay closed.** An item marked fixed, done, obsolete, dropped or recorded is closed. So is one
  with "Accepted risk" or "Fix in F02-T<NN>" for another task, and one with a "deferred" status that names its
  trigger (F01-T15's T15-5). They are not in the count.
- **What counts as a behavior change.** A fix is a cleanup only when every response gives the same output as
  before for every input a caller can produce: status, headers, body, chart geometry, stored rows, command
  output and exit code. A fix that changes output, visible output included, or that a review left to the owner,
  is not decided here and not fixed. It goes to "Sent to F02-T32" (owner, 2026-12-10). Task 18's named item
  stays here, because its behavior change is approved.
- **Race and impossible-input fixes are cleanup** (owner, 2026-12-10). Four items change output only across a
  race, or for an input no writer produces: items 03, 10 and 16, and item 44's `/` rule. They go in their own
  commit (commit 6), so it can be dropped without touching the rest.
- **Kept** (owner, 2026-12-10). An item whose own suggestion is to accept, to change nothing, or to wait for a
  condition that hasn't happened is marked `kept (F02-T23)`, with the reason. There are 11, marked "kept" in the
  inventory.
- **Obsolete, decided now** (4 items; the implementation confirms each still reads so at HEAD):
  - item 06, `format.py` `MS_PER_S` (F02-T06): `views.py`'s copy is gone (it has `US_PER_MS`), and the
    suggested import from `rag_core.units` breaks ADR 0015. The two copies left are in separate apps (`pages`,
    `data`).
  - item 12, `views.py` cooldown past its `until` (F02-T07): LLD "Dashboard pages", "Status" now says a
    cooldown is shown as written even when its end has passed.
  - item 27, `evals.py` `_trend_chart` en and pt targets (F03-T03): `config/evals.yaml` holds one target per
    metric, applied to every language, so a run can't store two.
  - item 40, F04-T08's "the example marks repeat the harness's rule": since F04-T14, `_mark` reads the run's
    stored `failed_to_measure` list, not the outcomes.
- **Obsolete found at implementation.** For each item, the implementer opens the named symbol at HEAD. If it is
  gone, or the case can no longer happen, the item is marked obsolete, naming the commit or task that changed it,
  and not fixed. If a planned fix turns out to change output, the item is not fixed. The PR lists it for
  F02-T32, and it gets no `F02-T23` status.
- **Refactors keep public names.** `charts.line_y`, `charts.gauge`, `charts.line_points`, `charts.line_xs`,
  `charts.line_numbers`, `charts.polyline_segments`, `charts.LinePoint` and `pages.evals.previous_run` stay
  importable under their names, because tests call them. A moved helper is re-imported where it was, so no
  test changes. No constant that the LLD's values table names as "Code (`<file>`)" moves (`EVAL_STALE_AFTER`
  stays in `evals.py`; the snapshot constants stay in `data/snapshots.py`).
- **Status lines.**
  - Table rows with a Status column: replace `open` with the status.
  - Rows without one (F04-T14): append `**Status (F02-T23):** …` to the row's last cell.
  - Bullets: add a `**Status (F02-T23):** …` line, as task 18 did.
  - Items sent to F02-T32 get no line from this task.
- **Cutoff.** The plan commit is the cutoff (owner, 2026-12-10). Before that commit, the main session reruns the
  scan on `main`. An item on this task's files added since `33ff911` joins the inventory under the same rules,
  and later nits go to a later cleanup. Of the static assets, only `trace.js` and `steps3d.js` have open items,
  and every one of them changes behavior, so this task fixes no `trace.js` item.
- **No library.** The task builds no infrastructure.

## Inventory

45 items in scope, from 12 files (paths under `docs/features/`; the line is the row's at `33ff911`, a hint
only, because sibling tasks edit the same files):
- fix: 25;
- named: 1;
- race or impossible input: 4;
- obsolete: 4;
- kept: 11.

| ID | Source file (line) | Item | Outcome |
| --- | --- | --- | --- |
| 01 | `02-transparency/tasks/03-snapshot-pull` (8) | `snapshots.py` `_pull_one`: no test of the atomic block | kept: every source still returns one row |
| 02 | same (10) | `snapshots.py` `_utc`: fractions of a second dropped | kept: its suggestion is "accept" |
| 03 | same (11) | `snapshots.py` `_iso`: a naive time has no zone | fix (race/input, commit 6): assert a zero UTC offset |
| 04 | same (13) | `pull_snapshots.py`: second `CommandError` line | kept: its suggestion is "accept" (`sys.exit` would change output) |
| 05 | `02-transparency/tasks/06-activity-page` (8) | `charts.py` sizes written again in `activity.html` | fix: view boxes and bar heights from `charts` constants, passed in the context |
| 06 | same (9) | `format.py` third `MS_PER_S` | obsolete (see Decisions) |
| 07 | same (10) | `format.py` `_number` bare decimals; repeated divide/round/format | fix: one constant per step, `_scaled` helper |
| 08 | same (16) | `views.py` `charts.ticks(top)` twice, `column_top` recomputed, `Bar.value` unused | fix |
| 09 | same (17) | `views.py` `recent` as dicts | fix: `_RecentRow` dataclass |
| 10 | same (18) | `views.py` `rendered_at` apart from the window's `now` | fix (race, commit 6) |
| 11 | same (19) | `views.py` `DAY_LABEL_EVERY` keyed apart from `WINDOWS` | fix: built from `activity.WINDOWS` with `zip(strict=True)` |
| 12 | `02-transparency/tasks/07-status` (8) | `views.py` cooldown past `until` | obsolete (see Decisions) |
| 13 | same (10) | `data/models.py` `GATEWAY_MODES`/`GATEWAY_REASONS` order; bare `1` | fix: tuples by `OUTCOMES`, `GATEWAY_STATE_ID` |
| 14 | same (11) | `status_store.py` / `snapshots.py` two ISO formatters | kept: "Accepted duplication"; neither precision changed |
| 15 | same (12) | `settings.py` repeats the API's models-file rule | kept: "Accepted"; the pointing comment is in place |
| 16 | `02-transparency/tasks/08-budget` (8) | `views.py` `activity_page`: two `now` reads | fix (race, commit 6) |
| 17 | same (11) | `views.py` spending reuses `_ChartDay` with `counts=[]` | fix: its own row type |
| 18 | same (14) | `rag_dashboard/limits.py` `ABOVE_ZERO`/`BOUNDS` after `Bounds`; the AC3 constants at the end of `test_trace_page.py` | fix, whole row: `Bounds` in its own module; the test constants move up |
| 19 | `02-transparency/tasks/10-owner-removal-and-review` (8) | `data/admin.py` traces list loads whole payloads | named: annotate the question, defer `payload` |
| 20 | `03-evals/tasks/01-evals-page-current-results` (36) | `evals.py` language columns in jsonb key order | fix: explicit order (`en`, `pt` first, then the rest sorted) |
| 21 | `03-evals/tasks/02-failures-and-flipped-results` (7) | `evals.py` `previous_run` "went live" `Exists` | fix: `CorpusVersion` queryset method |
| 22 | same (34) | `evals.py` `_Shown.hidden` comment names `_hides_question` | fix: point it at `_hidden_cases` |
| 23 | `03-evals/tasks/03-trend-across-versions` (7) | `evals.py` `_trend_query` reads whole `metrics` | kept: "revisit when the runs grow" |
| 24 | same (10) | `evals.py` current run read twice; `previous_run` its own query | fix: pick the current run from the trend's list |
| 25 | same (12) | `charts.py` `line_y` repeats `tick_y`'s projection | fix: one helper; `line_y`/`tick_y` delegate |
| 26 | same (14) | `charts.line_chart` generic | kept: "once a second line chart exists" |
| 27 | same (26) | `evals.py` `_trend_chart` en/pt targets | obsolete (see Decisions) |
| 28 | same (30) | `charts.py` module docstring: chart text only HTML | fix: name the gauge and line chart as exceptions |
| 29 | same (32) | `charts.py` `LINE_NUMBER_Y = LINE_HEIGHT - 8` | fix: `LINE_LABEL_GAP` |
| 30 | same (34) | `evals.py` context differs from the plan's forecast | kept: "none in code" |
| 31 | same (37) | `charts.py` `line_axis` left margin | kept: "when an ms metric becomes gated"; none is |
| 32 | `03-evals/tasks/06-langsmith-snapshot-pull` (10) | `evals.py` `_langsmith` / `status.py` `_uptime` repeat the newest-snapshot query and window rule | fix: `latest_snapshot(source, kind)`, `window_days(payload)` |
| 33 | same (11) | `evals.py`/`status.py` repeat `data/snapshots.py`'s constants | fix: import them |
| 34 | same (22) | `evals.py` `RUNS_MIN` repeats `data/snapshots.py`'s | fix: import it |
| 35 | same (44) | `snapshots.py` `_project_stats` zero-run missing keys | kept: "if the owner wants it pinned"; no such request |
| 46 | same (12) | the "valid run count" rule written in `snapshots._project_stats` and `evals._langsmith` | fix: one shared check, with item 32's helpers; if the two rules differ, the item is not fixed and the PR lists it for F02-T32 |
| 47 | same (16) | `snapshots.py` `ProjectNotFound(InvalidResponse)` inherits "invalid answer (HTTP 200)" | kept: "if more such cases come"; none has |
| 37 | `04-agent-and-defenses/tasks/07-expected-layer-in-attack-cases` (10) | `data/models.py` two `CheckConstraint`s copied | fix: comprehension; no migration |
| 38 | `04-agent-and-defenses/tasks/08-defenses-page` (7) | `defenses.py` `Example.mark` and `mark_text` | fix: `mark_text` a property of `mark`; the template is unchanged |
| 40 | same (14) | the example marks repeat the harness's rule | obsolete (see Decisions) |
| 41 | same (17) | `pages.defenses` imports from `pages.views` and `pages.evals` | fix: `pages/labels.py`, `pages/eval_runs.py` |
| 42 | same (19) | `hidden_cases` reads every dataset | fix: optional `dataset` filter |
| 43 | same (21) | every page repeats `page_language` → `override` → `render` → `public_page` | fix, whole row: `render_public` in `pages/http.py`, used by `views.py`, `evals.py`, `defenses.py`, `sources.py` |
| 44 | `04-agent-and-defenses/tasks/14-one-failed-to-measure-rule` (14) | `evals.py` `unmeasured_cases` repeats `_run_header`'s guard | fix: `_failed_to_measure_list(run)` (commit 4); `split("/", 1)` dropping entries without `/` (race/input, commit 6) |
| 45 | same (15) | `defenses.py` tri-state `bool \| None` | fix: pass the set to `_example` |

Per file:

| Source file | Items |
| --- | --- |
| snapshot-pull | 4 |
| activity-page | 7 |
| status | 4 |
| budget | 3 |
| owner-removal | 1 |
| evals-page | 1 |
| failures | 2 |
| trend | 9 |
| langsmith | 6 |
| expected-layer | 1 |
| defenses-page | 5 |
| one-failed-to-measure | 2 |

**Commits**, in this order, each passing `uv run pytest tests/dashboard -q` and ruff before the next:
1. `fix: defer the trace payload in the owner's traces list (F02-T23)`: item 19 and its test.
2. `refactor: data app constants, constraints and the went-live query (F02-T23)`: items 13, 18, 21 and 37, then
   `makemigrations --check --dry-run`.
3. `refactor: one reader for the external snapshots (F02-T23)`: items 32, 33, 34 and 46. `window_days` keeps each
   page's rounding; if the two differ, the shared helper is dropped and item 32 is marked fixed for the query
   only.
4. `refactor: eval data, labels and page rendering out of the page modules (F02-T23)`: items 20, 22, 24, 38,
   41, 42, 43, 44 (the helper) and 45.
5. `refactor: chart, format and overview context helpers (F02-T23)`: items 05, 07, 08, 09, 11, 17, 25, 28 and
   29.
6. `refactor: one clock per render and guards on internal inputs (F02-T23)`: items 03, 10, 16 and 44 (the `/`
   rule). Kept apart so it can be dropped alone.
7. `docs: record F02-T23 outcomes in the review nits (F02-T23)`: every status line, the task's checkboxes and
   Status "done".

## Sent to F02-T32

Not decided and not fixed here. Each would change behavior, visible output included, or is left to the owner.
Paths are under `docs/features/`; lines are at `33ff911`.

- `01-grounded-answers/tasks/15-retention-job` (72), `commands/retention.py` "1 rows": the command's output
  wording changes, and tests pin it.
- `02-transparency/tasks/08-budget` (10), `charts.py` gauge: the cutoff label moves near 0 and 1.
- `02-transparency/tasks/08-budget` (12), `views.py` cost ticks: the axis ticks and the cap-0 axis top change.
- `02-transparency/tasks/10-owner-removal-and-review` (10), `settings.py`: the admin's cookie names change.
- `02-transparency/tasks/10-owner-removal-and-review` (15), `settings.py`: in the admin process, an APPEND_SLASH
  redirect starts carrying the session's `Set-Cookie`/`Vary: Cookie`.
- `02-transparency/tasks/10-owner-removal-and-review` (17), `errors.py`: the error pages gain `Cache-Control:
  no-store`.
- `02-transparency/tasks/11-visual-layer` (8), `steps3d.js`: a failed scene setup disposes the WebGL context.
- `02-transparency/tasks/11-visual-layer` (9), `steps3d.js`: the tip hides when a drag starts.
- `02-transparency/tasks/11-visual-layer` (10), `steps3d.js`: the tip's clamp uses its real width.
- `02-transparency/tasks/11-visual-layer` (13), `steps3d.js`: the idle sway's frame rate drops.
- `02-transparency/tasks/11-visual-layer` (16), `trace.js`: a second finger no longer cancels the first's tap.
- `02-transparency/tasks/11-visual-layer` (17), `trace.js`: a swipe stops counting as a tap.
- `03-evals/tasks/01-evals-page-current-results` (20), `eval_catalog.py` `at_most`: the harness stores the
  bound, and the page reads it (a harness change).
- `03-evals/tasks/01-evals-page-current-results` (57), `evals.py` `_is_metric`: a group with a member named
  `value`, `target`, `passed` or `n` stops reading as one metric.
- `03-evals/tasks/01-evals-page-current-results` (59), `evals.py` `_flatten`: a name collision keeps both rows.
- `03-evals/tasks/01-evals-page-current-results` (61), `evals.py`: a bare stored target stops reading as
  "reported".
- `03-evals/tasks/02-failures-and-flipped-results` (18), `evals.py` `_shown`: an empty stored answer reads as
  missing.
- `03-evals/tasks/06-langsmith-snapshot-pull` (21), `evals.py` `_langsmith`: an unreadable newest row falls back
  to an older one.
- `04-agent-and-defenses/tasks/08-defenses-page` (33), `defenses.py` `_complement`: a share that isn't a number
  shows "not measured".

## Files and interfaces

- `apps/dashboard/data/admin.py`: `PublicTraceAdmin.get_queryset` annotates
  `question_text=KeyTextTransform("question", "payload")` and defers `payload`. `question()` returns the
  annotation, or `""`.
- `apps/dashboard/data/models.py`:
  - `GATEWAY_MODES`/`GATEWAY_REASONS` move next to `OUTCOMES`;
  - `GATEWAY_STATE_ID = 1`;
  - the two `eval_results` constraints come from one comprehension;
  - a `CorpusVersion` queryset method for "went live" (`active`, or `retired` with a linked run).
- `apps/dashboard/rag_dashboard/limits.py`, `rag_dashboard/bounds.py` (new): `Bounds` moves out, so `ABOVE_ZERO`
  and `BOUNDS` follow the imports.
- `apps/dashboard/pages/labels.py` (new): `label`, `OUTCOMES`, `NO_VALUE`. `views.py` imports them.
- `apps/dashboard/pages/eval_runs.py` (new): `current_run`, `previous_run`, `hidden_cases(runs, dataset=None)`,
  `unmeasured_cases`, `_failed_to_measure_list`. `evals.py` imports them, so `pages.evals.previous_run` still
  resolves.
- `apps/dashboard/pages/snapshot_reads.py` (new): `latest_snapshot(source, kind)` and `window_days(payload)`,
  used by `evals.py` and `status.py`. Both import the source and kind constants and `RUNS_MIN` from
  `data/snapshots.py`. The valid-run-count check (item 46) is shared by `snapshots._project_stats` and
  `evals._langsmith`.
- `apps/dashboard/pages/http.py`: `render_public(request, template, context) -> HttpResponse`. It renders under
  `translation.override(page_language(request))` and applies `public_page`. `views.py`, `evals.py`,
  `defenses.py` and `sources.py` call it; the trace page keeps its own status codes through the helper's
  `status` argument.
- `apps/dashboard/pages/evals.py`:
  - explicit language order;
  - the current run taken from the trend's runs;
  - the `_Shown.hidden` comment.
- `apps/dashboard/pages/defenses.py`:
  - imports from `labels` and `eval_runs`;
  - `Example.mark_text` becomes a property;
  - `_example` takes the unmeasured set.
- `apps/dashboard/pages/charts.py`:
  - one value-to-y projection behind `tick_y` and `line_y`;
  - `LINE_LABEL_GAP`;
  - view-box and bar-height constants for the activity charts;
  - `stacked_columns` takes `top`, and `Bar.value` goes;
  - the module docstring names its SVG-text exceptions.
- `apps/dashboard/pages/format.py`: named decimal steps; `_scaled(value, divisor, step, decimals)`.
- `apps/dashboard/pages/views.py`:
  - the overview's context (`_activity_context`, `_budget_context`): `_RecentRow`, a spending row type,
    `DAY_LABEL_EVERY` built from `WINDOWS`, ticks computed once, and the chart sizes in the context;
  - one `now` per render (commit 6).
- `apps/dashboard/pages/templates/pages/activity.html` (task 24's file, item 05 only): the view boxes and bar
  heights come from the context.
- `apps/dashboard/pages/sources.py` (task 24's file, item 43 only): calls `render_public`.
- `apps/dashboard/data/snapshots.py`: `_iso` asserts a zero offset (commit 6).
- `tests/dashboard/test_admin.py`: the new AC2 test.
- `tests/dashboard/test_trace_page.py` (task 20's file, item 18 only): the AC3 constants move up, with their
  values unchanged.
- The 12 source `review-nits.md` files: status lines.

## Existing tests that change

None in what they assert. `tests/dashboard/test_trace_page.py` has its AC3 constants moved to the constants block
(item 18), with the same values. One test is added (`tests/dashboard/test_admin.py`, the named item). Tasks 20
and 24 also edit `test_admin.py`, `test_trace_page.py`, `views.py`, `activity.html` and `sources.py`, so the
merges may conflict; whichever merges second rebases.

## Data change

None.

## Updated documents

None. LLD "Dashboard pages" already describes the traces list by what it shows, which doesn't change. No
constant the LLD's values table places moves.
