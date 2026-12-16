# Plan for F05-T12: A cover for every post, and more figures in the posts

Task: [task.md](task.md) · Spec: [spec.md](../../spec.md) · PRD: [prd.md](../../prd.md)

**Size: large** (a `plan.md`): it changes two repositories, the figures files' format and the blog's rules (both
LLDs), adds a dev dependency (rough.js) and a dev tool's seed in zorzo-api.

"The 20 posts" are the round post `2026-12-07-free-models-round-1` and the 19 corpus posts of kind `post` in
`domains/zorzo/src/domain_zorzo/corpus/`. "The 17 posts" are those that had no figure: all but
`dashboard-overview-activity`, `dashboard-overview-status` and `dashboard-trace-and-sources`. The page tests run on
the browser tests' build (`npm run build:test`: the checkout's corpus with the real figures folder, the fixture
rounds and the fixture post `notes-on-the-site`), at 1440 × 900 and 390 × 844 unless a size is named.

## Criteria

### AC1

**Mark:** Playwright test, plus a content test, plus the owner's visual check

**Scenario:**
- Given every post page the indexes link, in each language and at both sizes, when it loads, then the hero
  (`header.post-hero`) holds the cover art as an `<img>` (`.post-cover img`) whose alt text is non-empty and in the
  page's language, loaded (`complete`, `naturalWidth > 0`); the kind pill, the date line and the title (`h1`) are
  DOM text in the page's language; and, where the post's figures file has a subtitle, `.post-subtitle` holds that
  subtitle's text in the page's language.
- Given the fixture post `notes-on-the-site` (its fixture figures file gains a cover and a subtitle), when its pages
  load, then the hero shows its own cover (`data-cover="own"`) and its subtitle; given a fixture round with no
  figures file, then the hero shows the default art (`data-cover="default"`) with the default alt text
  (`blog.cover.defaultAlt`) and no `.post-subtitle`, and the page built.
- Given the repository's content (no build), when the content test reads the figures file of each of the 20 posts
  (`src/content/figures/<base>/figures.yaml`, the round's `src/content/rounds/<round>/figures.yaml`), then each has a
  `cover` with its image file present and alt text in both languages, and a `subtitle` in both languages.
- Given the site built from the branch (`npm run serve`, `ZORZO_API_DIR` at the zorzo-api branch), when the owner
  compares the 20 heroes side by side, then `visual-check.md` in this folder records his verdict per post (cover,
  subtitle in each language) next to two contact sheets (all 20 heroes at 1440 px in English; all 20 at 390 px in
  Portuguese) and `cover-reference.jpg`.

**Planned test:** Playwright, `tests/e2e/post-cover.spec.ts` (new), "every post opens with its cover and its text
over it", "a post without a cover shows the default art"; content, `tests/build/real-content.test.mjs` (new,
`node:test`, reads YAML only), "each of the 20 posts has its cover and subtitle". The visual check is the human
part.

### AC2

**Mark:** build test, plus a content test and a Playwright test

**Scenario:**
1. **Every post that had none has figures.** Given the repository's content, when the content test reads the figures
   files of the 17 posts, then each has at least one figure, and every figure of every post has alt text and a
   caption in both languages.
