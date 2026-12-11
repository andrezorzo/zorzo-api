# 33: Evals page texts and layout

**Status:** in progress

**What to build:** A visitor reading `/dash/evals` gets texts that say what is stored, and a layout that holds on
a phone and for a screen reader. Each item comes from a review and is listed by its F02-T32 id and source
(`review-nits.md` of that task):

- T32-26 (F03-T02, `evals.py` `_shown`): an empty stored answer (`""`, a retrieval row with no hits) reads as
  missing, so the fold no longer says "expected and answer" over nothing;
- T32-37 (F03-T01, `evals.html`): each "definition" link names its metric for a screen reader, instead of a dozen
  identical "definition" links (WCAG 2.4.4);
- T32-38 (F03-T01, `evals.html` and `styles.css`): a reported metric renders no empty verdict span, and the
  datasets card on a phone labels its case count;
- T32-39 (F03-T01, `styles.css`): "n = 28" stays on one line at 390 and 360 px;
- T32-40 (F03-T02, `evals.html` and `eval_side.html`): a flipped career-fact row prints the "not shown" note once,
  in the question cell;
- T32-41 (F03-T03, `eval_trend.html`): the trend legend's "blocked" and "live, blocked" marks draw the cross the
  chart draws on a blocked run's point.

Each fix changes what the page shows, so none was a cleanup. Added after the breakdown, by task 32's triage
(owner's decision, 2026-12-11).

**Decisions owned:**
- The hidden label's text for the "definition" links, in English and Portuguese.

**Blocked by:** none (task 32 decided these items).

- [ ] **AC1** · A failure or flipped row whose stored answer is `""` reads as having no answer: its fold says
  "expected" when the expected text is stored, and shows no fold otherwise (page test).
- [ ] **AC2** · Each "definition" link's accessible name includes its metric's label, in English and Portuguese
  (page test).
- [ ] **AC3** · A reported metric's cell has no verdict span, and the datasets table's case count cell carries a
  `data-label` that the phone layout shows (page test; screenshot at 390 px).
- [ ] **AC4** · At 390 and 360 px "n = <n>" doesn't wrap (screenshots at both widths).
- [ ] **AC5** · A flipped career-fact row shows the "not shown" note once, in its question cell (page test).
- [ ] **AC6** · The trend legend's "blocked" and "live, blocked" entries draw the chart's cross mark (page test
  on the legend's markup; screenshot).
- [ ] **AC7** · Each item's `review-nits.md` row is marked fixed with this task's id.
