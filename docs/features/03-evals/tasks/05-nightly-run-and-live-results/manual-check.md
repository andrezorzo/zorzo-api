# Manual check: live results on /dash/evals (F03-T05, AC6)

## Script

1. Create a database, migrate it, and seed a passing pre-release run and a failing nightly run (en
   `language_match` at 88.9%, 2 hours old); a second database gets the same nightly run 49 hours old (the stale
   variant, past `EVAL_STALE_AFTER`).
2. Serve the dashboard (`gunicorn … rag_dashboard.wsgi:application`) on each database.
3. Open `/dash/evals` at 390, 820 and 1536 px in English, at 390 px in Portuguese, the stale variant at 390 px, and
   at 360 px; screenshot the "Live results" block and check the page has no sideways scroll.
4. Check that:
   - the live block reads apart from the pre-release block;
   - the failing metric and its date are legible;
   - the stale variant reads too;
   - nothing scrolls sideways at 360 px.

## Run (2026-12-07)

Screenshots in `screens/`:

| Screen | File | Sideways scroll |
| --- | --- | --- |
| 390 px, en | `screens/live-phone.png` | no |
| 820 px, en | `screens/live-tablet.png` | no |
| 1536 px, en | `screens/live-desktop.png` | no |
| 390 px, pt | `screens/live-pt-phone.png` | no |
| 390 px, en, stale | `screens/live-stale-phone.png` | no |
| 360 px, en | `screens/live-360.png` | no |

- The live block has its own heading ("Live results" / "Resultados ao vivo"), the run's date, corpus version and
  models, its verdict, and the sentence on why it can differ from the pre-release run.
- The failing metric shows "✗ fail detected 2026-12-07" ("✗ falhou detectado em 2026-12-07") next to its value and
  target; on a phone the date wraps under the value.
- The stale variant adds "The newest nightly run is older than 48 hours: these results may be out of date." in amber
  above the table.

## Owner's verdict

Approved (2026-12-07): "the screenshots look ok".
