# Plan for F05-T29: The blog's index and series pages take the posts' design

Task: [task.md](task.md) · Spec: [spec.md](../../spec.md) · PRD: [prd.md](../../prd.md)

**Size: not small** (a `plan.md`): the code is zorzo-site's only, but it changes rules and values that zorzo-site's
LLD records ("Blog": "Output", "Index", "Series pages", "Values", "Styles", "Tests"). **Risk tier: medium** (code,
tests and page content in zorzo-site; the zorzo-api side is this plan and the task's records).

**Terms.** "The 20 posts" are F05-T12's: the round post `2026-12-07-free-models-round-1` and the 19 corpus posts of
kind `post`. "A card" is one post's block on the index or on a series page (this plan, "The card"). The page tests
run on the browser tests' build (`npm run build:test`: the checkout's 19 corpus posts with their real figures files,
the fixture post `notes-on-the-site`, and the two fixture rounds, which have no figures file); the build tests on
the fixture zorzo-api (`tests/build/helpers.mjs`, `fixtureApi`, with "A fixture series", `built-one`,
`evaluated-one` and `notes-on-the-site`). Sizes are 1440 × 900 and 390 × 844 unless one is named.

**The images: none to make.** All 20 posts already have their cover (F05-T12): one `cover.webp` per post,
1344 × 756, shared by both languages, its alt text in each language in the post's `figures.yaml` `cover:` block
(the round's in its round folder). That includes every part of the two brain series (F05-T07, "How this was built"
and "How the site is evaluated") and the other two series. The owner made them in his own image tool from the
prompts in [F05-T12's image-prompts.md](../12-post-covers-and-figures/image-prompts.md) (a shared base scene plus one
subject per post), at no cost. This task generates nothing, calls no image API and adds no new place for a cover:
the cards read the existing `cover:` blocks, and a series page shows its first part's cover (decision 4).

## Criteria

### AC1

**Mark:** Playwright test, plus build tests

**Scenario:**
- Given the browser tests' build, when `/blog/` and `/pt/blog/` load at 1440 × 900 and at 390 × 844, then every post
  page the index links (`indexedPostPaths`, the same 22 paths per language as today) is the link of exactly one
  card (`li.post-card`). Each card has:
  - its image (`.post-card-image img`, loaded, `naturalWidth > 0`): the post's own cover (`data-cover="own"`), or
    the blog's default art (`data-cover="default"`) for a post with no cover (the two fixture rounds);
  - its title, in the page's language, as the card's link (`.post-card-title a`);
  - its summary (`.post-card-summary`), the post's subtitle in the page's language, or no summary element for a post
    without a subtitle (the fixture rounds);
  - its date (`.post-card-date time[datetime]`), with the post hero's text ("Updated {date}" / "Atualizado em
    {date}" for a corpus post, the bare date for a round);
  - its series line (`.post-card-series`), "{series} · part {n} of {m}" / "{series} · parte {n} de {m}" in the
    page's language as plain text, on a post in a series only (none on `how-the-site-works`, `notes-on-the-site` and
    the rounds).
- Given the same pages, then the cards fit the grid: in each grid, every card has the same width, every card image
  box is 16:9 (height = width × 9 / 16, within 1 px) whether it shows a cover or the default art, the cards of one
  row share their top and their height, no card reaches past `main`'s right edge, and at 360 px the page has no
  sideways scroll (the existing 360 px test in `blog.spec.ts`, its list extended with the series pages).
- Given the same pages at 1440 × 900 and at 390 × 844 with device scale 2, when scrolled to their end, then every
  card image is from the page's origin under `/_astro/`, a WebP (a cover) or an SVG (the default art); a WebP is at
  most `CARD_MAX_BYTES` and at most twice as wide as its drawn width times the scale (or the smallest file its
  `srcset` offers); the first `CARD_EAGER` cards in page order have `loading="eager"` and the rest `loading="lazy"`;
  no card image has `fetchpriority="high"`. The pages request nothing under `/assets/vendor/three/` and have no
  `<canvas>` (no 3D).
- Given the fixture zorzo-api built in a temporary folder (build tests), then the index keeps its order rules
  (unchanged, LLD "Index"): under "How it works" / "Como funciona" the corpus posts newest `updated` in the page's
  language first, a series as its group (its name linking to its series page, then its cards in part order) placed
  by its newest part; under "Model rounds" / "Rodadas de modelos" the rounds, newest first; with no post and no
  round, "First post coming soon." / "Primeiro post em breve." and no card.

