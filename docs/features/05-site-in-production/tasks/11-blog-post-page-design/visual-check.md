# F05-T11 visual check (AC1)

Owner's comparison of the built post page with the approved mock rebuild (`mock-side-by-side.jpg`, left the image,
right the HTML rebuild). The page keeps the site's own text and navigation: compare the look, not the words.

## Screenshots

Taken from the fixture build (`npm run build:test`, served on port 4174), Chromium, full page.

| File | Page | Viewport |
| --- | --- | --- |
| `round-post-en-1536.png` | `/blog/2026-12-04-first-round/` (round post, English) | 1536 × 2048 |
| `corpus-post-pt-1536.png` | `/pt/blog/notes-on-the-site/` (fixture corpus post, Portuguese) | 1536 × 2048 |
| `corpus-post-en-390.png` | `/blog/notes-on-the-site/` (fixture corpus post, English) | 390 × 844 |

## What to look at

- The bar: a band across the window, `~/andre` as the mock's logo (mint, 600) and `/ blog` as its teal pill, the
  language switch at the right gutter; none of the mock's other links or its dashboard button.
- The hero band: the kind pill, the date line, the title in 600 on the article's left edge; a corpus post in a
  series also shows its series line.
- The contents column: "In this post" / "Neste post", numbered links, on glass over the ambient glow; on the phone,
  a closed "In this post" box right after the hero.
- The body: `## ` in mint before each section title, inline code in mint, the callout with its lilac left border,
  the figure in its card with the caption below.
- Contrast: the muted text on the glass and on the bands reads at least as well as in the mock.

## Agent notes

- Taken on 2026-12-14 from zorzo-site `feature/f05-t11-blog-post-design`, with the test build reading the local
  zorzo-api `main` checkout plus the fixture post (`tools/build-test.mjs`).
- The fixture post's figure is the test fixture `gate.png`, a thin strip, so the figure card looks like a bar; a
  real post's figure fills the card.
- Full-page screenshots draw the fixed ambient glow once per window height, so a faint seam can show where one
  window's height ends (most visible at about 844 px in the 390 px shot). In the browser the glow stays behind
  the page as it scrolls, with no seam.
- The round post's results tables are wider than the article column and scroll inside their own box, so their
  last column is cut at the column's edge, as before this task.
- Between 360 px and 64rem the prose keeps the 44rem measure (owner, 2026-12-14), which these widths don't show.

## Verdict

Approved by the owner on 2026-12-14: the look matches the mock and is better than the page before. The owner
will review the posts' content and formatting apart from this task.
