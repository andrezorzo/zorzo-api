# 15: The post names its author, with his photo and profiles

**Status:** in progress

**What to build:** A visitor sees who wrote a post and can reach him. Today the name "André de Castro Zorzo" at
the end of a post doesn't line up with the text column, and nothing links from it (owner, 2026-12-15).

- **In the post's hero:** the author's photo, his name and a short role line, under the title and subtitle, as in
  the blog post page mock of F05-T11 (`img2html/blog-post/reference.png`, outside the repos). The mock's name and
  role are AI-generated and are not reused.
- **At the end of the post:** the name aligned with the text column, and beside it links with icons to LinkedIn
  (`https://www.linkedin.com/in/andrezorzo`) and GitHub (`https://github.com/andrezorzo`), the same profiles the
  home page links to.

**Decisions owned:**
- The photo: the owner's own (2026-12-15), a 400×400 JPEG, kept outside the repos at
  `projects/site-rag/assets/author-photo.jpeg`. It is soft and grainy, so it shows small, as an avatar about the
  size GitHub's is (owner: fine at that size, even blurred). Its exact size, round crop and format on the page,
  and its alt text in each language, are the plan's.
- The icons: inline SVG in the site's stroke, with no icon library, each link with an accessible name in the
  post's language.

**Decided by the owner (2026-12-15):** the end of the post links only LinkedIn and GitHub, as icons; no résumé
link and no share links.

The role line is the owner's LinkedIn headline (2026-12-15): "Senior Backend Engineer | Python, AWS, Distributed
Systems | LLM Integrations & MCP". The Portuguese pages translate it, as the résumé and the career section are
translated, so the one-language-per-page rule holds (zorzo-site LLD, "Routes, one language per page"):
"Engenheiro Backend Sênior | Python, AWS, Sistemas Distribuídos | Integrações com LLMs e MCP". If it reads
poorly beside the photo, the owner picks another line.

**Decisions consumed from other tasks:**
- The blog post page's look (F05-T11), the home page's profile links (F05-T06).

**Blocked by:** F05-T14.

- [ ] **AC1** · Every post, in English and in Portuguese, shows the author's photo, name and role in its hero,
  and at its end the name aligned with the text column and the LinkedIn and GitHub links, each with its icon and
  an accessible name in the post's language (browser test, at 1440 px and 360 px).
- [ ] **AC2** · The photo loads from the site itself, compressed, at the size the page shows it (browser test);
  the owner's visual check is recorded in this task folder.

## Plan

