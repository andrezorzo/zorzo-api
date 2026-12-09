---
status: accepted
---

# 0021 · The site is built by Astro into static files

`zorzo-site` gains a build step: Astro, in static output only (no server adapter), turns the pages, the
blog and the generated sections into the files Pages serves (ADR 0018). Posts and other Markdown live in
content collections whose schema refuses what the blog tool refuses today (a missing
`reviewed_by_owner: true`, a wrong `lang`); the blog's rules (raw HTML off, the token allowlist, the link
host check, tables read from the results files and never from the Markdown) move into Markdown plugins
with their tests. Shared layouts carry the home page, the blog and the corpus posts that F04-T09 to T13
add, in both languages. Each language has its own URLs (owner's decision, 2026-12-08): English at the root
(`/`, `/blog/<slug>`), the main audience's language, and Portuguese under `/pt/`, through Astro's i18n
routing with `hreflang` alternates. Every page holds one language, so a shared link opens in the language
it was shared in; the PT · EN switch is a link to the same page in the other language and works without
JavaScript. A small script at `/` sends a visitor whose browser asks for Portuguese, or who chose it
before, to `/pt/`; an explicit choice of English keeps them at `/`. The interface text the scripts draw
(the answer panel, steps, health) takes its language from the page's `lang`. The brain stays a vanilla ES module that Astro bundles as a client script, the
site still works without WebGL, and nothing loads from another origin (libraries and fonts stay vendored).
The front is not the showcase, so the choice is the one that leaves the least custom front code to keep.
Pages builds the site from its repository: a push to `main` deploys it and a pull request gets a preview.
The build clones zorzo-api, public, at `main` and records the commit it used in the deployed pages. A
corpus change merged in zorzo-api (its domain folder) calls the Pages project's deploy hook from a
zorzo-api workflow, so a reviewed post or FAQ change reaches the site without a site commit; the hook's
URL, the only secret, can start a build and nothing else. The brain and corpus data under `/data/` are
not part of the build: ingest publishes them when a corpus version is activated (ADR 0019). The browser
tests keep running in the site's CI, against a build.

Discarded: the Python generators with committed HTML (no build step, but each new kind of content needs
its own generator, templates and `--check`, and five post series are coming); Eleventy (Markdown and
layouts, but no typed content schema and no bundling of the client modules); Hugo (one binary and no npm
dependencies, but Go templates and no client-side bundling); a client-rendered framework (the pages are
content, and the answer UI already works without one); building in GitHub Actions and deploying with
`wrangler` (a zorzo-api token that can write to the site's repository to trigger it, and a Cloudflare
token that can deploy, where the hook needs neither); a rebuild only on a daily schedule (a merged post
waits up to a day); rebuilding when ingest activates a corpus version (a GitHub token on the VPS);
both languages on one page, switched in the browser (a shared link opens in the reader's browser language,
search engines see the two texts mixed, and with JavaScript off both show); both languages under a prefix,
`/en/` and `/pt/` (every visitor of the main audience pays a redirect at `/`).

Cost accepted: a Node toolchain and its npm dependencies now produce the deployed site, so the lockfile
and dependency updates join the review; what is deployed is no longer what is in the repository, and the
browser tests run against the build; the build reads zorzo-api's domain files (link hosts, corpus posts,
the FAQ sources) at `main`, so a site build can change pages without a site commit, and the recorded
commit is what makes it reproducible; a post can appear between its merge and the activation of the
corpus version the agent answers from; the blog tool's byte-stability check becomes a build check;
switching language loads the other page, so an answer on screen is lost (the conversation id can survive
in `sessionStorage`, so the next question still follows up); URLs are hard to change after launch, which
is why they are decided before it.
