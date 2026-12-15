# Plan for F05-T11: The blog post page's design

Task: [task.md](task.md) · Spec: [spec.md](../../spec.md) · PRD: [prd.md](../../prd.md)

## Criteria

Every test below is in zorzo-site. The page tests run against the fixture build (`npm test`; spec "Testing
decisions", seam 1) at 1440 × 900 unless a viewport is named; the build tests run `astro build` on the fixture
zorzo-api (`npm run test:build`). "The four post pages" are the fixture round post `/blog/2026-12-04-first-round/`
and the fixture corpus post `/blog/notes-on-the-site/`, each in English and under `/pt/`. Where a scenario depends on a
decision of the owner (the contents on a phone, the pill's text), it follows the
recommendation and changes with the owner's choice.

The fixture corpus post `notes-on-the-site` (`tests/fixtures/corpus-posts/notes-on-the-site-{en,pt}.md`) gains, in
both languages, a third `#` section holding inline code, a block quote that starts with a bold label (the callout)
and enough paragraphs for the page to scroll past the column's height at 1440 × 900. Its figure stays where it is.

### AC1

**Mark:** Playwright test, plus the owner's visual check

**Scenario:**
- Given each of the four post pages, when it loads, then the post's header sits in the hero band (`.post-hero`):
  the kind pill in the page's language ("How it works" / "Como funciona" on the corpus post, "Model rounds" /
  "Rodadas de modelos" on the round post), the date line as today ("Updated 2026-12-09" / "Atualizado em
  2026-12-09", or the round's date) and the title as `h1`; the band spans the window's width.
- Given the same pages, when the contents column (`.post-toc`) is read, then its labels are the texts of the
  page's `h2`s in page order (on the round post, its prose `h2` and then "Measurements" / "Medições", and no
  `h3`), each link's `href` is `#` plus the id of its `h2`, and the ids on the page are unique.
- Given the corpus post in English, when the page is scrolled to its end, then the column stays in the window at
  its sticky offset; when the visitor follows the second contents link, then the URL's fragment is that heading's
  id and the heading's top is in the top 80 px of the window.
- Given the corpus post, when its body is read, then a prose `h2` is drawn with the `## ` marker in mint (its
  `::before`), inline code is a `<code>` in mint, the callout is a `<blockquote>` with a 3 px lilac left border,
  and the figure sits in its bordered card (`.figure-card`) with its caption below.
- Given screenshots of the round post in English and the corpus post in Portuguese at 1536 × 2048, and of the
  corpus post at 390 × 844, when the owner compares them with `mock-side-by-side.jpg`, then he records his verdict
  in `visual-check.md` in this folder, with the screenshots beside it.

**Planned test:** Playwright, `tests/e2e/blog-post.spec.ts` (new), "a post page takes the post design in each
language", "the contents list the page's sections and lead to them", "the contents column stays in view";
`tests/build/toc.test.mjs` (new, unit, `node:test`) for the id rules ("Decisions", "Heading ids"). The visual
check is the human part of the criterion.

### AC2

**Mark:** Playwright test

**Scenario:** Given each of the four post pages at 360 × 740, when it loads, then the page reads in one column
(the hero, then the contents, then the prose), the wide contents column is not shown, and the contents are a
closed `<details>` right after the hero; when the visitor opens it and follows its second link, then that
heading's top is in the top 80 px of the window. On each page the document has no sideways scroll and no element
outside a table's own scroll box passes the right edge.

**Planned test:** Playwright, `tests/e2e/blog.spec.ts`, "on a 360 px screen" (the existing no-sideways-scroll test
extended to the corpus post pages) and `tests/e2e/blog-post.spec.ts`, "on a phone the contents open above the
prose".

### AC3

**Mark:** Playwright test

**Scenario:** Given the four post pages (added to the pages the origin test opens), when each loads and the network
goes idle, then no request leaves the page's origin (Turnstile is never loaded on a blog page), and the JetBrains
Mono 600 face comes from `/assets/fonts/`. Given the home page, when it loads, then it requests no 600 face, so
its look is unchanged.

**Planned test:** Playwright, `tests/e2e/origins.spec.ts`, "pages load nothing from another origin but
Turnstile" (with the corpus post pages in `PAGES`) and "the 600 face loads only where it is used" (new).

## Contract

The contract doesn't change: no route, event or table. The new fragment anchors of a post page
(`/blog/<base>/#<id>`) are a page detail, ruled in "Decisions" and recorded in the LLDs.

## Contract verification

None (no contract item).

## Decisions

### What the page takes from the mock

- **The look comes from the mock, the colors from the site.** The task asks for the mock's look "in the site's
  palette": the mock's accents are already the site's (`--mint` #9FE1CB, `--lilac` #C0C0E0, `--amber` #F5D58A);
  its text greys map to the site's text tokens (body `--text` #CFE7E8, titles `--mint-hi` #D8FEFE, meta and
  labels `--muted` #8E8BBE, rules `--rule`), and the page background stays `--ink-0`. The mock's surfaces enter as
  new tokens with its sampled values, since the site has no surface colors yet: `--band` #0F1626 (bar and hero),
  `--band-line` #1F2639, `--surface` #1B2131 and `--surface-line` #2A3246 (callout, code block, figure card),
  `--pill` #21283E and `--pill-line` #363D58, and the bar's teal pill `--pill-mint` #1B3038 / `--pill-mint-line`
  #2D4B50. Every text pair keeps at least 4.5:1 (the lowest, `--muted` on `--band`, is about 5.6:1).
- **Sizes in `rem`, not the mock's scaled stage.** The mock scales a 1536-unit stage to the window; the page uses
  fixed `rem` sizes (16 px root) at the mock's 1536 px values, so text follows the visitor's font-size setting
  (modern-web-guidance, `typography`) and nothing grows past the mock on a wider screen. Line heights are unitless.
- **Layout on a wide screen (from 64 rem, 1024 px):** the site's left gutter (`.content`'s padding, the mock's 103
  units), then a grid of the contents column (up to 16.375 rem, 262 px) and the article column (up to 44 rem, 704
  px) with a 3 rem gap: 1120 px in all, the site's `.content` width, left-aligned as the rest of the site. The hero's
  text uses the same grid, so it starts where the article starts at every width.
