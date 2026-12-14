# 11: The blog post page's design

**Status:** to do

**What to build:** A visitor who opens a blog post reads it on a page laid out like the owner's mock
(`mock-reference.png`, an image idea; `mock-side-by-side.jpg` is the HTML rebuild the owner approved on
2026-12-14, left: the image, right: the page). The rebuild lives outside the repos at
`img2html/blog-post/` in the owner's workspace (`index.html`, `assets/styles.css`), as the visual reference.

What the page gains, in the site's palette and JetBrains Mono:
- a top bar with the logo, the section links and a button to the live dashboard;
- a hero band: a kind pill, date and reading time, the title, a subtitle, and an author row;
- a sticky left column: "In this article" with the post's headings, sharing links, and a button to the live
  dashboard;
- the body: `##`-marked headings, inline code in mint, figures in a bordered card with a caption, a "highlight"
  callout with a lilac left border.

It applies to every post kind the blog renders (round posts and corpus posts: `src/components/BlogPost.astro`,
`CorpusPost.astro`, `BlogShell.astro`), in both languages.

**Decisions owned:**
- Which of the mock's parts the site has and where each link goes: the "Documentation" and "About" links, the
  author's photo and role line, the share links (which networks, no third-party script), the reading time
  (how it is computed), the corpus version in the hero, the dashboard button's target.
- How the table of contents is built from a post's headings, and how the sticky column behaves on a phone.
- The body text size and line length for long reading (the mock: 16 px at 1536 px wide, about 73 characters
  per line).

**Decisions consumed from other tasks:**
- The blog's pages and post kinds (`docs/lld.md`, "Blog"), the figures of corpus posts (F02-T38), the site's
  palette and font.

**Blocked by:** none.

- [ ] **AC1** · A round post and a corpus post, in English and in Portuguese, render with the hero, the sticky
  table of contents of their own headings and the body styles of the mock (browser test; owner's visual check
  against `mock-side-by-side.jpg`, recorded in this task folder).
- [ ] **AC2** · On a phone, the post reads in one column, with the table of contents reachable and nothing
  overflowing (browser test).
- [ ] **AC3** · The page loads nothing from another origin (no share-button scripts, fonts vendored as today)
  (browser test).
