# Plan for F02-T33: Evals page texts and layout

Task: [task.md](task.md) · Spec: [spec.md](../../spec.md) · PRD: [prd.md](../../prd.md)

Not blocked: task 32 decided the six items ([plan](../32-triage-of-the-cleanups-behavior-changes/plan.md),
"Triage" and "Fix tasks"). The F02 spec predates this task; the page is F03's (LLD "8. Client", "Dashboard
pages", "Evals figures" and "Evals trend"), and this task changes how it shows what it already shows, not what
it reads. The code was read on zorzo-api `0ff6de1`.

## What is known

- **T32-26:** `_shown` (`apps/dashboard/pages/evals.py`) tests `expected` and `answer` with `is not None`. A
  retrieval row with no hits stores `answer=""` (`packages/core/src/rag_core/evals/runner.py`, the retrieval
  row's `", ".join(...)`), so the fold reads "expected and answer" and opens on an empty `<dd>`, and a flipped
  side shows an "answer" fold over nothing.
- **T32-37:** each metric row with a sentence ends in `<a href="…#612-eval-run">definition</a>`
  (`evals.html:24`), so a screen reader's link list holds one "definition" per metric.
- **T32-38:** `evals.html:29` always renders `<span class="verdict …">`, empty for a reported metric
  (`_result` gives `""` with no stored `passed`), and `.e-result .verdict` gives it side margins. The datasets
  card below 720 px places the count right of the name (`grid-template-areas: "set cases"`) with no label; its
  `<td class="e-cases">` has no `data-label`. `eval_live.html` renders the same unguarded span.
- **T32-39:** `.e-n` (`styles.css:284`) has no `white-space: nowrap`, so "n = 28" breaks at its spaces in a
  narrow cell (F03-T01 `manual-check.md`, 390 and 360 px).
- **T32-40:** a flipped row includes `eval_texts.html` three times (the question cell, then each
  `eval_side.html`), and each `_Shown` of a career fact has `career_note` true, so the note prints three times.
- **T32-41:** the legend's marks are CSS dots (`<i class="e-dot is-blocked">`); the chart draws a blocked run
  as an SVG circle (`e-mark is-blocked`) with an `e-cross` path from `charts.cross_path` (`LINE_MARK_R` 3.5,
  `LINE_CROSS` 2.5).

## Criteria

### AC1

**Mark:** HTTP test

**Scenario:** Given the current run with failed rows whose stored answer is blank (a retrieval row with no
hits, `""`; and one holding only spaces), one with an expected text and one without, and a flipped case whose
current side's stored answer is `""`, when a visitor opens `/dash/evals`, then the failure with an expected text
shows a fold summarised "expected" holding only that text, the failure without one shows "—", and the flipped
side shows its verdict and reason with no fold.

**Planned test:** e2e of the dashboard (seam 1), `tests/dashboard/test_evals_page.py`, "an empty stored answer
reads as no answer", rows seeded by SQL as in `test_the_failures_list_each_failed_row_of_the_current_run`.

### AC2

**Mark:** HTTP test

**Scenario:** Given the current run with the catalog's metrics, when a visitor opens `/dash/evals` in English
and in Portuguese, then each definition link's text, its hidden part included, is "definition" (or
"definição") followed by its row's metric label (decision below), one link per metric with a sentence, and the
visible text of the link is unchanged.

**Planned test:** e2e of the dashboard, `tests/dashboard/test_evals_page.py`, "each definition link names its
metric", parametrised `en`/`pt`: every `<a>` to the section 6.12 link, read as text, against the label of the
row it sits in.

### AC3

**Mark:** HTTP test, human review

**Scenario:** Given the current run with a reported metric (no stored target, no `passed`) and a gated one,
when a visitor opens `/dash/evals`, then the reported metric's cells hold no verdict mark while the gated
metric's keep theirs, and each dataset's case count cell carries `data-label` "cases" ("casos" in
Portuguese). At 390 px the reviewer sees the label above each dataset card's count (screenshot, with AC4's).

