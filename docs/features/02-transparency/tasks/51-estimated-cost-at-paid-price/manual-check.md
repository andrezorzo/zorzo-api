# F02-T51 manual check (visual check of the estimated cost)

The plan's "Visual check": the trace header and timeline, the budget panel and the daily spending, in English and
Portuguese at 390, 820 and 1536 px, with `config/models.yaml`.

## Setup used

- Throwaway database `zorzo_t51vc_check` on the local Postgres, migrated with `manage.py migrate`, seeded with
  `uv run python tools/browser-check/seed.py <url> config/models.yaml --expected-out <file>` (trace
  `3bd02918-1236-4d8f-814a-9600984d1bfa`).
- Dashboard served with `APP_ENV=local MODELS_FILE=config/models.yaml gunicorn` on 127.0.0.1:8751, from this
  worktree. Database dropped and server stopped afterwards.
- Screenshots taken with a small Playwright script (Chromium, element screenshots) kept outside the repo.

## check.mjs result

First run (before the fixes): `node check.mjs ... --expected <file>` exited 1 in its preflight ("no spend column
segment with a height; no spend day without segments"): the daily spending's `col-day` groups now hold a
`<rect class="est">` after the `rect.seg` ones, and the preflight regex did not allow it.

Fixes made:

1. `tools/browser-check/check.mjs`: the preflight regex now allows `rect.est` after the `rect.seg` rects, and still
   counts only `rect.seg` for the spend (a day is "without segments" when it has none, whatever `est` rects follow).
   `values.mjs` already read only `rect.seg`; unchanged.
2. The trace timeline's "est." line: the amount is wrapped in a `<span class="nw">` (`white-space: nowrap`, in
   `styles.css`; no inline style), so "est." may sit above the amount but "US$ 0,00021" never splits. Now two
   lines at 390 px ("est." / "US$ 0,00021") instead of three.

Rerun after the fixes, on a fresh database `zorzo_t51fix_check`, `MODELS_FILE=config/models.yaml`, the same file
passed to the seed (trace `29bad68e-b02d-40ce-aa71-4c2a80455866`): exit 0, `57 PASS, 0 FAIL` (one row MANUAL:
real-finger touch). Database dropped and server stopped afterwards.

## Screenshots (`screens/`)

| What | en | pt |
|---|---|---|
| Trace header ("Estimated cost") | `trace-header-en-{390,820,1536}.png` | `trace-header-pt-{390,820,1536}.png` |
| Trace timeline ("est." rows, price line) | `trace-timeline-en-{390,820,1536}.png` | `trace-timeline-pt-{390,820,1536}.png` |
| Overview, today's budget | `overview-budget-en-{390,820,1536}.png` | `overview-budget-pt-{390,820,1536}.png` |
| Daily spending (chart, legend, table) | `daily-spending-en-{390,820,1536}.png` | `daily-spending-pt-{390,820,1536}.png` |

## What to look at

1. The "est." line in the timeline's cost column at 390 px: now "est." above "US$ 0,00021" (en and pt), the
   amount in one piece; rows keep their height and alignment. At 820 and 1536 px the same two lines are tight but
   readable.
2. No sideways scroll at 360 and 390 px (measured earlier: `scrollWidth - clientWidth` = 0 on the overview and the
   trace, en and pt); the fix only shortens the cost cell.
3. In the daily spending the estimate outline is only seen on the day with no spend (12/10); on the other days it
   coincides with the spent column's edge, so it is not told apart. At 1536 px the chart is short (about 220 px
   tall). Nothing overlaps or clips in any of the 24 images.
4. The Portuguese number format: decimal comma ("US$ 0,00021", "US$ 0,075") and the thousands dot ("2.780 ms").

## Owner's verdict

Approved by the owner on 2026-12-19, after viewing the captures in `screens/`.
