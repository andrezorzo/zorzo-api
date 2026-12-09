# Plan for F05-T01: Site built by Astro

Task: [task.md](task.md) · Spec: [spec.md](../../spec.md) · PRD: [prd.md](../../prd.md)

No blocker. The code lands in `zorzo-site`; this plan, the task's records and the zorzo-api LLD changes land in
zorzo-api. ADR 0021 is the decision this task executes.

## What is known

- **The site today** (zorzo-site `main`, 0661e16): one `index.html` (656 lines) holding both languages as
  `.pt` / `.en` blocks and `data-pt` / `data-en` attributes, shown by `html[data-lang]`, which an inline script
  sets before the first paint from `?lang=`, `localStorage["lang"]` or `navigator.language`. The PT · EN
  buttons call `setLang` (`i18n.js`), and `ask.js`, `hubs.js` and `intro.js` redraw in place through `onLang`
  (answer panel, trace and defenses links, hub cards).
- **Generated content:** `tools/build_sections.py` writes the FAQ and narrative into `index.html` between
  markers; `tools/build_posts.py` writes `blog/index.html` and one flat `blog/<round>.html` per round, both
  languages on each page; both share `tools/docgen.py` (markdown-it filter, link hosts, review check) and are
  checked by `.github/workflows/corpus-sections.yml` (`--check` against zorzo-api `main`, daily).
- **Relative paths:** `data/manifest.json`, `demo-data/manifest.json`, `assets/data/*.json`, `blog/index.html`
  are fetched or linked relative to the page; under `/pt/` they would resolve to `/pt/...`.
- **Astro 7.4.13** (2026-11-18, the newest release at least two weeks old), read in the installed package:
  - i18n with `defaultLocale: "en"`, `locales: ["en", "pt"]`, `prefixDefaultLocale: false` gives English at `/`
    and Portuguese at `/pt/`; it writes no `hreflang` and never redirects by browser language in static output
    (the layout writes the alternates; the root script does the redirect).
  - The default Markdown processor is Sätteri; remark and rehype plugins run only under
    `markdown.processor: unified({...})`, from `@astrojs/markdown-remark` (7.3.10, 2026-11-18).
  - The `glob()` loader renders Markdown during content sync, which `astro build` runs first; a plugin that
    throws aborts the sync with `Error rendering <entry>`, and a schema failure throws
    `InvalidContentEntryDataError` naming the collection and entry. A loader `base` may sit outside the
    project (`../zorzo-api/...`); a missing base only warns.
  - Client scripts are bundled by Vite into `/_astro/` with hashed names; `is:inline` leaves a script as
    written. No cross-origin load by default (dev toolbar is dev only; view transitions and prefetch opt-in).
  - Node `>=22.23.4`; the site's CI uses Node 24.

## Criteria

### AC1

**Mark:** integration test.

**Scenario:** Given the fixture domain and the fixture rounds, when the site is built, then `dist/` holds the
home page, the blog index and one page per round, at `/`, `/blog/`, `/blog/<round>/` and the same under
`/pt/`; each page has one `lang` (`en` or `pt-BR`), only that language's text, the FAQ and narrative sections
on the home page, and `<link rel="alternate" hreflang>` to itself, to the other language and `x-default` to
the English URL, all absolute on `https://zorzo.dev.br`.

**Planned test:** build, `tests/build/site.test.mjs` (new, `node:test`, runs `astro build` into a temporary
folder): "builds each page in both languages with hreflang alternates", "the home page carries the FAQ and the
narrative of its language", "the blog index lists the rounds newest first", "a blog with no round says the
first post is coming".

### AC2

**Mark:** integration test.

