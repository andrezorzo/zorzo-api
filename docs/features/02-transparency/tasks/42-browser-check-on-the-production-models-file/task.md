# 42: Browser check on the production models file

**Status:** in progress

**What to build:** The dashboard's browser check (`tools/browser-check/check.mjs`) passes on the scene the posts'
figures are captured from, not only in its own setup. F02-T38 ran it once with `config/models.yaml` for the seed
and the dashboard and got 52 PASS, 5 FAIL, where its own setup (`config/models.local.yaml`) gives 57 PASS
(F02-T38 `capture.md`, "The browser check on the new seed"). The five:

- "T6 columns tooltips" [pt] and [en] and "V3 daily-spending tips" [pt] and [en]: the first column of the daily
  spending chart gives an empty tip, "tip day undefined".
- "AC4 light SVG": "tab link hit=false"; the check asks `elementFromPoint` at the centre of `a.tab`, which finds
  nothing when that point is outside the viewport.

The only difference between the two setups is the models file, whose longer chains make the right column taller,
so the spending chart and the page's scroll positions move. Each failure is either the check aiming at a point the
taller page moved (a fault in the check) or a visitor who gets an empty tip or can't reach the link (a fault in
the dashboard). Added after F02-T38 (owner's decision, 2026-12-11).

**Decisions owned:**
- For each of the five, whether the fault is in the check or in the dashboard.
- Whether the check also runs on `config/models.yaml` from now on, as a second setup in F02-T11's
  `manual-check.md`, "Setup".

**Decisions consumed from other tasks:**
- The browser check's setup and items (F02-T11 `manual-check.md`; F02-T35 `browser-check.md`).
- The seed as F02-T38 changed it.

**Blocked by:** F02-T38.

- [ ] **AC1** · The cause of each of the five failures is recorded in the task folder, with the evidence that
  places it in the check or in the dashboard (document).
- [ ] **AC2** · A fault in the dashboard is fixed with a test that fails before the fix and passes after it
  (test).
- [ ] **AC3** · The browser check passes every item on the dashboard seeded and served with `config/models.yaml`,
  and still with `config/models.local.yaml` (browser check runs, recorded in the task folder).