**Size: small.** The code is zorzo-site's only; no route, event, table, environment variable or configuration value
changes; no dependency is added (the photo goes through Astro's image service and `sharp`, already in the stack for
the figures: zorzo-site `docs/lld.md`, "Stack"); nothing is in the high tier. zorzo-site's LLD describes the post
page part by part ("Blog", "Output": the hero's parts and what follows the prose; "Styles"; "Tests"), its
components ("Modules") and its assets ("Assets and licenses"), and those descriptions grow with this task. They
change with the code, in the zorzo-site pull request, as the spec says for the site ("The site", "Documents") and
as F05-T13 did. No LLD rule changes: nothing in it limits the hero to its present parts, and the blog's other pages
keep their footer as written.

Every test below is in zorzo-site and runs against the browser tests' build (`npm test`: the fixture rounds, the
checkout's corpus posts and the fixture post `notes-on-the-site`; zorzo-site `docs/lld.md`, "Development data and
tests"). "Every post" means every post page the English and the Portuguese blog index link, found as
`tests/e2e/blog.spec.ts` finds them at 360 px, so a new post is covered with no test change.

### AC1

**Mark:** Playwright test

**Scenario:** Given every post, in each language, at 1440 × 900 and at 360 × 740, when it loads, then:

- in its hero (`.post-hero`), after the title and, on a post in a series, after the series line: the author's
  photo (an `img` drawn round, 40 × 40 CSS px, with the alt text of the page's language), "André de Castro Zorzo",
  and the role line of the page's language (decision 4);
- at its end, inside the article column (`.post-main`), after the prose and the measurements or the series links:
  one `footer.post-byline` holding the name, a link to the page's language's home page as today, whose left edge
  is the article column's (within 0.5 px), and the LinkedIn and GitHub links, each `href` the home page's
  (`https://www.linkedin.com/in/andrezorzo`, `https://github.com/andrezorzo`), each drawn as a visible icon
  (`svg`, `aria-hidden="true"`, a box of non-zero size) and found by its role and accessible name in the page's
  language ("LinkedIn profile" / "Perfil no LinkedIn", "GitHub profile" / "Perfil no GitHub");
- the byline ends at or before the article column's right edge, and the page has no other footer naming the
  author (the blog's footer is gone from post pages, decision 6).

**Planned test:** Playwright, `tests/e2e/post-byline.spec.ts` (new): "every post names its author in its hero and
at its end at 1440 px" and "… at 360 px". The list of posts is checked to hold both fixture rounds and
`notes-on-the-site` in each language, so an empty list can't pass.

### AC2

**Mark:** Playwright test, plus the owner's visual check

**Scenario:**

- Given every post, in each language, at 1440 × 900 and at 360 × 740 (device scale 1), when its hero's photo has
  loaded, then its `currentSrc` and every URL of its `srcset` are on the page's origin, under `/_astro/`; the drawn
  size is at most its natural size and the natural size at most twice the drawn size; the `srcset` has a `1x` and a
  `2x` candidate, and each candidate's natural width is at most twice the drawn width (no 400 px file is sent);
  and each candidate answers `image/webp` in at most `PHOTO_MAX_BYTES` (4 KB; the build makes about 0.5 KB and
  1.3 KB, measured with the installed `sharp`).
- Given screenshots of the real build (`npm run serve`) of a corpus post in a series
  (`how-this-was-built-idea-to-spec`) in English at 1440 px and in Portuguese at 360 px, each of its hero and of
  its end, and of the round post's end in English at 1440 px, when the owner looks at them, then he records in
  this task folder (`visual-check.md`, with the screenshots) whether the photo reads well at that size and the
  role line beside it; a "no" on the role line is his pick of another line (task text).

**Planned test:** Playwright, `tests/e2e/post-byline.spec.ts`: "the author's photo comes from the site at the size
it shows, at 1440 px" and "… at 360 px".

### Contract

The contract doesn't change.

### Contract verification

None.

### Decisions

1. **The photo enters through Astro's image service.** The owner's 400 × 400 JPEG is committed as the source,
   `src/assets/author-photo.jpeg` (23 KB), and drawn with `astro:assets` `<Image>` at `width={40} height={40}`
   with `densities={[1, 2]}`: the build writes WebP files (Astro's default output) of 40 × 40 and 80 × 80 under
   `/_astro/` with hashed names, and the page never sends the source. Why: the figures already take this path
   (`CorpusPost.astro`), so nothing is resized by hand and no dependency is added. WebP is Baseline Widely
   available; AVIF was larger at this size (0.8 KB and 2.1 KB against 0.5 KB and 1.3 KB), so there is no
   `<picture>` and no second format.
2. **Size and crop.** Shown at 2.5 rem (40 px at the default text size), the mock's avatar and GitHub's in a
   comment, as the task asks; `border-radius: 50%` over the whole square, with `object-fit: cover`. The face is in
   the middle of the frame, so the circle trims only background corners, and no pixel crop is made. The box keeps
   its size when the image doesn't load (the `width` and `height` attributes), so nothing moves.
3. **Loading.** `loading="eager"` (the hero is above the fold; Astro's default would be lazy), `decoding="async"`
   as Astro writes it.
4. **Text in the strings files.** A new `blog.author` object in `src/i18n/en.json` and `pt.json`: `role` (the
   task's two lines, as written there), `photo` (the alt text: "Photo of André de Castro Zorzo" / "Foto de André de
   Castro Zorzo"), `linkedin` ("LinkedIn profile" / "Perfil no LinkedIn") and `github` ("GitHub profile" / "Perfil
   no GitHub"). The name stays `AUTHOR` in `src/lib/site.mjs`, the one source the page titles and the home page
   already read. The photo has its own alt text, as the task asks, though the name stands beside it.
5. **One source for the profiles.** `src/lib/site.mjs` gains `PROFILES` (`linkedin`, `github`, the task's URLs),
   read by the byline and by the home page's five links to them (`HomePage.astro`: the hero's two, the projects
   note's GitHub, the contact list's two), so the post's links are the home page's by construction. The home page's
   HTML doesn't change.
6. **Where the end of the post lives, and the misalignment's root cause.** Today the name at the end of a post is
   the blog's footer: `BlogShell.astro` writes `<footer class="foot">` as a child of `main.content`, after
   `article.post`. It sits at `.content`'s left padding (the gutter), the left edge of the post grid, where the
   contents column starts; the article column is the grid's second column, `--toc-w` + `--post-gap` (16.375 rem +
   3 rem, 310 px) further right from 64 rem (`styles.css`, `.post-grid`). So from 1024 px up the name starts 310 px
   left of the text (at 1440 px: x 90 against x 400); below 64 rem the grid has one column at the gutter, and the
   two line up. Below the article, `.post-body`'s 10 rem of room plus `.foot`'s 96 px top padding put it about
   256 px under the last line. The fix moves the byline into the article column: `PostBody.astro` writes
   `<PostByline locale>` after its slot, inside `.post-main`, so it shares the prose's left edge at every width,
   for a round post (after the measurements) and a corpus post (after the series links) alike. `BlogShell` takes a
   `footer` prop (default `true`); `BlogPost` and `CorpusPost` pass `false`, so a post shows one name at its end.
   The index and the series pages keep their footer as it is: their content starts at the gutter, where it lines
   up. The 10 rem of room stays below the byline.
7. **The hero's author block.** `PostHero.astro` takes `locale` and writes `<PostAuthor locale>` after its slot
   (the series line), so it follows the title and, in a series, the series line; when F05-T12 adds a subtitle, it
   goes before the author block, as in the mock. The name there is text, not a link (the mock's); the links are at
   the end of the post. Layout: a flex row, `align-items: center`, 1.125 rem gap, 1.5 rem above; the photo
   `flex: none`; the name 0.875 rem, 600, `--mint-hi`; the role 0.78 rem, line height 1.5, `--muted`
   (`--muted` on `--band` is about 5.6:1, F05-T11), wrapping between words (`overflow-wrap: break-word`), so the
   long role wraps on a phone with no sideways scroll. The mock's "Versão do Corpus" line is not taken.
8. **The end of the post.** `footer.post-byline`: a wrapping flex row, `align-items: center`, gaps 0.5 rem × 1 rem,
   3 rem above, 1.5 rem padding over a `--rule` line (the series links' rule); the name first (a link home, the
   site's link style, as today's footer), then `ul.post-profiles` with no bullets and the two links in that order,
   LinkedIn and GitHub. Each link is `inline-flex` with 0.375 rem padding, so its target is 2 rem square (over
   WCAG's 24 px), `--muted`, `--mint` on hover and focus, the site's amber `:focus-visible` outline; no motion.
   No `target="_blank"`, as the home page's links.
9. **The icons.** Inline SVG in `PostByline.astro`, no icon library and no third-party drawing: a 24-unit
   `viewBox`, drawn at 1.25 rem, `fill: none; stroke: currentColor; stroke-width: 1.5; stroke-linecap: round;
   stroke-linejoin: round` (the mock's icon recipe, the weight of the site's thin HUD lines), `aria-hidden="true"`
   and `focusable="false"`, the accessible name on the link (`aria-label`, decision 4). LinkedIn: the mock's stroke
   icon (a rounded square with "in"), drawn in the img2html run, ours. GitHub: GitHub's mark (the Octocat
   silhouette) traced as one stroke outline on the same grid for this task; GitHub's logo guidelines allow the mark
   to link to a GitHub profile.
10. **Tests reach every post** through `indexedPostPaths(page)`, moved from `blog.spec.ts`'s 360 px test into
    `tests/e2e/fixtures.ts` with `POST_PATH`: it opens `/blog/` and `/pt/blog/` and returns the post paths their
    `main` links, once each. Both specs use it.
11. **Edge cases.** A post with no series: the author block follows the title, and the byline follows the prose. A
    round post: the byline follows the measurements. Without JavaScript nothing changes (no script). With a larger
    text size the photo and text grow in `rem`, and AC2's bound (natural ≤ 2 × drawn) still holds at 1x. A photo
    that fails to load leaves its 40 px box and its alt text. Under `prefers-reduced-transparency` or without
    `backdrop-filter` nothing changes: no part of the byline is on glass.
12. **The photo's terms (owner, 2026-12-15).** The repository is MIT (zorzo-site `docs/lld.md`, "Assets and
    licenses"), and the photo will sit in it. The photo is not under MIT: all rights reserved by the owner, said
    in `src/assets/LICENSE` beside it and in "Assets and licenses". Discarded: leaving it under the repository's
    MIT license.

### Files and interfaces

- `src/assets/author-photo.jpeg` (new, the owner's file, unchanged), with its terms (decision 12).
- `src/components/PostAuthor.astro` (new): `{ locale }`, the hero's photo, name and role.
- `src/components/PostByline.astro` (new): `{ locale }`, the end's name and profile links with their icons.
- `src/components/PostHero.astro`: takes `locale`; writes `PostAuthor` after its slot.
- `src/components/PostBody.astro`: writes `PostByline` after its slot, in `.post-main`.
- `src/components/BlogShell.astro`: `footer?: boolean` (default `true`).
- `src/components/BlogPost.astro`, `CorpusPost.astro`: pass `locale` to `PostHero` and `footer={false}` to
  `BlogShell`.
- `src/components/HomePage.astro`: the profile links read `PROFILES`.
- `src/lib/site.mjs`: `PROFILES`.
- `src/i18n/en.json`, `pt.json`: `blog.author`.
- `src/styles/styles.css`: `.post-author`, `.post-avatar`, `.post-author-name`, `.post-author-role`,
  `.post-byline`, `.post-profiles`.
- `tests/e2e/post-byline.spec.ts` (new); `tests/e2e/fixtures.ts`: `indexedPostPaths`, `POST_PATH`.

### Existing tests that change

`tests/e2e/blog.spec.ts`, "the post and the index have no sideways scroll at 360 px": its list of posts comes from
`indexedPostPaths` (decision 10); its assertions don't change. No other test reads the blog's footer on a post
page (the build test that reads `<footer` after the corpus list reads the index, which keeps it).

### Data change

None.

### Documents updated

With the code, in the zorzo-site pull request, through the `lld` skill in update mode: zorzo-site `docs/lld.md`,
"Modules" (`src/assets/`, `PostAuthor`, `PostByline`, `site.mjs`'s profiles); "Blog", "Output" (the hero's author
block after the title and series line; the post's end, in the article column, with the byline instead of the
blog's footer, which stays on the index and the series pages), "Styles" (the new classes) and "Tests"
(`post-byline.spec.ts`); "Assets and licenses" (the photo and its terms). Nothing in zorzo-api's documents.
