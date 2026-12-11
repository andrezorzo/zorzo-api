# F02-T33 manual check (AC3, AC4, AC6)

The reviewer opens `/dash/evals` at 390 and 360 px (and 1536 px for the legend) and checks that every
"n = <n>" sits on one line, nothing scrolls sideways, each dataset card labels its case count, and the trend
legend's "blocked" and "live, blocked" marks show the chart's cross.

## Script

1. A throwaway database migrated by the dashboard's `migrate`, seeded with the trend scene of
   `tests/dashboard/test_evals_page.py` (`seed_trend`: five `pre_release` runs, live and blocked ones, and a
   `nightly` run; `n` of two digits).
2. Serve: `APP_ENV=local DATABASE_URL=… uv run gunicorn --chdir apps/dashboard --bind 127.0.0.1:8033 rag_dashboard.wsgi:application`.
3. Screenshot with headless Chrome (`--force-prefers-reduced-motion`) at 390 px (en and pt), 360 px (en) and
   1536 px (en).

## Run of 2026-12-11 (implementer)

| Width | Language | Screenshot | Result |
| --- | --- | --- | --- |
| 390 | en | [evals-390.png](evals-390.png) | "n = 30/40/12" on one line; dataset cards label "cases"; legend marks crossed |
| 390 | pt | [evals-pt-390.png](evals-pt-390.png) | same, with "casos" |
| 360 | en | [evals-360.png](evals-360.png) | "n = <n>" on one line, no sideways scroll |
| 1536 | en | [evals-1536.png](evals-1536.png) | legend's "blocked" and "live, blocked" show the cross the chart draws on blocked points |

Seen by the implementer: a reported metric (Recall) shows no gap where the verdict was; the datasets card
shows "cases" above its count.

Verdict of André: pending (human review, to be recorded by the owner).
