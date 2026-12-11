# F02-T42 findings

## Setup

zorzo-api `main` `9ce7b90`, a fresh database seeded and a dashboard serving the production models file (2026-12-11):

```
docker exec zorzo-postgres-1 createdb -U zorzo zorzo_t42_check
APP_ENV=local DATABASE_URL=postgresql://zorzo:zorzo@localhost:5432/zorzo_t42_check uv run python apps/dashboard/manage.py migrate
uv run python tools/browser-check/seed.py postgresql://zorzo:zorzo@localhost:5432/zorzo_t42_check config/models.yaml
APP_ENV=local DATABASE_URL=postgresql://zorzo:zorzo@localhost:5432/zorzo_t42_check MODELS_FILE=config/models.yaml \
  uv run gunicorn --chdir apps/dashboard --bind 127.0.0.1:8042 rag_dashboard.wsgi:application
cd tools/browser-check && node check.mjs http://127.0.0.1:8042 <trace id> --expected <file>
```

The unchanged check reproduced F02-T38's result: **52 PASS, 5 FAIL**, the same five items. The diagnostics below
were throwaway scripts and a throwaway line in the AC4 item's message, not committed.

## Verdicts (AC1)

All five are faults in the check. The dashboard shows each tip and keeps the tab links reachable.

### T6 columns tooltips [pt], [en] and V3 daily-spending tips [pt], [en]

All four hover `[data-tip="spend-1"]`, the first day of the daily spending chart, through `hoverTip`
(`scrollIntoViewIfNeeded`, then `hover({ force: true })`).

- **Nothing covers the target.** At the hover point (the day's box centre, 1171, 749 in the viewport) after the
  scroll, `document.elementFromPoint` found `rect.hit` inside `spend-1`: the pointer reaches the day.
- **The tip opens and is closed by the scroll.** The scroll that brought the chart into view moved the page from
  `scrollY` 0 to 310; with the hover right after it, no tip was visible. `tips.js` closes every tip on `scroll`
  (`addEventListener("scroll", () => closeAll(), …)`), and the browser dispatches the scroll's event at the next
  frame, after the hover's `pointerenter` has opened the tip. The same script waiting two animation frames between
  the scroll and the hover saw the tip "28/11 gasto US$ 0,02525". `spend-2`, hovered with no scroll in between,
  showed its tip in both runs.
- **Why only on the production file:** its longer chains make the "Active chain" panel taller, so the daily
  spending chart starts below the 864 px viewport and `spend-1` is the first target that needs a scroll. With
  `config/models.local.yaml` the chart is in view from the start.
- **A visitor's side:** a mouse tip closing when the page scrolls is the page's rule (the tip's position would be
  stale), and the next pointer move over a day opens it again. Not a fault.

### AC4 light SVG

The item's message with the tab's rect added: `tab link hit=false [tabTop=-284 scrollY=310 vh=864 hitEl=null]`.
The earlier items left the page scrolled by 310 px, so the first `a.tab` sat 284 px above the viewport, and
`elementFromPoint` returns `null` outside it. On a fresh page, unscrolled, the same probe found `a.tab is-active`
at the tab's centre.

## The fix (no dashboard fault, so AC2 has nothing to prove)

`tools/browser-check/check.mjs`:

- `intoView(page, locator)` waits for the page's scroll position to hold (both axes, `STILL_FRAMES` frames, at most
  `SETTLE_MS`, failing when it doesn't), scrolls the target into view, and waits again; `hoverTip` and the taps that
  open a tip (T35 AC7, T6 touch) and the AC5 taps go through it.
- `hoverTip` moves the mouse to a point of the target that `elementFromPoint` resolves to the target or a child
  (`pointOn`), in place of `hover({ force: true })`, and fails naming the element at the target's centre when no
  point down its middle column does (plan, decision 2).
- The AC4 item scrolls the first `a.tab` into view before asking `elementFromPoint` (plan, decision 3).

With the fix, on the same database and dashboard: **57 PASS, 0 FAIL** (plus the one MANUAL item). AC3's runs are
in [browser-check.md](browser-check.md).