**Scenario:** Given a copy of the fixture rounds with one defect, when the site is built, then the build exits
non-zero and its output names the file, for: a text without `reviewed_by_owner: true` (false, missing); a
front matter with a wrong or missing `title`, `date` or `lang`, or an extra key; raw HTML in a text; a link
to a host outside `link_hosts`; a results file that isn't JSON, misses or adds a field, has a wrong type, a
`bool` for a number, a negative count, an unknown `stage`, a bad `eval_set`, `model_config_version` or
`round`, metrics after a failed probe, a target without a verdict, or a metric repeated for one language;
two results files with the same stage and candidate; a round with no results file; a folder that isn't
`<YYYY-MM-DD>-<slug>`. And a round whose runs span earlier days, or whose UTC date is one day past the post,
builds. (Today's `tests/tools/test_build_posts.py` cases; raw HTML and off-list links change from escaped or
dropped to refused, decision below.)

**Planned test:** build, `tests/build/content.test.mjs` (new): one case per defect above, each copying
`tests/fixtures/rounds/` to a temporary folder, applying the change and asserting the exit code and the file
name in the output; "a run a day past the post builds", "runs on earlier days build and show each run date".
Where `astro sync` alone proves a refusal, the case runs sync instead of a full build.

### AC3

**Mark:** Playwright test.

**Scenario:** Given the built site, when a visitor follows the switch on `/`, `/blog/` or a post, then they
reach the same page in the other language, with JavaScript on and off. Given `/` with `localStorage["lang"]`
`pt`, or no saved choice and a browser asking for `pt-BR`, then the visitor lands on `/pt/` (hash kept); with
`en` saved, or `?lang=en`, they stay on `/`; `/?lang=pt#faq` lands on `/pt/#faq`. Following the switch saves
the choice it leads to.

**Planned test:** Playwright, `tests/e2e/language.spec.ts` (new): "the switch links to the same page in the
other language", "the switch works without JavaScript", "a saved Portuguese choice opens /pt/", "a Portuguese
browser with no choice opens /pt/", "a saved English choice stays on /", "a ?lang link keeps working",
"following the switch saves the choice". Browser language set with Playwright's `locale`.

### AC4

**Mark:** Playwright test.

**Scenario:** Given the site built with the fixture rounds and served as files, when the existing browser
suite runs (brain with and without WebGL, the answer panel against the recorded streams, the offline state,
blocks, tools, conversation, gate, trace links, corpus sections, blog), then every test passes, in English at
`/` and in Portuguese at `/pt/`.

**Planned test:** the existing `tests/e2e/*.spec.ts`, served from `dist/` by `tools/serve.py` (list under
"Existing tests that change"); `playwright.config.ts` builds first.

### AC5

**Mark:** Playwright test.

**Scenario:** Given the built site, when a visitor opens the home page, the blog index and a post in both
languages and focuses the question box, then every request goes to the page's origin except Turnstile's
script on `challenges.cloudflare.com`; and every page has `<meta name="zorzo-api-commit">` with the 40-hex
commit of the zorzo-api checkout the build read (`-dirty` appended when its domain folder had uncommitted
changes).

**Planned test:** Playwright, `tests/e2e/origins.spec.ts` (new): "pages load nothing from another origin but
Turnstile", "every page records the zorzo-api commit" (compared with `git rev-parse HEAD` of the checkout the
test build used).

### AC6

**Mark:** document.

**Scenario:** Given the task's PRs, when the reviewer reads zorzo-site `docs/lld.md` ("Stack", "Modules",
"Development data and tests", "Blog", "Corpus sections", "Open questions") and `AGENTS.md` ("Commands"), then
they describe the Astro build, the content collections and plugins, the routes per language and the commands
(`npm run build`, `npm run serve`, `npm test`, `npm run test:build`), with nothing left of the Python
generators or the in-place language switch. (zorzo-api `docs/lld.md` takes the new rules in this plan's commit,
"Documents updated".)

## Contract

The contract doesn't change: no API route, event or table. The front's URLs change before launch (the site is
not public yet):

| Before | After |
| --- | --- |
| `/` with `?lang=` or the saved choice | `/` English, `/pt/` Portuguese; `/?lang=pt` redirects to `/pt/` |
| `/blog/index.html` | `/blog/`, `/pt/blog/` |
| `/blog/<round>.html` | `/blog/<round>/`, `/pt/blog/<round>/` |
| `/blog/rounds/<round>/*.json` (served as files) | not deployed: the tables are built from them |

## Contract verification

