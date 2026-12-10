# F04-T11 manual check (AC4)

zorzo-site `c8c5af3` (`main`), built with `ZORZO_API_DIR=<zorzo-api worktree> npm run build` on zorzo-api
`7d9f5bb` (exit 0, 22 pages), served locally and captured with Playwright, full page, on 2026-12-09.

| Width | Blog index | Series part |
| --- | --- | --- |
| 1536 px | [blog-index-en-1536.png](blog-index-en-1536.png) | [part-1-en-1536.png](part-1-en-1536.png) |
| 820 px | [blog-index-en-820.png](blog-index-en-820.png) | [part-1-en-820.png](part-1-en-820.png) |
| 390 px | [blog-index-en-390.png](blog-index-en-390.png) | [part-2-en-390.png](part-2-en-390.png) |
| 390 px, Portuguese | [blog-index-pt-390.png](blog-index-pt-390.png) | [part-2-pt-390.png](part-2-pt-390.png) |

- **The series on the index:** `/blog/` lists "How this was built" with its three parts in order, under "How it
  works"; `/pt/blog/` lists "Como este site foi feito" the same way, under "Como funciona".
- **Each part's page:** "part n of 3" ("parte n de 3"), with F04-T09's previous and next links in the page's
  language: part 1 has no previous link and part 3 no next link, in both languages.
- **No sideways scroll at 360 px:** `document.documentElement.scrollWidth` is 360 on `/blog/`, `/pt/blog/` and
  each part's page in both languages (eight pages).

**André's verdict, 2026-12-10:** approved.
