# F03-T01 manual check (AC6)

The reviewer opens `/dash/evals` with a current run at 390, 820 and 1536 px and checks that the page reads
well: the run header, one panel per layer with both languages side by side, rows as a table from 720 px and as
one card per metric below it, the datasets list, the "Evals" tab marked as active, and no sideways scroll at
360 px.

## Script

1. A migrated throwaway database (`apps/dashboard/AGENTS.md`, "Apply migrations") with one active corpus
   version linked to a `pre_release` run. The run below copies the `metrics` of a real local full run and one
   `eval_results` row per (dataset, case, language) of that run, so the counts are real.
2. Serve the pages: `APP_ENV=local DATABASE_URL=… uv run gunicorn --chdir apps/dashboard --bind 127.0.0.1:8011 rag_dashboard.wsgi:application`.
3. Open http://127.0.0.1:8011/dash/evals?lang=en at 1536, 820 and 390 px, and `?lang=pt` at 390 px.
4. Check: the run header (date in UTC, corpus version, short models hash, verdict, failed-to-measure count);
   retrieval, generation and end-to-end panels in that order, each row with the label, the sentence, the
   definition link and one cell per language (value, target with ≥ or ≤, pass or fail, `n`); "reported" where
   a metric has no target; the datasets with their case counts and repository links; the "Evals" tab
   highlighted; metric rows as cards below 720 px.
5. At 360 px, nothing scrolls sideways.

## Run of 2026-12-04 (implementer)

Run without compose: a throwaway database migrated by the dashboard's `migrate`, seeded from local eval run 3
(a full run of the paid-probe round: 85 cases failed to measure, run failed), gunicorn with `APP_ENV=local`,
and headless Chrome with `--force-prefers-reduced-motion`.

| Width | Language | Screenshot | Result |
| --- | --- | --- | --- |
| 1536 | en | [evals-desktop.png](evals-desktop.png) | three layer panels and datasets as tables, "Evals" tab active |
| 820 | en | [evals-tablet.png](evals-tablet.png) | tables, one panel across |
| 390 | en | [evals-phone.png](evals-phone.png) | one card per metric, en and pt side by side |
| 390 | pt | [evals-pt-phone.png](evals-pt-phone.png) | Portuguese interface and figures (decimal comma, "meta", "passou") |
| 360 | en | [evals-360.png](evals-360.png) | one card per metric, no sideways scroll |

Seen by the implementer: at 390 and 360 px a long cell wraps "n = 28" across two lines (recorded in
`review-nits.md`).

Reviewed by André on 2026-12-04: the layout looks good at every width (a general look, not every figure read).