2. **The build still refuses a broken figure.** Given the fixture figures and one change per case, when `astro sync`
   runs, then it fails naming the figures file (and the figure's number where there is one) for: a missing caption;
   an empty alt or caption in one language; an image file that is missing or of another type; a per-language image
   with one language missing; an SVG figure with a `<script>`, a `<foreignObject>`, a `<style>` element, an `on…`
   attribute, an `href` or `url(` that isn't a fragment (`#…`) of its own, an `id` without the file's prefix, no
   `viewBox`, a `viewBox` wider than `DIAGRAM_MAX_WIDTH`, a `font-size` under `DIAGRAM_MIN_FONT`, an animation
   element that starts on its own (a `begin` other than `indefinite` or one of its own ids' `.begin`/`.end` with an
   offset) or ends after `MOTION_MAX_SECONDS`, or a file over `FIGURE_SVG_MAX_BYTES`; a cover with an empty alt, a
   missing image, a raster under 1344 × 756 or off 16:9 by more than 1 %, an SVG cover breaking the SVG rules or over
   `COVER_SVG_MAX_BYTES` (a cover, shown as an image, keeps the rules that guard the build: no script,
   `<foreignObject>`, `<style>`, `on…` attribute or outside reference; the id, size and motion rules are an inline
   figure's); a subtitle empty or over `SUBTITLE_MAX_CHARS` in a language; a figures file with none of
   `subtitle`, `cover` and `figures`; a round's figures file whose section is no `#` heading of its `post-<lang>.md`.
   And a corpus post or a round with no figures file builds (the fallback, never a failure).
3. **Each diagram is its spec.** Given every diagram spec in `tools/figures/`, when the drift test draws it in
   memory, then each output equals the committed SVG byte for byte, in both languages.
4. **The path of a question moves only when it should.** Given the fixture post's animated diagram (a fixture copy
   of the same generator's output), when the page loads with `prefers-reduced-motion: no-preference` and the figure
   is scrolled into view, then its animation starts once (the first SMIL element's `beginElement` ran: the dot's
   position changes), it ends within `MOTION_MAX_SECONDS`, and the "Play again" / "Reproduzir de novo" button shows
   and starts it again; with `reduce`, or with JavaScript off, then nothing moves and the button stays hidden, and
   the figure shows the whole diagram lit (its rest state).

**Planned test:** content, `tests/build/real-content.test.mjs`, "the 17 posts have figures, each with alt text and a
caption"; build, `tests/build/content.test.mjs`, "a post's figures" (one case per refusal above, extended) and "a
post with no figures file builds"; `tests/build/site.test.mjs`, "a round post's figure closes its section in each
language" and "an SVG figure is inlined with its alt text as its label"; unit, `tests/build/diagrams.test.mjs` (new),
"each committed diagram is its spec drawn"; Playwright, `tests/e2e/figures.spec.ts` (new), "the path of a question
plays once in view, and stays still under reduced motion or without JavaScript".

### AC3

**Mark:** Playwright test, plus a build test

**Scenario:**
- Given every post page the indexes link, in each language, at 1440 × 900 and at 390 × 844 with device scale 2, when
  the page loads and is then scrolled to its end, then every image request of the hero and the figures is to the
  page's origin under `/_astro/`, a WebP, or an SVG for the default art and for a cover under the SVG medium; each
  response body is at most `COVER_MAX_BYTES` (a raster cover), `COVER_SVG_MAX_BYTES` (an SVG cover or the default
  art) or `FIGURE_MAX_BYTES` (a raster figure); each raster `<img>`'s chosen file (`currentSrc`) is at most twice as
  wide as its drawn width times the device scale, or is the smallest file its `srcset` offers.
- Given the same pages, then the cover `<img>` has `loading="eager"` and `fetchpriority="high"`, every raster figure
  has `loading="lazy"`, and at 1440 × 900 no raster figure below the fold was requested before the scroll.
- Given the fixture post built with its cover (build test), when its page's head is read, then `og:image` is an
  absolute `https://zorzo.dev.br/_astro/…jpg` URL of a 1200 × 630 JPEG of at most `OG_IMAGE_MAX_BYTES` in `dist`,
  with `og:image:width`, `og:image:height`, `og:image:type` and `og:image:alt` (the cover's alt in the page's
  language); a page without its own cover has no `og:image`.

**Planned test:** Playwright, `tests/e2e/figures.spec.ts`, "covers and figures load from the site, compressed, at the
size shown" and "figures below the fold load lazily"; build, `tests/build/site.test.mjs`, "a post's cover is its
og:image".

## Contract

The contract doesn't change: no route, stream event or table is created, changed or removed. What changes is the
format of a post's figures file in zorzo-site (a content format, owned by zorzo-site's LLD, "Blog", "Figures", with
the code) and a post page's head (`og:image`, ruled in "Decisions"). The zorzo-api dev seed (`tools/browser-check/`)
writes rows of existing tables only, locally.

## Contract verification

Nothing to verify: no contract item. The figures file's rules are proved by AC2 (refusals) and AC1 (cover,
subtitle); the `og:image` head by AC3.

## Decisions

### The covers' medium (the owner's verdict at the plan's approval)

The owner compares, at approval, `cover-reference.jpg` (generated art) with the SVG prototype
`cover-prototype-reading-the-dashboard.svg` and its render `.png` (this folder; drawn by a script for this plan: the
room's gradient, the two glows, three ribbons of strands over a filled band, a stylized dashboard of shapes only, the
left third dark), and writes `generated` or `SVG` in `image-prompts.md`, "Owner's verdict on the medium". One medium
for all 20 covers, so the blog reads as one series. The rest of this plan is closed for either answer:

- **`generated` chosen.** André generates the 20 covers from `image-prompts.md` in his own tool (no image API is
  called by anyone) and drops each as `<base>.<png|jpg|jpeg|webp>` in the zorzo-site worktree's `covers-inbox/`
  (git-ignored, `.gitignore` gains `/covers-inbox/`). The implementer imports each with `tools/import_cover.mjs`
  (new): crops to 16:9 around the centre, resizes down to at most 1920 × 1080 and never up (refusing a source under 1344 × 756, the size the owner's free image tool gives; owner, 2026-12-15), and writes
  `cover.webp` at quality 90 into the post's folder (corpus: `src/content/figures/<base>/`; round:
  `src/content/rounds/<round>/`), lowering the quality in steps of 5 until the file is at most 600 KB, so the
  repository keeps one modest source per post. He reviews each import in the page, and the owner's verdict per image
  goes in `image-prompts.md`'s table (`accepted`, or `regenerate` with the change, the prompt adjusted there). The
  task's PR opens only when all 20 are `accepted` (AC1's content test fails otherwise).
- **`SVG` chosen.** The implementer draws the 20 covers with `tools/draw_covers.mjs` (new): the prototype's base
  (room, glows, ribbons, monitor, left shade) shared, and one screen per post composed of the same shape vocabulary
  (panels, bars, lines, nodes, gauges; never a glyph or a digit), following the subjects of `image-prompts.md`. Each
  is `cover.svg` in the post's folder, at most `COVER_SVG_MAX_BYTES`, under the SVG figure rules (no script, no
  external reference). The page shows it as an `<img>` (Astro passes an SVG through); its `og:image` is rasterized
  by the build (below), which needs `image.dangerouslyProcessSVG: true` in `astro.config.mjs`: accepted, since only
  the repository's own SVGs reach the image service and the sync refuses an SVG with a script or an outside
  reference before the build reads it. The owner's verdict per cover goes in the same table.
- **Either way,** the covers arrive while the rest is built: the code, the default art, the subtitles and the figures
  don't wait for them, and a post without its cover yet builds with the default art (below). The owner's steps are
  only these: the medium's verdict at approval; under `generated`, the images and the verdict on each; the visual
  check of AC1; the merges by risk tier.

### How a post names its cover, and its fallback

