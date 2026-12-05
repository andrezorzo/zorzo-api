# F03-T03 manual check (AC3)

The reviewer opens `/dash/evals` with several stored `pre_release` runs (live, blocked and neither) at 390, 820
and 1536 px and in Portuguese at 390 px, and checks that the trend reads well: lines, target, markers and the
runs list legible, the chart grid three across on desktop, two on tablet and one on phone, and no sideways
scroll at 360 px.

## Script

1. A migrated throwaway database (`apps/dashboard/AGENTS.md`, "Apply migrations") seeded with copies of the
   four local `pre_release` runs in creation order (all four failed), version 1 `retired` linked to the first
   and version 2 `active` linked to the third, plus a fifth copy of the fourth, one hour later, with `passed`
   set to true, so a plain run shows (no real run passed yet).
2. Serve the pages: `APP_ENV=local DATABASE_URL=… uv run gunicorn --chdir apps/dashboard --bind 127.0.0.1:8013 rag_dashboard.wsgi:application`.
3. Open http://127.0.0.1:8013/dash/evals?lang=en at 1536, 820 and 390 px, and `?lang=pt` at 390 px; scroll to
   "Trend across versions".
4. Check: one chart per gated metric with the en and pt lines and the dashed target; runs 1 and 3 drawn as live
   and blocked (filled, fail-colour ring, cross), runs 2 and 4 as blocked, run 5 plain; the legend names the
   marks; the numbered runs list says the same in words; three, two and one charts across.
5. At 360 px, nothing scrolls sideways.

## Run of 2026-12-04 (implementer)

Headless Chrome through Playwright with reduced motion; each screenshot is the whole trend section.
`document.documentElement.scrollWidth` equalled the viewport width at every width.

| Width | Language | Trend |
| --- | --- | --- |
| 1536 | en | [trend-desktop.png](trend-desktop.png) |
| 820 | en | [trend-tablet.png](trend-tablet.png) |
| 390 | en | [trend-phone.png](trend-phone.png) |
| 390 | pt | [trend-pt-phone.png](trend-pt-phone.png) |
| 360 | en | [trend-360.png](trend-360.png) |

Reviewed by André on 2026-12-04: approved at every width.
