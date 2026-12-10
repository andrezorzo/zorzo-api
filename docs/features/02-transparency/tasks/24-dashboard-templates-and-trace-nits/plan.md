# Plan for F02-T24: Dashboard templates and trace nits

Task: [task.md](task.md) · Spec: [spec.md](../../spec.md) · PRD: [prd.md](../../prd.md)

A cleanup of the review nits recorded against the dashboard's templates (`*.html`), the trace and tool-step
rendering (`pages/trace_tools.py` and the trace page's code in `views.py`), `styles.css` and the activity and
sources pages (`pages/activity.py`, `pages/sources.py`), plus the two behavior changes task 18 named for this
task. Each item is fixed; kept, with the reason (its own condition is not met); or marked obsolete, with the
reason. An item whose fix would change behavior (visible output included), or that a review left to the owner,
is not fixed: it is listed under "Sent to F02-T32" (owner's decision, 2026-12-10). Nothing else a visitor sees
changes.

**How the inventory was made** (on `main` 4a8bed4, 2026-12-10): every table row and every top-level bullet of
the 52 `review-nits.md` files under `docs/features/` was read; an item is in scope when its file is one of the
paths above. Closed items (fixed, obsolete, dropped, accepted risk, or moved by task 18 to another task) are
left out. The shared rules of the sibling cleanups (owner's decision, 2026-12-10) settle the boundaries: a row
naming files of two cleanups belongs whole to the task whose file holds the main fix, which may edit the small
part in the sibling's file (rule A); comment-only items and renames go to the area's task (rules B and C). So
this task also takes the seven trace-page items in `views.py`, F04-T04's `trace_tools.py` comment items,
F02-T09 `NO_DATE`, F02-T08 `spend-day`/`col-day` and F04-T08 `.d-table`. Left to siblings: the rest of
`views.py`, `charts.py`, `evals.py`, `defenses.py`, `format.py`, `data/`, the static JS (`trace.js` included),
F02-T06's chart view boxes and F04-T08 `Example` (T23); `tests/dashboard/` (T20); the prototype (T19);
zorzo-site (T21, T28).

**Cutoff.** Nits recorded after this plan's commit go to a later cleanup.

## Inventory

50 items in scope: 21 fixed, 6 kept, 1 obsolete, 3 named records (two findings), 19 sent to F02-T32. Line
numbers are the item's first line in its file on 4a8bed4.

| Source `review-nits.md` | Item (line) | Disposition |
| --- | --- | --- |
| F02-T01 `01-trace-page` | `views.py` citations numbered by retrieval position (8) | Named: number by first use (AC3) |
| | `views.py` "expires in 0 minutes" (11) | F02-T32 |
| | `trace.html` untranslated "fallback" badge (17) | Fix: `{% translate %}` with a `pgettext` context, PT msgstr "fallback" (same word, no visible change) |
| F02-T06 `06-activity-page` | `activity.py` `RECENT_OUTCOMES` alias (11) | Fix: one name (LLD "Activity figures" names one success set) |
| | `activity.py` 6 queries, one CTE (12) | F02-T32 |
| | `activity.py` `now=` vs the database's `now()` (13) | F02-T32 |
| | `activity.py` no shared snapshot (14) | F02-T32 |
| | `activity.py` `CITED_SQL` join (15) | Kept: "if it ever matters"; the page is bounded by retention and the edge cache |
| | `styles.css` topic row grid (22) | F02-T32 |
| F02-T08 `08-budget` | `test_activity_page.py` + `activity.html` `spend-day`/`col-day` (15) | Fix: one column class, T06's count scoped to its panel (rule A: the template holds the fix); to F02-T32 if the shared class draws differently |
| F02-T09 `09-sources-page` | `sources.py` literal `"active"` (8) | Fix: one dashboard constant in `data/models.py` used by `sources.py`, `activity.py` and the constraints; ingest keeps its own (ADR 0015), said in the comment |
| | `sources.py` public `NO_DATE` (9) | Fix: `_NO_DATE` (rule C) |
| | `base.html` tab `{% if %}` twice (10) | Fix: one `{% if %}` per tab emitting both attributes |
| | `base.html` Overview branch never reached (11) | Obsolete: `views.py` sets `active_tab = "overview"` since F02-T06 |
| | `styles.css` `.catalog` repeats `.found` (14) | Fix: shared selector list |
| F02-T10 `10-owner-removal-and-review` | `admin/base_site.html` `userlinks` copy (14) | Kept, when the override still matches the installed Django's `admin/base.html` (checked, version named in the reason); F02-T32 if it drifted |
| F02-T11 `11-visual-layer` | `activity.py` time-per-step query (12) | Kept: "if the page gets slow" |
| | `base.html` ribbon and beam write `d` twice (14) | Fix: `<use>` for the ribbon; F02-T32 if the visual check differs |
| | `activity.html` zero day has no hover target (28) | F02-T32 |
| F02-T12 `12-retrieval-scores-and-excerpt-in-the-trace` | `views.py` `detailed_sources` re-reads the hits (11) | Fix: the flag from the built sources |
| | `trace.html` tables repeat rank and document cells (12) | Fix: one include for the common cells |
| | `styles.css` `nth-child`, repeats, literal px (13) | Fix: target the cell classes, drop repeats, same computed values |
| F02-T15 `15-eval-runs-off-the-free-quota` | `eval_live.html` paid-first sentence (16) | Kept: "accept while the config ships paid-first"; `config/evals.yaml` has `paid_first: true` (checked again at implementation) |
| F02-T29 `29-latency-of-the-paid-route` | `services/trace.py` `cut` (10) | Named: unended calls in `cut` as `tool` (AC4) |
| F03-T01 `01-evals-page-current-results` | `evals.html` `n =` not in catalogs; `blocktranslate` with/bare (23) | Fix: both values with `with`; `n` stays a literal symbol, with a translator comment |
| | `evals.html` raw ints vs `format.count` (33) | F02-T32 |
| | `evals.html` identical "definition" links (39) | F02-T32 |
| | `styles.css`/`evals.html` empty verdict span, unlabeled count (42) | F02-T32 |
| | `styles.css` "n = 28" wraps (48) | F02-T32 |
| F03-T02 `02-failures-and-flipped-results` | `eval_question.html` repeats `trace.html`'s placeholder (10) | Fix: one include |
| | `evals.html`/`eval_side.html` note three times (21) | F02-T32 |
| F03-T03 `03-trend-across-versions` | `styles.css` three parallel state rule sets (17) | Kept: "if a state is added"; none was |
| | `eval_trend.html` legend without the cross (43) | F02-T32 |
| | `evals.html` second no-results wording (49) | F02-T32 |
| F03-T05 `05-nightly-run-and-live-results` | `eval_live.html` literal `"is-fail"` (34) | Fix: compare with the class the context passes (one line in `evals.py`, rule A) |
| F03-T06 `06-langsmith-snapshot-pull` | `eval_langsmith.html` date vs `views._clock` (13) | F02-T32 |
| F04-T01 `01-tool-registry-and-tool-step` | `services/trace.py` cut tool call (50) | Named: same finding as F02-T29's (AC4) |
| F04-T04 `04-tool-steps-on-site-and-trace` | `trace_tools.py` `TOOL_CHUNKS_SQL` loses the "..." (8) | F02-T32 |
| | `views.py` timeline tie-break (13) | F02-T32 |
| | `trace_tools.py` interface vs plan (16) | Kept: a record of a plan deviation that asks for no change |
| | `styles.css` badge wraps at 1536 px (21) | F02-T32 |
| | `views.py` `_Source.marks` comment and `trace_tools.py` docstring (29) | Fix: "a tool passage's or a hit's calls" in both (rule B) |
| | `trace_tools.py`/`views.py` `chunk_marks` twice (32) | Fix: computed once in `_trace_context`, passed to `tool_passages` |
| | `trace_tools.py` reason written twice near `EXCERPT_READ_FACTOR` (35) | Fix: keep one comment (rule B) |
| | `views.py` `_Row` precomputed `detail` and `tip_lines` (42) | Fix: the row carries them, the template prints them |
| | `views.py`/`trace_tools.py` merge `_Source` and `ToolPassage` (43) | Fix: one source type in `trace_tools.py` |
| | `trace.html` mark legend wording (48) | F02-T32 |
| | `views.py` `has_tool_passages` (53) | Fix: `has_marks` in the view and the template (rule C) |
| F04-T08 `08-defenses-page` | `.d-table` repeats `.e-table` (8, no file named: `styles.css`) | Fix: the tables carry `.e-table` too and keep only their widths; F02-T32 if the pixel check differs |
| | `defenses.html` raw block counts (35) | F02-T32 |

**How implementation decides "obsolete" for the rest.** Before fixing an item, the agent reads the named code on
the branch; if the construct the item describes is gone (the code moved, the case no longer exists), the item is
marked obsolete with the commit or task that removed it, instead of being fixed. A fix that turns out to change
the rendered HTML or the screenshots (AC2) is reverted and the item moves to "Sent to F02-T32".

## Sent to F02-T32

Not fixed here: each fix would change behavior or visible output, or a review left it to the owner. Their
Status reads "sent to F02-T32 (F02-T24)".

- F02-T01 `01-trace-page`, `views.py` expiry (11): the header text under a minute ("less than a minute") or the
  page's `max-age`.
- F02-T06 `06-activity-page`, `activity.py` CTE (12): the page's query structure (the reviewer's owner call).
- F02-T06, `activity.py` `now=` (13): which clock (Python's or the database's) decides the window's rows.
- F02-T06, `activity.py` snapshot (14): the transaction isolation of a render, or an owner's "accept".
- F02-T06, `styles.css` topic rows (22): the topic list's column layout.
- F02-T11 `11-visual-layer`, `activity.html` zero day (28): a new tooltip target for a day with no column.
- F03-T01 `01-evals-page-current-results`, `evals.html` `format.count` (33): `n` and case counts gain digit
  grouping at 1,000 and up.
- F03-T01, `evals.html` "definition" links (39): the links' accessible names.
- F03-T01, `styles.css`/`evals.html` verdict span and count label (42): the cell gap and the mobile card label.
- F03-T01, `styles.css` "n = 28" (48): line wrapping at 390 and 360 px.
- F03-T02 `02-failures-and-flipped-results`, `evals.html`/`eval_side.html` (21): the "not shown" note printed
  once instead of three times.
- F03-T03 `03-trend-across-versions`, `eval_trend.html` legend (43): the legend's marks.
- F03-T03, `evals.html` no-results sentence (49): a second wording with no active version.
- F03-T06 `06-langsmith-snapshot-pull`, `eval_langsmith.html` date (13): the time's format ("if the difference
  isn't wanted" is the owner's call).
- F04-T04 `04-tool-steps-on-site-and-trace`, `TOOL_CHUNKS_SQL` (8): the "..." mark on a cut excerpt.
- F04-T04, `views.py` timeline order (13): the order of a tool row and its `tools` row when they start together.
- F04-T04, `styles.css` cited badge (21): the badge's wrapping at 1536 px.
- F04-T04, `trace.html` mark legend (48): the legend's text, EN and PT.
- F04-T08 `08-defenses-page`, `defenses.html` block counts (35): digit grouping at 1,000 and up.

## Criteria

### AC1

**Mark:** document

**Scenario:** Given the PR's diff, when the reviewer opens each source `review-nits.md` of the inventory, then
every in-scope item's Status reads "fixed (F02-T24)", "kept: <reason> (F02-T24)", "obsolete: <reason>
(F02-T24)" or "sent to F02-T32 (F02-T24)", as the inventory says; the three named records read "fixed
(F02-T24)". The Status goes in the table's Status cell; in a table without one, at the end of the row's last
cell; under a bullet, as a `**Status (F02-T24):**` line, as task 18 did. The count matches the inventory (50).

### AC2

**Mark:** integration test, plus human review

**Scenario:** Given the branch, when the full verification of `apps/api/AGENTS.md` runs, then it passes, and
`git diff main -- tests/` changes no expected value except those AC3 and AC4 need. Given the dashboard served
on main and on the branch over the same seeded database (`tools/browser-check/seed.py`, plus one eval run and
defense events seeded with the SQL of `tests/dashboard/test_evals_page.py` and `test_defenses_page.py`), when
the reviewer compares the rendered HTML of `/dash/` (both windows), `/dash/t/<id>` (one trace with tool calls
and a cut call, one without), `/dash/evals`, `/dash/defenses` and `/dash/sources`, in EN and PT, then the only
differences are the hashed static names, the `spend-day`/`col-day` class and the AC3 numbering; and the
screenshots of the same pages at 1536, 390 and 360 px (the browser check's still-page setup) are the same pixel
for pixel, so the `styles.css` and template refactors draw the same page.

**Planned test:** the full verification; the comparison is recorded in `visual-check.md` in this folder
(commands, page list, the HTML diff and the screenshot comparison).

### AC3

**Mark:** HTTP test

**Scenario:** Given a stored trace whose published claims cite the hits out of retrieval order, a source only
an unsupported claim cites and an uncited hit, when `/dash/t/<id>` renders, then each published claim's `[n]`
is the site's first-use number, the source of the unsupported claim follows, then the uncited hit, and the
sources table lists them in number order (LLD "Dashboard pages", "Citation numbers on the trace").

**Planned test:** HTTP, `tests/dashboard/test_trace_page.py`, "citations are numbered by first use, as on the
site".

### AC4

**Mark:** unit test, plus HTTP test

**Scenario:** Given a recorder that saw a tool call's `start` and no end before `done`, when it builds the
stored trace, then `cut` holds `tool` once (twice-cut calls too); given that trace stored, when `/dash/t/<id>`
renders, then the cut call shows as one cut row with its tool and argument, as before, and no extra row.

**Planned test:** unit, `tests/core/test_trace_recorder.py`, "an unended tool call is listed in cut as tool";
HTTP, `tests/dashboard/test_trace_page.py`, "the tool entry of cut adds no row".

## Contract

The contract doesn't change: no route, event or table changes. The stored trace's `cut` (a list of step names
in `public_traces.payload`) can now hold `tool`; its shape is the same, and the LLD owns its meaning (section
"Documents updated").

## Contract verification

None: no contract item.

## Decisions

- The two named items carry their ripple: the dashboard skips `tool` in the stored `cut`, because it already
  draws each cut call from the `tool` events (`trace_tools.cut_calls`), so the page keeps one row per cut call;
  the eval report starts counting cut tool calls under `tool`, which is what F02-T29's finding asked.
- The citation rule matches the site's `showClaims` (zorzo-site `src/scripts/ui/ask.js`): claims in order, an
  `unsupported` claim adds no number, chunks before tool sources within a claim. The LLD carries the rule
  (owner-approved, 2026-12-10) so the trace page and the site have one written rule.
- AC1 and AC2 are amended and AC3 and AC4 added (owner's decision, 2026-12-10), so each named behavior change has
  its own criterion and its test changes are allowed.
- Boundaries follow the siblings' shared rules and fixed assignments (owner's decision, 2026-12-10). A fix that
  touches a sibling's file (the corpus-status constant in `data/models.py`, the fail class in `evals.py`, the
  `spend-day` count in `test_activity_page.py`) goes in with its item; whichever of T20/T23 and T24 merges second
  rebases.
- Items whose fix changes behavior, or that a review left to the owner, go to F02-T32 unfixed (owner's decision,
  2026-12-10); an item conditioned on something that hasn't happened is kept with that reason.
- The rendered-HTML diff and the pixel comparison are the checks that a refactor changed no output.
- No library is involved: no infrastructure is built.

## Commits

1. `refactor:` templates (`trace.html` badge and include, the shared placeholder include, `base.html` tabs and
   ribbon, `evals.html` `blocktranslate`, `eval_live.html` fail class, `activity.html` column class and its test
   scope), with the `.po`/`.mo` recompiled (`apps/dashboard/AGENTS.md`, "Compile the translations").
2. `refactor:` `styles.css` (`.catalog`/`.found`, `nth-child` and repeats, `.d-table` on `.e-table`).
3. `refactor:` `activity.py` alias, `sources.py` `_NO_DATE`, the corpus-status constant.
4. `refactor:` the trace page's code: `detailed_sources`, `chunk_marks` once, `_Row` fields, one source type,
   `has_marks`, the two comments.
5. `fix:` the stored trace lists an unended tool call in `cut` as `tool`; the trace page skips it (AC4).
6. `fix:` the trace page numbers citations by first use (AC3).
7. `docs:` the Status of every inventory item in its `review-nits.md`, `visual-check.md`, the task's Status and
   AC checkboxes.

Each code commit runs `uv run pytest tests/dashboard -q` (and `uv run pytest tests/core -q` for 5); the full
verification runs once before the PR.

## Files and interfaces

- `apps/dashboard/pages/templates/pages/{base,trace,evals,eval_live,eval_question,activity}.html`, a new include
  for the hidden-question placeholder and one for the trace tables' common cells.
- `apps/dashboard/pages/static/pages/styles.css`.
- `apps/dashboard/pages/locale/pt/LC_MESSAGES/django.{po,mo}`.
- `apps/dashboard/pages/activity.py`, `pages/sources.py` (`_NO_DATE`); `data/models.py` gains the
  corpus-status constant (no migration: same values).
- `apps/dashboard/pages/evals.py`: the fail class in the live block's context.
- `apps/dashboard/pages/trace_tools.py`: one source type replaces `ToolPassage` and `views._Source`;
  `tool_passages` takes the chunk marks.
- `apps/dashboard/pages/views.py`: `_trace_context` skips `TOOL_STEP` in the stored `cut`, computes the marks
  once, sets `has_marks` and `detailed_sources` from the built sources; `_Row` carries `detail` and `tip_lines`;
  `_sources` and `_claims` number by LLD "Citation numbers on the trace".
- `packages/core/src/rag_core/services/trace.py`: `TraceRecorder.build` adds `TOOL_STEP` to `cut` when
  `_calls` holds an unended call.
- `tests/core/test_trace_recorder.py`, `tests/dashboard/test_trace_page.py`: the AC3/AC4 cases;
  `tests/dashboard/test_activity_page.py`: the `col-day` count scoped to its panel.

## Existing tests that change

- `tests/dashboard/test_trace_page.py`: the cases that derive `[n]` from the retrieval position (the
  `enumerate(hits)` marks and the tool-number arithmetic of the F04-T04 case) follow the first-use rule wherever
  the fixture's first use differs from retrieval order (AC3).
- `tests/dashboard/test_activity_page.py`: the `col-day` count reads T06's panel only (the F02-T08 item asks it).
- `tests/evals/test_runner.py` and `tests/evals/test_metrics.py` change only if a fixture trace has an unended
  tool call (AC4).

No other expected value changes (AC2).

## Data change

None: traces stored before the change have no `tool` in `cut` and keep rendering as now; they expire on their own.

## Documents updated

- `docs/lld.md`, "4. Data", "Stored trace": `cut` also names `tool` once when a tool call started and never ended.
- `docs/lld.md`, "6.12 Eval run", step latency: a tool call the deadline cut counts under `tool`.
- `docs/lld.md`, "Dashboard pages", "Tool calls on the trace": the `tool` entry of `cut` adds no row; tool
  passages are numbered with the hits by the new rule.
- `docs/lld.md`, "Dashboard pages": new bullet "Citation numbers on the trace".
