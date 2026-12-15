---
doc_key: understanding-the-code-site-en
title: "Understanding the code, part 3: zorzo-site, the front"
kind: post
lang: en
authority: 2
source_url: https://zorzo.dev.br/blog/understanding-the-code-site/
updated: 2026-12-10
reviewed_by_owner: true
series: Understanding the code
part: 3
---
# A static build

zorzo-site is a static site built by Astro, configured in `zorzo-site/astro.config.mjs`, with no server of its own
(ADR 0021). Each page exists once per language, English at the root and Portuguese under /pt/.

The page files in `zorzo-site/src/pages/` are thin entries, one per language, and the page bodies live in
`zorzo-site/src/components/`; the page text is in `zorzo-site/src/i18n/`, and one layout,
`zorzo-site/src/layouts/Base.astro`, writes the language alternates and records the zorzo-api commit the build
read.

The one typeface, JetBrains Mono, is served from `zorzo-site/public/assets/fonts/`. The build reads zorzo-api
itself, never a copy: `zorzo-site/src/lib/zorzo-api.mjs` finds a checkout through `ZORZO_API_DIR` and reads only
its domain folder, for the allowed link hosts, the FAQ, the narrative and the posts.

A corpus change merged in zorzo-api starts a site build, so the pages follow the corpus with no change here. The
front and the backend live in two repositories (ADR 0010), and part 1 covers zorzo-api.

# Content from the corpus, and the blog

The blog has two sources. The model eval rounds live in `zorzo-site/src/content/rounds/`, one folder per round with
its results files and its text.

The corpus posts, this series included, are zorzo-api's corpus files of kind `post`, picked by their front matter:
`corpusPosts` at `zorzo-site/src/content.config.ts:338` is their collection, and its checks refuse a post the owner
hasn't reviewed, one missing its other language, or a broken series, so the build fails naming the file.

The Markdown rules are remark plugins in `zorzo-site/src/markdown/`:

- no raw HTML,
- no link outside the allowed hosts,
- and headings moved under the page's own.

`zorzo-site/src/lib/blog.mjs` turns the rounds and the posts into the blog's pages, each series in part order, and
the blog components draw them, with the series navigation in its own component.

# Boot and data

`zorzo-site/src/scripts/main.js` boots the page: the intro, then the published data, then the brain when the
browser can run it. The data comes from the backend, not from the build: `loadPublished` at
`zorzo-site/src/scripts/data/published.js:35` reads the manifest the ingest publishes and the corpus folder it
names, so a new corpus version reaches the brain with no site build.

The API client, `ask` in `zorzo-site/src/scripts/data/api.js`, sends the question with `fetch` and reads the stream
with its own small Server-Sent Events reader, `read` at `zorzo-site/src/scripts/data/api.js:83`: both line endings,
heartbeat comments skipped, a frame split across network chunks joined back. The format is a few lines, so no
library.

Each frame becomes an event the interface draws, a failure comes out as one error with a kind the interface turns
into a message, and the conversation id stays in session storage.

# The brain

The 3D brain is in `zorzo-site/src/scripts/scene/`, drawn with Three.js vendored in the site, so no request goes to
a CDN. Each chunk's region comes from its document kind, `REGION` at `zorzo-site/src/scripts/scene/layout.js:7`:

- résumé, narrative and FAQ in the frontal lobe,
- projects and repositories in the temporal lobe,
- site documents in the parietal lobe,
- posts in the occipital lobe.

`placeChunks` at `zorzo-site/src/scripts/scene/layout.js:30` gives a region's chunks its points in angular order,
so chunks close in meaning sit close on the surface. The surface is `zorzo-site/public/assets/data/brain.json`,
built from a 3D mesh, and `zorzo-site/public/assets/data/entities.json` lists the companies, technologies and
projects that light up when named.

Without WebGL, or with reduced motion, a still image replaces the brain and the rest works the same. The brain
model is derived from "Brain Model" by Nevit Dilmen (NIH 3D), under CC BY-SA 4.0.

# The interface

The interface is in `zorzo-site/src/scripts/ui/`. `startAsk` at `zorzo-site/src/scripts/ui/ask.js:25` runs the
question box:

- the example questions,
- the steps list drawn from the stream's events,
- and the answer panel, which draws each verified claim with its citations and opens a cited passage from the
  published corpus.

> Every text from the stream enters the page as text, never as HTML.

The other modules show the backend's health (online, degraded or offline), the intro and the navigation cards, and
fetch the Turnstile token on the first use of the box. `zorzo-site/src/scripts/i18n.js` holds the text the scripts
draw, in the page's language. The interface works the same when the brain is absent.

# The edge

The site is served by Cloudflare Pages, and one origin carries the pages, the API, the dashboard and the published
data (ADR 0019). `zorzo-site/public/_routes.json` is the hand-written list of the prefixes that run code, /api/,
/dash/ and /data/, each with a one-line entry in `zorzo-site/functions/` that imports its logic from
`zorzo-site/edge/`.

Every other path is a static file and runs nothing. Until the backend is wired, all three answer through `unwired`
at `zorzo-site/edge/unwired.js:7`, a 503 the front reads as offline; the backend will sit behind a Cloudflare
Tunnel (ADR 0018).

`zorzo-site/wrangler.toml` holds the function's runtime config, the same in production and in the tests, all on
Cloudflare's free plan (ADR 0020).

# Tools and tests

`zorzo-site/tools/` holds the scripts that build the brain data and the still image, record test streams from the
real API, serve the built site locally with the API and the dashboard behind one origin, and fetch zorzo-api's
domain folder for CI.

`zorzo-site/tests/` has three kinds of tests:

- build tests that run Astro on fixture content and expect each refusal to name its file,
- Playwright browser tests against recorded streams and the published data of the test corpus,
- and edge tests that run the functions in Pages' local runtime.

Every recorded stream is checked against a copy of zorzo-api's stream schema that the stream recorder refreshes.
