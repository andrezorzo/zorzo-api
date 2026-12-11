# Plan for F02-T42: Browser check on the production models file

Task: [task.md](task.md) · Spec: [spec.md](../../spec.md) · PRD: [prd.md](../../prd.md)

Added after F02-T38 (owner's decision, 2026-12-11). The F02 spec predates it, so the task's "Decisions owned" are
what this plan executes. Blocked by F02-T38, merged 2026-12-11 (#231). The code was read on zorzo-api `main`
`9420fd2` (2026-12-11).

**What F02-T38 saw** (its `capture.md`, "The browser check on the new seed"): on a database seeded with
`config/models.yaml` and a dashboard serving that file, `node check.mjs` gave 52 PASS, 5 FAIL; on its own setup
(`config/models.local.yaml` for both) 57 PASS. Nothing else differs between the two runs. The production file has
longer chains (several entries per stage, paid ones among them), so the activity page's "Active chain" panel
(`activity.html`, `p-chain`) is taller and every panel after it, the daily spending chart included, sits lower.

**The failures, read against the code:**

- **T6 columns tooltips [pt], [en]** (`check.mjs`, "T6 [lang] columns tooltips (mouse)") and **V3 daily-spending
  tips [pt], [en]** (`values.mjs` `checkColumns` with `kind: "spend"`): both hover `[data-tip="spend-1"]`, the
  first day of the daily spending chart, through `hoverTip` (`check.mjs`): `scrollIntoViewIfNeeded`, then
  `hover({ force: true })` at the centre of the day's `<g>`. V3 reports `tip day "undefined"`: no visible
  `.tip` with a first line. `tips.js` opens a tip on the target's `pointerenter` and fills it from the row whose
  `id` is the target's `data-tip` (`content`). The template writes `spend-<n>` on both the `<g>` and the table's
  `<tr>` (`activity.html`), so the tip has a source. Two candidates remain:
  1. **The check:** the hover lands on another element (`force: true` skips Playwright's check that the target
     receives the pointer), for example a tip left open by the chart before it or a panel the taller page moved
     over that point; `pointerenter` never fires on `spend-1`.
  2. **The dashboard:** a visitor's pointer on the first spending day doesn't open its tip, for the same cause seen
     from the page's side (something covers the chart's first slot), or the tip opens with no content.
- **AC4 light SVG** (`check.mjs`, "AC4 light SVG: aria-hidden, no text, pointer-events none, links reachable"):
  `tab link hit=false`. The item asks `document.elementFromPoint` at the centre of the first `a.tab` (the page
  tabs, `base.html`) without scrolling. It runs after "AC2 mouse", which scrolls `.steps3d` into view.
  `elementFromPoint` returns `null` for a point outside the viewport, so when the page is scrolled far enough that
  the tabs are above it, the item fails whatever the page does. Most likely a fault in the check; confirmed by
  logging the tab's `getBoundingClientRect().top` at that moment.

## Criteria

### AC1

**Mark:** document

**Scenario:** Given the dashboard seeded and served with `config/models.yaml` (setup in `findings.md`), when the
implementer runs the failing items with a diagnostic (for each hover: the point, `document.elementFromPoint` at
it, whether `pointerenter` reached the target, the tip's content; for AC4: the tab's rect and the viewport), then
`findings.md` in the task folder holds, for each of the five, the evidence and the verdict, check or dashboard.
For a dashboard fault the evidence includes the same pointer action done in a headed Chromium at that scroll
position (a screenshot with the pointer on the first spending day). The reviewer finds a verdict per failure and
evidence that supports it.

### AC2

**Mark:** browser test (the browser check), applies only if AC1 finds a dashboard fault

**Scenario:** Given the dashboard seeded with `config/models.yaml`, when the pointer enters the first day of the
daily spending chart, then its tip shows that day and its cost. The test is a check item that fails on `main` and
passes with the fix, its output in `findings.md` before and after. If AC1 finds only check faults, `findings.md`
says so and AC2 has nothing to prove.

**Planned test:** `tools/browser-check/check.mjs`, the existing "T6 [lang] columns tooltips (mouse)" and V3
items, with the hover made strict (decision 2), which then fail on the unfixed page.

### AC3

**Mark:** document (browser check runs)

**Scenario:** Given the branch at its final commit, when `node check.mjs <base-url> <trace-id> --expected <file>`
runs once on a dashboard seeded and served with `config/models.yaml` and once with `config/models.local.yaml`
(each on a fresh database, as in F02-T11's `manual-check.md`, "Setup"), then each run ends with every item PASS
(plus the one MANUAL item), and `browser-check.md` in the task folder records both summaries and the item count.

## Contract

The contract doesn't change.

## Contract verification

None: no route, event or table.

## Decisions

1. **Investigate before fixing, one diagnostic run.** The task names two possible places for each fault, and the
   code alone doesn't settle the hover ones. The implementer seeds once with `config/models.yaml`, serves it, and
   adds a temporary diagnostic to the failing items (not committed); the findings decide where each fix goes.
   One heavy run at a time on the machine (root `AGENTS.md`, "Full verification").
2. **`hoverTip` stops forcing the hover, and checks the pointer reached the target.** `force: true` hides exactly
   this class of fault: a hover that lands on another element passes silently or fails with an unrelated message.
   The helper moves the pointer to a point inside the target that `elementFromPoint` resolves to the target or a
   child of it (the day's `rect.hit` covers the slot's full height, so such a point exists unless something covers
   the whole slot), and fails with the element found there when there is none. A day whose whole slot is covered is
   a dashboard fault, so the check then reports it rather than hiding it. This holds whatever AC1 finds.
3. **AC4 scrolls the tab into view before asking `elementFromPoint`.** The item checks that the light SVG never
   takes a click from a link; a point outside the viewport tests nothing. If AC1 shows the tab was in view and still
   not hit, that is a dashboard fault and AC2's rule applies to it instead.
4. **A dashboard fault is fixed in the dashboard, with the check as its test** (AC2). The pages have no Playwright
   suite in zorzo-api; the browser check is the browser test of the visual layer (`apps/dashboard/AGENTS.md`,
   "Browser check of the visual layer"). A server-side cause (a template or `charts.py` value) also gets a pytest
   in `tests/dashboard/`.
5. **The check keeps one standing setup, `config/models.local.yaml`** (the task's second owned decision; owner's
   decision, 2026-12-11). Decision 2 makes the check fail loudly on a covered target in any layout, and AC3 runs
   both files once; a second standing run would double a manual check that already takes the machine's memory for
   several minutes. Discarded: adding "and once with `config/models.yaml` for the seed and the dashboard" to
   `apps/dashboard/AGENTS.md`'s browser-check row.
- **Owner-only steps:** none.

## Files and interfaces

- `tools/browser-check/check.mjs`: `hoverTip(page, locator)` without `force`, resolving a point inside the target
  (decision 2), same return shape; the AC4 item scrolls `a.tab` into view first (decision 3).
- `tools/browser-check/values.mjs`: no change expected (it calls `helpers.hoverTip`); a change only if AC1 points
  at it.
- If AC1 finds a dashboard fault: the file it points at, among `apps/dashboard/pages/templates/pages/activity.html`,
  `apps/dashboard/pages/static/pages/js/tips.js` and the dashboard's stylesheet, plus a pytest in
  `tests/dashboard/` for a server-side cause.
- In the task folder: `findings.md` (AC1, AC2's before and after) and `browser-check.md` (AC3), records.

## Existing tests that change

The browser check's hover helper (decision 2): every item that hovers a `[data-tip]` target now fails when the
pointer can't reach it, where it used to hover through whatever covered it. On `config/models.local.yaml` no item
is expected to change outcome (57 PASS in F02-T38); AC3 shows it.

## Data change

None. `seed.py` already takes the models file as an argument.

## Documents updated

None.

- `docs/lld.md`, "Dashboard pages": no change unless AC1 finds a dashboard fault that breaks a rule it records
  (the tooltips' behaviour); then the `lld` skill's update mode, in the task's PR.
- `apps/dashboard/AGENTS.md`: no change (decision 5).
