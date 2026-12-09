# F04-T09 manual check (AC6)

zorzo-site `8f6bb36` on `feature/f04-t09-corpus-posts`, built with `ZORZO_API_DIR=<zorzo-api worktree> npm run
build` on zorzo-api `7675d12` (the commit recorded in each page's `zorzo-api-commit` meta), served locally and
captured with Playwright, full page, on 2026-12-09.

After this check, the review fixes `f9d5c3c` and `ac889fe` changed two sentences of the post's text; the pages' layout and lists
are unchanged.

| Width | Blog index | Post |
| --- | --- | --- |
| 1536 px | [blog-index-en-1536.png](blog-index-en-1536.png) | [post-en-1536.png](post-en-1536.png) |
| 820 px | [blog-index-en-820.png](blog-index-en-820.png) | [post-en-820.png](post-en-820.png) |
| 390 px | [blog-index-en-390.png](blog-index-en-390.png) | [post-en-390.png](post-en-390.png) |
| 390 px, Portuguese | [blog-index-pt-390.png](blog-index-pt-390.png) | [post-pt-390.png](post-pt-390.png) |

- **Two lists:** `/blog/` lists "How the site works" under "How it works" and the model round under "Model
  rounds"; `/pt/blog/` lists "Como o site funciona" under "Como funciona" and the round under "Rodadas de modelos" (decision
  4).
- **The post page:** the title, date, sections, the eight steps and the retention table read cleanly in both
  languages.
- **No sideways scroll at 360 px:** `document.documentElement.scrollWidth` is 360 on `/blog/`,
  `/blog/how-the-site-works/`, `/pt/blog/` and `/pt/blog/how-the-site-works/`.

**André's verdict, 2026-12-09:** approved. The blog pages' design needs work, in a later task.
