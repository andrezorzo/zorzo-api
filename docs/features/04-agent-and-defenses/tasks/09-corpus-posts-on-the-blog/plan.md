# Plan for F04-T09: Corpus posts on the blog

Task: [task.md](task.md) · Spec: [spec.md](../../spec.md) · PRD: [prd.md](../../prd.md)

A corpus document of kind `post` is also a page on the site's blog. It is an `en`/`pt` pair `<base>-<lang>`, like
the other corpus documents. The ingest takes it like any document, and the agent searches and opens it like any
document. Two optional front matter fields, `series` and `part`, place a post in a series. zorzo-site's Astro build
reads the pair from the zorzo-api checkout it already reads for the FAQ and the narrative, and writes
`/blog/<base>/` and `/pt/blog/<base>/` from the file at every build, with no copy kept in zorzo-site.

Images live in zorzo-site, in a figures file per post that names the section each image closes. The corpus file
holds none, and the ingest refuses an image in any document's text. The first post, "How the site works", absorbs
the five `site_doc` pairs the owner mapped to it (spec "Notes"). It gets one golden case per language.

The task builds on F05-T01's Astro blog (zorzo-site `docs/lld.md`, "7. Blog"), not on the retired
`tools/build_posts.py` the task text named (decision 1).

## Criteria

### AC1

**Mark:** integration test

**Scenario:** Given the fixture corpus plus a post pair, ingested into a fresh database (`EMBEDDER=fake`,
`APP_ENV=local --activate`). The pair is `notes-on-the-site-en` and `-pt`, kind `post`, `series` and `part` set,
`source_url` its blog page. Then:

- **Ingest:** the run activates the version with both posts in `documents`, kind `post`, and their chunks.
- **Search:** a tool intent's `search_corpus` with kind `post` returns chunks of the English post only, the pair
  rule keeping the question's language. With no kind, the search may also return them.
- **Open:** `get_document` with `notes-on-the-site-en` returns that document's chunks in order, and the answer's
  claims cite them.
- **Other documents unchanged:**
  - The fixture's three documents have the same chunks, kinds and hashes as an ingest of the fixture corpus
    alone.
  - Every existing test of the gate (`test_gate.py`), the ingest command (`test_ingest.py`) and the tools
    (`test_tools.py`) passes with no change.
  - The site's existing build tests pass with no change (AC2).

**Planned test:**

- Integration, `tests/api/test_tools.py`, "a post pair is searched by search_corpus and opened by get_document
  like any other document".
- Integration, `tests/ingest/test_ingest.py`, "a post pair with its series ingests and leaves the other documents
  as they were".

### AC2

**Mark:** integration test (zorzo-site build test)

**Scenario:** Given a fixture zorzo-api checkout whose corpus holds:

- the fixture FAQ and narrative;
- a post pair `notes-on-the-site-en` / `-pt`;
- a `site_doc` pair.

When `astro build` runs on it with the fixture rounds:

- **Pages:** `/blog/notes-on-the-site/` and `/pt/blog/notes-on-the-site/` exist, each in its language. Each has
  the post's title as `h1`, its `updated` date, and its prose from the corpus file with `#` as `h2` and no heading
  ids. Each has the hreflang alternates of every page and no results table.
- **Other documents:** the `site_doc` pair has no page, and the home page's FAQ and narrative are as before.
- **No copy:** a second build, after one sentence of `notes-on-the-site-en.md` is changed in the checkout and
  committed, shows the new sentence on the English page. zorzo-site's diff holds no post text (human check in the
  PR).

The `--check` half the criterion had is gone with the Astro build (decision 1).

**Planned test:** Build, `tests/build/site.test.mjs`, describe "corpus posts":

- "a corpus post is a page in each language, built from the corpus file";
- "a changed corpus file changes its page at the next build";
- "a corpus document that isn't a post is no blog page".

### AC3

**Mark:** integration test

**Scenario:** Given the fixture checkout of AC2, when `notes-on-the-site-pt.md` has `reviewed_by_owner: false`
(and, in a second case, no `reviewed_by_owner` key), then `astro sync` exits non-zero with an error naming
`notes-on-the-site-pt.md`.

On the ingest side, the existing `test_rejects_an_unreviewed_document` already writes a `kind: post` document
and expects the candidate rejected. It is kept as is and named in the PR.

**Planned test:**

- Build, `tests/build/content.test.mjs`, describe "a corpus post", "refuses a corpus post with
  reviewed_by_owner false" and "… missing".
- Integration, `tests/ingest/test_ingest.py`, `test_rejects_an_unreviewed_document` (existing).

### AC4

**Mark:** integration test

**Scenario:**

