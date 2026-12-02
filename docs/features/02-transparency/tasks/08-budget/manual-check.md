# F02-T08 manual check (AC4)

The reviewer opens `/dash/` with seeded `budget_daily` rows and traces and compares the budget and daily
spending panels with the prototype (`../../prototype/screens/dash-*.jpg`) at 1536, 820 and 390 px, and
checks that nothing scrolls sideways at 360 px.

## Script

1. With Postgres up, make a migrated database with `budget_daily` rows for the last 14 UTC days (today below
   the cap) and some traces of the last days with costs (answered at a few millionths, the others at 0).
2. Serve it: `APP_ENV=local DATABASE_URL=<that database> uv run gunicorn --chdir apps/dashboard --bind
   127.0.0.1:8001 rag_dashboard.wsgi:application` (no `LIMITS_FILE`: the default resolves at the repository
   root), and open http://127.0.0.1:8001/dash/?lang=pt.
3. At 1536 px, compare with `dash-desktop.jpg`: today's budget and daily spending in the third column (below
   the status and active chain cells of F02-T07, empty on this branch); the gauge's arc with the amber
   gradient and glow, the tinted track past the cutoff, the cutoff tick labelled 80%; "hoje", today's
   spending and "de US$ 0,1" under the arc; "corte do pago" 80% in amber and "custo médio por resposta";
   the daily columns with the dashed amber cap line, a day label every third day, today the last.
4. At 820 px, compare with `dash-tablet.jpg`: today's budget sixth (next to topics), daily spending ninth.
5. At 390 px, compare with `dash-phone.jpg`: today's budget sixth and daily spending seventh, after the recent
   questions.
6. At 360 px, no part scrolls sideways or is cut at the right edge.
7. Accepted differences (plan decisions): costs in F02-T01's format (`US$ 0,1`, not `US$ 0,10`), one series
   in the daily spending chart ("Daily spending series"), the cap's value in the panel head ("teto US$ 0,1")
   instead of on the line; the y axis ticks in the cost format.

## Run of 2026-12-02 (implementer)

A throwaway migrated database (14 `budget_daily` rows from US$ 0.03 to US$ 0.083, today US$ 0.03; 40 traces
over 12 days, answered ones at US$ 0.000071) served by gunicorn with `APP_ENV=local` and the default limits
file; screenshots by headless Chrome at each width, in Portuguese, in `screens/`:

- `dash-desktop-1536.png`, `dash-tablet-820.png`, `dash-phone-390.png`, `dash-phone-360.png`.
- The two panels sit in their prototype cells and order at each width; at 360 px nothing is cut at the right
  edge (seen on the screenshot).
- Left for the owner's verdict: the comparison with the prototype screens. AC4 is not marked passed.

## Owner's verdict, 2026-12-02

Approved: the budget panels match the prototype at the three widths (screenshots above). The single spending
series and the absence of a state label are the plan's decisions; the empty space beside the panels at 1536
and 820 px is F02-T06's grid, which F02-T07's status panel fills.