- **Below 64 rem: one column.** The hero, the contents (AC2), the prose, each at the gutter's width.
- **Top bar (BlogShell's bar, on every blog page: posts, the index and the series pages).** A band across the
  window in `--band` with a `--band-line` bottom rule, at least 5.4375 rem high from 64 rem up and 3.5 rem below,
  never a fixed height, not sticky (the mock's isn't). It keeps the site's navigation and text: `~/andre` takes the
  mock logo's style (mint, 600, 1.5 rem; 1.125 rem below 64 rem), and `/ blog` the mock's teal pill (0.72 rem,
  radius 5 px), both links as today; the language switch keeps its look at the right gutter. Nothing else from the
  mock's bar (its links and its dashboard button are out of scope).
- **Hero (posts only).** A band across the window in `--band` with a `--band-line` bottom rule, 4 rem padding on
  top and 3.5 rem below (2.5 rem and 2 rem below 64 rem), no fixed height. In it, as the blog writes them today:
  the kind pill (decision 4), the date line (`.post-date`, 0.78 rem, `--muted`), the title (`h1`, 600,
  `clamp(1.75rem, 1rem + 2.2vw, 2.625rem)`, line height 1.1, `text-wrap: balance`, `overflow-wrap: break-word`, at
  most 47.5 rem wide) and, on a corpus post in a series, the series line (1.0625 rem, `--lilac`, its link as today).
  The hero is `position: relative` with its text in an inner box, so F05-T12's cover can be added as a layer behind
  the text with no change to this layout.
- **Contents column.** The label "In this post" / "Neste post" (0.78 rem, 500, uppercase, `--muted`, as the mock)
  and a numbered list of the sections (`<ol role="list">`, numbers from a CSS counter as the mock, links 0.8125 rem
  in `--muted`, mint on hover and focus, a 3 px shift on hover that reduced motion turns off). The column is
  `position: sticky` at 2 rem from the top, with `max-height: calc(100svh - 4rem)` and its own vertical scroll, so a
  long list or a large text size never hides its end.
- **Body.** The article column is the reading measure (decision 2: 1 rem text, line height 1.65, up to 44 rem,
  about 73 characters). A first paragraph before any heading takes the mock's lead style (1.0625 rem, line height
  1.8). `h2`: 1.375 rem, 600, `--mint-hi`, 3 rem above and 1 rem below, its `## ` marker in mint from `::before`
  (written `content: "## "; content: "## " / "";`, the site's pattern for a decoration screen readers skip where
  the alt syntax is supported), `scroll-margin-top: 2rem`. `h3` and below keep today's post styles.