1. **The page shows an image.** Given the fixture checkout of AC2 and a fixture figures file for
   `notes-on-the-site`, `figures.yaml`, next to a small PNG. It places the image at the end of the section headed
   "The gate" in English and "O portão" in Portuguese, with alt text in each language. When the site is built,
   each language's page shows one `figure` with an `img` that has the alt text, `width`, `height` and
   `loading="lazy"`. The figure comes after that section's last paragraph and before the next `h2`. The corpus
   files hold no reference to the image.
2. **A broken figures file fails the build.** `astro sync` fails, naming the figures file, when:
   - a figure names a section the post doesn't have in one language;
   - its image file is missing;
   - its alt text is empty;
   - the figures folder names no corpus post.
3. **The corpus holds no image.** Given a corpus document whose text has a Markdown image (`![…](…)`), a reference
   image (`![…][…]`) or an `<IMG` tag, the ingest gate reports the file with the rule "image in the text", and the
   candidate is rejected with no document written. With no passage able to hold one, no citation of a post carries
   an image.

**Planned test:**

- Build, `tests/build/site.test.mjs`, "a figure from zorzo-site closes its section in each language".
- Build, `tests/build/content.test.mjs`, describe "a post's figures": one case per refusal above.
- Unit, `tests/ingest/test_gate.py`, "an image in a document's text is a finding" (parametrized over the three
  forms).
- Integration, `tests/ingest/test_ingest.py`, "rejects a document with an image in its text".

### AC5

**Mark:** integration test

**Scenario:**

1. **The series shows on each page.** Given a fixture series of two post pairs. `series-one-en` / `-pt` is part 1
   and `series-two-en` / `-pt` is part 2. The series is "A fixture series" in English and "Uma série de teste" in
   Portuguese. When the site is built, then in each language:
   - each page shows the series name and "part 1 of 2" or "part 2 of 2", in the page's language;
   - part 1 links to part 2 as next, and has no previous link;
   - part 2 links to part 1 as previous, and has no next link;
   - every link stays in the page's language (`/pt/blog/…` on a Portuguese page).

   A post outside the series shows neither.
2. **A broken series fails the build.** `astro sync` fails, naming the file, when:
   - two posts of one series in one language have the same `part`;
   - the parts of a series skip a number;
   - the two files of a pair have different parts;
   - an English series' Portuguese twins carry two different series names;
   - a file has `series` without `part`, or the reverse.

   The ingest also refuses a lone `series` or `part`, or a `part` below 1.

**Planned test:**

- Build, `tests/build/site.test.mjs`, "a series shows its name and links its parts in order in each language".
- Build, `tests/build/content.test.mjs`, describe "a corpus post's series": one case per refusal.
- Unit, `tests/ingest/test_gate.py`, "a series needs its part and a part its series" and "a part below one is
  refused".

### AC6

**Mark:** human review

**Scenario:** In the task's PRs, the reviewer opens `post-review.md` in the task folder and finds:

- **The commit reviewed:** the zorzo-api commit of `how-the-site-works-en.md` and `how-the-site-works-pt.md` that
  André reviewed. Both files have `reviewed_by_owner: true`, and André's verdict is written per language.
- **The coverage table:** each section of the five absorbed `site_doc` pairs (spec "Notes") against the post's
  section that now carries its facts, or "dropped" with André's call. With the pairs removed (decision 2), no fact
  leaves the corpus unless he dropped it.
