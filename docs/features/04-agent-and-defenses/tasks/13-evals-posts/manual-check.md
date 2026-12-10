# F04-T13 manual check (AC4)

zorzo-site `c8c5af3` (`main`), built with `ZORZO_API_DIR=<zorzo-api worktree> npm run build` on zorzo-api
`d19d4cf` (exit 0, 30 pages; the posts as in `a30a514`), served locally and captured with Playwright, full page,
on 2026-12-10.

| Width | Blog index | Series part |
| --- | --- | --- |
| 1536 px | [blog-index-en-1536.png](blog-index-en-1536.png) | [part-1-en-1536.png](part-1-en-1536.png) |
| 820 px | [blog-index-en-820.png](blog-index-en-820.png) | [part-1-en-820.png](part-1-en-820.png) |
| 390 px | [blog-index-en-390.png](blog-index-en-390.png) | [part-7-en-390.png](part-7-en-390.png) |
| 390 px, Portuguese | [blog-index-pt-390.png](blog-index-pt-390.png) | [part-7-pt-390.png](part-7-pt-390.png) |

- **The series on the index:** `/blog/` lists "How the site is evaluated" with its seven parts in order, under
  "How it works"; `/pt/blog/` lists "Como o site é avaliado" the same way, under "Como funciona".
- **The model rounds list:** below it, as before: "Model rounds" ("Rodadas de modelos") with round 1 unchanged.
  The zorzo-site diff is empty.
- **Each part's page:** "part n of 7" ("parte n de 7"), with the previous and next links in the page's language:
  part 1 has no previous link, part 7 no next link, and parts 2 to 6 both, in both languages.
- **No sideways scroll at 360 px:** `document.documentElement.scrollWidth` is 360 on `/blog/`, `/pt/blog/` and
  each part's page in both languages (sixteen pages).

**André's verdict, 2026-12-10:** approved.
