# Plan for F05-T16: The site and its posts are found by search engines and AI answers

Task: [task.md](task.md) · Spec: [spec.md](../../spec.md) · PRD: [prd.md](../../prd.md)

**Size: large** (a `plan.md`): it adds two dependencies to zorzo-site, new static paths (`/robots.txt`, the
sitemap, the feeds, `/llms.txt`), new keys in a post's figures file and new rules in both LLDs.

"The 20 posts" are F05-T12's: the round post `2026-12-07-free-models-round-1` and the 19 corpus posts of kind `post`
(`tests/build/real-content.test.mjs`). "Indexed pages" are every page the build writes except the two 404 pages: in
each language the home page, the blog index, each post and each series page. The build tests run on the fixture
site (`tests/build/helpers.mjs`: the fixture rounds, `fixtureApi({ posts: true })`, `fixtureFigures()`); the
content tests read the repository's own YAML and strings with no build. No test or tool makes a billable call.

## Criteria

### AC1

**Mark:** build test, plus a content test

**Scenario:**
- Given the fixture site built with the fixture rounds, corpus posts (a lone post, a two-part series, the two hub
  series) and figures, when the build ends, then the build's own check (`checkSite`, decision "The build checks
  every page") finds nothing, and the test reads in `dist`, for every indexed page in each language: exactly one
  `<link rel="canonical">`, absolute, equal to its `og:url` and to the page's own URL; exactly one
  `<script type="application/ld+json">` that parses, with `@context` `https://schema.org` and the `@graph` types of
  its kind (decision "Structured data"): `/` and `/pt/` a `WebSite` and a `ProfilePage` whose `mainEntity` is the
  `Person` with `sameAs` holding both `PROFILES` URLs; the blog index a `Blog` and a `BreadcrumbList`; a series page
  a `CreativeWorkSeries` and a `BreadcrumbList`; a post a `BlogPosting` (headline, description, url, `inLanguage`,
  `dateModified`, image, author `@id` the `Person`'s) and a `BreadcrumbList`; its `twitter:card`, an `og:image`
  whose file is in `dist`, and a `<title>` and description that no other page of its language repeats.
- Given the same build, when the test reads `sitemap-index.xml` and the sitemap it names, then its URLs are exactly
  the indexed pages' URLs, each with `xhtml:link` alternates `en` and `pt-BR` equal to the page's `hreflang`
  alternates; neither 404 page is in it, and neither has a canonical or JSON-LD.
- Given that build's output copied, when one page loses its canonical, another its JSON-LD, and a third its sitemap
  entry, then `checkSite` returns one finding per page, naming its file and the rule (so the build, which throws on
  any finding, fails).
- Given a figures file with one change per case, when `astro sync` runs, then it fails naming the file for: a
  `searchTitle` over `SEARCH_TITLE_MAX_CHARS` or empty in a language; a `keyword` without `searchTitle` or
  `subtitle`, or absent from either in a language (case aside); a `related` that is not a list or is empty, holds the post
  itself, a duplicate, a slug that is no post, or more than `RELATED_MAX` entries.
- Given the repository's strings and figures files (no build), when the content test reads them, then each of the
  20 posts has `searchTitle`, `keyword` and `subtitle` in both languages; the home page, the blog index and the
  four series have their head texts (decision "Head texts") in both languages, their title at most
  `SEARCH_TITLE_MAX_CHARS`, their description at most `SUBTITLE_MAX_CHARS`, their keyword in both; and no primary
  term repeats within a language across these pages.

**Planned test:** build, `tests/build/search.test.mjs` (new): "every indexed page has its canonical, its structured
data and its sitemap entry, in each language", "the sitemap lists exactly the indexed pages with their alternates",
"a page that loses its canonical, its structured data or its sitemap entry is a finding"; build,
`tests/build/content.test.mjs`, "a post's search texts and related posts" (one case per refusal); content,
`tests/build/real-content.test.mjs`, "each page has its search texts, one primary term each".

### AC2

**Mark:** build test, plus an edge test

**Scenario:**
- Given the fixture site, when the build ends, then `dist/robots.txt` allows every crawler, disallows `/api/`,
  `/dash/` and `/data/`, and names `https://zorzo.dev.br/sitemap-index.xml`; `dist/rss.xml` and `dist/pt/rss.xml`
  are RSS 2.0, each listing every post of its language once (both fixture rounds and every fixture corpus post),
  newest first, each item's link its page, its `guid` that link, its `pubDate` the post's date, its description the
  subtitle (or the title without one); `dist/llms.txt` lists every post in each language as
  `- [title](url): description`, the home pages, the series pages and the profiles, and every URL in it is an
  indexed page's, the résumé's, a profile's or a repository's. Every indexed page's head links its language's feed.
- Given the same build behind the local Pages runtime, when `/robots.txt`, `/sitemap-index.xml`, `/rss.xml`,
  `/pt/rss.xml` and `/llms.txt` are requested, then each answers `200` from the static files (no function code ran),
  the text files as `text/plain` and the XML files as XML.

**Planned test:** build, `tests/build/search.test.mjs`: "robots.txt points to the sitemap and keeps crawlers off the
backend", "each language's feed lists its posts", "llms.txt maps the pages and the posts of both languages"; edge,
`tests/edge/routes.test.mjs`, "every other path is a static file and runs no function code" (its list gains the five
paths).

### AC3

**Mark:** build test, plus a content test

**Scenario:**
- Given the fixture site, where `notes-on-the-site` names `built-one` and the round `2026-12-04-first-round` as
  related and the first round names `2026-12-18-second-round` (a fixture round names only a round, since the rounds
  build without the corpus posts), when a post page is read in each language, then a post in
  a series links its previous and next parts (`rel="prev"`/`rel="next"`, existing) and its series page (the series
  line, existing), and a post with related posts has `nav.post-related` linking each, in the figures file's order,
  by its title in the page's language; a post without `related` has no `nav.post-related`.
- Given the repository's figures files (no build), when the content test reads them, then each of the 20 posts names
  1 to `RELATED_MAX` related posts, and each post outside a series (`how-the-site-works` and the round post) is
  named by at least one other post.

**Planned test:** build, `tests/build/search.test.mjs`: "a post links its series and its related posts in each
language"; content, `tests/build/real-content.test.mjs`, "each post
names its related posts, and none is reached only from the index".

### AC4

**Mark:** human review (the owner's check, after the site is live)

**Scenario:** Given `https://zorzo.dev.br/`, `https://zorzo.dev.br/pt/`, one English post and one Portuguese post
live, when the owner runs each URL through Google's Rich Results Test (and, for the types it doesn't cover, the
Schema Markup Validator, validator.schema.org) and a social preview validator (LinkedIn's Post Inspector,
linkedin.com/post-inspector), then he records in `live-check.md` in this folder, per URL, the detected items and
"no errors" (warnings listed, not blocking), with a screenshot of each preview. It runs after launch (decision "The live site").

### AC5

**Mark:** human review (the owner's text check; AC5 added by the owner, 2026-12-16)

**Scenario:** Given `keywords.md` (the research, decision "Keyword research") and `text-check.md` (per page and
language: the chosen primary term, `<title>`, description, and for a post its related posts; plus the default
social card), when the owner reads them before the pull requests open, then `text-check.md` records his verdict
per page (`accepted`, or the change), and the texts in the branch are the accepted ones.

## Contract

The contract doesn't change: no API route, stream event or table is created, changed or removed. What this task
adds is static files of the site (`/robots.txt`, `/sitemap-index.xml` and `/sitemap-0.xml`, `/rss.xml`,
`/pt/rss.xml`, `/llms.txt`), tags in every page's head and new keys in a post's figures file: all zorzo-site's,
ruled in its LLD (written with this plan, "Documents updated"). `public/_routes.json` doesn't change: none of the
new paths is under `/api/`, `/dash/` or `/data/`.

## Contract verification

Nothing to verify: no contract item. The static files are proved by AC2, the head tags and the sitemap by AC1, the
figures file's new keys by AC1 (refusals) and AC3 (`related`).

## Decisions

### Libraries (AGENTS.md "Dependencies"; checked in the published packages' code, unpacked from npm)

- **`@astrojs/sitemap` 3.7.7 (MIT, 2026-12-01): taken**, devDependency, exact pin. 3.7.8 (2026-12-11) is under two
  weeks old. Read in its `dist/`: it lists the built pages from Astro's `astro:build:done` `pages` plus the page
  routes, drops `404` and `<locale>/404` when the locales are given, honours `trailingSlash` and `build.format:
  "directory"` (slash URLs), and with its own `i18n` option (`{ defaultLocale: "en", locales: { en: "en", pt:
  "pt-BR" } }`, independent of Astro's i18n routing, which this site doesn't use) adds `xhtml:link` alternates to
  every URL whose path matches across `/` and `/pt/`. It writes `sitemap-index.xml` and `sitemap-0.xml`, never
  `sitemap.xml` (the owner kept these names, 2026-12-16: decision "The sitemap and `robots.txt`"), and no `x-default` (the head keeps it; Google reads either). A `filter` keeps only
  slash URLs, so an endpoint (`rss.xml`, `llms.txt`) never enters it. Its dependencies `sitemap` 10.0.0
  (2026-10-19), `sax` and `zod` are already older than two weeks; `zod` 4.6.7 is already in the lockfile. What stays
  ours: nothing but the config.
- **`@astrojs/rss` 4.0.20 (MIT, 2026-12-01): taken**, devDependency, exact pin. It writes RSS 2.0 only (no Atom),
  escapes through `fast-xml-parser`'s builder (5.12.1, 2026-11-13), validates items with zod, and takes channel
  extras as `customData` (`<language>`, the `atom:link rel="self"`). This settles the feed's format (decision
  "The feed").
- **`schema-dts` 2.1.0** (types for schema.org): rejected. It checks only at type-check time, and this repository
  runs no `astro check`/`tsc` in CI, so it would prove nothing; the build's own check (below) does.
- **`astro-seo` 1.2.0** and **`astro-seo-schema` 7.0.2**: rejected. `Base.astro` already writes the head; a component
  for a dozen tags and one `<script>` adds a dependency and hides the escaping this plan decides.
- **`astro-robots-txt` 1.0.0** (last release 2023) and **`@4hse/astro-llms-txt` 1.0.5** (one maintainer, builds
  from rendered HTML): rejected; each file is a few lines from data the site already has.
- **JSON-LD validators** (`jsonld` 9.0.0 needs schema.org's context, fetched over the network or vendored;
  `structured-data-testing-tool` and `schemarama`, unmaintained since 2022): rejected. Validity is checked by our
  rules per page kind in the build, and by Google's tools in AC4.

### Every indexed page's head (`Base.astro`)

- **Canonical:** `<link rel="canonical">` to the page's own absolute slash URL (`localePath(locale, path)` on
  `SITE`), the same string as `og:url` and the sitemap's `loc`. Each language's page is its own canonical; the
  `hreflang` alternates (existing) join the pair. A query string (`/?lang=pt`) or the production `*.pages.dev` alias
  serves the same file, so its canonical names the clean URL on `zorzo.dev.br`.
