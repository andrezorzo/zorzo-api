# F05-T17: the built site before and after the cleanup

AC2's two checks that nothing a visitor sees changes (plan, "AC2"), run on 2026-12-17.

## Site HTML

`npm run build` on zorzo-site `main` (`de4c1e0`) and on `feature/f05-t17-review-nits-cleanup`, both with
`ZORZO_API_DIR` at this task's zorzo-api branch, then the two `dist/` folders compared with the hashed asset names
normalized.

- **Files:** the same set in both (228 under `_astro/`).
- **Pages:** 75 compared; the only differences, by count of pages:
  - 40 post pages: `<body>` → `<body class="post-page">` (S2);
  - 50 blog pages (25 per language): `/ blog` in the blog pill → `<span aria-hidden="true">/</span> blog` (S10, the
    owner's "fix here").

A first run found 21 more files on the branch: the original covers and the default card, shipped because S20's
memo read each image's `src`, which Astro records as a use of the original. The memo now keys by the image itself;
the run above is after that fix.

## Site styles

A Playwright probe (not committed) on both builds read the computed style of 25 properties of the post title, the
index and series `h1` and its path, `body`, `body::before`, `.post`, `.blog-bar`, the blog pill, the contents and
each direct child of `.content`, on 2 English and 2 Portuguese post pages (a round and corpus posts), both blog
indexes, a series page and the 404, at 1440 × 900 and 390 × 844: 4050 values.

- No stable difference. One page at 390 px (`/blog/how-the-site-works/`) differed by 0.3 px in its height,
  in opposite directions on two runs: layout timing, not the code.