- Each URL above and its `hreflang`: AC1.
- The redirect at `/` and `?lang=`: AC3.

## Decisions

- **Astro 7.4.13, static output, `build.format: "directory"` and `trailingSlash: "always"`.** Pages serves a
  folder's `index.html` at the slash URL and redirects the slashless one, so no edge rule is needed; `file`
  format would need `.html`-less serving. `site: "https://zorzo.dev.br"` for absolute alternates.
- **i18n routing as ADR 0021 says:** `defaultLocale: "en"`, `locales: ["en", "pt"]`, no prefix for English.
  The `pt` pages are `src/pages/pt/...` beside the English ones, through one layout per page kind that takes
  the locale; the interface text of the page bodies comes from one strings file per locale used at build,
  and `i18n.js` keeps the runtime catalog the scripts draw from.
- **The page's language rules the scripts.** `i18n.js` reads `document.documentElement.lang`; `setLang`,
  `onLang` and every redraw on switch go (`ask.js`, `hubs.js`, `intro.js`). The switch is
  `<a href hreflang>` to the other page; a small inline script on every page saves the choice in
  `localStorage["lang"]` when it is followed. The conversation id stays in `sessionStorage` across pages (ADR
  0021, cost accepted).
- **Root script, inline in `/`'s head before any paint:** `?lang=pt` → `/pt/` and `?lang=en` → stay, both
  without saving; else saved `pt` → `/pt/`; else no saved choice and the first of `navigator.languages`
  starting with `pt` → `/pt/`; the hash is kept, `location.replace` so Back works. `/pt/` never redirects. The
  `?lang=` branch keeps the FAQ and narrative `source_url`s (`https://zorzo.dev.br/?lang=pt#faq`) working
  without a corpus change; moving them to `/pt/#faq` waits for the next corpus edit (zorzo-api LLD "FAQ and
  career narrative on the site", planned change).
- **Raw HTML and off-list links refuse a blog post, as AC2 says** (owner's decision, 2026-12-08). Today the filter escapes raw HTML and
  keeps an off-list link's text; a post is text the owner reviews in the site's own repository, so a silent
  change of what he approved hides the mistake, and a failed build names it. The FAQ and narrative keep
  today's rule (escape, keep the text), since the ingest accepted them and a site build must not refuse what
  the agent answers from (zorzo-api LLD "FAQ and career narrative on the site").
- **Markdown through `unified()` with our remark plugins, `@astrojs/markdown-remark` 7.3.10.** Sätteri runs
  no remark plugin. Plugins, in `src/markdown/`: `allowlist` (headings, paragraphs, lists, `strong`, `em`,
  tables, links, as `docgen.py`; an image keeps its alt text, code its content as a paragraph, a blockquote its
  blocks, a rule goes; in a post, raw HTML throws), `links` (keeps `http`/`https` to a `link_hosts` entry or a
  subdomain; otherwise text in a section, a throw in a post), `headings` (the shift: `#` → `h2` in a post,
  `h3` in a section, capped at `h6`). Smart punctuation and syntax highlighting off, so the text stays as
  written. The mode (post or section) comes from the entry's collection, read from the file path the plugin
  receives.
- **Libraries before our code.** `rehype-sanitize` drops what it doesn't allow and can't name the file or
  refuse, so it doesn't meet AC2; it is not added (our allowlist leaves no raw HTML to sanitize). The results
  file schema is zod (`astro/zod`, already in Astro) with `.strict()`, replacing `build_posts.py`'s field
  checks. `yaml` 2.9.1 reads `link_hosts` from `domain.yaml` at build (Astro's own YAML parser is not public
  API). Nothing else.
- **Content collections** (`src/content.config.ts`):
  - `posts`: `glob("*/post-{en,pt}.md")` under the rounds folder; schema `title` (non-empty), `date`, `lang`,
    `reviewed_by_owner: z.literal(true)`, strict; `lang` and `date` checked against the file name and folder
    name in the schema's refinement.
  - `results`: `glob("*/*.json")` under the rounds folder, the strict zod schema of today's results file.
  - Cross-file rules (a round with no results file, a stage and candidate repeated, a folder name that isn't
    `<YYYY-MM-DD>-<slug>`, a post missing a language) run in a small loader step that throws naming the folder,
    so they fail the sync like the schema does.
  - `sections`: `glob("corpus/{faq,narrative}-{en,pt}.md")` with `base` the domain folder, schema
    `reviewed_by_owner: z.literal(true)` and `lang` matching the file (passthrough for the ingest's other keys).
- **Where the content lives:** the rounds move from `blog/rounds/` to `src/content/rounds/`, unchanged inside;
  `SITE_ROUNDS` (an env var) points the build at another folder, which the tests use. The results files are
  not deployed (zorzo-site LLD "Open questions" closed).
- **Blog URLs:** `/blog/<round>/` with the round folder's name (date and slug), so a post's URL never changes
  with its title.
- **The tables:** an Astro component renders each stage's table from the `results` entries as
  `build_posts.py` does (columns, sorting, rounding to three decimals with the language's decimal mark, up to
  six when a value would print as its missed target, escaped strings, the provenance line). Byte stability and
  `--check` go: the build is the check.
- **zorzo-api at build:** `ZORZO_API_DIR` (default `../zorzo-api`) is the checkout; the build reads only
  `domains/zorzo/src/domain_zorzo/` (`domain.yaml`, `corpus/`) and fails, naming the path, when it is missing.
  The commit comes from `git -C <dir> rev-parse HEAD`, plus `-dirty` when `git status --porcelain` on the domain
  folder lists anything; no commit, no build. `npm run fetch-api` (`tools/fetch-zorzo-api.sh`) makes a
  depth-1, sparse, blob-filtered clone of the public repository at `main` into `.zorzo-api/` (git-ignored), for
  CI and for Pages (task 02's build command: `npm run fetch-api && ZORZO_API_DIR=.zorzo-api npm run build`).
- **Assets:** fonts, `poster.webp`, the brain and entity data, the vendored Three.js license and the résumé
  PDF go to `public/` at their current paths; the ES modules are bundled by Astro, Three.js included, into
  hashed `/_astro/` files, which closes the open question of visitors mixing old and new modules. Every
  fetched or linked path becomes absolute (`/data/manifest.json`, `/assets/data/brain.json`, `/blog/`).
  Turnstile stays `is:inline` from its origin.
- **`demo-data/` and `data/` stay out of the build.** `tools/serve.py` serves `dist/` and maps `/data/` and
  `/demo-data/` to the repository folders, as Pages won't have them (data comes from R2, task 04); it keeps
  forwarding `/api/*` and `/dash/*`. `npm run serve` builds, then serves.
- **Two builds in the tests.** The browser tests run against a build made with the fixture rounds
  (`SITE_ROUNDS=tests/fixtures/rounds`, into `dist-test/`), as they served fixture pages before, so a real
  post never breaks them; CI also runs `npm run build` on the real rounds and zorzo-api `main`, so the real
  site must build. The build tests use the fixture domain in `tests/fixtures/zorzo-api/` (a git repository
  made by the test at start, from committed files, so the commit can be read).
- **Retired:** `tools/build_posts.py`, `tools/build_sections.py`, `tools/docgen.py`, `tests/tools/`,
  `tests/fixtures/posts/expected*/`, `tests/fixtures/sections/`, the committed `blog/*.html` and `index.html`,
  and `.github/workflows/corpus-sections.yml`. `ci.yml` runs `npm ci`, `npm run fetch-api`, `npm run build`,
  `npm run test:build` and `npx playwright test`; it drops its `paths-ignore` for nothing. These `.github`
  changes make the code PR high risk: the owner names it.
- **The site is the same.** Same markup, classes and styles; the page bodies are moved, not redesigned. The
  noscript fallback and the 6 s still-image script take their text from the page's language.

## Files and interfaces

zorzo-site:

- `astro.config.mjs` (new): site, i18n, `build.format`, `trailingSlash`, `markdown.processor: unified(...)`,
  the plugins.
- `src/content.config.ts` (new): `posts`, `results`, `sections` collections and the cross-file check.
- `src/markdown/allowlist.mjs`, `links.mjs`, `headings.mjs` (new): the remark plugins.
- `src/lib/zorzo-api.mjs` (new): the checkout path, `link_hosts`, the commit.
- `src/layouts/Base.astro` (new): head (fonts, alternates, commit meta, the choice-saving script), the switch.
- `src/pages/index.astro`, `src/pages/blog/index.astro`, `src/pages/blog/[round].astro` and the same under
  `src/pages/pt/` (new); `src/components/` for the hero, sections and results tables.
- `src/i18n/en.json`, `src/i18n/pt.json` (new): the page text at build.
- `assets/js/**` → `src/scripts/**`: `i18n.js` (language from the page; `setLang`, `onLang` removed),
  `ui/intro.js`, `ui/hubs.js`, `ui/ask.js` (redraws on switch removed), `data/published.js`, `main.js`
  (absolute paths).
- `public/` (new): fonts, poster, brain and entity data, résumé, licenses.
- `tools/serve.py`: `--root` (default `dist`), `/data/` and `/demo-data/` from the repository.
- `tools/fetch-zorzo-api.sh` (new).
- `package.json`: `astro` 7.4.13, `@astrojs/markdown-remark` 7.3.10, `yaml` 2.9.1; scripts `build`,
  `build:test`, `serve`, `fetch-api`, `test`, `test:build`; `engines.node`.
- `playwright.config.ts`: web server builds `dist-test/` and serves it.
- `.github/workflows/ci.yml` changed, `corpus-sections.yml` removed.
- `tests/build/site.test.mjs`, `tests/build/content.test.mjs` (new); `tests/fixtures/rounds/` (moved from
  `tests/fixtures/posts/rounds/`), `tests/fixtures/zorzo-api/` (from `tests/fixtures/posts/domain/` and
  `tests/fixtures/sections/domain/`).
- `docs/lld.md`, `AGENTS.md`, `.gitignore` (`dist/`, `dist-test/`, `.astro/`, `.zorzo-api/`).

zorzo-api: `docs/lld.md` (below, and AC6 at the end).

## Existing tests that change

- **Every `tests/e2e/*.spec.ts`:** served from `dist-test/`; `/?lang=en` and `/?lang=pt` become `/` and
  `/pt/`.
- **`ask.spec.ts`, `guard.spec.ts`, `trace-link.spec.ts`, `tools.spec.ts`, `conversation.spec.ts`:** the cases
  that click PT · EN and expect a redraw in place (trace and defenses links rewritten, block message redrawn)
  become "the page in each language draws in its language", since the switch now loads the other page.
- **`blog.spec.ts`:** visits the built fixture blog (`/blog/`, `/blog/<round>/`, `/pt/...`) instead of
  routing `blog/*.html` to `tests/fixtures/posts/expected/`; the empty-blog case moves to the build test
  (AC1).
- **`corpus-sections.spec.ts`:** one language per page, so "only the selected language shows" becomes "each
  page has its own language's sections"; the JavaScript-off case keeps both sections readable.
- **`tests/tools/test_build_posts.py`, `test_build_sections.py`:** removed; their refusal cases move to
  `tests/build/content.test.mjs` (AC2), the rendering cases (escaping, allowed tags, list start, links) to
  `tests/build/site.test.mjs` against the built sections.

## Data change

None. The rounds move folders unchanged.

## Documents updated

- zorzo-api `docs/lld.md`, "Interface language": the planned change (ADR 0021) takes the place of the current
  rule, as the LLD's convention asks at the plan commit; added: `?lang=` at `/` overrides without saving, and
  switching loads the other page, so the "language switch redraws the block message" sentence goes.
- zorzo-api `docs/lld.md`, "FAQ and career narrative on the site": built by the site's build from zorzo-api
  `main` instead of a committed copy with a check mode; each page records the commit; a changed file reaches
  the site with the next build (HLD flow 6.4); section links take the `/pt/#faq` form, the `?lang=` form
  keeps working, and the `source_url`s move with the next edit to those files.