- **Previews:** `og:site_name` (`AUTHOR`), `og:locale` (`en_US` / `pt_BR`) and `og:locale:alternate` (the other);
  `twitter:card` `summary_large_image` and `twitter:image:alt` (the image's alt text); X reads the `og:` title,
  description and image. No `twitter:site`: there is no X account.
- **`og:image` on every page,** the 404 pages included: a post with its own cover keeps it (F05-T12); every other
  page (home, blog index, series pages, 404, a post without a cover) takes the **default social card**:
  `src/assets/og-default.png`, 1200 × 630, the blog's default art (`cover-default.svg`'s ribbons, ours, no
  third-party asset) with "André de Castro Zorzo" and "zorzo.dev.br" in JetBrains Mono 600 on its dark left side, no
  other text, so one image serves both languages. Made once by `tools/make_og_card.mjs` (new; Playwright, already a
  devDependency, screenshots an HTML card at 1200 × 630, as `tools/make_poster.py` does for the poster), committed,
  and served through `getImage` as the cover's `og:image` is (JPEG, `OG_IMAGE`, at most `OG_IMAGE_MAX_BYTES`). Its alt
  text is `head.ogImageAlt` in the page's language. The brain's poster is not used: it is a render of the CC BY-SA
  mesh, and a share card made from it would carry that license.