**Planned test:** Playwright, `tests/e2e/blog-cards.spec.ts` (new): "the index shows every post as a card, in each
language, at {width} px", "a post without a cover or a summary still gets a card that fits the grid", "card images
load from the site, compressed, at the size shown, at {width} px"; `tests/e2e/origins.spec.ts` gains the series pages;
build, `tests/build/site.test.mjs`, the index tests rewritten to the cards' markup (below, "Existing tests that
change").

### AC2

**Mark:** Playwright test, plus build tests

**Scenario:**
- Given the browser tests' build, when each of the four series pages loads in each language (`/blog/series/<slug>/`
  and `/pt/blog/series/<slug>/`: `how-this-was-built`, `how-the-site-is-evaluated`, `reading-the-dashboard`,
  `understanding-the-code`), then its hero shows the pill "Series" / "Série", the series' name in the page's
  language as the page's only `h1`, and its description as `p.post-subtitle`: `blog.seriesHead.<slug>.description`
  of the page's language (the same text as the page's meta description). Its cards follow, one per part, in `part`
  order (their links equal the series' parts in order), and each card's image source, title, summary, date and
  series line equal the index card's for the same post in the same language.
- Given the same pages, then the hero's art is the first part's cover, a `.post-cover[data-cover="own"]` layer whose
  `<img>` has `alt=""`, `loading="eager"` and `fetchpriority="high"` (decision 4).
- Given the fixture zorzo-api (build tests), when "A fixture series" (two parts, no `blog.seriesHead` entry) and a
  new series added in the test ("Café & Code: the sequel!") build, then each page shows its name as `h1`, the
  `blog.seriesFallback` text as its description, and its parts as cards in part order; a series of one part
  (`how-this-was-built` in the fixture, only `built-one`) has one card and the default art in its hero
  since that part has no cover.

**Planned test:** Playwright, `tests/e2e/blog-cards.spec.ts`, "a series page shows its name, its description and its
parts as the index's cards, in order"; build, `tests/build/site.test.mjs`, "a series is a page in each language, its
parts in order" and "a new series gets its page" (both rewritten to the cards and the description).

### AC3

**Mark:** human review

**Scenario:** the implementer builds the site from the branch with the real content (`npm run fetch-api`, then
`ZORZO_API_DIR=.zorzo-api npm run build`, served by `npm run serve`; one heavy run at a time on the machine) and
records in this task folder eight screenshots, full page: `index-en-1440.png`, `index-pt-1440.png`,
`index-en-390.png`, `index-pt-390.png`, and the same four for one series page
(`series-how-the-site-is-evaluated-<lang>-<width>.png`, the longest series). The owner compares them with the post
page's design (`../11-blog-post-page-design/round-post-en-1536.png`, `../12-post-covers-and-figures/contact-sheet-en.jpg`
and a live post page) and records his verdict in `visual-check.md` in this folder, per page, language and width. A
change he asks for is made and screenshotted again before the PR merges; a change that contradicts a rule of this
plan is an escalation, not an implementer's decision.

## Contract

The contract doesn't change: no route, event or table is created, changed or removed. The routes `/blog/`,
`/pt/blog/`, `/blog/series/<slug>/` and `/pt/blog/series/<slug>/` exist (F02-T14, F05-T07) and keep their paths,
head texts, structured data and social card (F05-T16).

## Contract verification

Nothing to verify: no contract item.

## Decisions

### 1. Library before own code

No infrastructure is built: the cards are Astro components and CSS. The images go through `astro:assets`
`<Image>`, already the covers' path (F05-T12), so the build writes the card sizes under `/_astro/`; no new
dependency.

### 2. The card

One component, `PostCard.astro`, used by the index and the series pages, so "the same cards" (AC2) holds by
construction.

- **Markup:** `<li class="post-card" data-cover="own|default">`, then `div.post-card-image` (the image), then
  `div.post-card-text` with, in the post hero's order: `p.post-card-date` (`<time datetime>` with the hero's date
  text), the title as a heading whose level the caller gives (`h2` on a series page, under its `h1`; `h3` under the
  index's `h2`; `h4` under a series group's `h3`), its text a link to the post (`.post-card-title a`), then
  `p.post-card-summary` (the subtitle) when the post has one, then `p.post-card-series` when it is in a series.
