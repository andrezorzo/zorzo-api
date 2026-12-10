# F04-T12 manual check (AC4)

zorzo-site `94fefe4` (`feature/f04-t12-dashboard-figures`, the three figures on top of `main`), built with
`ZORZO_API_DIR=<zorzo-api worktree> npm run build` on zorzo-api `79e132b` (exit 0, 26 pages; the posts as in
`cd7113d`), served locally and captured with Playwright, full page, on 2026-12-10.

| Width | Blog index | Series part |
| --- | --- | --- |
| 1536 px | [blog-index-en-1536.png](blog-index-en-1536.png) | [part-2-en-1536.png](part-2-en-1536.png) |
| 820 px | [blog-index-en-820.png](blog-index-en-820.png) | [part-2-en-820.png](part-2-en-820.png) |
| 390 px | [blog-index-en-390.png](blog-index-en-390.png) | [part-4-en-390.png](part-4-en-390.png) |
| 390 px, Portuguese | [blog-index-pt-390.png](blog-index-pt-390.png) | [part-4-pt-390.png](part-4-pt-390.png) |

- **The series on the index:** `/blog/` lists "Reading the dashboard" with its five parts in order, under "How it
  works"; `/pt/blog/` lists "Lendo o painel" the same way, under "Como funciona".
- **Each part's page:** "part n of 5" ("parte n de 5"), with the previous and next links in the page's language:
  part 1 has no previous link, part 5 no next link, and parts 2 to 4 both, in both languages.
- **The figures:** each closes the section its figures file names, before the next heading, with that language's
  alt text and caption, in both languages:

  | Post | Closes | Next heading |
  | --- | --- | --- |
  | `dashboard-overview-activity` | Questions per day × outcome / Perguntas por dia × resultado | Time per step × day / Tempo por passo × dia |
  | `dashboard-overview-status` | Today's budget / Orçamento de hoje | Daily spending / Gasto diário |
  | `dashboard-trace-and-sources` | Timeline / Linha do tempo | Sources found / Fontes encontradas |

- **No sideways scroll at 360 px:** `document.documentElement.scrollWidth` is 360 on `/blog/`, `/pt/blog/` and
  each part's page in both languages (twelve pages).
- **Part 1's link to the evals page post** points to `/blog/evals-reading-the-evals-page/`, F04-T13's part 6,
  which exists once F04-T13 merges.

## How the figures were captured

From the zorzo-api dashboard run locally (gunicorn, `APP_ENV=local`, provider keys unset) on a throwaway
database migrated and seeded with `tools/browser-check/seed.py`, with the real corpus ingested with
`EMBEDDER=fake`. English interface, 2× device scale, reduced to a 256-colour palette:

- **overview-activity:** 600 px wide, with the "Status now" panel hidden by CSS injected at capture time
  (`.p-status{display:none}`), so the headline figures sit above the questions per day chart. Both panels are
  real; their stacking is staged.
- **overview-status:** 1536 px wide, cropped to Status now, Active chain and Today's budget.
- **trace:** 820 px wide, one seeded trace (header and claims side by side above the timeline).

The values are the seed's example data (Fallback 100 %, intent `career`, corpus version 7); `review-nits.md`
lists them for a recapture.

**André's verdict, 2026-12-10:** approved, the figures with the seed's example data included (their defects stay in `review-nits.md`).
