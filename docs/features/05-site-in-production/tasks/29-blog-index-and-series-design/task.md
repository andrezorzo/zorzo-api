# 29: The blog's index and series pages take the posts' design

**Status:** in progress

**What to build:** in zorzo-site, the blog's index (`/blog/`, `/pt/blog/`) and its series pages
(`/blog/series/<series>/`, `/pt/blog/series/<series>/`) are plain lists of text, while a post page (for example
`/pt/blog/reading-the-dashboard/`) has the newer design, with its figures and images. The index and series pages
take that design: each post as a card with its image, title, summary, date and series, in both languages, without
3D and without loading anything from another origin. Raised by the owner on 2026-12-23, after the site went live.

**Decisions owned:**
- The card's content and layout on the index and on a series page, and the image each post shows (a figure it
  already has, or a cover chosen another way), with the case of a post without any image.
- How the series pages present the series itself (its title, its description, the order of its posts).

**Decisions consumed from other tasks:** the post page's design and the blog rules (zorzo-site `docs/lld.md`,
"Blog"); the post byline (F05-T15); the brain series (F05-T07).

**Blocked by:** none.

- [ ] **AC1** · The index shows every post as a card with its image, title, summary, date and series, in each
  language, and a post without an image still gets a card that fits the grid; checked by a browser test.
- [ ] **AC2** · A series page shows the series' title and description and its posts as the same cards, in the
  series' order; checked by a browser test.
- [ ] **AC3** · The owner approves the index and a series page in both languages, on desktop and on a phone,
  against the post page's design (screenshots recorded in this task folder).