- **The sources:** each section names the HLD and LLD sections and the code it was drafted from, and every rule
  value the post states has a row in `test_corpus_values.py` (F01-T18's rule).

`manual-check.md` records the real site built with `npm run build` on that zorzo-api commit. It has screenshots
at 1536, 820 and 390 px and in Portuguese at 390 px, and André's verdict. The screenshots show that:

- `/blog/` and `/pt/blog/` list "How the site works" in its language, in two lists (decision 4);
- the post page reads cleanly;
- nothing scrolls sideways at 360 px.

### AC7

**Mark:** document

**Scenario:** The reviewer opens `golden.yaml` and finds `en-how-the-site-works` and `pt-how-the-site-works`.
Each asks how the site works and expects `how-the-site-works-<lang>` among its sources. Their question text is
approved by André (decision 5). The existing
`test_the_zorzo_eval_set_cites_only_the_real_corpus` holds every expected source to the real corpus.

Then the reviewer opens `eval-run.md` in the task folder. For the real corpus, ingested locally as a candidate
with the real embedder, it records:

1. a `--layer retrieval` run (no provider call) with the two cases' recall at `RERANK_TOP_N`;
2. the run that proves "passes it", a `--dataset golden` run with the real models that the owner authorized
   (decision 5), with:
   - the command and corpus version;
   - the eval set version;
   - the time and cost (the OpenRouter key's usage before and after, as F02-T15's `eval-run.md` does);
   - each of the two cases passing by LLD "6.12 Eval run", "Pass".

### AC8

**Mark:** human review

**Scenario:** In the zorzo-api PR, the reviewer finds that the five absorbed pairs are removed from the corpus
(decision 2):

- `site-overview`, `site-pipeline`, `site-verification`, `site-defenses`, `site-privacy`.

Then:

- **Golden cases:** the 12 cases that expected one of them expect `how-the-site-works-<lang>` in its place,
  keeping their other sources:
  - `en-retrieval`, `en-unsupported-claim`, `en-hosting-cost`, `en-ip-stored`, `en-rate-limit`,
    `en-ai-written-code`;
  - `pt-answer-cache`, `pt-budget-out`, `pt-questions-retention`, `pt-backend-stack`, `pt-brain-lights`,
    `pt-conversation-memory`.

  A case that would list the post twice lists it once.
- **No dataset cites a removed key:** no other dataset cites a removed `doc_key`. The existing real-corpus test
  fails if one does.
- **Corpus values:** `test_corpus_values.py`'s rows of the removed documents point to `how-the-site-works`, with
  the post's sentences.
- **LLD pointers:** the LLD's pointers to `site-privacy-*.md` point to the post ("Updated documents").

### AC9

**Mark:** document

**Scenario:** The reviewer opens zorzo-api `docs/lld.md` and finds what this plan's "Updated documents" lists:

- In "3. Cross-cutting implementation concepts", "Configuration", "Domain values": zorzo's `post` kind is the
  only mark of a blog post.
- In "6.1 Corpus version": the `series` and `part` fields and the refusal of an image in the text.
- In "5. Interfaces", "Published data": a new "Corpus posts on the blog" paragraph.

In zorzo-site `docs/lld.md`, "7. Blog", the reviewer finds:

- the corpus posts as input;
- their refusals, pages and series;
- the figures;
- the index layout.

"6. Corpus sections", "1. Stack" and "5. Development data and tests" follow.

## Contract

No API route, stream event or table changes: the ingest stores no new column (`series` and `part` are not stored,
since the agent doesn't read them), and the published data keeps its shape. The interfaces below are the
corpus file and the site's build.

### Corpus document front matter · altered (zorzo-api, `rag_core.ingest.frontmatter`)

| Item | Before | After |
| --- | --- | --- |
| `series` | refused (unknown key) | optional, a non-empty string: the series name in the document's language |
| `part` | refused (unknown key) | optional, an integer from 1: the document's place in its series |
| `series` / `part` together | — | both or neither; the finding names the missing field (`invalid front matter (part)`) |
| Body | any Markdown | an image (`![` or an `<img` tag, any case) is a finding, "image in the text", for every document |

The ingest gives the kind `post` no rule of its own: it is a kind of zorzo's `document_kinds`, as today.

### Corpus post · new (zorzo, read by zorzo-site's build)

What the site's build requires of a document of kind `post`, beyond the ingest's rules:

| Item | Rule |
| --- | --- |
| `doc_key` | `<base>-<lang>`, with `lang` the file's own; `<base>` is the URL slug |
| Pair | both `<base>-en` and `<base>-pt` exist, both of kind `post` |
| `reviewed_by_owner` | `true` |
| `title` | non-empty: the page's `h1` and `<title>` |
| `updated` | required, written `YYYY-MM-DD`: the date the page shows |
| `source_url` | exactly `https://zorzo.dev.br/blog/<base>/` (`en`) or `https://zorzo.dev.br/pt/blog/<base>/` (`pt`) |
| `series`, `part` | the pair's two files have the same `part`; in one language a series' parts are 1 to n, each once; one series' twins share one name per language |
| Body | the blog's post rules: no raw HTML, links only to `link_hosts`; `#` is the top section level, with no heading repeating the title |
| `<base>` | not equal to a round folder's name |

### Blog pages · new (zorzo-site, static)

| Path | What it is |
| --- | --- |
| `/blog/<base>/`, `/pt/blog/<base>/` | `200 text/html`: the bar, the `updated` date, the title, the series line and links when the post has a series, the prose with its figures |
| `/blog/`, `/pt/blog/` | altered: the corpus posts listed apart from the rounds (decision 4) |
| `/blog/<round>/`, `/pt/blog/<round>/` | unchanged |

### Figures file · new (zorzo-site)

`src/content/figures/<base>/figures.yaml` (or the folder `SITE_FIGURES` names, for the tests), with its images in
the same folder:

| Field | Type | Rule |
| --- | --- | --- |
| `figures` | list, at least one | in page order |
| `figures[].image` | path relative to the file | an image file Astro's image pipeline reads (PNG, JPEG, WebP, AVIF or SVG); missing fails the sync |
| `figures[].section` | `{en, pt}`, non-empty strings | the text of a top-level heading of the post in that language; the figure closes that section |
| `figures[].alt` | `{en, pt}`, non-empty strings | the `alt` text |
| `figures[].caption` | `{en, pt}`, optional | a `figcaption` |

## Contract verification

- Front matter `series` and `part`, both or neither, `part` from 1: AC5 (gate unit tests).
- The image refusal in any document: AC4 (gate unit test, ingest rejection).
- A post ingested, searched and opened like any document; other documents unchanged: AC1.
- Corpus post rules: review flag AC3; pair, `source_url`, `updated`, slug clash and post Markdown rules: AC2's
  build plus the "a corpus post" refusals in `content.test.mjs` (one case each). They carry no criterion of their
  own, since each one only keeps a broken file off the site.
- Series rules and the series line and links: AC5.
- Blog pages per language, generated from the corpus file, `site_doc` not paged: AC2.
- The index listing: AC6 (the real build) and the build test "the index lists the corpus posts apart from the
  rounds" (no criterion of its own; its layout is decision 4).
- Figures file and its refusals: AC4.

## Decisions

- **No library to choose for infrastructure.** The task builds no client, retry, queue or cache. The pieces it
  uses already exist:
  - **Markdown:** Astro's content layer and our remark plugins.
  - **Front matter:** `@astrojs/markdown-remark`'s `extractFrontmatter` and `yaml` 2.9.1, both in the lockfile.
  - **Images:** Astro's image pipeline (`astro:assets` `<Image>`, the default `sharp` service). `sharp` 0.35.6 is
    already in zorzo-site's lockfile as Astro's optional dependency, with its Linux binaries, so no dependency
    is added.

  Checked in the installed Astro 7.4.13:
  - YAML data entries are supported (`core/config/settings.js`, `.yaml`/`.yml`);
  - a content-layer schema's `image()` resolves a path relative to the entry's file (`content/utils.js`,
    `getEntryData`).

  A custom image step (copying files from `public/`, writing width and height by hand) is rejected: Astro already
  sets the dimensions and hashes the file.
- **The kind `post` is the mark (owned decision).**
  - `post` is already in zorzo's `document_kinds`. Using it needs no new marker, and "is it a post?" has one
    answer in one field.
  - The site selects corpus files by `kind: post` read from their front matter, never by file name. So a document
    of any other kind is never rendered by the blog, and AC1's "render exactly as before" holds by construction.
  - Rejected: keep `site_doc` and add a `post: true` field. That is a second marker for the same fact, it leaves
    the `post` kind dead, and it adds a core field for a site concept.
  - Cost: a `search_corpus` call with kind `site_doc` no longer finds the explanation of the site. So
    `KIND_LABELS["post"]` changes from "his posts" to "posts about how this site, its code and its AI agent work,
    also on its blog". `about_system` reads every kind, so its retrieval is unaffected. AC7's golden cases measure
    it.
- **Series in the front matter, not in zorzo-site (owned decision).** `series` (the name, in the file's language)
  and `part` (from 1) sit in the corpus file.
  - A post joins or leaves a series with no zorzo-site commit, as ADR 0021 wants for corpus changes.
  - The owner reviews the order with the text.
  - The ingest checks only their shape, since the core is the same for any domain (ADR 0011). The cross-file
    rules (gaps, repeats, a pair's parts) are the blog's, so they live in the site's build.
  - Rejected: a `series.yaml` in zorzo-site listing doc_keys in order. It keeps the core untouched, but every
    series change would need a site commit and a second review.
- **Not stored.** `series` and `part` go into no table. The agent doesn't use them, and a column would be a
  migration (high tier) for nothing.
- **The image refusal applies to every document,** not only to posts.
  - The core doesn't know which kind is a post, and the spec's rule ("the corpus text stays text") holds for any
    passage.
  - No document of the real corpus or the test fixtures has an image today (checked with grep), so nothing that
    ingests now is refused.
  - Like the PII pass, it fails closed on the text: an escaped `\![` written as prose is reworded.
- **The URL is the pair's base.** `doc_key` `how-the-site-works-en` gives `/blog/how-the-site-works/`, and the
  Portuguese page keeps the same slug under `/pt/` (ADR 0021: `/blog/<slug>`, one URL per language).
  - One dynamic route, `src/pages/blog/[slug].astro` (and its `pt` twin), replaces `[round].astro`. Its
    `getStaticPaths` merges rounds and corpus posts.
  - A slug equal to a round's name fails the build, naming both files.
- **`source_url` is the post's page in its language.** The front's citations and `/dash/sources` then open the
  post on the blog. The build refuses any other value, so a citation never points at a wrong page.
  - Until production exists the URL doesn't resolve, as for every document today.
  - A post can appear on the blog before the corpus version holding it is activated (ADR 0021, accepted cost).
- **Post Markdown rules apply to corpus posts.** Today a file in the corpus folder is a section (lenient: raw HTML
  becomes text, a foreign link loses its link). After this task:
  - only the four FAQ and narrative files are sections;
  - every other file is a post, so a corpus post gets the post rules (`#` to `h2`, raw HTML and foreign links fail
    the build);
  - a file the build doesn't expect still gets the stricter rules.

  `modeOf` reads the section files' paths, not the corpus folder.
- **A post's body starts below its title:** its sections are `#`, like a round's post. The page writes the
  title as `h1`, and the chunker already puts the title first in every heading path. "How the site works"
  follows this, and the existing site documents' "# How this site works — …" first heading is not copied.
- **Figures are placed by the page.** The post's rendered HTML is split before each `<h2>`. The post rules leave
  no raw HTML, and text is escaped, so a literal `<h2>` in prose can't split it. Each figure is written at the end
  of the section whose heading text it names in that language. A heading match, not a position, keeps a figure
  with its section when the text above it changes. A renamed heading fails the build, so a figure never lands
  in the wrong place silently.
- **The date shown is `updated`.** The site requires it for a post, while the core keeps it optional. It is read
  as written, like a round's `date`.
- **No `--check`.** With no committed HTML there is nothing to fall behind. A merged corpus change starts a site
  build through `site-rebuild.yml` (F05-T02, LLD "Published data"), as for the FAQ. F05-T05 reports a failed
  build. A Pages build that fails keeps the previous deployment.

  Accepted risk: a zorzo-api PR can merge a post that breaks a blog-only rule (a skipped part, a wrong
  `source_url`). zorzo-api's CI doesn't build the site, so this surfaces at the site build, not in the PR. The
  implementation PR's checklist runs `ZORZO_API_DIR=<branch checkout> npm run build` in zorzo-site before a post
  merges.
- **The browser tests don't see the real posts.** `npm run build:test` reads the real zorzo-api checkout, so once
  the post merges, `dist-test/` has it. The corpus posts list has its own class, so `blog.spec.ts`'s
  `.post-list` assertions (the fixture rounds) are unaffected. The corpus post fixtures live apart from
  `tests/fixtures/zorzo-api/`, copied in only by the new build tests, so the existing build tests are unchanged.
- **The post's front matter:** `doc_key` `how-the-site-works-<lang>`, kind `post`, `authority` 2 (as the site
  documents it replaces), `source_url` its page, `updated` the review date, no series (decision 3).
- **Drafting.** Claude drafts both languages from the HLD, the LLD, the code and the five absorbed documents. André
  reviews them, and only then is `reviewed_by_owner: true` set. The post holds no interview questions or prepared
  answers (spec).
- **PR order:** zorzo-api first, then zorzo-site.
  - zorzo-api carries the core fields, the gate rule, the label, the post, the corpus removals, the eval cases, the
    LLD text and the task records.
  - zorzo-site's CI builds on zorzo-api `main`, so the real post must be there. Today's site ignores `kind: post`
    files, so the zorzo-api merge breaks nothing in between.
- **Sibling plans.** F05-T02 adds `site-rebuild.yml` and edits LLD "Published data" next to the paragraph this plan
  adds (possible text collision, no shared decision). F02-T16 targets the privacy and overview passages this task
  absorbs, and its AC2 now points to the post (decision 2).
- **Decision 1 (owner, 2026-12-09): AC2 and AC3 follow the Astro build.** They named the retired blog tool and
  its `--check`. The task now reads, with its "Decisions consumed" bullet naming the Astro blog (zorzo-site LLD
  "7. Blog"):
  - **AC2** · zorzo-site's Astro build writes one static page per post from the zorzo-api corpus file, in both
    languages, with no copy of the post's text kept in zorzo-site; a build on a changed corpus file writes the
    changed page.
  - **AC3** · The site build refuses a post whose file lacks `reviewed_by_owner: true`, as the ingest does, so
    an unreviewed post reaches neither the agent nor the blog.

  "The build is the check" (zorzo-site LLD "7. Blog") and the deploy hook replace the staleness check.
- **Decision 2 (owner, 2026-12-09): the five absorbed pairs are removed.** The mapping was approved on 2026-12-06
  (spec "Notes"): `site-overview`, `site-pipeline`, `site-verification`, `site-defenses`, `site-privacy`.
  - One text per fact, so the post and the old documents can't drift, and future edits (F02-T16's providers)
    happen once. Two documents with the same fact can't take two of the `RERANK_TOP_N` passages: the pair rule
    only merges `<base>-en`/`-pt`, not the old document and the post.
  - What follows: the 12 golden cases retargeted (AC8), the corpus-values rows moved, the LLD's privacy-page
    pointers rewritten, and F02-T16's AC2 retargeted to the post (owner-approved, edited in this plan commit). The
    post must carry every fact the cases and the corpus-values test need.
  - The post states the providers as `config/models.yaml` has them when it is drafted, since it is drafted from
    the LLD and the config. F02-T16 keeps the footer, the choice of a providers test and its run.
  - Rejected: (b) keep them. No churn now, but two texts would state the same values, and the corpus-values test
    would hold both.
- **Decision 3 (owner, 2026-12-09): one post within `get_document`'s cap.** The five absorbed bodies hold 15,249
  characters in English and 16,776 in Portuguese, about 3,812 and 4,194 tokens by the chunker's estimate
  (`CHARS_PER_TOKEN` 4), against `CONTEXT_MAX_TOKENS` 2,500.
  - The post aims at about 10,000 characters per language. Overlaps are written once: session TTL is in pipeline
    and privacy, the cache in verification and privacy, the budget in defenses and pipeline.
  - What goes is the owner's call per fact, in the coverage table (AC6). `get_document` then opens the post whole,
    and AC6 and AC7 read as written.
  - Rejected: (b) one post with everything, since `get_document` would return only its first chunks, about 65% in
    English; (c) a short series, since AC6 and AC7 name one document.
- **Decision 4 (owner, 2026-12-09): the blog index has two lists.**
  - First the corpus posts, newest `updated` first, with a series shown as its name and its parts in order, placed
    by its newest part. Then the rounds, newest first. The posts are lasting explanations and the rounds a dated
    log, so mixing them would bury the explanations as rounds accumulate. `blog.spec.ts` and the existing index
    build test stay valid.
  - The strings:
    - headings "How it works" / "Como funciona" and "Model rounds" / "Rodadas de modelos";
    - a post's date line, "Updated {date}" / "Atualizado em {date}";
    - the series line, "{series} · part {n} of {m}" / "{series} · parte {n} de {m}";
    - the series links, "Previous" / "Anterior" and "Next" / "Próximo".
  - The blurb ("Build notes: …") and "First post coming soon" stay. The note shows only with neither posts nor
    rounds.
  - Rejected: (b) one list, newest first, which would need the browser build on the fixture zorzo-api.
- **Decision 5 (owner, 2026-12-09): AC7's run is a free retrieval run, then a golden run the owner authorizes.**
  Eval runs call the paid entry first (F02-T15). F02-T15's full run cost US$0.105 for 218 cases (its
  `eval-run.md`).
  - First a `--layer retrieval` run with no provider call. Then a `--dataset golden` run with the real models (42
    cases, not stored), started only once the owner authorizes it and recorded with its cost. By case count it is
    about a fifth of a full run.
  - The activating run stays the owner's step at publish time, as in F01-T16.
  - Rejected: (b) a full pre-release run now, which costs more and needs F02-T15's failures fixed first; (c)
    retrieval only, which would need new AC7 text.
  - The eval-text changes, approved:
    - **The two golden questions:** "How does this site work, from the question I type to the answer I get?" /
      "Como este site funciona, da pergunta que eu digito à resposta que recebo?"
    - **The `tools` cases:** `en-site-whole` and `pt-site-whole` gain `args: {get_document:
      how-the-site-works-<lang>}`, since one document is now clearly right.
- **Decision 6 (owner, 2026-12-09): the first post ships with no image.** The mechanism is proven on the fixtures
  (AC4), and the first real figure comes with a later post. Rejected: (b) a diagram of a question's path, which
  needs a hand-made SVG or a new Mermaid renderer dependency.

## Files and interfaces

zorzo-api:

- `packages/core/src/rag_core/ingest/frontmatter.py`: `DocumentMeta.series: str | None` (min length 1) and
  `part: int | None` (≥ 1), with `_series_has_a_part` (both or neither; the error names the missing field, as
  `_project_has_a_link` does).
- `packages/core/src/rag_core/ingest/gate.py`: `_images(body: str) -> list[str]`, called in `check` for every
  document, with the rule `image in the text (the corpus stays text)`.
- `domains/zorzo/src/domain_zorzo/tools/search_corpus.py`: `KIND_LABELS["post"]`.
- `domains/zorzo/src/domain_zorzo/corpus/how-the-site-works-en.md` and `-pt.md` (new; drafted by Claude, reviewed
  by André).
- `domains/zorzo/src/domain_zorzo/corpus/site-{overview,pipeline,verification,defenses,privacy}-{en,pt}.md`:
  removed (decision 2).
- `domains/zorzo/src/domain_zorzo/evals/golden.yaml`: two new cases, and the 12 cases' sources change (decision 2).
- `domains/zorzo/src/domain_zorzo/evals/tools.yaml`: the two `site-whole` cases' `args` (decision 5).
- `tests/ingest/test_gate.py`, `tests/ingest/test_ingest.py`, `tests/api/test_tools.py`: the cases of AC1, AC3,
  AC4 and AC5.
- `tests/ingest/test_corpus_values.py`: rows moved to the post (decision 2).
- Task folder: `post-review.md`, `eval-run.md`, `manual-check.md` with its screenshots, `review-nits.md`.

zorzo-site:

- `src/lib/zorzo-api.mjs`: `corpusPostFiles(): string[]`, the corpus files whose front matter `kind` is
  `post` (read with `extractFrontmatter` and `yaml`); `sectionFiles(): string[]`, the four FAQ and narrative paths.
- `src/content.config.ts`: the `corpusPosts` collection, which globs `corpusPostFiles()`. Its loose schema checks
  `doc_key`, `title`, `kind: post`, `lang`, `reviewed_by_owner: true`, `updated`, `source_url`, `series` and `part`,
  letting the ingest's other keys through. A loader step checks the lang and suffix, the written date and
  `source_url`, and an `after` step checks the pairs, the series and the slug clash with rounds. Also the
  `figures` collection, which globs `*/figures.yaml` under `SITE_FIGURES` (default `src/content/figures`) with an
  `image()` schema. Its `after` step checks the slug and the section headings against the posts.
- `src/lib/blog.mjs`: `corpusPosts()` gives `[{slug, date, posts: {en, pt}, series: {name: {en, pt}, part, of,
  prev, next} | null}]`. `blogPaths(locale)` merges rounds and posts for `getStaticPaths`, refusing a clash.
  `figuresOf(slug)`.
- `src/pages/blog/[round].astro` and `src/pages/pt/blog/[round].astro`: renamed `[slug].astro`, rendering
  `BlogPost` for a round or `CorpusPost` for a post.
- `src/components/CorpusPost.astro` (new): the bar, the date line, the title, the series line and links
  (`SeriesNav.astro`, new), and the prose split at `<h2>` with each figure (`<Image>`) closing its section.
- `src/components/BlogIndex.astro`: the two lists (decision 4).
- `src/markdown/allowlist.mjs`: `modeOf(file, sectionFiles)`. `headings.mjs` and `links.mjs` take `sectionFiles`
  in place of `corpusDir`. `astro.config.mjs` passes them.
- `src/i18n/en.json`, `pt.json`: the strings of decision 4.
- `src/styles/styles.css`: the corpus posts list, the series line and links, `.post figure` (fits 360 px).
- `tests/fixtures/corpus-posts/` (new): the AC2 post pair, the AC5 series, a `site_doc` pair.
  `tests/fixtures/figures/notes-on-the-site/` (new): `figures.yaml` and a small PNG.
- `tests/build/helpers.mjs`: `fixtureApi({ posts })` copies the corpus post fixtures in before the commit, and
  `astro()` passes `SITE_FIGURES`.
- `tests/build/site.test.mjs`, `tests/build/content.test.mjs`: the new describes.
- `docs/lld.md`, `AGENTS.md` (the "Add a blog post" row gains the corpus post and the figures file).

## Existing tests that change

- `tests/ingest/test_corpus_values.py`: the `Stated` rows of `site-defenses`,
  `site-pipeline`, `site-privacy` and `site-verification` name `how-the-site-works`, with the post's English and
  Portuguese sentences. Same keys and owners. A value the post no longer states loses its row, and
  `post-review.md` records that.
- `golden.yaml`'s 12 cases (data, not a test file). The real-corpus test is unchanged and
  checks them.

None in zorzo-site:

- the corpus post fixtures are copied only by the new tests;
- `[round].astro` becoming `[slug].astro` keeps every URL;
- the `modeOf` change keeps the FAQ and narrative as sections.

## Data change

- **Corpus:** the "How the site works" pair (new), and the five absorbed pairs removed (decision 2). This is a
  new corpus version: activating it in production needs a passing pre-release run of that version, the owner's
  step (LLD "6.1").
- **Eval set:** two golden cases, the retargeted sources, and the `tools` args (decision 5). The eval set version
  changes, so earlier runs no longer qualify for activation (LLD "6.1"). André approved the question texts
  (decision 5).
- **Local runs:** the AC7 retrieval run uses a local candidate of the real corpus with the real embedder and no
  provider call. The models run happens only with the owner's authorization (decision 5).

## Updated documents

Applied in the plan commit (the owner approved the text, 2026-12-09).

- `docs/lld.md`, header: the date becomes 2026-12-09.
- `docs/lld.md`, "3. Cross-cutting implementation concepts", "Configuration", "Domain values": after the
  `document_kinds` sentence, add:

  > zorzo's `post` kind marks a document that is also a page of the site's blog (section 5, "Published data",
  > "Corpus posts on the blog"; F04-T09): the kind is the only mark, so a document of any other kind is never a
  > blog page.

- `docs/lld.md`, "6.1 Corpus version": a new bullet after the one on invalid front matter:

  > - A document may declare `series`, a non-empty name in its own language, and `part`, a whole number from 1,
  >   both or neither (planned, F04-T09). They give a post's place in a series on the site's blog (section 5,
  >   "Published data"). The ingest checks only their shape: a lone `series` or `part`, or a `part` below 1, is
  >   invalid front matter, named by field. They are not stored. A document whose text holds an image (a Markdown
  >   image, `![`, or an `<img` tag in any case) fails the run like invalid front matter, naming the file and the
  >   rule. The corpus stays text, so no passage or citation carries an image, and a page's images live in
  >   zorzo-site (zorzo-site LLD, "Blog").

- `docs/lld.md`, "5. Interfaces", "Published data": a new paragraph after "FAQ and career narrative on the site":

  > **Corpus posts on the blog** (planned, F04-T09). A corpus document of kind `post` (section 3,
  > "Configuration", "Domain values") is also a page on the site's blog. Like the FAQ, it is not published data:
  > the site's build reads it from zorzo-api at `main` (zorzo-site LLD, "Blog"; ADR 0021). The rules the build
  > keeps, whatever its code:
  >
  > - A post is a pair `<base>-en` / `<base>-pt` (section 6.3, "Mirrored documents"), both of kind `post`. Its
  >   pages are `/blog/<base>/` and `/pt/blog/<base>/`, written from the file at every site build, with no copy in
  >   zorzo-site. A changed file reaches the site with the next build, which a merge to the domain folder starts,
  >   as for the FAQ.
  > - The build fails, naming the file, when a post:
  >   - lacks `reviewed_by_owner: true`;
  >   - lacks its other language or a written `updated` date;
  >   - has a `source_url` other than its page in its language;
  >   - breaks a series rule;
  >   - has raw HTML or a link outside `link_hosts`.
  >
  >   So an unreviewed post reaches neither the agent (section 6.1) nor the blog.
  > - A post's `source_url` is its page (`https://zorzo.dev.br/blog/<base>/`, `…/pt/blog/<base>/`), so the
  >   front's citations and `/dash/sources` open it on the blog.
  > - The posts with the same `series` in one language form a series in `part` order, numbered 1 to n with no gap
  >   or repeat. The two files of a pair have the same `part`. Each page names its series and links to the previous
  >   and next part in its own language.
  > - Images are kept in zorzo-site and placed by the page only. The corpus file holds none (section 6.1).
  > - A post can reach the blog before the corpus version that holds it is activated (ADR 0021, accepted cost).

- `docs/lld.md`, "6.5 Tools", the `search_corpus` row: "answered from the corpus's site documents, the
  'Understanding the code' post among them (planned, F04-T10)" becomes "answered from the corpus's site documents
  and posts: 'How the site works' (F04-T09) and 'Understanding the code' (planned, F04-T10)".
- `docs/lld.md` (decision 2):
  - **"8. Client", "Free-tier notice":** "the site's privacy page (corpus `site-privacy-en.md` and
    `site-privacy-pt.md`, 'Who answers the questions')" becomes "the 'How the site works' post (corpus
    `how-the-site-works-en.md` and `-pt.md`, its section on who answers the questions)".
  - **"12. Open questions", the free-tier item:** the privacy page's pointer adds "which the 'How the site
    works' post replaces, F04-T09". The item stays a statement of the stale text, which the post doesn't carry,
    and F02-T16 still checks it.
