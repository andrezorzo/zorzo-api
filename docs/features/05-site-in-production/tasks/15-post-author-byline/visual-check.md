# F05-T15: visual check (AC2)

Task: [task.md](task.md) (plan: its "Plan" section)

The owner's part of AC2: he looks at the post page and the screenshots below and records his verdict here.

## How the screenshots were taken

- zorzo-site branch `feature/f05-t15-author-byline` (commit `c1ee033`), the real build: `npm run build` with
  `ZORZO_API_DIR` at this task's zorzo-api worktree, served by `tools/serve.py 4181`.
- Chromium (Playwright), device scale factor 2, 2026-12-15. The hero shots are the `.post-hero` band; the end
  shots are the window scrolled to the bottom of the page.

| Screenshot | Page | Viewport |
| --- | --- | --- |
| [how-the-site-works-en-hero-1440.png](how-the-site-works-en-hero-1440.png) | `/blog/how-the-site-works/` | 1440 × 900, hero |
| [how-the-site-works-en-end-1440.png](how-the-site-works-en-end-1440.png) | `/blog/how-the-site-works/` | 1440 × 900, end |
| [how-the-site-works-en-hero-360.png](how-the-site-works-en-hero-360.png) | `/blog/how-the-site-works/` | 360 × 740, hero |
| [how-the-site-works-en-end-360.png](how-the-site-works-en-end-360.png) | `/blog/how-the-site-works/` | 360 × 740, end |
| [how-the-site-works-pt-hero-1440.png](how-the-site-works-pt-hero-1440.png) | `/pt/blog/how-the-site-works/` | 1440 × 900, hero |
| [how-the-site-works-pt-end-1440.png](how-the-site-works-pt-end-1440.png) | `/pt/blog/how-the-site-works/` | 1440 × 900, end |
| [how-the-site-works-pt-hero-360.png](how-the-site-works-pt-hero-360.png) | `/pt/blog/how-the-site-works/` | 360 × 740, hero |
| [how-the-site-works-pt-end-360.png](how-the-site-works-pt-end-360.png) | `/pt/blog/how-the-site-works/` | 360 × 740, end |

## What to look at

- The hero: after the title (and a series post's series line), the round photo at 40 px, the name and the role
  line, translated on the Portuguese page; at 360 px the role wraps beside the photo.
- The end: a rule, then the name, linked home, starting at the text column's left edge (before this task it sat
  about 310 px to its left from 1024 px up), with the LinkedIn and GitHub icons beside it.
- The photo: soft at that size, as agreed; it loads as WebP, 474 B at 1x and 1244 B at 2x.

## Verdict

Approved by the owner (2026-12-15), on the build served at port 4181.