- **The feed link:** `<link rel="alternate" type="application/rss+xml">` to the page's language's feed, on every
  indexed page; the 404 pages have none (they stand for no URL).
- **JSON-LD:** one `<script type="application/ld+json">` per indexed page, from `Base.astro`'s new `jsonLd` prop,
  serialized by `jsonLdText(graph)`: `JSON.stringify` with every `<` written `<` (and U+2028/U+2029 escaped),
  so a title holding `</script>` can't end the element. The 404 pages have none.

### Structured data (`src/lib/structured-data.mjs`, new)

Every page's script is `{"@context": "https://schema.org", "@graph": [...]}`; every URL in it is absolute on `SITE`
and a page's own node's `url` is its canonical. The person is one entity across both languages, `@id`
`https://zorzo.dev.br/#person`, written in full on the home pages and referenced elsewhere by `@id` with `name` and
`url`.

- **Home pages:** `WebSite` (`@id` `…/#website`, `name` `AUTHOR`, `alternateName` `zorzo.dev.br`, `url`
  `https://zorzo.dev.br/`, `inLanguage` `["en", "pt-BR"]`) and `ProfilePage` (`url` the page's, `inLanguage`,
  `mainEntity` the `Person`: `name`, `alternateName` "André Zorzo", `url` `https://zorzo.dev.br/`, `image` the
  author photo's 80 px file already published (F05-T15; no larger copy of the photo is exposed), `jobTitle`
  (`head.jobTitle`), `description` (`head.description`), `knowsAbout` (`head.knowsAbout`, a list), `sameAs` the
  `PROFILES` values (LinkedIn, GitHub), so search engines join the name to the profiles). Google's `ProfilePage` is
  the type for a page about one person, and it holds the task's `Person`.
