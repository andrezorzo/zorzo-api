# 03: Trend across versions

**Status:** in progress

**What to build:** A technical evaluator sees on `/dash/evals` each gated metric, per language, across the stored pre-release runs, one point per run in creation order, with the runs that went live and the ones the gate blocked marked, so that changes are visibly measured and a blocked version is shown, not hidden (spec "Trend").

**Decisions consumed from other tasks:**
- The metric catalog and the page's sections (01).

**Blocked by:** 01 Evals page with the current results.

- [ ] **AC1** · One series per gated metric and language over the stored `pre_release` runs, in creation order; a run linked to a version that was activated (status `active` or `retired`) is marked as live, and a run with `passed` false is marked as blocked and stays on the chart.
- [ ] **AC2** · The chart is a server-rendered SVG, and its figures are also in the HTML, so the page reads in full without JavaScript.
- [ ] **AC3** · The chart is checked at 390, 820 and 1536 px with screenshots in the task folder.
