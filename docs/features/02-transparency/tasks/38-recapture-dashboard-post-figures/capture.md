# F02-T38 capture record

zorzo-api `35bfbcb` (`feature/f02-t38-recapture-figures`: the seed and `tools/browser-check/figures.mjs`) and
zorzo-site `4e86786` (same branch name: the four PNGs and the three `figures.yaml`), captured on 2026-12-11.

## Commands

From the zorzo-api root, with Postgres up (a throwaway database, dropped afterwards):

```
docker exec zorzo-postgres-1 createdb -U zorzo zorzo_t38_check
APP_ENV=local DATABASE_URL=postgresql://zorzo:zorzo@localhost:5432/zorzo_t38_check uv run python apps/dashboard/manage.py migrate
uv run python tools/browser-check/seed.py postgresql://zorzo:zorzo@localhost:5432/zorzo_t38_check config/models.yaml
APP_ENV=local DATABASE_URL=postgresql://zorzo:zorzo@localhost:5432/zorzo_t38_check MODELS_FILE=config/models.yaml \
  uv run gunicorn --chdir apps/dashboard --bind 127.0.0.1:8038 rag_dashboard.wsgi:application
cd tools/browser-check && node figures.mjs http://127.0.0.1:8038 <the trace id seed.py printed> --out <dir>
```

Palette reduction, one PNG at a time, with Pillow 13.0.0:
`Image.open(f).convert("RGB").quantize(256, method=Image.Quantize.MAXCOVERAGE).save(f, optimize=True)`.
`quantize(256)`'s default method (median cut) was tried first: it merged the accent colours into the background
(the budget gauge went from amber to beige, "supported" from green to grey; up to 75 levels off a channel).
Maximum coverage keeps every pixel within 6 levels of the capture; the price is faint banding in the dark
background. Fast octree was the third option (within 14 levels, more banding).

`figures.mjs` runs with reduced motion, so the background beam and the panels' lit rims stay still: two runs on
the same database gave identical PNGs.

## Images

| Figure | Size (px) | Framing |
| --- | --- | --- |
| `dashboard-overview-activity/overview-activity.png` | 1160 × 1132 | `/dash/` at 600 px, 2×, headline figures and questions per day, "Status now" hidden |
| `dashboard-overview-status/overview-status.png` | 856 × 1784 | `/dash/` at 1536 px, 2×, Status now, Active chain and Today's budget |
| `dashboard-trace-and-sources/trace-header-claims.png` | 1080 × 2031 | the trace at 390 px, 3×, header and claims, the timeline hidden; 360 CSS px wide |
| `dashboard-trace-and-sources/trace-timeline.png` | 1080 × 2013 | the trace at 390 px, 3×, the timeline panel; 360 CSS px wide |

The status figure is taller than F04-T12's (1188 px): `config/models.yaml`'s chains have five entries each, so
the Active chain panel wraps them over several lines.

## The fallback share (AC3)

The seed's rule: 55 day traces have spans (the last `DAYS_OF_SPANS` days), every `FALLBACK_EVERY`-th (8th) of them
falls back, so 55 // 8 = 6; the highlight trace has model calls and a fallback too. Predicted: 7 of 56 =
**12.5 %**. The figure shows Fallback **12.5 %** beside Success 84 %. The database agreed: 56 traces with a
model call, 7 with a `fallback_reason`.

## The browser check on the new seed

In its own setup (F02-T11 `manual-check.md`, "Setup": the seed's default `config/models.local.yaml`, the
dashboard's default models file), `node check.mjs http://127.0.0.1:8039 <id> --expected <file>`:
**57 PASS, 0 FAIL** (plus the one MANUAL item, real-finger touch).

Also run once on the figures' scene (`config/models.yaml` for the seed and the dashboard): 52 PASS, 5 FAIL. The
five: T6 columns tooltips [pt] and [en] and V3 daily-spending tips [pt] and [en], each on the first column of
the daily spending chart (tip empty, "tip day undefined"), and AC4 light SVG ("tab link hit=false"). Not
investigated; the scene differs from the check's setup only in the models file, whose longer chains make the
right column taller (the spending chart and the page's scroll positions move). The check's setup stays
`models.local.yaml`, as the plan decided.

## Post at 360 px (AC1)

`npm run build` in zorzo-site with `ZORZO_API_DIR=<this worktree>` (54 pages, exit 0), `dist/` served locally and
captured with Playwright at 360 px, 2×: [post-360-en.png](post-360-en.png), [post-360-pt.png](post-360-pt.png),
from the "Claims" heading to "Sources found" / "Fontes encontradas". Each figure shows 315 CSS px wide, a
scale of 315/360 = 0.875: the timeline's 13 px rows render at about 11.4 px and its 11 px fallback reason at
about 9.6 px. `trace-header-claims.png` closes "Claims" and `trace-timeline.png` closes "Timeline" / "Linha do
tempo"; the page doesn't scroll sideways (`scrollWidth` 360).

## Verdict

**André's verdict:** ok (2026-12-11), the faint banding of the MAXCOVERAGE palette included.