- **Inline code** (`<code>` outside `<pre>`): the page's font, `--mint`, no background, `overflow-wrap: anywhere`,
  so a long `zorzo-site/src/...:<line>` reference wraps on a phone; inside a link it takes the link's color.
- **Code blocks** (`<pre><code>`): `--surface` with a 1 px `--surface-line` border, radius 8 px, 1 rem × 1.375 rem
  padding, 0.875 rem text in `--text`, and they wrap (`white-space: pre-wrap; overflow-wrap: anywhere`): no box
  scrolls sideways, so none needs a `tabindex` the post rules don't allow.
- **Callout** (`<blockquote>` in a post): `--surface`, a 1 px `--surface-line` border with a 3 px `--lilac` left
  border, radius 8 px, 1 rem × 1.375 rem padding, 2 rem above; its paragraphs 0.9375 rem, line height 1.7. A bold
  label is the author's text (`> **Note:** …`), not added by the page. A quote inside a quote takes the same box.
- **Figures** (F02-T38's `figures.yaml`, unchanged): each `<Image>` sits in a `.figure-card` (`--band` background,
  1 px `--surface-line` border, radius 10 px, 5 px padding; the image radius 6 px), 2.125 rem above, its
  `figcaption` below the card (0.78 rem, `--muted`, 0.8 rem above). The image keeps `width`, `height` and
  `loading="lazy"`, and fits 360 px.
