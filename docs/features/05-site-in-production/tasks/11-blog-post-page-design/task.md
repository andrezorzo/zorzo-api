# 11: The blog post page's design

**Status:** in progress

**What to build:** A visitor who opens a blog post reads it on a page laid out like the owner's mock
(`mock-reference.png`, an image idea; `mock-side-by-side.jpg` is the HTML rebuild the owner approved on
2026-12-14, left: the image, right: the page). The rebuild lives outside the repos at
`img2html/blog-post/` in the owner's workspace (`index.html`, `assets/styles.css`), as the visual reference.

The mock gives the **look**: its layout, colors, fonts and component styles. Its texts, menus, links and
author details are placeholders (owner, 2026-12-14): the page keeps the site's own navigation, content and
text in both languages, and takes from the mock only how they look.

What the page takes from the mock, in the site's palette and JetBrains Mono:
- the top bar's style, applied to the site's existing navigation;
- a hero band's style for the post's existing header (its kind, date and title, as the blog renders them today);
- a sticky left column with the post's headings as a table of contents;
- the body styles: `##`-marked headings, inline code in mint, figures in a bordered card with a caption, a
  callout with a lilac left border.

It applies to every post kind the blog renders (round posts and corpus posts: `src/components/BlogPost.astro`,
`CorpusPost.astro`, `BlogShell.astro`), in both languages.

**Decisions owned:**
- How the table of contents is built from a post's headings, and how the sticky column behaves on a phone.
- The body text size and line length for long reading (the mock: 16 px at 1536 px wide, about 73 characters
  per line).
- Out of scope unless the owner asks: parts the mock shows that the site has no content for (author photo and
  role, share links, reading time, a dashboard button, new nav links).

**Decisions consumed from other tasks:**
- The blog's pages and post kinds (`docs/lld.md`, "Blog"), the figures of corpus posts (F02-T38), the site's
  palette and font.

**Blocked by:** none.

- [ ] **AC1** · A round post and a corpus post, in English and in Portuguese, render their existing content with the
  mock's look: the hero style, the sticky table of contents of their own headings and the body styles
  (browser test; owner's visual check against `mock-side-by-side.jpg`, recorded in this task folder).
- [ ] **AC2** · On a phone, the post reads in one column, with the table of contents reachable and nothing
  overflowing (browser test).
- [ ] **AC3** · The page loads nothing from another origin (fonts vendored as today) (browser test).