**Planned test:** e2e of the dashboard, `tests/dashboard/test_evals_page.py`, "a reported metric has no verdict
mark" (the row's HTML has no `class="verdict`) and "the datasets' case counts carry their label", parametrised
`en`/`pt`. The screenshot goes in `manual-check.md` (AC4).

### AC4

**Mark:** human review

**Scenario:** Given a throwaway database seeded as in F03-T01's `manual-check.md` (a real run's metrics, `n`
of two digits), when the reviewer opens `/dash/evals` at 390 and 360 px, in English and in Portuguese at 390 px,
then every "n = <n>" sits on one line, no page scrolls sideways, each dataset card labels its count (AC3), and
the trend legend's "blocked" and "live, blocked" marks show the chart's cross (AC6, also at 1536 px).
Screenshots and the script go in this task's folder (`manual-check.md`), with André's verdict.

### AC5

**Mark:** HTTP test

**Scenario:** Given a flipped case that is a career fact, when a visitor opens `/dash/evals`, then the flipped
results section shows "not shown: a fact of André's career" once, in the question cell, and both sides show
their verdict and reason only; its failure row still shows the note in place of its expected and answer.

**Planned test:** e2e of the dashboard, `tests/dashboard/test_evals_page.py`,
`test_a_career_fact_never_shows_its_answers` gains the count (one in the flipped section) and the cell it sits
in (the question cell of the flipped table, none in the before and after cells).

### AC6

**Mark:** HTTP test, human review

**Scenario:** Given stored runs that are live, blocked, and both, when a visitor opens `/dash/evals`, then the
trend legend's "blocked" entry holds the chart's blocked mark (an `e-mark is-blocked` circle and an `e-cross`
path) and "live, blocked" holds the live and blocked circle with the same cross, "live" holds a live circle
and no cross, each in an SVG hidden from assistive technology, and the entries' text is unchanged. The
reviewer sees the crosses in the legend match the chart's (AC4's screenshots).

**Planned test:** e2e of the dashboard, `tests/dashboard/test_evals_page.py`,
`test_the_legend_names_the_three_marks` (`en`/`pt`) gains the marks each entry holds. The task's wording asks
for the legend's markup, as that test already reads it.

### AC7

**Mark:** document

**Scenario:** Given the three source `review-nits.md` files, when the reviewer greps `F02-T33`, then each of
the six items carries `**Status (F02-T33):** fixed.` under its bullet, after its F02-T32 status:
- `docs/features/03-evals/tasks/01-evals-page-current-results/review-nits.md`: T32-37 (definition links),
  T32-38 (verdict span and `data-label`), T32-39 (`n` nowrap);
- `docs/features/03-evals/tasks/02-failures-and-flipped-results/review-nits.md`: T32-26 (`_shown`), T32-40
  (career note once);
- `docs/features/03-evals/tasks/03-trend-across-versions/review-nits.md`: T32-41 (legend cross).

`grep -rc "(F02-T33)" docs/features --include=review-nits.md` totals 6.

## Contract

The contract doesn't change: `/dash/evals` keeps its route, parameters and status codes, and no table or event
changes.

## Contract verification

None.

## Decisions

- **No library:** template, CSS and a view's text rule; no infrastructure.
- **Blank reads as missing (AC1).** `_shown` reads an `expected` or `answer` that is empty or only whitespace as
  not stored, for both texts and in both lists, so the fold's summary names only the texts it holds, and a place
  with no text falls back to "—" or nothing as today (`dash`). Whitespace counts too because a fold over spaces
  shows nothing either; the stored row is untouched.
- **The career note stands once in a flipped row (AC5).** `_shown` gains a keyword, `note` (default true), saying
  whether the note stands in that place; `_flipped` builds both sides with `note=False`. The note's place stays
  the question cell, as the review suggested, and `eval_side.html` doesn't change. With `note=False` a career
  fact's side shows its verdict and reason, as the answer was never passed (LLD "Evals figures").
- **The verdict span renders only with a verdict (AC3),** in `evals.html` and in `eval_live.html` too: the live
  table shows only metrics with a target, but a stored target without a boolean `passed` gives the same empty
  span, and one rule for the page's two metric tables costs one line.
- **The datasets card's label (AC3)** reuses the column header's catalog entry, "cases"/"casos", and the phone
  layout shows it above the count, as the metric cards' and the failure cards' labels do (`display: block`,
  mono, 11 px, faint): the cell joins the existing `::before` rule of the `max-width: 719.98px` block.
- **The legend draws the chart's marks (AC6).** All three point entries ("live", "blocked", "live, blocked")
  become a small inline SVG with the chart's own classes (`e-mark`, `is-live`, `is-blocked`, `e-cross`) and
  geometry (`LINE_MARK_R`, and the cross from `charts.cross_path` at the key's centre), so the legend can't
  drift from the chart; the `.e-dot` rules go. The SVG sets `--line` to the legend's neutral colour (today's
  `--text-dim`), since outside a language's line the chart's `--line` is undefined. "live" changes too, so the
  three marks read as one family; the two line keys and the target key stay CSS.
- **The marks are tested on markup (AC3, AC6),** against the spec's rule of text-only assertions: the task
  asks for it, and `test_the_legend_names_the_three_marks` already reads the legend's classes. What the marks
  look like is AC4's human review.
- **Overlap with the sibling fix tasks.** `apps/dashboard/pages/static/pages/styles.css` is also edited by
  F02-T34 (T32-46, the trace's cited badge) and F02-T35 (T32-34, the activity topic rows); the rules are in other
  sections, so it is a textual merge. `apps/dashboard/pages/charts.py` may also be edited by F02-T35 (T32-35, the
  activity chart's zero-day hit areas); this task adds only to `LineFrame`. F02-T34 changes a msgid (T32-47), so
  it rebuilds the `.mo`; this task adds no msgid (the hidden label below) and
  touches neither `django.po` nor `django.mo`. F02-T36 (admin settings) and F02-T37 (zorzo-site) share no file.
  No zorzo-site figure shows `/dash/evals` (`src/content/figures/`), so F02-T38 is not affected.
- **The hidden label of the definition links (AC2) is the metric's label after a colon: "definition:
  Faithfulness" and "definição: Fidelidade"** (owner's decision, 2026-12-11). The link keeps "definition" visible
  and gains a visually hidden part (`<span class="sr">`), so the accessible name starts with the visible word
  (WCAG 2.5.3, label in name). The colon is the same in both languages, so the hidden part is
  `: {{ row.label }}` and needs no catalog entry, as with "n =". "definition of Faithfulness" / "definição de
  Fidelidade" was the other choice: it needs a new msgid (and the `.mo` that F02-T34 also rebuilds), and some
  Portuguese labels read badly after "de" ("definição de Dentro do limite de ferramentas").
- The plan's other decisions are approved as recommended (owner, 2026-12-11).

## Files and interfaces

- `apps/dashboard/pages/evals.py`: `_shown(results, hidden, *, expected=True, answer=True, dash=True,
  note=True) -> _Shown`, reading a blank stored text as missing (a small helper for the blank rule) and
  setting `career_note` only when `note`; `_flipped` passes `note=False` for both sides.
- `apps/dashboard/pages/charts.py`: `LineFrame` gains the legend key's viewBox, its centre and its cross path
  (`cross_path` at that centre), next to `mark_r`.
- `apps/dashboard/pages/templates/pages/evals.html`: the definition link's hidden metric label; the verdict
  span inside `{% if result.verdict %}`; `data-label="{% translate "cases" %}"` on the `e-cases` cell.
- `apps/dashboard/pages/templates/pages/eval_live.html`: the verdict span inside `{% if result.verdict %}`.
- `apps/dashboard/pages/templates/pages/eval_trend.html`: the three point entries of the legend as
  `<svg class="e-key-mark" viewBox="…" aria-hidden="true" focusable="false">` holding the chart's circle and, for
  the blocked ones, its cross; they read `trend.frame`, since the legend sits outside the charts' `with`.
- `apps/dashboard/pages/static/pages/styles.css`: `.e-n` gets `white-space: nowrap`; `.e-key-mark` (size,
  alignment, `--line`); the `.e-dot` rules removed; in the phone block, `.e-cases::before` joins the labels'
  `::before` rule.
- `tests/dashboard/test_evals_page.py`: the tests named in "Criteria".
- `docs/features/03-evals/tasks/0{1,2,3}-*/review-nits.md`: the six statuses (AC7).
- `docs/features/02-transparency/tasks/33-evals-page-texts-and-layout/manual-check.md` and its screenshots
  (AC4).

## Existing tests that change

- `test_metrics_are_grouped_by_layer_with_both_languages`: the Faithfulness sentence cell ends in "definition:
  Faithfulness" instead of "definition", since the hidden label is text in the cell. The other
  sentence asserts use `startswith` and don't change.
- `test_a_career_fact_never_shows_its_answers` (AC5) and `test_the_legend_names_the_three_marks` (AC6) gain
  assertions; what they assert today still holds.

## Data change

None.

## Documents updated

None. The LLD's "Evals figures" and "Evals trend" say what the page shows (expected, answer and reason; a
career fact's texts never passed; the legend names the marks), and each holds after this task; the hidden
label, the empty-text rule, the note's single place and the legend's drawing are presentation that the page
tests and `manual-check.md` record. The HLD doesn't describe the page's markup.
