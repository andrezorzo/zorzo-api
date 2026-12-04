# F03-T02 manual check (AC6)

The reviewer opens `/dash/evals` with a current run that has failures and a previous version's run, at 390,
820 and 1536 px and in Portuguese at 390 px, and checks that the failures and flipped results read well: a
table per section from 720 px and one card per row below it, the expected and answer folded until opened, and
no sideways scroll at 360 px.

## Script

1. A migrated throwaway database (`apps/dashboard/AGENTS.md`, "Apply migrations") with two corpus versions:
   version 1 `retired`, linked to a copy of local eval run 1 (F02-T13's full run), and version 2 `active`,
   linked to a copy of local eval run 3 (a paid-probe full run with 104 failed rows). Every `eval_results` row
   is copied with its question and expected `public_ok` filled from the domain's eval set, as a run stored
   after the migration holds them.
2. Serve the pages: `APP_ENV=local DATABASE_URL=… uv run gunicorn --chdir apps/dashboard --bind 127.0.0.1:8012 rag_dashboard.wsgi:application`.
3. Open http://127.0.0.1:8012/dash/evals?lang=en at 1536, 820 and 390 px, and `?lang=pt` at 390 px; scroll to
   "Failures" and "Flipped results".
4. Check: failures grouped by dataset, each row with question, layer, reason and a folded "expected" /
   "answer" that opens on click; flipped rows with dataset, question, layer and both corpus versions' verdict,
   reason and answer side by side; `facts` rows with the "not shown" note and no answer; hidden `public_view`
   questions as "[hidden: not shown in public]"; rows as cards below 720 px.
5. At 360 px, nothing scrolls sideways.

## Run of 2026-12-04 (implementer)

Headless Chrome through Playwright with reduced motion; each screenshot is the top of its section (the lists
run to about a hundred rows). `document.documentElement.scrollWidth` equalled the viewport width at every
width.

| Width | Language | Failures | Flipped results |
| --- | --- | --- | --- |
| 1536 | en | [failures-desktop.png](failures-desktop.png), one opened: [failures-desktop-open.png](failures-desktop-open.png) | [flipped-desktop.png](flipped-desktop.png) |
| 820 | en | [failures-tablet.png](failures-tablet.png) | [flipped-tablet.png](flipped-tablet.png) |
| 390 | en | [failures-phone.png](failures-phone.png) | [flipped-phone.png](flipped-phone.png) |
| 390 | pt | [failures-pt-phone.png](failures-pt-phone.png) | [flipped-pt-phone.png](flipped-pt-phone.png) |
| 360 | en | [failures-360.png](failures-360.png) | [flipped-360.png](flipped-360.png) |

Reviewed by André on 2026-12-04: approved at every width.
