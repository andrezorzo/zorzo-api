# F05-T13: visual check (AC2)

Task: [task.md](task.md) · Plan: [plan.md](plan.md)

The owner's part of AC2: he reads the screenshots below and records his verdict here.

## How the screenshots were taken

- zorzo-site branch `feature/f05-t13-results-tables` (commit `fcb5dc6`), the real build: `npm run build` with
  `ZORZO_API_DIR` at the zorzo-api main checkout, served by `tools/serve.py 4173`.
- Chromium (Playwright 1.64.1), reduced motion, full page, 2026-12-15.
- On each page the document had no sideways scroll (`scrollWidth - clientWidth` = 0).

| Screenshot | Page | Viewport |
| --- | --- | --- |
| [round-1-en-1440.png](round-1-en-1440.png) | `/blog/2026-12-07-free-models-round-1/` | 1440 × 900, full page |
| [round-1-pt-360.png](round-1-pt-360.png) | `/pt/blog/2026-12-07-free-models-round-1/` | 360 × 740, full page |
| [reading-the-dashboard-pt-360.png](reading-the-dashboard-pt-360.png) | `/pt/blog/reading-the-dashboard/` (decided 2) | 360 × 740, full page |

## What to look at

- Per stage (route, answer, judge): a "Metrics" heading, then one table per metric, captioned with the metric's
  name, with a "Candidate" column and one column per language (`en`, `pt`); each cell as before (value, target,
  verdict, or "reported" / "not measured"); a dash where a candidate has no value in a language.
- Candidates with no metric (the five route candidates that failed the probe) are in no table (decided 3); their
  runs list says why (probe "failed", the failures).
- Then a "Runs" heading and one item per candidate: its name, then probe, requests, p50 / p95 ms, failures, failed
  to measure, run date (UTC), commit, models config.
- At 360 px: long names and cells wrap inside their column; nothing passes the right edge, no scroll box.
- `reading-the-dashboard` at 360 px: its Markdown table ("Page | What it reads") keeps its form and fits (decided 2).

## Verdict

Approved by the owner on 2026-12-15, read in the browser on the real round post
(`/blog/2026-12-07-free-models-round-1/`), English and Portuguese.