- **Blog index:** `Blog` (`url`, `name` the page's title, `description`, `inLanguage`, `author` the person) and a
  `BreadcrumbList`.
- **Series page:** `CreativeWorkSeries` (`url`, `name` the series' name, `description`, `inLanguage`, `author`,
  `hasPart`: each part as `{"@type": "BlogPosting", url, headline}` in order) and a `BreadcrumbList`.
- **Post:** `BlogPosting` (`url`, `mainEntityOfPage` the same, `headline` the post's title as the `h1` shows it,
  `description` the description below, `image` the page's `og:image` URL, `inLanguage` `en` / `pt-BR`,
  `dateModified`, `author` the person, `isPartOf` its series' `CreativeWorkSeries` (`name`, `url`) or the `Blog`);
  a round post also has `datePublished`, its folder's date. A corpus post has no `datePublished`: its only date is
  `updated`, and writing it as the publish date would move the publish date at every edit (Google's Article
  properties are all recommended, none required). And a `BreadcrumbList`.
- **Breadcrumbs** (JSON-LD only, nothing drawn): home ("Home" / "Início", `blog.crumbs`) → blog ("Blog") → for a
  series page or a post in a series, the series (its name, its page) → the post (its title). Positions from 1, each
  `item` an absolute URL, the last the page's own.

### Head texts, and which are corpus text

The texts below are what search results and previews show. **This task changes none of the corpus text**: a post's
`title` and body live in zorzo-api's corpus, where a change makes new chunks, a new corpus version and an
activation run; they keep their wording, and where the research finds a better title or heading for the corpus,
`keywords.md` lists it as a proposal for a later corpus task. Every text below lives in zorzo-site and changes no
chunk.

| Page | `<title>` and `og:title` | description and `og:description` | Primary term |
| --- | --- | --- | --- |
| Home | `head.title` (`head.ogTitle` stays for `og:title`) | `head.description` (`head.ogDescription` for `og:`) | `head.keyword` |
| Blog index | `blog.head.title` | `blog.head.description` | `blog.head.keyword` |
| Series page | `blog.seriesHead.<slug>.title` | `blog.seriesHead.<slug>.description` | `….keyword` |
| Post | figures file `searchTitle`, else `<title> · André de Castro Zorzo` as today | the figures file's `subtitle`, else the title | figures file `keyword` |
| 404 | as today | as today | none |

- **A series with no entry** (a new series in the corpus) falls back to today's title, `<name> · Blog · André de
  Castro Zorzo`, and to `blog.seriesFallback` ("{series}: a series of {n} posts by André de Castro Zorzo." /
  "{series}: uma série de {n} posts de André de Castro Zorzo."), so a new series never fails the build.
- **The primary term** is data only, never written into the page (no `<meta name="keywords">`: Google ignores it):
  the term the page is meant to rank for, which its title and description contain.
- **`llms.txt`'s descriptions** are these same descriptions; its opening paragraph is `llms.summary` (English).

### The summary at the top of a post

The post's **`subtitle`** (F05-T12) is the summary: the sentence under the title (`p.post-subtitle`, existing), the
page's meta and `og:` description, the `BlogPosting`'s `description`, the feed item's description and the post's
line in `llms.txt`. One sentence per language, at most `SUBTITLE_MAX_CHARS` (160), the length a search result
shows. Not corpus text: the agent already answers from the post's body, and a summary in the chunks would only
repeat it while making every rewording a new corpus version. The 20 subtitles are rewritten in this task from the
keyword research, each carrying its post's primary term, and the owner reads them in the text check. Discarded: a
second, longer `summary` field (two lead texts under one title), and a front matter field in the corpus (corpus
text, above).

### Related posts

- **Chosen by hand,** in the post's figures file, which already holds what zorzo-site adds to a post: `related:
  [<slug>, …]`, each a corpus post's base or a round folder's name, 1 to `RELATED_MAX` (3) for the 20 posts, in the
  order shown. Not "same series only": the series is already linked (previous, next, its page), and a round post or
  a lone post has no series. Not in the corpus front matter: corpus text.
- **The content sync refuses**, naming the file: `related` not a list of strings or empty (a post without related posts leaves the key out), the post itself, a duplicate, a
  slug that is neither a corpus post nor a round, more than `RELATED_MAX`. A post of the same series is allowed.
  Renaming a post in the corpus therefore fails the site's build until the figures files that name it follow, as a
  figures folder that names no post already does.
- **On the page:** `PostRelated.astro` (new), `nav.post-related` with the heading "Related posts" / "Posts
  relacionados" (`blog.related`, an `h2` with the id `related`, which joins `PAGE_IDS` in `src/lib/toc.mjs` so a
  prose heading can't take it, and no contents entry, as the series links have none) and a list of links,
  each the related post's title in the page's language; written after the series links and before the byline, in
  the article column, in the series links' style (`--rule` line above). A post without `related` writes nothing.
- **No post reached only from the index:** a post in a series is linked by its series page and its neighbours; a
  post outside a series must be named by another post's `related`. The real-content test holds this for the 20
  posts (AC3); a new lone corpus post added in zorzo-api with no zorzo-site change is not caught until the next
  zorzo-site CI run, an accepted gap: it costs a link, never a broken page, and failing Pages' build on a corpus merge
  for it would stop the deploy.

### Build checks: what fails the build, and where

- **The build checks every page** (`src/lib/search-check.mjs`, new): an integration listed after the sitemap's, in
  `astro:build:done`, runs `checkSite(dir)` on the output and throws, listing every finding (file and rule), when:
  an indexed page lacks exactly one canonical equal to its `og:url` and own URL; lacks exactly one JSON-LD script
  that parses, has `@context` `https://schema.org` and the `@graph` types of its kind with their properties
  (section "Structured data"; the kind read from the path: `/`, `/blog/`, `/blog/series/<slug>/`,
  `/blog/<slug>/`, and the same under `/pt/`); has an empty `<title>` or description, or one another page of its
  language has; is missing from the sitemap or its
  alternates differ from its `hreflang` ones; any page, the 404 pages included, lacks `twitter:card` or an `og:image`
  whose file is in `dist`; or when the sitemap lists a URL that is no indexed page, a 404 page has
  a canonical, JSON-LD, or a sitemap entry, or the feeds, `robots.txt` or `llms.txt` are missing. It runs on every
  build: the tests', CI's real build and Pages' deploy.
- **The content sync** (per figures file, naming it): the `searchTitle`, `keyword` and `related` refusals of AC1 and
  "Related posts"; the subtitle's existing limit.
- **The content tests** (`real-content.test.mjs`, repository YAML and strings, no build): each of the 20 posts has
  its texts and related posts; the home, blog and four series texts are present, within the lengths and carry their
  term; primary terms are unique per language; the lone posts are named by another. These hold the real content
  without making a new corpus post fail Pages' build.
- **Only the owner judges:** whether a term is the right one, whether a text reads well, is true to the post and
  answers the searcher's question, and the social card's look (the text check).
- **Values** (`src/lib/search-check.mjs`, named constants, recorded in zorzo-site's LLD): `SEARCH_TITLE_MAX_CHARS`
  60 (Google cuts a result's title by width, about 600 px, near 60 characters); `RELATED_MAX` 3. The description's
  limit stays `SUBTITLE_MAX_CHARS` 160 (F05-T12).
- A term "in" a text: the text contains the term, compared after `toLocaleLowerCase` in the text's language, accents
  as written (a Portuguese term carries its accents).

### The sitemap and `robots.txt`

- **Sitemap** (`@astrojs/sitemap` in `astro.config.mjs`): every indexed page in both languages with its alternates;
  no `lastmod` (the dates are in each post's `dateModified` and the feeds; a `lastmod` on some URLs only would be a
  second date source), no `changefreq` or `priority` (Google ignores both).
- **`robots.txt`** (`src/pages/robots.txt.js`, an endpoint, so the sitemap URL comes from `SITE`):
  `User-agent: *`, `Disallow: /api/`, `Disallow: /dash/`, `Disallow: /data/`, then `Sitemap:
  https://zorzo.dev.br/sitemap-index.xml`. Every crawler, the AI answer engines' included (GPTBot, ClaudeBot,
  PerplexityBot, Google-Extended), may read the pages: being cited is the task's goal. `/dash/` is kept off because
  its pages are the backend's (each crawl a request through the Tunnel to the VPS), its traces are visitors'
  questions that expire with retention, and it is no search page of this task; `/api/` and `/data/` are not pages.
  The pages still link the dashboard. Cloudflare Pages marks preview deployments `noindex` on its own.

### The feed

RSS 2.0 (`@astrojs/rss`), one per language, `/rss.xml` and `/pt/rss.xml`, since a reader subscribes in one language:
channel title "André de Castro Zorzo · Blog", description `blog.head.description`, link the language's blog index,
`<language>` `en` / `pt-BR`, an `atom:link rel="self"`. One item per post of that language (rounds and corpus
posts), newest first by its date (`updated`, or the round's date, at 00:00 UTC), with `title`, `link` and `guid` (the
page, a permalink), `pubDate`, `description` (the summary, else the title) and `category` (the series' name, when in
one). No full text (`content:encoded`): the page is the canonical reading place, and a feed copy of the HTML would need
its own pass for figures and the post rules. Atom discarded: RSS 2.0 is read by every reader and LinkedIn's and
Feedly's importers, and the library writes it. An empty blog gives a valid feed with no item.

### `llms.txt`

One file, `/llms.txt` (`src/pages/llms.txt.js`), in the llmstxt.org form: `# André de Castro Zorzo`, a `>` line
(`llms.summary`), then `## About` (the two home pages, the résumé PDF, the profiles and the two repositories), `##
Posts` (every English post, `- [title](url): description`, grouped by series in part order, lone posts after),
`## Posts em português` (the same for Portuguese), and `## Series` (each series page, both languages). Not a page, so
it holds both languages, each line in one. A `[` or `]` in a title is written `\[` / `\]`; text is one line. No
`llms-full.txt` and no Markdown copy per post: the pages are static HTML a crawler reads whole, and a second copy of
each post would be one more thing to keep in step.

### Keyword research (owner, 2026-12-16: the search texts matter most)

Done during implementation, before any text is written, and recorded in `keywords.md` in this folder.

- **Subjects:** the person (home page: name, role, stack, "remote"), the blog index, each series ("How this was
  built", "How the site is evaluated", "Reading the dashboard", "Understanding the code"), each lone post
  (`how-the-site-works`, the round post), and each part's own angle within its series.
- **Per language, separately:** English searched for the US and worldwide, Portuguese for Brazil; a pt-BR term is
  found by its own searches (Brazilians often search tech terms in English, or without accents), never translated
  from the English one.
- **Free sources only** (AGENTS.md "Costs"): Google Trends (trends.google.com: Explore → related queries and related
  topics, 12 months, per country; "Trending now" when a subject is current); Google's autocomplete and "People also
  ask" and "Related searches" on a results page (google.com in English, google.com.br in Portuguese); Bing's
  suggestions and related searches. The implementer reads them with the `browse` skill; a page that refuses
  automated reads is pasted by the owner. **Google Keyword Planner** (Google Ads → Tools → Keyword Planner, free with a
  Google Ads account and no campaign) gives monthly volume ranges and ideas per language and location: it needs the
  owner's login, so it is an **owner step**, asked at the start of the implementation: he exports the ideas per
  subject as CSV into this folder (`keyword-planner-<subject>.csv`) or pastes them in the chat. No campaign is ever
  created and nothing is paid. Without the export, the research goes on with the other sources, and `keywords.md`
  says the volumes are missing.
- **AI answers (GEO):** the question forms people ask an assistant ("how do I evaluate a RAG", "o que é um agente
  de IA"), taken from "People also ask", autocomplete's question forms and the related searches; the owner may paste
  what a free assistant's web UI answers for a few of them. Each post's summary answers its subject's main question
  in one sentence.
- **Choosing:** per page and language, one primary term: searched (it shows in at least one source), matching what
  the post really covers, and winnable by a personal site (the long tail over a head term a big site owns; the first
  results page is looked at). Never repeated across pages of one language.
- **`keywords.md`:** per subject and language, the seed terms, the terms found with their source and the date read,
  the volume range when the owner's export has it, the chosen term per page and why, and the corpus title or heading
  proposals. **Search Console** data (real queries and positions) exists only after the site is live: its first
  reading belongs to the post-launch step (decision "The live site").

### The texts, and the owner's text check

The implementer writes, from `keywords.md`: the home's, blog's and four series' head texts in both languages
(`src/i18n/*.json`, including `head.jobTitle`, `head.knowsAbout`, `head.ogImageAlt`, `llms.summary`), and for each of
the 20 posts `searchTitle`, `keyword`, a rewritten `subtitle` and `related` in its figures file. `text-check.md`
lists them per page and language with the default social card's image; the owner's verdict per page is recorded
there before the pull requests open (as F05-T12's visual check), and a "change" is applied and shown again.

### Edge cases

- A post without a figures file, or without `subtitle`: description and summary are its title, no subtitle line;
  without `searchTitle`, today's `<title>`; without a cover, the default card; without `related`, no list. It builds.
- A series of one part: no previous or next; its series page links it.
- An empty blog: the feeds have no item, `llms.txt` has no post line, the sitemap still lists the home pages and the
  blog index.
- A text with `<`, `&` or quotes: escaped by Astro in attributes, by the library in the feed, `<` in JSON-LD;
  `llms.txt` is plain text with brackets escaped.
- `/?lang=pt`: the same file, canonical `/`. A path without its slash redirects (existing) to the canonical URL.
- A related post renamed or removed in the corpus: the sync fails naming the figures file (above).
- Two pages of a language with one title or description: the build fails naming both files.

### The implementer's decisions

- The wording of every text within the rules and the owner's check; the default card's layout within the decision.
- Markup details of `nav.post-related` within the series links' style (pixel values within ±4 px).
- The order of the JSON-LD properties and nodes.

### Order of the work, and the pull requests

1. zorzo-site: the dependencies, the head, the structured data, the sitemap, `robots.txt`, the feeds, `llms.txt`,
   `related` and its component, the build check, the default card, and the tests on fixtures (AC1–AC3). In parallel,
   the owner's Keyword Planner export is asked for.
2. The keyword research → `keywords.md`. 3. The texts → `text-check.md` → the owner's check; the real-content tests
   green. 4. The review loop, the full verification.
5. Two pull requests: zorzo-site (code, texts, its LLD; medium tier) and zorzo-api (this plan's commit with
   zorzo-api's LLD, `keywords.md`, `text-check.md`, `off-site-checklist.md`, `review-nits.md` when there are nits;
   medium tier for the LLD text until approved with this plan, then low). zorzo-site merges first.
6. After the site is live: decision "The live site".

`off-site-checklist.md` (this folder, written in step 1, the task's "Off the site" list as checkboxes): Google Search
Console with a **Domain** property, verified by a DNS TXT record added in `infra/terraform/` (a small zorzo-api PR,
high tier, since Terraform owns the zone's records), then the sitemap submitted; Bing Webmaster Tools imported from
Search Console (no second verification); the site linked from the LinkedIn profile and posts, the GitHub profile
README and the public repositories' "Website" field; a republished post (dev.to: `canonical_url` in its front matter;
Medium: its import tool, which sets the canonical) only with the canonical link to the site.

## Files and interfaces

zorzo-site:

- `package.json` / `package-lock.json`: `@astrojs/sitemap` 3.7.7, `@astrojs/rss` 4.0.20 (devDependencies, exact).
- `astro.config.mjs`: `sitemap({ i18n: { defaultLocale: "en", locales: { en: "en", pt: "pt-BR" } }, filter })` and
  `searchCheck()`, in the order `notFoundPages`, `sitemap`, `searchCheck` (the check reads the sitemap written).
- `src/layouts/Base.astro`: canonical, `og:site_name`, `og:locale`, Twitter tags, the feed link, `jsonLd?: object`,
  `ogImage` required for every page (the default card when none is given), the 404's tags as decided.
- `src/lib/structured-data.mjs` (new): `person(locale)`, `homeGraph(locale, { photo })`, `blogGraph(locale)`,
  `seriesGraph(locale, series)`, `postGraph(locale, { … })`, `breadcrumbs(locale, trail)`, `jsonLdText(graph)`.
- `src/lib/search-check.mjs` (new): `SEARCH_TITLE_MAX_CHARS`, `RELATED_MAX`, `checkSite(dir)` → `string[]`, and the
  integration `searchCheck()`.
- `src/lib/og-image.mjs`: `defaultOgImage(locale)` → the card's `{ url, width, height, type, alt }`.
- `src/lib/blog.mjs`: `figuresOf` returns `searchTitle`, `keyword`, `related` (the related posts resolved to `{ slug,
  title }` in the locale); `feedPosts(locale)` → every post of the locale, newest first, `{ title, url, date,
  description, series }`, read by the feeds and `llms.txt`.
- `src/content.config.ts`: the figures schema's `searchTitle`, `keyword`, `related` and their refusals; "a figures
  file holds …" names the new keys.
- `src/pages/robots.txt.js`, `src/pages/rss.xml.js`, `src/pages/pt/rss.xml.js`, `src/pages/llms.txt.js` (new).
- `src/components/PostRelated.astro` (new); `CorpusPost.astro`, `BlogPost.astro` (title, description, JSON-LD,
  related); `BlogShell.astro` (passes `jsonLd`, `ogImage`, the description); `BlogIndex.astro`, `SeriesPage.astro`
  (head texts, JSON-LD); `HomePage.astro` (JSON-LD, the photo's URL); `NotFound.astro` (the default card).
- `src/i18n/en.json`, `pt.json`: `head.keyword`, `head.jobTitle`, `head.knowsAbout`, `head.ogImageAlt`, `blog.head`,
  `blog.seriesHead`, `blog.seriesFallback`, `blog.related`, `blog.crumbs`, `llms.summary`; `head.title` and
  `head.description` rewritten.
- `src/lib/toc.mjs`: `PAGE_IDS` gains `related`.
- `src/assets/og-default.png` (new), `tools/make_og_card.mjs` (new). `src/styles/styles.css`: `.post-related`.
- `src/content/figures/<base>/figures.yaml` (19) and the round's: `searchTitle`, `keyword`, `related`, `subtitle`.
- Tests: `tests/build/search.test.mjs` (new); `tests/build/content.test.mjs`, `tests/build/real-content.test.mjs`,
  `tests/build/site.test.mjs`, `tests/edge/routes.test.mjs`; `tests/fixtures/figures/notes-on-the-site/figures.yaml`
  and `tests/fixtures/rounds/2026-12-04-first-round/figures.yaml` gain `searchTitle`, `keyword`, `related`.
- `docs/lld.md` (written with this plan, "Documents updated").

zorzo-api: this folder's records (`keywords.md`, `keyword-planner-*.csv` when the owner exports, `text-check.md`,
`off-site-checklist.md`, `live-check.md` after launch, `review-nits.md`); `docs/lld.md`.

## Existing tests that change

- `tests/build/site.test.mjs`, "only the 404 pages are noindex and have no alternates": it counts `hreflang`
  alternates only (the feed link is also `rel="alternate"`), and expects one canonical on every indexed page and none
  on a 404 page.
- `tests/build/site.test.mjs`, "a post's cover is its og:image": a page without its own cover now has the default
  card as `og:image` (was: none).
- `tests/build/content.test.mjs`, "a post's figures": the empty-file refusal's message names the new keys.
- `tests/edge/routes.test.mjs`, "every other path is a static file and runs no function code": the five new paths
  join its list.

## Data change

None in any database. The figures files' new keys and rewritten subtitles are zorzo-site content, written in this
task; no corpus file changes.

## Documents updated

Written with this plan, through the `lld` skill's update mode:

- zorzo-site `docs/lld.md`: section 1 "Stack" (the two packages); section 2 "Modules" (the new modules, pages,
  component, asset and tool) and "Routes, one language per page" (a new "Search and previews" part, planned, F05-T16:
  the head, the structured data per page kind, the sitemap, `robots.txt`, the feeds, `llms.txt`, the build check);
  section 5 "Development data and tests" (the new fixture keys and tests); section 7 "Blog" (the figures file's
  `searchTitle`, `keyword` and `related` and their refusals; a post's title, description and related posts in
  "Output"; "Social preview": the default card instead of no `og:image`; the values; "Styles"; "Tests"); section 8
  "Assets and licenses" (the card, the two packages); section 9 "Edge function", "Static paths and 404" (the crawl
  files are static).
- zorzo-api `docs/lld.md`, section 5 "Published data", "Corpus posts on the blog": a new bullet "Search and previews"
  (planned, F05-T16): a post's search title, summary, primary term and related posts live in zorzo-site, not in the
  corpus; a post outside a series is named as related by another post; the pointer to zorzo-site's LLD. In "Covers
  and figures", a page without its own cover shows the site's default social card.
- zorzo-api `task.md`: Status "in progress".

## Decisions taken at approval (owner, 2026-12-16: "segue o recomendado")

- **The live site (AC4).** The code and records pull requests merge when ready, and the task stays "in progress".
  After launch (F05-T02's Registro.br step), the owner runs the off-site checklist and AC4, and a records pull request
  (`live-check.md`, the checklist ticked, a first Search Console reading in `keywords.md`) sets the task "done". No
  criterion changes. Discarded: splitting AC4 into a pre-launch code check and a launch check; holding the pull
  requests until the site is live.
- **AC5, the owner's text check, is a criterion** (added to `task.md` in this commit), so the check shows in the pull
  requests' criteria. Discarded: a plan step with no criterion.
- **The sitemap keeps the library's names**, `sitemap-index.xml` naming `sitemap-0.xml`, with `robots.txt` naming the
  index; the task's "Technical" bullet and AC1 now say "the sitemap (`sitemap-index.xml`)". Crawlers find it through
  `robots.txt` and Search Console, never by its name. Discarded: our own `/sitemap.xml` endpoint.
- **AC3's "the other posts of its series"** is proved by a post's previous and next links and its series line's link
  to the series page, which lists every part (all existing); the page doesn't change. Discarded: a list of every part
  at the end of each post.
- **`robots.txt`** keeps crawlers off `/api/`, `/dash/` and `/data/`, as decided above.