- `docs/hld.md`: no change. Flow 6.4 already says reviewed posts reach the site without a site commit.
- `GLOSSARY.md`: no change. "Post" is used in its plain sense.
- `task.md`: Status "in progress". AC2's and AC3's text and the "Decisions consumed" bullet, as decision 1
  reads.
- `docs/features/02-transparency/tasks/16-provider-names-in-footer-and-privacy-page/task.md`: AC2 points to the
  "How the site works" post (decision 2, owner-approved).
- For another repository, not edited here (in zorzo-site's PR):
  - **`docs/lld.md`, "7. Blog":**
    - **Input:** gains "corpus posts: the files of kind `post` in the domain's `corpus/` folder, selected by their
      front matter, as the `corpusPosts` collection".
    - **Refusals:** gain the corpus post rules of the contract above, and the figures file's.
    - **Output:** gains `/blog/<base>/` and `/pt/blog/<base>/`, with the date line, title, series line and links,
      prose (post rules) and figures.
    - **Index:** follows decision 4.
    - **Figures:** a new bullet: `src/content/figures/<base>/figures.yaml`, images through `astro:assets`, each
      figure closing the section it names in each language.
    - **Tests:** gain the corpus post fixtures.
  - **"6. Corpus sections", "Filter":** the mode comes from the four section files, not the corpus folder.
  - **"1. Stack":** "zorzo-api at build" reads the corpus posts too, and Astro's image service (`sharp`, already
    in the lockfile) handles the figures.
  - **"5. Development data and tests":** `tests/fixtures/corpus-posts/` and `tests/fixtures/figures/`, and
    `SITE_FIGURES`.
  - **`AGENTS.md`:** the commands table.