- **A field beside the figures, not a fixed file name** (task, "Decisions owned"): the post's figures file gains two
  optional top-level keys, so one file holds everything zorzo-site adds to a post:

  ```
  subtitle: {en: "…", pt: "…"}
  cover:
    image: ./cover.webp            # PNG, JPEG, WebP or SVG, beside the file
    alt: {en: "…", pt: "…"}
  figures: […]                     # as today, now optional
  ```

  A field because the cover needs its alt text in two languages anyway, and a fixed name would add a second rule
  for where its text lives. The tools write `cover.webp` / `cover.svg` by convention; the field is the authority.
- **Round posts get the same file in their round folder**, `src/content/rounds/<round>/figures.yaml`, with its images
  beside it (task: "the round post's folder"): the round folder already holds all of a round's content, and a round's
  name can't be a corpus post's base, so the two kinds never collide. A second collection (`roundFigures`) globs it
  with the same schema; its sections are checked against the round's `post-<lang>.md` headings.
- **No cover yet:** the hero shows `src/assets/cover-default.svg`, the prototype's base without a screen (room,
  glows, ribbons; drawn in this task, whatever the medium), with the alt text `blog.cover.defaultAlt` ("Mint and
  lilac ribbons of light over a dark background" / "Fitas de luz verde-menta e lilás sobre um fundo escuro"), and
  no `og:image`. No subtitle: no `.post-subtitle` line. No figures file at all: no cover, no subtitle, no figure, and
  the build passes. A new post therefore never fails the build for lack of a cover; a cover that is present and
  broken fails it, like a figure (AC2).
- **The subtitle** is one sentence per language, at most `SUBTITLE_MAX_CHARS` (160) characters, kept with the cover
  in zorzo-site: it is not corpus text, so it changes no chunk and no corpus version. The implementer drafts the 20
  pairs from each post's opening; the owner approves them in AC1's visual check. F05-T16 may reuse it as its
  summary or description; that is its decision.

### The cover on the page

- **Wide (from 64rem):** the hero band keeps its padding and grid (F05-T11) and gains a `.post-cover` layer behind
  `.post-hero-text`: the image `object-fit: cover`, `object-position: right center`, filling the band, under a scrim
  from the left (`--band` at 0.92 alpha at 0, 0.75 at 35 %, transparent at 60 %), so every text pair keeps 4.5:1 over
  the art's dark left third. With a cover, the band is at least `clamp(24rem, 30vw, 34rem)` tall and the hero's text
  box at most 36rem wide (the art's left third at 1440 px), so the title never runs over the screen. The kind pill
  keeps its glass over the art (F05-T11's lighter blur).
- **Narrow (below 64rem):** the cover is a 16:9 block at the top of the hero, full width, the text below it on the
  band, as today: text over art on a phone would cover the screen the art is about.
- **The subtitle** (`p.post-subtitle`) sits right after the title: 1.0625rem, line height 1.6, `--text`, at most
  34rem, no glass.
- **Text stays text:** the pill, the title and the subtitle are HTML in the page's language, selectable and
  translated; the image holds no text (the prompts and the SVG covers forbid any glyph).
- **Not on the index:** the blog index and the series pages show no cover (task: "every blog post opens with a
  cover").

### Social preview (`og:image`)

- **Yes, the cover is the post's `og:image`** (task, "Decisions owned"), at **1200 × 630**, the size Open Graph
  consumers (LinkedIn, WhatsApp, X, Slack) crop to without letterboxing: made by `getImage` from the cover
  (`width: 1200, height: 630, fit: "cover", position: "center"`, format JPEG, quality 80; an SVG cover rasterized,
  above), at most `OG_IMAGE_MAX_BYTES` (300 KB, under WhatsApp's practical limit for a preview). JPEG because every
  consumer reads it, which isn't true of WebP. The head gains `og:image` (absolute, on `Astro.site`),
  `og:image:width`, `og:image:height`, `og:image:type` and `og:image:alt` (the cover's alt in the page's language),
  through a new optional `ogImage` prop of `Base.astro`.
- **A page with no cover of its own gets no `og:image` from this task**; the default image and the Twitter card are
  F05-T16's (its task, "Decisions owned").

### Formats, sizes, weight and loading

- **WebP for every raster** (covers and figures), through `astro:assets` `<Image>` with `widths` and `sizes`, never
  the source file: WebP is read by every browser of the Baseline target and keeps each file under its limit. Not
  AVIF: about a third smaller, but its encoder is several times slower, and the browser tests' build encodes every
  real cover and figure in each of CI's four shards.
- **Covers:** `widths={[640, 960, 1280, 1344, 1920]}` (those over the source dropped, so a 1344 × 756 source still serves its full width), `sizes="100vw"`, quality 80,
  `priority` (so `loading="eager"` and `fetchpriority="high"`): the hero is above the fold. Each
  delivered file at most `COVER_MAX_BYTES` (250 KB). An SVG cover: one file, at most `COVER_SVG_MAX_BYTES` (80 KB;
  the prototype is about 34 KB).
- **Raster figures:** `widths={[480, 720, 960, 1440]}` (capped at the source), `sizes="(min-width: 30rem) 30rem,
  100vw"`, quality 85 (text in captures stays crisp), `loading="lazy"`, `decoding="async"`; each delivered file at most
  `FIGURE_MAX_BYTES` (150 KB).
- **SVG figures are inlined** in the page, not `<img>`: inline, their labels are real text in the site's own font
  (an SVG loaded as an image can't load a web font), the page's stylesheet colours them, `prefers-reduced-motion`
  and the page's script reach the animation, and they cost no request (so no lazy loading). Each file at most
  `FIGURE_SVG_MAX_BYTES` (40 KB; Pages compresses the HTML). The figure gets `role="img"` and `aria-label` from its
  alt text, so a screen reader reads the alt once and not each label.
- **Display size ("small or large"):** every figure, raster or SVG, is drawn at most **30rem** (480 px) wide,
  centred in the article column, and at the column's width below that. Captures are phone-layout crops of at most
  360 CSS px (F02-T38's rule, kept) and diagrams are drawn 400 units wide, so at 30rem their text shows at about
  1.2–1.3× its drawn size, close to the body's 16 px, instead of being blown up to 44rem; and at 360 px it never
  shrinks below about 11 px. The three existing figures shrink on a wide screen by this rule (the trace crops from
  about 1,300 to about 900 CSS px tall); the owner sees them in AC1's visual check.
- **Values** (zorzo-site, `src/lib/figures.mjs`, named constants, recorded in its LLD "Blog"): `COVER_MAX_BYTES`
  256,000; `FIGURE_MAX_BYTES` 153,600; `OG_IMAGE_MAX_BYTES` 307,200; `COVER_SVG_MAX_BYTES` 81,920;
  `FIGURE_SVG_MAX_BYTES` 40,960; `SUBTITLE_MAX_CHARS` 160; `DIAGRAM_MAX_WIDTH` 400; `DIAGRAM_MIN_FONT` 14;
  `MOTION_MAX_SECONDS` 5. A build whose output breaks a byte limit isn't refused by the sync (the sizes exist only
  after encoding); AC3's browser test fails it.

### Figures: kinds, and how each is made

- **Kinds** (task, "Decisions owned"; zorzo-api LLD "Corpus posts on the blog", "Covers and figures", written in this
  plan commit): a **capture** of a real page, a **diagram** drawn as SVG (every flow is one, hand-drawn, with real
  text labels in each language), and one **animation** (the path of a question). No **chart of real data** is drawn
  by hand: every number the posts discuss is either deliberately absent from the text (the eval set's counts, live
  figures that age) or already in a table built from the results files (the round post), and a drawn chart would
  type numbers by hand, which the round posts' rule forbids; the dashboard's own charts enter as captures. No
  generated art in the body: generated art never stands for a screen, a flow or a number.
- **Per language:** a figure's `image` is one file for both languages or `{en: …, pt: …}`, one per language. Every
  diagram has two files (its labels), and every new capture two (the dashboard and the site have both languages).
  The four existing captures are retaken per language in the same capture run (F04-T12's kept nit "per-language
  images"), so a Portuguese page shows only Portuguese pages.
- **Diagrams: rough.js at authoring time, committed as SVG.** `tools/draw_figures.mjs` (new) reads the specs in
  `tools/figures/<base>/<name>.mjs` (boxes with positions and labels `{en, pt}`, arrows, groups, tones; one spec may
  serve two posts) and writes `<name>-en.svg` / `<name>-pt.svg` into the post's figures folder (or round folder).
  Each stroke is rough.js's `generator().toPaths()` (no DOM), coordinates rounded to one decimal, its seed derived
  from the file name, so a redraw is byte-identical (checked in the installed 4.6.6: equal output for a nonzero seed,
  random for seed 0). Labels are `<text>` in JetBrains Mono, wrapped by the generator from the font's fixed advance
  (0.6 em) and refused at generation when a line overflows its box, so the longer Portuguese labels are caught
  before review. The look, to the cover's polish (task): a dark gradient panel (`--ink-0` to `--band`), rough strokes
  in `--mint` and `--lilac` (amber for the one thing to notice), boxes filled `--surface` with a soft glow (an
  `feGaussianBlur` copy) on the accented ones, arrows as rough curves with heads; colours as classes the site's
  stylesheet sets (`.dg-*`), ids prefixed `<base>-<name>-` so two inline SVGs never share one. The drift test (AC2)
  redraws every spec.
- **Library verdict** (AGENTS.md, "Dependencies"; the plan-task rule "library before own code"):
  - rough.js 4.6.6 (MIT, 2023-11-20, the stroke library Excalidraw itself draws with; dependencies
    `path-data-parser`, `points-on-curve`, `points-on-path`, `hachure-fill`, all MIT, same author): **taken**, as a
    devDependency only, at authoring time. It gives the hand-drawn stroke; what stays ours is the layout (positions
    in the spec), the label wrapping and the SVG assembly. Stale releases don't matter for a deterministic dev-time
    tool with no runtime exposure.
  - Mermaid's `look: handDrawn` (rough.js inside, automatic layout): rejected; it renders only in a browser
    (mermaid-cli drives a headless Chromium), writes labels as `<foreignObject>` HTML by default, ships its own
    styles and ids, and its generic look can't take the glow and gradients the task asks for.
  - Drawing in Excalidraw and exporting: rejected; a manual export per language, the Excalifont embedded in each
    file (tens of KB), and no spec to redraw from when a label changes.
  - Our own jitter on paths: rejected; it is what rough.js already does well.
  - rough.js in the browser at run time: rejected; a script on every figure, nothing without JavaScript.
- **The animation:** `path-of-a-question` (how-the-site-works, "The path of a question"), six boxes in a column
  (question, gate, agent, search, model, cited answer; each with a small sub-label, such as "guard · route · cache"),
  a dot travelling the arrows and each box lighting in its turn (owner, 2026-12-14). It is SVG SMIL (`<animate>`,
  `<animateMotion>`, `<set>`), Baseline Widely available, every element starting from the first one, whose `begin`
  is `indefinite`: nothing moves until a script starts it. `src/scripts/figure-motion.js` (new, bundled only on a
  page with such a figure): when `prefers-reduced-motion` isn't `reduce`, an `IntersectionObserver` (half the figure
  in view) calls `beginElement()` once, and shows the figure's "Play again" / "Reproduzir de novo" button
  (`blog.figure.replay`), which plays it again. One pass lasts at most `MOTION_MAX_SECONDS` (5 s), under WCAG
  2.2.2's limit for motion that starts by itself, and ends on its rest state (`fill="freeze"`): the whole diagram lit,
  the same picture as the still. Without JavaScript, or with reduced motion, the SVG is that still and the button
  stays hidden. It is the only script a post page adds (F05-T11 had none but the language switch).
- **Captures: real local pages, F02-T38's way.**
  - **Dashboard** (zorzo-api): `tools/browser-check/figures.mjs` gains the new crops and a language argument
    (`--lang en|pt`, each figure written `<name>-<lang>.png`), against a local dashboard on a database seeded by
    `tools/browser-check/seed.py`. The evals and defenses pages need rows the seed doesn't write today, so it gains a
    `--evals` flag: two pre-release runs (an older failed one and the live version's passing one, linked), one
    nightly run, their per-case results over the eval set's datasets in both languages, the failed-to-measure list,
    and `defense_events` rows over the last 30 days on L0, L1, L2 and L5. The browser check runs the seed without
    the flag, so its oracle (`check.mjs`) doesn't move; the capture run uses it. Phone layout (390 px viewport, 3×,
    crops of at most 360 CSS px), `reducedMotion: "reduce"`, palette reduced with Pillow's `quantize(256)` except the
    WebGL chart (`time-per-step`), kept in full colour; caption "Example data from a local test database, not the live
    site." / "Dados de exemplo de um banco de teste local, não do site no ar."
  - **Site** (zorzo-site): `tools/capture_figures.mjs` (new, Playwright, already a devDependency): `home-page` and
    `brain` from `npm run serve` with `data/` copied from a local ingest of the real corpus (the AGENTS.md row "Use
    the API's published data"), WebGL drawn by headless Chromium as `tools/make_poster.py` does; `answer-panel` from
    the browser tests' build with `/api/v1/ask` answered by `tests/fixtures/streams/answer.sse` and `/data/` by
    `tests/fixtures/data/`, as the Playwright tests do (the recorded stream's ids belong to that corpus). Same phone
    crops; caption "The site built locally, …; not the live site." / "O site construído localmente, …; não o site no
    ar." with what the data is.
  - Each capture run, its commits and its commands are recorded in `capture.md` in this folder, as F02-T38's.
- **Alt text and captions, both languages:** the alt text says what a reader would otherwise miss (what the
  picture shows, in a sentence or two, the labels of a diagram in reading order); the caption, now required, names
  the figure in one line and, for a capture, where its data came from. The implementer drafts them; the owner reads
  them in AC1's visual check.
- **Where a figure sits:** at the end of the section it names, after the section's last block (F02-T38, F05-T14's
  note). A post's Portuguese section is the heading at the same position in its `-pt` file (F05-T14's pair rule).

### The figure survey (owner's approval of this list = approval to draw it)

D = diagram (hand-drawn SVG, per language), A = animated diagram, C = capture (per language). A section not listed
has no figure, for the reason given under each post.

**1. `how-the-site-works`** (none today): 6

| Section | Figure | Kind | Why |
| --- | --- | --- | --- |
| What the site is | `home-page` | C | The section describes the page (the brain, its points of light, the question box): the page itself says it at once. |
| Stack and hosting | `hosting` | D | Where each part runs (Pages and the edge, the Tunnel, the VPS's compose, the model providers, R2, LangSmith) is a map; the prose spreads it over three paragraphs. |
| The path of a question | `path-of-a-question` | A | The owner's animation (task): question, gate, agent, search, model, cited answer. |
| Claims and the judge | `claim-verdicts` | D | A branching outcome: each claim's three verdicts, the removal, the one repair, the abstention. |
| Defenses and cost | `defense-layers` | D | Seven layers in the order a question meets them; the prose names them in one sentence. |
| When things fail | `degraded-modes` | D | A ladder of fallbacks: next model, circuit breaker, search-only mode, static page offline. |

No figure: "How the code is written" (the "How this was built" series draws that workflow), "The answer cache" (one
rule), "Who answers the questions" (the providers are in `hosting`), "What is stored and for how long" (its table is
the figure).

**2. `how-this-was-built-idea-to-spec`**: 2

| Section | Figure | Kind | Why |
| --- | --- | --- | --- |
| The path in one view | `path-in-one-view` | D | The section is the series' map: documents, then per feature, then per task, with where parts 1, 2 and 3 start. |
| The project documents | `project-documents` | D | Six documents and their "points to" relations: one owner per fact is a graph. |

No figure: the five skill sections (each a procedure already written as a list; a box per bullet would repeat it).

**3. `how-this-was-built-tasks-and-plans`**: 3

| Section | Figure | Kind | Why |
| --- | --- | --- | --- |
| Tasks: to-tasks | `tracer-bullet` | D | A tracer bullet is a picture: one vertical slice through the layers (schema, API, interface, tests). |
| A wave in parallel | `waves` | D | Blockers grouping tasks into waves, each task in its own worktree, a shared decision moved earlier. |
| Status | `task-status` | D | A state diagram: to do, in progress (plan commit), done (pull request), cancelled. |

No figure: "The plan: plan-task" (a list of checks), "The plan commit" (its states are in `task-status`), "The task
folder" (a list of what it holds).

**4. `how-this-was-built-code-to-merge`**: 2

| Section | Figure | Kind | Why |
| --- | --- | --- | --- |
| Test first: tdd | `vertical-slices` | D | One slice at a time against horizontal slicing is a contrast best seen side by side. |
| The review loop | `review-loop` | D | A loop with an exit: simplify, code-review, security review when needed, fix and back, nits aside, clean round to push. |

No figure: "Building: the implement skill" (an ordered list), "What a finding becomes" (in `review-loop`), "The pull
request", "Merge by risk tier" (a three-item list), "Secrets, costs and dependencies".

**5. `understanding-the-code-request`**: 4

| Section | Figure | Kind | Why |
| --- | --- | --- | --- |
| Two repositories, one workspace | `workspace` | D | The import rules (core, apps, domain, dashboard; who may import whom) are a dependency graph. |
| The agent graph | `agent-graph` | D | Ten steps, three optional ones and four exits: the graph itself. |
| Retrieval | `hybrid-search` | D | Two rankings fused, then a rerank chain of three levels. |
| The model gateway | `gateway-chain` | D | The chain walk: free entries, cooling ones skipped, the paid entry within the budget, search-only when exhausted. |

No figure: "The API app" (one route and its stream; the run is in `agent-graph`), "Verification and the answer
cache" (`claim-verdicts` in post 1 draws the verdicts), "Gate and guard" (lists).

**6. `understanding-the-code-backend`**: 2

| Section | Figure | Kind | Why |
| --- | --- | --- | --- |
| Tools | `tool-loop` | D | A loop with a cap: the model picks calls, the registry checks them, passages join, at most three calls. |
| Ingest | `ingest-pipeline` | D | A pipeline: folder, gate, split, embed, candidate, activation, publish. |

No figure: "Evals" and "The dashboard" (their series draw and show them), "The domain package", "Configuration,
contracts and infrastructure", "Tests" (lists of folders).

**7. `understanding-the-code-site`**: 4

| Section | Figure | Kind | Why |
| --- | --- | --- | --- |
| A static build | `static-build` | D | Two sources (zorzo-api's domain folder, zorzo-site's code) into one build, per language, to Pages, and the deploy hook that starts it. |
| The brain | `brain` | C | The section describes the brain's surface and its lit points; the real one shows it. |
| The interface | `answer-panel` | C | The answer panel with verified claims and citations, as a visitor sees it. |
| The edge | `edge-routes` | D | Which paths run code and which are static files: a routing picture. |

No figure: "Content from the corpus, and the blog" (its two sources are in `static-build`), "Boot and data" (a short
sequence), "Tools and tests" (lists).

**8. `reading-the-dashboard`**: 2

| Section | Figure | Kind | Why |
| --- | --- | --- | --- |
| The pages | `dashboard-pages` | C | The overview's top with its tabs: the five pages as the reader will meet them. |
| Where the data comes from | `dashboard-data` | D | Who writes each table and which page reads it. |

No figure: "What every page does" (rules), "The evals page" (part 6 of the evals series shows it).

**9. `dashboard-overview-activity`** (has `overview-activity`, retaken per language): +1

| Section | Figure | Kind | Why |
| --- | --- | --- | --- |
| Time per step × day | `time-per-step` | C | The section explains a 3D chart (turning, tapping bars): a picture of it does what words can't. |

No figure: "The window", "The headline figures" (in `overview-activity`), "Topics", "Most cited sources", "Recent
questions" (lists the text describes in full).

**10. `dashboard-overview-status`** (has `overview-status`, retaken per language): +1

| Section | Figure | Kind | Why |
| --- | --- | --- | --- |
| Daily spending | `daily-spending` | C | Fourteen columns against the cap's line: the chart the section explains. |

No figure: "Status now", "Active chain" (in `overview-status`), "Uptime" (one line), "Average cost per answer" (one
figure).

**11. `dashboard-trace-and-sources`** (has `trace-header-claims` and `trace-timeline`, retaken per language): +1

| Section | Figure | Kind | Why |
| --- | --- | --- | --- |
| Sources found | `sources-found` | C | The numbered sources with their two scores, which the section teaches to read. |

No figure: "Reaching a trace", "The header" (in `trace-header-claims`), "The sources page" (a list of titles).

**12. `dashboard-defenses`** (none today): 2

| Section | Figure | Kind | Why |
| --- | --- | --- | --- |
| Blocks per layer | `blocks-per-layer` | C | The layers' table with its two counts, the core of the page. |
| Attack examples | `attack-examples` | C | The cases grouped by layer with their marks, which the section defines one by one. |

No figure: "The run", "False blocks", "No run yet" (short rules).

**13. `evals-the-eval-set`**: 2

| Section | Figure | Kind | Why |
| --- | --- | --- | --- |
| The datasets | `datasets` | D | Nine datasets grouped by what the agent should do (answer, abstain or decline, resist, use tools, recover, stay off public pages). |
| How a case runs | `case-run` | D | The live path against the eval path: what is the same, what is left out (gate, cache), where the trace goes. |

No figure: "Why the site is evaluated", "The eval set" (a case's fields), "The eval set's version".

**14. `evals-layers-and-metrics`**: 1

| Section | Figure | Kind | Why |
| --- | --- | --- | --- |
| Three layers | `three-layers` | D | The three layers over the question's path, and the reading rule (generation drops, retrieval holds: the model). |

No figure: the metric sections (lists of definitions; part 6's capture shows them on the page).

**15. `evals-the-eval-judge`**: 2

| Section | Figure | Kind | Why |
| --- | --- | --- | --- |
| Two models that judge | `two-judges` | D | Two judges on two paths: the answer's judge inside the agent, the eval judge only in eval runs. |
| One change at a time | `one-change` | D | A two-by-two of what changed (judge, models) and what activation decides. |

No figure: "Its four judgments" (a list), "One pinned model", "Can the eval judge be trusted?", "When the eval judge
fails".

**16. `evals-the-activation-gate`**: 1

| Section | Figure | Kind | Why |
| --- | --- | --- | --- |
| Activation | `activation-gate` | D | The flow the owner named (task): candidate, the pre-release run's conditions, activation in one transaction, publish; any other run refused. |

No figure: "The corpus", "The ingest" (its gate is the flow's first box), "After activation", "Changes outside the
corpus".

**17. `evals-pre-release-and-nightly-runs`**: 2

| Section | Figure | Kind | Why |
| --- | --- | --- | --- |
| The nightly run | `two-runs` | D | The two runs side by side: what each asks, on which version, what each decides. |
| The alert | `alert-states` | D | A state diagram: opened by a miss or a leak, closed by a pass, untouched by an unmeasured-only run. |

No figure: "A pre-release run", "Pass" (rules), "Why the two can differ", "Spend".

**18. `evals-reading-the-evals-page`**: 2

| Section | Figure | Kind | Why |
| --- | --- | --- | --- |
| The current run | `current-run` | C | The run's header and its metrics by layer and language, as the section reads them. |
| The trend | `trend` | C | A trend chart with its two lines and target, which the section teaches to read. |

No figure: "The metrics" (in `current-run`), "A case that failed to measure", "Live results", "Failures and flipped
results", "Datasets and LangSmith", "Before the first run".

**19. `evals-model-rounds`**: 1

| Section | Figure | Kind | Why |
| --- | --- | --- | --- |
| How a round runs | `round-run` | D | Probe, then a run alone in its step, the other steps on the production chain, then a results file. |

No figure: "Why the order is measured", "What a round doesn't do", "The results", "The round posts".

**20. `2026-12-07-free-models-round-1`** (round post, none today): 2

| Section | Figure | Kind | Why |
| --- | --- | --- | --- |
| What I measured | `round-run` | D | The same method as post 19, drawn from the same spec. |
| The chosen order | `chosen-order` | D | Three chains of model names in order, tinted by provider, each ending in the paid model: the round's outcome and its provider-spread rule at a glance. Names only, no number. |

No figure: "What the numbers say" (the measurements' tables carry every number; a drawing would type them by hand),
"The paid model at the end", "Caveats".

**Count:** 43 new figures over the 20 posts: 31 diagrams, 1 animated diagram, 11 captures (8 of the dashboard, 3 of
the site); plus the 4 existing captures retaken per language. Every one of the 17 posts gets at least one.

### Build checks (the content sync, naming the file)

The refusals of AC2 step 2, in `src/content.config.ts` (the `figures` and new `roundFigures` collections, the
schema of "How a post names its cover"); the SVG rules in `src/lib/figures.mjs` (`svgFindings(text, file, {
prefix, cover })`, a small tag-and-attribute scan, enough for files the repository's own tool writes and its review
reads: no XML parser dependency). The weight of each encoded file is AC3's (browser test), the drift AC2 step 3's.

### Existing behaviour that stays

- A figure's `section` and its refusal when the section is no heading (F02-T38); its card (`.figure-card`, glass,
  F05-T11); its place after the section's last block.
- No corpus file changes: no figure, cover or subtitle is corpus text, so no corpus version and no eval run follow
  from this task.

### The implementer's decisions

- The layout of each diagram (positions, wording of each label within the post's own terms, in both languages) and
  each capture's exact crop, within the survey and the rules above.
- The alt texts, captions and subtitles' wording (the owner reads them in AC1).
- Pixel-level hero values within ±4 px, and the scrim's stops, as long as every text pair keeps 4.5:1 (checked in
  the visual check's screenshots).
- The seed's example values for the evals and defenses pages, as long as the pages show every state their posts
  describe (a passed and a failed run, a failed-to-measure case, each attack mark).

### Order of the work, and the pull requests

1. zorzo-site: the schema and checks, the hero with the default art, the subtitle, `og:image`, the inline SVG figures
   and the motion script, the tests (AC1–AC3 on fixtures). 2. The diagram generator and the 32 diagram figures (30 specs; `round-run` serves two posts). 3. zorzo-api:
   the seed flag and the capture script; the captures (one heavy run at a time). 4. The covers as they arrive. 5. The
   real-content tests green, the visual check, the review loop, the full verification.

Two pull requests: zorzo-site (code, figures, covers, its LLD; medium tier, `astro.config.mjs` included) and
zorzo-api (this plan's commit, the seed and capture tool, the records `image-prompts.md` with its verdicts,
`visual-check.md`, `capture.md`, `review-nits.md`; medium tier). zorzo-site merges first: it needs nothing new from
zorzo-api `main`, since every section it names already exists.

## Files and interfaces

zorzo-site:

- `src/content.config.ts`: the figures schema (`subtitle?`, `cover?`, `figures?` with at least one; `image` a path or
  `{en, pt}`, an SVG kept as its resolved path for the page to read and inline, a raster through `image()`; `caption`
  required); the `roundFigures` collection over `src/content/rounds/*/figures.yaml`; the cover
  and SVG refusals; a round post's `sections` (its `#` headings) as a corpus post has.
- `src/lib/figures.mjs` (new): the values of "Formats, sizes, weight and loading"; `svgFindings(text, file, { prefix,
  cover })` → `string[]`; `inlineSvg(text, { alt })` → the SVG with `role="img"` and `aria-label`.
- `src/lib/blog.mjs`: `figuresOf(slug)` → `{ subtitle?, cover?, figures }` for a corpus post or a round (the round's
  collection when the slug is a round).
- `src/components/PostHero.astro`: props gain `cover?: { image, alt }` (`alt` in the page's language) and `subtitle?`;
  writes `.post-cover` (own or default, `data-cover`) and `p.post-subtitle`.
- `src/components/PostFigure.astro` (new): one figure in its card (`<Image>` with the widths of a raster, or the
  inlined SVG; the replay button for a moving one) and its `figcaption`.
- `src/components/PostProse.astro` (new): the prose split before each `<h2>` with each section's figures after it,
  moved out of `CorpusPost.astro` so `BlogPost.astro` (rounds) uses it too.
- `src/components/CorpusPost.astro`, `src/components/BlogPost.astro`: the hero's cover and subtitle, `PostProse`, the
  `ogImage` for `BlogShell`.
- `src/components/BlogShell.astro`, `src/layouts/Base.astro`: optional `ogImage: { url, width, height, alt }` →
  the four `og:image*` metas.
- `src/scripts/figure-motion.js` (new): starts each moving figure once in view, unless reduced motion; the replay
  button.
- `src/assets/cover-default.svg` (new). `src/styles/styles.css`: `.post-cover`, `.post-subtitle`, the hero with a
  cover, the figure's 30rem width, `.dg-*` diagram classes, `.figure-replay`.
- `src/i18n/en.json`, `pt.json`: `blog.cover.defaultAlt`, `blog.figure.replay`.
- `src/content/figures/<base>/` for the 19 posts and `src/content/rounds/2026-12-07-free-models-round-1/`: the figures
  files, the covers, the diagrams and the captures.
- `tools/draw_figures.mjs` and `tools/figures/<base>/<name>.mjs` (new); `tools/capture_figures.mjs` (new);
  `tools/import_cover.mjs` (new, `generated` medium) or `tools/draw_covers.mjs` (new, `SVG` medium); `astro.config.mjs`
  (`image.dangerouslyProcessSVG`, `SVG` medium only).
- `package.json` / `package-lock.json`: `roughjs` 4.6.6 (devDependency, exact pin). `.gitignore`: `/covers-inbox/`.
- Tests: `tests/build/real-content.test.mjs`, `tests/build/diagrams.test.mjs`, `tests/e2e/post-cover.spec.ts`,
  `tests/e2e/figures.spec.ts` (new); `tests/build/content.test.mjs`, `tests/build/site.test.mjs`,
  `tests/e2e/blog-post.spec.ts`, `tests/fixtures/figures/notes-on-the-site/` (a cover, a subtitle, a diagram pair and
  a moving diagram pair, beside `gate.png`), a fixture round's figures file for the round case of AC2.
- `docs/lld.md` (with the code; "Documents updated").

zorzo-api:

- `tools/browser-check/seed.py`: `--evals` (eval runs and their results, defense events); `figures.mjs`: the new
  crops, `--lang`.
- This folder, in the task's PR: `image-prompts.md` (verdicts), `visual-check.md` and its contact sheets,
  `capture.md`, `review-nits.md` when a review leaves nits.

## Existing tests that change

- `tests/build/content.test.mjs`, "a post's figures": the fixture file's new keys; a missing caption becomes a
  refusal (every existing figure has one).
- `tests/build/site.test.mjs`, "a figure from zorzo-site closes its section in each language": the fixture post now
  has three figures (the PNG, a diagram, the moving diagram); it asserts the PNG's `<img>` with its `srcset` and
  `sizes`, and the SVGs inlined with their labels.
- `tests/build/test-build.test.mjs`: unchanged in intent; its `<figure>` match stays (the raster figure's markup).
- `tests/e2e/blog-post.spec.ts`, "a post page takes the post design" (the hero now holds the cover layer, the
  checks of the pill, date and title unchanged) and "the body draws the mock's headings, code, callout and figure"
  (it targets the raster figure, `.doc figure:has(img)`, now that the post has three).

## Data change

None in any database. The zorzo-api seed's `--evals` writes example rows into a local test database only, for the
captures.

## Documents updated

- zorzo-api `docs/lld.md`, section 5 "Published data", "Corpus posts on the blog": a new bullet "Covers and figures"
  (planned, F05-T12), after "Images are kept in zorzo-site": the cover (art only, one image, the page's text over it,
  the subtitle not corpus text), the fallback and the refusal, the cover as `og:image`, the kinds of figure and what
  generated art may never stand for, alt text and captions in both languages; the mechanics pointed to zorzo-site's
  LLD, "Blog". Written in this plan commit through the `lld` skill's update mode.
- zorzo-api `task.md`: Status "in progress".
- zorzo-site `docs/lld.md`, with the code, in the zorzo-site PR (spec, "The site", Documents): section 1 "Stack"
  (`roughjs`, dev only); section 2 "Modules" (`figures.mjs`, the new components and scripts, the new tools); section
  5 "Development data and tests" (the new fixtures and tests); section 7 "Blog" ("Figures": the file's new keys, the
  round folder, per-language images, inline SVG and its rules, the 30rem size, the values; "Output": the hero's
  cover, default art and subtitle, `og:image`; "Styles"; "Tests"); section 8 "Assets and licenses" (rough.js MIT,
  dev only; the covers and figures under the repository's license).
