# Plan for F05-T07: Blog series on the brain

Task: [task.md](task.md) · Spec: [spec.md](../../spec.md) · PRD: [prd.md](../../prd.md)

## Criteria

Every test below is in zorzo-site. The page tests run against the fixture build (`npm test`; spec "Testing
decisions", seam 1) at 1440 × 900 unless a viewport is named; the build tests run `astro build` on the fixture
zorzo-api (`npm run test:build`).

### AC1

**Mark:** integration test

**Scenario:**
- Given the fixture corpus, with its series "A fixture series" / "Uma série de teste" (two parts), when the site
  is built, then `/blog/series/a-fixture-series/` and `/pt/blog/series/a-fixture-series/` exist: each has the
  series name in its language as `h1` and the two posts, part 1 then part 2, each linking to its post page in
  that language, and the language switch points to the other page.
- Given the same fixture plus a second series added by the test (a new pair of posts with a new `series`), when
  the site is built, then that series has its page in both languages too, with no code change.
- Given a corpus post named `series`, or two series whose English names make the same slug, when the site is
  built, then the content sync fails, naming the files.

**Planned test:** build tests, `tests/build/site.test.mjs`, "a series is a page in each language, its parts in
order" and "a new series gets its page"; `tests/build/content.test.mjs`, "a corpus post can't be named series"
and "two series can't share a slug".

The four series the real corpus holds today are checked at review: the PR lists the eight series pages a
`npm run build` on zorzo-api `main` writes (AC6).

### AC2

**Mark:** integration test

**Scenario:** Given the fixture build, when the blog index is read in each language, then the series' name is a
link to its series page in that language; when a part's page is read, then the series name in its series line
("A fixture series · part 1 of 2") is a link to the same page.

**Planned test:** build tests, `tests/build/site.test.mjs`, "the index and the series line link to the series
page".

### AC3

**Mark:** Playwright test

**Scenario:** Given the home page in English and in Portuguese, when the visitor opens the "How this was built"
point and then the "How the site is evaluated" point, then each card is titled "Blog · <series>" in the page's
language, has its one line, and its link points to `/blog/series/<slug>/` (or `/pt/…`) and opens that page; both
points sit on the back half of the brain (their brain `x` is greater than 0, the half where only Blog and
Contact sit today).

**Planned test:** Playwright, `tests/e2e/blog.spec.ts`, "the series points open their series pages".

### AC4

**Mark:** Playwright test

**Scenario:** Given the home page, when the visitor opens the Blog point, then its card, title, line and link
to `/blog/` are as today.

**Planned test:** the existing Playwright test, `tests/e2e/blog.spec.ts`, "the blog hub opens the index and the
index opens the post", unchanged.

### AC5

**Mark:** Playwright test

**Scenario:**
- Given the home page at 390 × 844 and at 1440 × 900, in each language, with the brain at rest, then no two of
  the seven point labels' boxes overlap.
- Given WebGL off, then the hub list has the two series links, in the page's language, to their series pages,
  and the existing "hub list stays clear of the name and role" tests still pass with the longer list.

**Planned test:** Playwright, `tests/e2e/home.spec.ts`, "no point label overlaps another" (both viewports);
`tests/e2e/fallback.spec.ts`, "the hub list links the series pages".

### AC6

**Mark:** human review

**Scenario:** Given this folder, when the owner opens the screenshots (the two new cards open on desktop, and
one series page in English and in Portuguese), then they show the cards and the page; the PR lists the series
pages of a real build; and the zorzo-site PR's CI shows the browser suite passing.

## Contract

The contract doesn't change: no route, event or table. The new static pages are listed under "Documents
updated".

## Contract verification

None (no contract item).

## Decisions

- **The series page's path is `/blog/series/<slug>/`** (`/pt/blog/series/<slug>/` in Portuguese), the same slug
  in both languages, as a post keeps its base in both. The slug comes from the English series name: lowercase,
  accents dropped, every run of other characters a hyphen, no hyphen at the ends ("How this was built" →
  `how-this-was-built`). The English name is the one the build already keys a series by (`corpusPosts()` in
  `src/lib/blog.mjs`).
- **Refusals that keep the path safe:** the content sync fails, naming the files, when a corpus post's base is
  `series` (its page would be `/blog/series/`, the folder of the series pages) or when two series' English names
  make the same slug. A round can't clash: its folder starts with a date.
- **One page per series, from the posts alone:** a new `getStaticPaths` in `src/pages/blog/series/[series].astro`
  and `src/pages/pt/blog/series/[series].astro` maps over the series `corpusPosts()` already builds, so a new
  `series` value in the corpus makes a page with no code change (AC1). No index of all series: the blog index
  already lists them.
- **The page:** the bar (the way back and the language switch), the series name as `h1`, and its parts in order,
  each its title linking to its post, with its `updated` date as on the index. Title `<series> · Blog · André de
  Castro Zorzo`; description the series name. No new i18n key besides the hub text below.
- **Two new hubs, `built` and `evaluated`,** in the hub list of `tools/build_brain.py`, which moves to a new
  `tools/hubs.py` with the snap to the surface: `uv run tools/hubs.py` re-places the hubs in the committed
  `brain.json` against its own `dust`, with no mesh (the 43 MB mesh is not in the repository), and
  `build_brain.py` imports the same list. A hub snapped to the 3-decimal `dust` differs from one snapped to the
  mesh's points by under 0.001 brain units, which no one can see.
- **Where they sit:** both on the back half (brain `x > 0`), in the two empty stretches of it on the screen:
  `built` near (0.45, 0.42, 0.30), on the upper back between "How this site works" and "Blog"; `evaluated` near
  (0.88, −0.22, 0.30), on the lower back between "Blog" and "Contact". The numbers are where the search starts:
  the AC5 test is the judge, and the implementation moves a point if a label overlaps.
- **Labels shorter than the card titles:** a label shows the series name only ("How this was built", "Como este
  site foi feito"); the card's title is "Blog · <series>" (AC3). A hub's text gets an optional `label`, used by
  `hubs.js` in place of `title` when present; `openCard` in the test fixtures takes the label to click.
- **The cards' text** (in `src/scripts/i18n.js`; approved by the owner, 2026-12-10):

  | Hub | Title | Line | Link |
  | --- | --- | --- | --- |
  | `built`, EN | Blog · How this was built | From idea to spec, tasks and plans, code and merge: how the site was made. | Read the series |
  | `built`, PT | Blog · Como este site foi feito | Da ideia à spec, das tarefas aos planos, do código ao merge: como o site foi feito. | Ler a série |
  | `evaluated`, EN | Blog · How the site is evaluated | The eval set, the metrics, the judge and the gate that decides what goes live. | Read the series |
  | `evaluated`, PT | Blog · Como o site é avaliado | O conjunto de avaliação, as métricas, o juiz e o portão que decide o que vai ao ar. | Ler a série |

- **"The back" is the rear of the brain as the visitor sees it** (the right half of the side view), not the face
  turned away from the camera, which shows only when the brain is dragged round and would hide the points on a
  phone (owner, 2026-12-10).
- **The hub list without WebGL** gets the two series links after "How this site works", their text the series
  name in the page's language.
- **The series line on a post** keeps its text (`blog.series` in `en.json` / `pt.json`); only `{series}` becomes
  a link, so the key's text and order stay as they are.

## Files and interfaces

zorzo-site:

- `src/lib/blog.mjs`: `seriesSlug(name)`; `seriesList()` → `[{ slug, name: { en, pt }, parts }]`; `seriesPaths(locale)`
  for `getStaticPaths`; each post's `series` gains `slug`.
- `src/content.config.ts`: the two refusals in `checkCorpusPosts`.
- `src/components/SeriesPage.astro` (new); `src/pages/blog/series/[series].astro` and
  `src/pages/pt/blog/series/[series].astro` (new).
- `src/components/BlogIndex.astro`: the series name links to its page.
- `src/components/SeriesNav.astro`: `{series}` in the series line links to its page.
- `src/components/HomePage.astro`: the two links in the hub list.
- `src/scripts/i18n.js`: the `built` and `evaluated` hub texts, and `label` on them.
- `src/scripts/ui/hubs.js`: a label shows `label ?? title`.
- `tools/hubs.py` (new): the hub list and the snap; `tools/build_brain.py` imports it.
- `public/assets/data/brain.json`: seven hubs.
- `tests/build/site.test.mjs`, `tests/build/content.test.mjs`, `tests/e2e/blog.spec.ts`, `tests/e2e/home.spec.ts`,
  `tests/e2e/fallback.spec.ts`, `tests/e2e/fixtures.ts` (`openCard` with a label).
- `docs/lld.md`, `AGENTS.md` ("Rebuild the brain data": the hubs-only command).

## Existing tests that change

- `tests/e2e/fallback.spec.ts`, "the hub list links the how post": the list now has two more links; the test
  still checks the how link and is not loosened.
- `tests/e2e/blog.spec.ts` and the other callers of `openCard`: the helper takes an optional label; the calls
  stay as they are. The build test "a series shows its name and links its parts in order in each language"
  reads the series line as text, so the new link leaves it passing unchanged.

## Data change

`public/assets/data/brain.json`: two hubs added; `dust`, `bright` and `pools` unchanged.

## Documents updated

- zorzo-api `docs/lld.md`, section 5 "Published data", "Corpus posts on the blog": each series also has a page listing its parts,
  at `/blog/series/<slug>/` and `/pt/blog/series/<slug>/`, the slug from the English name; a post named `series`
  and two series with one slug are refused (planned, F05-T07).
- zorzo-site `docs/lld.md` ("Brain data": seven hubs and `tools/hubs.py`; "Blog": the series pages and the
  links; the hub bullet), with the code, in the zorzo-site PR (spec "The site", Documents).