- **One link, the whole card clickable:** the title's link is the card's only link; its `::after` covers the card
  (the card `position: relative`), so a click anywhere opens the post and a screen reader hears one link named by
  the title, not the whole card's text. The series line is plain text: the index links the series page from the
  group's heading (decision 3) and a post's own series line links it (existing).
- **The image is decorative on the card:** `alt=""`. The title next to it names the card, and the cover's alt text
  (one to three sentences) would be read once per card, 20 times on the index. The cover keeps its alt text on the
  post page's hero, where it is the content (F05-T12, unchanged).
- **The image:** a cover is `<Image>` at `CARD_WIDTHS` (those over the source dropped, `widthsFor`), `sizes`
  `CARD_SIZES`, quality `COVER_QUALITY`, WebP, `decoding="async"`; the default art (`src/assets/cover-default.svg`)
  is passed through as one file, as on the hero. Both fill a 16:9 box (`aspect-ratio: 16 / 9`, `object-fit:
  cover`, `object-position: right center`, the hero's): the cover is 16:9 already, so nothing is cut; the default
  art is 16:9 too.
- **Loading:** the first `CARD_EAGER` cards in page order `loading="eager"`, the others `loading="lazy"`; no card
  image takes `fetchpriority="high"` (the series hero's art does, decision 4).
- **Look** (the post page's vocabulary, F05-T11): the card is a glass panel as the figure card and the contents
  column (`--glass` with `--glass-hi`, `backdrop-filter`, the inset `--rule` line), 10px radius, the image inset 5px
  with a 6px radius (the figure card's); its text box 1rem × 1.125rem padding; the date `--muted` at .78rem,
  tabular figures; the title 600, 1.0625rem, line height 1.35, `--mint-hi`, `overflow-wrap: anywhere`,
  `text-wrap: balance`; the summary .875rem, line height 1.6, `--text`; the series line .78rem `--lilac`. The card
  is a flex column, so cards of one row stretch to one height and the series line sits at the bottom
  (`margin-top: auto`). Hover and focus: the card's outline line turns `--mint` (no movement, no zoom); keyboard
  focus on the title link draws the site's amber `:focus-visible` outline around the whole card
  (`.post-card:has(a:focus-visible)`, Baseline widely available; the link's own outline is then off). Without
  `backdrop-filter`, or under `prefers-reduced-transparency: reduce`: the opaque `--surface` with its
  `--surface-line` border, as the other glass. No transition under `prefers-reduced-motion: reduce`.
- **The grid:** `ol.post-cards`, no list style, `display: grid`, `grid-template-columns: repeat(auto-fill,
  minmax(min(100%, 18rem), 1fr))`, gap 1.5rem, inside `.content`'s 1120px cap: three columns at 1440 px, two on a
  tablet, one on a phone. `auto-fill`, not `auto-fit`, so a group of one card keeps a column's width instead of
  stretching across the page.
- **The ambient layer:** the index and the series pages take `bodyClass="post-page"`, so the glass blurs the same
  two glows as on a post page. The class keeps its name (it means "a page in the post design"; `Base.astro`'s
  comment says so).

### 3. The index

- **Its head:** a band across the window (`header.list-hero`, the post hero's `--band` background, padding and bottom
  line, its text at the gutter), holding the `h1` (`PathHeading`, `~/andre/blog`, as today) and the blurb
  (`p.lede`). It has no art (the mock's band, `img2html/blog-post/reference.png`) and no minimum height: the cards
  carry the images.
- **Its body** (D1-B, owner, 2026-12-24): "How it works" / "Como funciona"
  (`h2`), then each corpus item in `corpusList` order (unchanged): a series is `section.series-group` with an `h3`
  holding `a.series-name` (its name, linking to its series page, as today) and its cards (`h4` titles) in part
  order; consecutive posts outside a series share one `ol.post-cards` (`h3` titles). Then "Model rounds" / "Rodadas
  de modelos" (`h2`) and one `ol.post-cards` of the rounds, newest first. A heading with nothing under it is not
  written (as today). With neither posts nor rounds, the note "First post coming soon." and no grid.

### 4. The series page

- **Its hero:** `header.post-hero.list-hero`, the post hero's band and text box: the pill "Series" / "Série"
  (`.post-kind`, a new key `blog.seriesKind`), the series' name as `h1` (as today; the brain's series cards test it),
  and its description as `p.post-subtitle`: `seriesHead(locale, series).description`, the text F05-T16 wrote and the
  owner accepted for the page's meta description and JSON-LD, or `blog.seriesFallback` for a series without an
  entry. One text, so what the page shows is what search shows.
- **Its art** (D2-A, owner, 2026-12-24): the first part's cover as the hero's `.post-cover` layer
  (`data-cover="own"`), drawn as on a post page (from 64rem behind the text under the scrim, below 64rem a 16:9
  block above it), with `alt=""` (the `h1` names the page; the cover's alt text describes its own post),
  `loading="eager"` and `fetchpriority="high"`; when the first part has no cover, the default art
  (`data-cover="default"`), also `alt=""`.
- **Its body:** one `ol.post-cards`, the parts in `part` order (unchanged rule), `h2` titles.
- **Unchanged:** the page's `<title>`, description, structured data, social card (the default card, F05-T16) and
  footer.

### 5. Edge and partial cases

- **A post without a cover** (a new post before its cover arrives, the fixture rounds): its card shows the default
  art in the same 16:9 box, `data-cover="default"`, and the build passes (F05-T12's rule, unchanged).
- **A post without a subtitle:** no `.post-card-summary`; the card keeps its row's height (stretch), the series line
  at its bottom.
- **A post outside a series:** no series line.
- **A series of one part:** a group of one card on the index (a column's width, `auto-fill`), a series page with one
  card.
- **A series without a `blog.seriesHead` entry** (a new series in the corpus): the fallback description; the page
  builds (existing rule).
- **A long title or name:** wraps (`overflow-wrap: anywhere`), never a sideways scroll at 360 px.
- **No JavaScript:** nothing on these pages needs it.
- **A cover that fails to load:** its 16:9 box keeps its size (`aspect-ratio` on the box, `--ink-0` background), so
  the grid doesn't move.

### 6. A new post's cover (the rule stays F05-T12's)

Nothing new: a new post's cover follows F05-T12's workflow, recorded in zorzo-site's LLD ("Blog", "Covers") and in
[image-prompts.md](../12-post-covers-and-figures/image-prompts.md): the base scene plus one subject line for the post,
the owner generates the image in his own tool, drops it in `covers-inbox/`, `tools/import_cover.mjs` writes
`cover.webp`, and the alt text goes in the post's `figures.yaml`. Until then the post's hero and its cards show the
default art, and the build passes. No new check, warning or manifest.

### 7. Values (zorzo-site, `src/lib/figures.mjs`, named constants, recorded in its LLD "Blog", "Values")

- `CARD_WIDTHS` 480, 720, 960: a card is at most about 22.5rem (360 px) wide at 1440 px and about 350 px on a phone,
  so 720 covers scale 2 and 960 a wide card at scale 2 on a tablet.
- `CARD_SIZES` `"(min-width: 64rem) 22.5rem, (min-width: 40rem) 50vw, 100vw"`.
- `CARD_MAX_BYTES` 49,152 (48 KiB): the 20 covers re-encoded at 960 px, WebP quality 80, weigh at most 31.8 KB
  (measured while planning), so the limit leaves room for a busier cover.
- `CARD_EAGER` 3: one desktop row.

### 8. The implementer's decisions

The exact paddings and type sizes within the look above, the hover colour's transition time, the class names of
inner wrappers, and the test helpers' shape. Anything that changes a rule above is an escalation.

### 9. Owner's decisions on the plan (2026-12-24)

- **D1, the index's layout: B** (owner, 2026-12-24). The series stay groups, as the index lists them today: each
  series' name (a link to its page) over its cards in part order, the posts outside a series as cards between the
  groups, the rounds after (decision 3). It keeps the index's order rules and its tests' meaning, and a reader sees
  each series as a unit. Discarded: A, one grid of every post newest first, which would mix the parts of different
  series by date (many share 2026-12-10) and need a second link on each card.
- **D2, the series page's art: A** (owner, 2026-12-24). The first part's cover is a layer behind the series page's
  hero, as on a post page (decision 4), or the default art when that part has none. No new image or file; the same
  image shows again, smaller, in the first card. Discarded: B, no art (the mock's plain band), and C, an image of
  the series' own, four new images in a new `src/content/series/<slug>/figures.yaml`.

### 10. Decisions of other tasks this one changes

- F05-T12 ("The cover on the page"): "the blog index and the series pages show no cover" ends; the cards show them
  (the task asks for it).
- F05-T07 (the index lists a series as its name and its parts): the structure stays (D1-B) and only the markup
  changes.

## Files and interfaces

zorzo-site:

- `src/components/PostCard.astro` (new): props `{ href, title, date: { datetime, text }, summary?, series?: { name,
  part, of }, cover?: { image }, level: 2 | 3 | 4, eager: boolean, locale }`; writes the card (decision 2).
- `src/components/ListHero.astro` (new): props `{ pill?, lede?, cover?: { image } }`, the `h1` in its default slot;
  the band of the index and of a series page (`header.list-hero`, plus `post-hero` on a series page); a cover is
  drawn as `.post-cover[data-cover]` with `alt=""` and `priority`.
- `src/components/BlogIndex.astro`: the head band and the cards (decision 3); `bodyClass="post-page"`.
- `src/components/SeriesPage.astro`: the hero and the cards (decision 4); `bodyClass="post-page"`.
- `src/components/PostRow.astro`: removed (no caller left).
- `src/lib/blog.mjs`: `cardOf(locale, post)` → `{ href, title, date, summary?, series?, cover? }` for a corpus post or
  a round, from `figuresOf` (its `subtitle` and `cover`) and the post's data, so both pages build a card one way;
  `corpusList` and `seriesList` unchanged.
- `src/lib/figures.mjs`: `CARD_WIDTHS`, `CARD_SIZES`, `CARD_MAX_BYTES`, `CARD_EAGER`.
- `src/styles/styles.css`: `.list-hero`, `.post-cards`, `.post-card*`, `.series-group`, the cards in the glass rules
  and their fallbacks; `.post-list`, `.corpus-list`, `.series-parts` and their rules removed; `.content >
  :where(:not(...))` gains `.list-hero`.
- `src/layouts/Base.astro`: the `bodyClass` comment only.
- `src/i18n/en.json`, `pt.json`: `blog.seriesKind` ("Series" / "Série").
- Tests: `tests/e2e/blog-cards.spec.ts` (new); `tests/e2e/blog.spec.ts`, `tests/e2e/origins.spec.ts`,
  `tests/build/site.test.mjs` (below).
- `docs/lld.md` (below, "Documents updated").

## Existing tests that change

- `tests/build/site.test.mjs`: "a blog with no round says the first post is coming" (no `post-card` instead of no
  `post-list`); "a series is a page in each language, its parts in order" and "a new series gets its page" (the
  cards instead of `ol.series-parts`, plus the description); "the index and the series line link to the series
  page" (the group's `a.series-name`); "the index lists the corpus posts apart
  from the rounds" and "each index lists the corpus posts by its own language's updated date" (the same orders, read
  from the cards' and groups' links instead of `ol.corpus-list` / `ol.post-list`). The orders they assert don't
  change.
- `tests/e2e/blog.spec.ts`: the rounds' links are read from the cards (`.post-card-title a`) instead of
  `.post-list a`; the 360 px test adds the eight series pages.
- `tests/e2e/origins.spec.ts`: `PAGES` gains `/blog/series/how-this-was-built/` and its Portuguese page.

## Data change

None. No figures file, cover, corpus file or i18n text changes but the new `blog.seriesKind`.

## Documents updated

- zorzo-site `docs/lld.md`, section 7 "Blog" (committed in zorzo-site's plan PR, the task's zorzo-site branch, as its
  first commit):
  - "Output": the sentence "The index and the series pages show no cover" replaced by the cards (one per post, on
    the index and the series pages: cover or default art, decorative; title link; summary; date; series line).
  - "Index": the head band and the cards, the series as groups (D1-B); the order rules unchanged.
  - "Series pages": the hero (pill, name, description from `seriesHead`, the first part's cover as its art, D2-A)
    and the parts as cards.
  - "Values": `CARD_WIDTHS`, `CARD_SIZES`, `CARD_MAX_BYTES`, `CARD_EAGER`.
  - "Styles": `.list-hero`, `.post-cards`, `.post-card*`, `.series-group` instead of `.post-list`, `.corpus-list`,
    `.series-parts`; the cards on glass; the index and series pages take the ambient layer.
  - "Tests": `tests/e2e/blog-cards.spec.ts`.
- zorzo-api: none. Its LLD ("Corpus posts on the blog", "Covers and figures") says what a cover is; where the site
  shows it is zorzo-site's LLD.