- **Glass, as the dashboard's panels** (owner, 2026-12-14; decision 7). Glass shows only over something to
  blur, so the page gets an ambient layer: a `position: fixed` pseudo-element of `body` behind everything
  (`z-index: -1`, `pointer-events: none`), two soft radial glows in the site's accents (mint toward the top right,
  lilac toward the bottom left, each at most 0.12 alpha) over `--ink-0`, no image and no script. The surfaces then
  take the dashboard's recipe (`apps/dashboard/pages/static/pages/styles.css`, `.panel`), without its beam light: a
  translucent fill (`--glass` rgba(22, 29, 42, .72) with a `--glass-hi` rgba(48, 60, 82, .28) top gradient),
  `backdrop-filter: blur(14px) saturate(1.2)` (with the `-webkit-` form, as the site's hub card), a 1 px inset rim in
  `--rule` and a faint top highlight. Which surfaces: the contents column (it becomes a panel, so the text sliding
  under its sticky box blurs), the callout, the code block and the figure card; the hero's kind pill takes a lighter
  blur. The article's prose never sits on glass, so the reading measure keeps a flat background.
  - **Fallback:** `backdrop-filter` is Baseline 2024, not yet Widely available, so it is an enhancement (zorzo-site
    `AGENTS.md`, "Web platform"): `@supports not ((backdrop-filter: blur(1px)) or (-webkit-backdrop-filter:
    blur(1px)))` and `@media (prefers-reduced-transparency: reduce)` give the same surfaces the opaque `--surface`
    fill, so nothing reads worse without it.
  - **Contrast:** every text pair on glass keeps 4.5:1 against the glass's fill over the brightest point of the
    ambient glow (the fill's 0.72 alpha keeps `--muted` on it about 5:1), checked in the plan's AC1 screenshots.
  - **Cost:** blur on at most four kinds of box, none of them the article; the ambient layer is one fixed element
    (no repaint on scroll). The cover F05-T12 puts behind the hero will blur under the pill the same way.
- **Tables** keep today's styles: a round's results tables scroll in their `.table-scroll` box inside the article
  column; a Markdown table's cells wrap.
- **Series links move to the end of the post.** The series line stays in the hero; the previous and next links
  (`nav#series-nav`, F05-T07, `rel` and text unchanged) move after the prose, above a `--rule` line, so a reader
  finishing a part finds the next one where they are. The LLD's rule ("each page names its series and links to the
  previous and next part") holds.
- **Fonts.** JetBrains Mono 600 (latin and latin-ext) joins 400 and 500 in `public/assets/fonts/`, from the same
  `@fontsource/jetbrains-mono` 5.3.0 release (OFL-1.1, the license already there), for the title, the `h2`s and the
  bar's `~/andre` (decision 5). The preload stays the 400 face. No 700: the mock's 700 (logo, the callout's
  bold) is drawn in 600, and `strong` keeps the site's 500.
- **Index, series pages and 404.** The index and the series pages share BlogShell, so they take the new bar and
  nothing else; their lists and headings keep their styles. The 404 pages use `Base` without BlogShell and don't
  change.
- **Out of scope, as the task says** (decision 3): author photo and role, share links, reading time, the
  dashboard button, new nav links, and the mock's subtitle (posts have no subtitle field). The contents column holds
  only the contents.

### Contents and heading ids

- **What is listed:** the page's `h2`s, in page order: the post's `#` headings (each `h2` after the shift) and, on
  a round post, the results section's own `h2` ("Measurements" / "Medições"), last. Deeper headings are not listed:
  no post has one today, and a flat list keeps the column short.
- **Where the text comes from:** `entry.rendered.metadata.headings` (Astro's list of the rendered headings, `{
  depth, slug, text }`), kept at `depth === 2`, its `text` written by Astro as escaped text. The page counts the
  `<h2>` tags in the rendered HTML (only a heading writes one: the post rules leave no raw HTML and escape all text)
  and fails the build, naming the file, when the two counts differ.
- **Heading ids** (`withHeadingIds` in `src/lib/toc.mjs`): the HTML keeps dropping the pipeline's ids
  (`renderedHtml`), then each `<h2>` of the prose gets the page's own id, in order:
  - the slug of its text by the series slug's rule (lowercase, accents dropped, every run of other characters a
    hyphen, none at the ends; one function, `slugOf` in `src/lib/slug.mjs`, which `seriesSlug` becomes): "O que
    eu medi" → `o-que-eu-medi`, so a shared link has no percent-encoding;
  - a text with no letter or digit gets `section`;
  - an id already taken on the page gets `-2`, `-3` … , the first free one: taken are the ids the page itself
    writes (`results`, the results `h2`; `series-nav`), listed once in `toc.mjs`, and the ids given before it;
  - a heading whose text is empty after trimming gets its id but no contents entry, since a link with no text
    can't be read.
- **When there are no contents:** with fewer than two entries the page writes no contents (no column, no
  `<details>`); the article stays in its column, so its left edge doesn't move from post to post.
- **A renamed heading changes its anchor**, as it already moves its figures (zorzo-site LLD "Blog", "Figures"); old
  links to the fragment open the top of the post. Accepted: no redirect for fragments.
- **No scroll-spy.** The mock marks no current section, and CSS `:target-current` is not Baseline; the page adds
  no script.
- **Library verdict** (AGENTS.md, "Dependencies"): Astro's `rehypeHeadingIds` already runs and gives the heading
  list (used above), but its slugs (`github-slugger`) keep accents and don't know the page's own ids, which is why
  the site drops them; `remark-toc` writes the list into the Markdown, not into a column; `rehype-slug` and
  `rehype-autolink-headings` have the same slug. No new dependency: the slug rule exists, and the id pass is a
  few lines over the heading list.

### The post rules

- **Posts keep inline code, code blocks and block quotes** (decision 6). `allowlist.mjs` in post mode keeps
  `inlineCode` (`<code>`), `code` (`<pre><code>`, its `lang` and `meta` cleared, so no `class` attribute) and
  `blockquote`; everything else is as today, and the rule "no attribute but a checked `href` and an ordered list's
  `start`" still holds. Sections (the FAQ, the narrative) are unchanged. Today no post has a code block or a block
  quote; a corpus post's code references (zorzo-api LLD "Corpus posts on the blog") start showing as code.
- **No callout marker syntax:** a block quote is the callout. GFM's `> [!NOTE]` is not part of the parser the site
  runs and would need a plugin and label text in both languages.

### Behavior without JavaScript, phones and the platform

- **No script.** The contents are links to fragments, the phone's contents a native `<details>`, the column CSS
  `position: sticky`: all work with JavaScript off. The page's only script stays Base's language-switch saver.
- **On a phone and below 64 rem** (decision 1): the contents are a `<details>` right after
  the hero, closed, its summary the label "In this post" / "Neste post"; open, it shows the same numbered list.
  It is not sticky. The wide column and the `<details>` are two renderings of one list from `PostToc.astro`, a
  media query showing one; the hidden one is `display: none`, out of the accessibility tree and find-in-page.
- **Baseline Widely available only:** grid, `position: sticky`, `svh`, `details`, `scroll-margin-top`,
  `overflow-wrap: anywhere`, `text-wrap: balance`, `:focus-visible` (the site's amber outline stays), and the
  `content` alt syntax with its plain fallback, as the site already writes it. `prefers-reduced-motion` turns off
  the TOC shift; smooth scrolling already follows it.
- **Nothing from another origin:** the fonts are vendored files; no image, script or style from elsewhere (AC3).

### The implementer's decisions

- The exact class names and whether the full-width bands use negative margins on the gutter or another technique,
  as long as no sideways scroll appears (AC2).
- The fixture text added to `notes-on-the-site`, within the scenario above.
- Pixel-level spacing within ±4 px of the values above when the visual check asks for it.

### Decisions taken by the owner

The owner approved every recommendation below on 2026-12-14; the alternatives stay as the record.

- **Decided 1 (task, "Decisions owned"): how the contents are built and how the column behaves on a phone.**
  Taken: as written above: the page's `h2`s (plus a round's "Measurements"), ids from the heading text with
  the collision rules; on a wide screen a sticky column; below 64 rem a closed `<details>` after the hero, not
  sticky; no contents with fewer than two entries. Alternatives:
  - b. Below 64 rem, the same list always open above the prose (one rendering, no `<details>`). Simpler; a post with
    ten sections puts about a screen of links before the text on a phone.
  - c. On a phone, a slim sticky bar with a button that opens the list as a popover. Always one tap away; needs a
    script to close the popover after a jump, and a second sticky layer.
  - d. List `###` headings too, nested. No post has one today; it lengthens the column.
- **Decided 2 (task, "Decisions owned"): body text size and line length.** Taken: 1 rem (16 px) text, line
  height 1.65, the article column up to 44 rem (about 73 characters of JetBrains Mono), the mock's values; on a
  phone the same size at the screen's width. Alternatives:
  - b. Keep the site's 15.5 px and 68 ch (`--measure`), as the home page. Consistent; denser than the mock.
  - c. 17 px with a 66 ch column. Easier long reading; further from the mock and fewer words per line on a phone.
- **Decided 3 (task, "Decisions owned"): the mock's parts with no site content stay out** (author photo and role, share
  links, reading time, dashboard button, new nav links, subtitle). Taken: out, as the task says, and the
  hero and the column hold only the site's content. Alternative:
  - b. Add reading time (computed from the words, one new string per language). Cheap, but new text the owner
    hasn't asked for.
- **Decided 4: the hero pill's text.** The task says the hero shows the post's kind "as the blog renders" it; the blog
  names a kind only as the index's group headings. Taken: the index's group name in the page's language
  ("How it works" / "Como funciona" for a corpus post, "Model rounds" / "Rodadas de modelos" for a round post), as
  plain text, no new string. Alternatives:
  - b. The series name for a post in a series, the group name otherwise. More specific; repeats the series line
    under the title.
  - c. No pill. Less like the mock.
- **Decided 5: the 600 weight.** Taken: vendor JetBrains Mono 600 (two woff2 files, about 29 KB, loaded only
  by the pages that use it) for the title, the `h2`s and `~/andre`, as the mock. Alternative:
  - b. Draw them in the site's 500. No new file; the title is lighter than the mock's.
- **Decided 6: widening the post rules** (the callout and code need it). Taken: posts keep inline code, code
  blocks (no highlighting, no class) and block quotes (the callout), as in "The post rules". Alternatives:
  - b. Keep only inline code (the task's mint code needs it) and leave the callout styled but unreachable until a
    post needs one.
  - c. A marker syntax (`> [!NOTE]`) through a remark plugin, with a translated label. More to keep; plain block
    quotes cover the mock's callout.

- **Decided 7: glass, as the dashboard's panels** (the owner asked for it while reviewing this plan). Taken:
  the ambient glow layer plus glass on the contents column, the callout, the code block, the figure card and the
  hero pill, with the opaque fallback (above). Alternatives:
  - b. Glass on the contents column and the callout only, same ambient layer.
  - c. Also a sticky glass top bar (the mock's bar isn't sticky; the text would blur under it as you scroll).
  - d. No ambient layer: the boxes are only translucent, since a flat background has nothing to blur.

## Files and interfaces

zorzo-site:

- `src/lib/slug.mjs` (new): `slugOf(text)`; `src/lib/blog.mjs`: `seriesSlug = slugOf`.
- `src/lib/toc.mjs` (new): `PAGE_IDS` (`results`, `series-nav`); `withHeadingIds(html, headings, file)` →
  `{ html, toc: [{ id, text }] }`, `headings` the rendered headings, `file` named in the count error.
- `src/components/PostHero.astro` (new): props `{ kind, date: { datetime, text }, title }`, default slot after the
  title (the series line); `header.post-hero` with an inner `.post-hero-text`.
- `src/components/PostToc.astro` (new): props `{ toc, locale }`; the wide `nav.post-toc` and the narrow
  `details.post-toc-compact`, nothing under two entries.
- `src/components/PostBody.astro` (new): props `{ toc, locale }`; the grid of `PostToc` and the article column (its
  default slot).
- `src/components/BlogPost.astro`, `src/components/CorpusPost.astro`: the hero, the ids, the body; `CorpusPost`
  splits before each `<h2` opening tag, writes `.figure-card` round each `<Image>`, and puts the series links after
  the prose.
- `src/components/SeriesNav.astro`: only the previous and next links; `src/components/SeriesLine.astro` (new): the
  series line, moved from `SeriesNav` unchanged.
- `src/components/Results.astro`: its `h2` gets `id="results"`.
- `src/components/BlogBar.astro`: `~/andre` and `/ blog` as the two styled links inside `.blog-path`.
- `src/markdown/allowlist.mjs`: post mode keeps `inlineCode`, `code` (cleared `lang`, `meta`) and `blockquote`.
- `src/styles/styles.css`: the new tokens, the bar, the hero, the post grid, the contents, the body styles.
- `src/i18n/en.json`, `src/i18n/pt.json`: `blog.contents` ("In this post" / "Neste post").
- `public/assets/fonts/fonts.css`, `jetbrains-mono-latin-600-normal.woff2`, `jetbrains-mono-latin-ext-600-normal.woff2`.
- `tests/fixtures/corpus-posts/notes-on-the-site-{en,pt}.md`; `tests/build/toc.test.mjs` (new);
  `tests/e2e/blog-post.spec.ts` (new); `tests/e2e/blog.spec.ts`; `tests/e2e/origins.spec.ts`;
  `tests/build/site.test.mjs`.
- `docs/lld.md` (with the code; "Documents updated").

zorzo-api: this folder's `visual-check.md` and screenshots (AC1), written during implementation.

## Existing tests that change

- `tests/build/site.test.mjs`, "a post keeps only the allowed tags, with the same text rules": `code`, `pre` and
  `blockquote` join a post's allowed tags, still with no attribute but `a href`; the section test ("a section keeps
  only the allowed tags and attributes") stays as it is, guarding that sections didn't widen.
- `tests/build/site.test.mjs`, "a corpus post is a page in each language" and "a figure from zorzo-site closes its
  section in each language": they match `<h2>text</h2>` and assert no heading id; they now match `<h2 id="…">` with
  the id the rule gives, and assert that only `h2`s carry ids.
- `tests/e2e/blog.spec.ts`, "on a 360 px screen": the corpus post pages join the pages it checks.
- `tests/e2e/origins.spec.ts`: the corpus post pages join `PAGES`.

## Data change

None.

## Documents updated

- zorzo-api `docs/lld.md`, section 5 "Published data", "Corpus posts on the blog": how a post's Markdown shows on
  its page (planned, F05-T11): its `#` headings are listed as the page's contents, each at an anchor made from its
  text, so renaming one changes its anchor; a block quote is a callout; inline code and code blocks keep their code
  form, with no highlighting; how each is drawn is in zorzo-site's LLD, "Blog".
- zorzo-site `docs/lld.md`, with the code, in the zorzo-site PR (spec "The site", Documents): section 1 "Stack" (the
  font row: 400, 500 and 600); section 2 "Modules" (`slug.mjs`, `toc.mjs`, the new components); section 6 "Corpus
  sections", "Filter" (post mode keeps inline code, code blocks and block quotes; sections unchanged); section 7
  "Blog" ("Output": the hero, the contents, the heading ids replacing "heading ids dropped" for a post's `h2`s, the
  series links after the prose; "Series"; "Figures": the card; "Styles": the new classes and tokens; "Tests").
