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

`node check.mjs http://127.0.0.1:8751 <trace-id> --expected <file>` exited 1 in its preflight, before any check ran:

```
seed missing or different (run seed.py on a fresh database): no spend column segment with a height; no spend day without segments
```

Cause seen in the served HTML: the daily spending's `col-day` groups now hold a `<rect class="est">` after the
`rect.seg` ones (and a day with no spend holds only the `est` rect), and the preflight's regex in `check.mjs`
(`data-tip="spend-N">...(rect.seg)*</g>`) does not allow it, so no spend day matches. The seed itself is fine (14
spend days, the page serves 200). Not fixed here (the task's code is out of this step's scope).

## Screenshots (`screens/`)

| What | en | pt |
|---|---|---|
| Trace header ("Estimated cost") | `trace-header-en-{390,820,1536}.png` | `trace-header-pt-{390,820,1536}.png` |
| Trace timeline ("est." rows, price line) | `trace-timeline-en-{390,820,1536}.png` | `trace-timeline-pt-{390,820,1536}.png` |
| Overview, today's budget | `overview-budget-en-{390,820,1536}.png` | `overview-budget-pt-{390,820,1536}.png` |
| Daily spending (chart, legend, table) | `daily-spending-en-{390,820,1536}.png` | `daily-spending-pt-{390,820,1536}.png` |

## What to look at

1. The "est." line in the timeline's cost column at 390 px: it wraps to "est. US$" / "0,00021" (three lines in
   the cost cell with "US$ 0"), and the row's height grows; check it stays readable and aligned.
2. No sideways scroll at 360 and 390 px: measured `scrollWidth - clientWidth` = 0 on the overview and the trace,
   en and pt, at both widths.
3. The outline columns and the legend in the daily spending: the "estimated" columns are outlined, over the
   spent ones; on the day with no spend (12/10) only the small outline shows. Check the legend swatches match.
4. The Portuguese number format: decimal comma ("US$ 0,00021", "US$ 0,075") and the thousands dot ("2.780 ms").

## Owner's verdict

pending
