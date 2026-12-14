# Review nits (F04-T09)

Recorded during the task's reviews, for a later cleanup task; not fixed here. zorzo-site nits are in this
file too (`AGENTS.md`, "Git conventions").

## Simplify (2026-12-09)

### zorzo-site

| File | Problem | Suggested fix |
| --- | --- | --- |
| src/components/CorpusPost.astro, BlogPost.astro, BlogIndex.astro | `AUTHOR` byline written three times | One shared export in src/lib or src/i18n **Status (F02-T28):** fixed in zorzo-site #32 |
| src/content.config.ts corpusPosts schema | `updated: z.union([z.date(), z.string()])` only so the loader can overwrite it with the written string | Schema takes the string; `writtenDate` supplies it before validation **Status (F02-T28):** fixed in zorzo-site #32 |
| src/components/BlogIndex.astro | Each list repeats separate `length > 0` guards for `<h2>` and `<ol>`; `<time>` repeated in both item branches; `post: any` | One guarded fragment per list; render `<time>` once **Status (F02-T28):** fixed in zorzo-site #32 |
| src/content.config.ts `twinNames` | Second pass and a Set only to compare twin series names | Compare `series` in the per-id twin loop (also catches a twin missing its series) **Status (F02-T28):** fixed in zorzo-site #32 (same rule, one comparison against the first twin's name; no build that passes today is refused) |
| src/lib/zorzo-api.mjs, astro.config.mjs, content.config.ts | `path.join(domainDir(), "corpus")` recomputed in several places | Export `corpusDir()` **Status (F02-T28):** fixed in zorzo-site #32 |
| tests/build/content.test.mjs `syncPosts` | About 26 `astro sync` runs, each with a new fixture checkout, git commit and cache | Unit-test the one-file refusals through the check functions, or batch independent edits **Status (F02-T21):** kept: independent refusals can't share one `astro sync` (it throws on the first error) and the other option needs the check functions exported from `src/`; for F02-T32 if wanted. **Status (F02-T32):** dropped: test speed only; F02-T21 kept it |
| src/content.config.ts `checkCorpusPosts` | series/part pairing and `part >= 1` also enforced by the zorzo-api ingest gate, with no cross-reference | Comment pointing at the gate's rule **Status (F02-T28):** fixed in zorzo-site #32 |

### zorzo-api

| File | Problem | Suggested fix |
| --- | --- | --- |
| packages/core/src/rag_core/ingest/frontmatter.py `_series_has_a_part` | Repeats the three-line `PydanticCustomError` / `ValidationError.from_exception_data` raise of `_project_has_a_link` | Shared helper when a third validator needs it **Status (F02-T28):** kept: no third validator needs it (`_project_has_a_link` and `_series_has_a_part` only). |

## Code review, round 1 (2026-12-09)

### zorzo-api

| File | Problem | Suggested fix |
| --- | --- | --- |
| domains/zorzo/src/domain_zorzo/corpus/how-the-site-works-pt.md | Nothing enforces that `get_document` returns the post whole; PT is at 2,498 of 2,500 estimated tokens after the owner's review | Test that chunks each real post and asserts `fitting(contents, context_max_tokens) == len(chunks)` **Status (F02-T19):** obsolete: `test_every_corpus_post_opens_whole_within_get_document_cap` in `tests/ingest/test_corpus_posts.py` (F04-T10) chunks every real post, `how-the-site-works-pt` included, and asserts `fitting(...) == len(chunks)`. |
| packages/core/src/rag_core/ingest/frontmatter.py `series` | A name of only spaces passes `min_length=1` | `pattern=r"\S"` or a stripping constraint **Status (F02-T28):** sent to F02-T32: the ingest would refuse a series name of only spaces **Status (F02-T32):** accepted risk (residual-risk.md) |
| packages/core/src/rag_core/ingest/gate.py `IMAGE` | Only `![` and `<img`; `<svg>`, `<picture>`, `<image>`, `<object>`, `<embed>`, `data:image/` pass | Widen the regex and the parametrized test **Status (F02-T28):** sent to F02-T32: the ingest gate would refuse more image markup (`<svg>`, `<picture>`, `data:image/` …) **Status (F02-T32):** accepted risk (residual-risk.md) |
| domains/zorzo/src/domain_zorzo/tools/get_document.py | Description lists "a page about this site", not posts | "a page or post about this site" **Status (F02-T27):** sent to F02-T32: `get_document`'s description is model-facing tool text, which would change. **Status (F02-T32):** accepted risk (residual-risk.md) |

### zorzo-site

| File | Problem | Suggested fix |
| --- | --- | --- |
| src/content.config.ts `headingsOf` | A fence line with an info string closes an open fence, unlike CommonMark, so a `#` line in a nested code sample counts as a section and the mismatch surfaces only at page render | Close only on the bare marker (`/^ {0,3}(`{3,}\|~{3,})[ \t]*$/`) **Status (F02-T28):** sent to F02-T32: a fence line with an info string would stop closing a fence, which changes the sections a post has **Status (F02-T32):** accepted risk (residual-risk.md) |
| src/components/CorpusPost.astro | Two `#` sections with the same text both get a figure naming it | Sync refuses a figure section matching more than one heading **Status (F02-T28):** sent to F02-T32: the build would refuse a figure section that matches two headings **Status (F02-T32):** accepted risk (residual-risk.md) |
| src/content.config.ts, src/lib/zorzo-api.mjs, src/lib/blog.mjs | Module-level caches keep file text for the process; under `astro dev` an edited post is checked against the old text | Key the cache on mtime or digest, or drop it in dev **Status (F02-T28):** fixed in zorzo-site #32 (keyed on modification time; the corpus posts read from the collection on each call; `tests/build/caches.test.mjs`) |
| src/components/SeriesNav.astro | A one-part series renders an empty `<nav>` landmark | Render the nav only with `prev` or `next` **Status (F02-T28):** sent to F02-T32: a one-part series would render no `<nav>` **Status (F02-T32):** accepted risk (residual-risk.md) |
| src/content.config.ts | `writtenDate`'s doc comment now sits above the `files` cache | Move it above `writtenDate` **Status (F02-T28):** fixed in zorzo-site #32 |
| src/content.config.ts figures loader | Every build warns that `src/content/figures/` doesn't exist (first post has no figure, decision 6) | Commit `src/content/figures/.gitkeep` or load only when the folder exists **Status (F02-T28):** obsolete: F04-T12 committed three figure folders under `src/content/figures/`, so the build no longer warns that the folder is missing |

## Code review, round 2 (2026-12-09)

### zorzo-api

| File | Problem | Suggested fix |
| --- | --- | --- |
| apps/ingest/AGENTS.md "Practices" | (pre-existing) The FAQ/narrative bullet still says to run `tools/build_sections.py` in zorzo-site and commit `index.html`; both are gone since F05-T01 | Say a merged FAQ or narrative change reaches the site at its next build (deploy hook) **Status (F02-T19):** fixed: the bullet says a merged FAQ or narrative change reaches the site at its next build, through the deploy hook. |
| apps/ingest/AGENTS.md "Practices" | "the optional `series` and `part` of a post" reads as posts-only, but the ingest accepts them on any kind (LLD 6.1 "A document may declare") | "optional `series` and `part` (they place a post in a series on the blog)" **Status (F02-T19):** fixed: the bullet reads "optional `series` and `part` (they place a post in a series on the blog)". |
| domains/zorzo/src/domain_zorzo/corpus/site-code-map-{en,pt}.md `tools/` row | Doesn't describe `fetch-zorzo-api.sh` or `convert_mock_corpus.py` | Describe the folder as scripts, including fetching zorzo-api for the build **Status (F02-T19):** obsolete: `site-code-map` no longer exists; F04-T10 replaced it with the "Understanding the code" series. |

### zorzo-site

| File | Problem | Suggested fix |
| --- | --- | --- |
| src/lib/zorzo-api.mjs `corpusPostFiles` | The catch reports I/O errors (EACCES, EISDIR) as "front matter is not readable YAML" | Wrap only the parse step **Status (F02-T28):** fixed in zorzo-site #32 |
| tests/build/content.test.mjs | The unreadable front matter refusal is tested only on a post; a non-post file (faq, site_doc) now also stops the build, untested | Add a case breaking the fixture site_doc's front matter **Status (F02-T21):** fixed: a `site_doc` case with unreadable front matter, in zorzo-site #<n>. |
| src/scripts/i18n.js | The `search_corpus` step labels ("nos documentos do site" / "nos posts") no longer match the API's kind labels | Align them with `KIND_LABELS` **Status (F02-T28):** sent to F02-T32: the `search_corpus` step labels would change text **Status (F02-T32):** dropped: the site's labels are short UI names for the same kinds; `KIND_LABELS` is model-facing text F02-T27 owns |

## Code review, round 3: the owner's corpus edits (2026-12-09)

### zorzo-api

| File | Problem | Suggested fix |
| --- | --- | --- |
| domains/zorzo/src/domain_zorzo/corpus/site-code-map-{en,pt}.md | "four apps, built into three images" turns false when F05-T04 adds `apps/backup` and its image; LLD "7. Background processes" (Deploy) also names an `evals` image where compose runs evals on `target: api` | Update the count with F05-T04, or word it without numbers; settle the `evals` image in the LLD **Status (F02-T19):** fixed: `site-code-map` no longer exists (F04-T10 replaced it); LLD "1. Code structure" says four apps in three images, and the Deploy row of "7. Background processes" runs `evals` on the `api` image, as compose does. |
| domains/zorzo/src/domain_zorzo/corpus/how-the-site-works-{en,pt}.md "What is stored" | The nightly backup to R2 and the monthly restore test are stated in the present, but `apps/backup` and its timers come with F05-T04 | Activate this corpus in production only with F05-T04, or soften the sentence until then **Status (F02-T19):** obsolete: the corpus first goes live in production through F05-T05's pipeline, which F05-T04 (the backups and the R2 publishing) blocks. |
| domains/zorzo/src/domain_zorzo/corpus/site-code-map-{en,pt}.md opening | "The pages, such as the posts and the FAQ" calls the FAQ a page; it is a section of the home page (`#faq`) | "The pages and sections, such as the posts and the FAQ" **Status (F02-T19):** obsolete: `site-code-map` no longer exists; F04-T10 replaced it with the "Understanding the code" series. |
| docs/lld.md "1. Code structure" | Says "three apps with their own images"; there are four apps in three images (evals runs on the API image), as the code map now says | Fix with the LLD skill, with the image count of F05-T04 **Status (F02-T19):** fixed: LLD "1. Code structure" says four apps in three images, with `evals` on the `api` image; F05-T04 updates it when it adds `apps/backup`. |
| domains/zorzo/src/domain_zorzo/corpus/how-the-site-works-{en,pt}.md | Some edited lines are not re-wrapped to the corpus's ~114 columns | Re-wrap them **Status (F02-T19):** fixed: the lines are rewrapped to the corpus width in both languages. |

## Code review, round 4: the review fixes (2026-12-09)

### zorzo-api

| File | Problem | Suggested fix |
| --- | --- | --- |
| docs/hld.md "8. Cross-cutting concepts", "Observability" | Says LangSmith gets each trace "with personal data masked"; the redactor masks contact identifiers, document and card numbers and secrets, not names | Fix with the HLD skill: name what is masked **Status (F02-T19):** fixed: HLD 8 "Observability" says the trace is masked of contact identifiers, document and card numbers and secrets, not names. |
| domains/zorzo/src/domain_zorzo/corpus/site-evals-{en,pt}.md | Say the ingest publishes the brain data to R2, in the present; only `LocalDataPublisher` exists until F05-T04 | Accepted as the target design, like the other site documents; revisit if the corpus is activated in production before F05-T04 **Status (F02-T19):** obsolete: `site-evals` no longer exists (F04-T13 replaced it with the evals posts), and the corpus first goes live in production through F05-T05's pipeline, which F05-T04 blocks. |
| domains/zorzo/src/domain_zorzo/corpus/how-the-site-works-{en,pt}.md admin sentence | "never through the public edge" dropped for room (owner's OK); the fact stays in HLD 8 and LLD "Admin" | Bring it back if the post gains room **Status (F02-T19):** kept: no room. `how-the-site-works-pt` is at the size test's cap (a draft with the clause made `get_document` keep 9 of its 10 chunks), and a trim is André's call at his text review. |

## Code review, round 5: the LangSmith sentence (2026-12-09)

### zorzo-api

| File | Problem | Suggested fix |
| --- | --- | --- |
| domains/zorzo/src/domain_zorzo/corpus/how-the-site-works-{en,pt}.md "What is stored" | On the page, "scrubbed the same way" / "limpo do mesmo jeito" points back past the retention table and the backup sentence | "scrubbed like the questions" / "limpo como as perguntas" **Status (F02-T19):** fixed: "scrubbed like the questions" / "limpo como as perguntas". |
| domains/zorzo/src/domain_zorzo/corpus/how-the-site-works-{en,pt}.md "What is stored" | LangSmith's trace is "scrubbed" and the Postgres copy "redacted", though both pass the same redactor; the public page only also hides questions with `public_ok` false | One term, or say only the public page also hides questions with a name **Status (F02-T19):** fixed: one term for traces, "redacted" / "com dados removidos", for both LangSmith's trace and the public copy (the retention table row is read by `test_corpus_values.py`); questions stay "scrubbed". |
| domains/zorzo/src/domain_zorzo/corpus/how-the-site-works-{en,pt}.md "What is stored" | The scrubbing list omits card numbers, which the redactor also masks | Add "card numbers" / "números de cartão" when the post has room **Status (F02-T19):** kept: no room, as for the admin sentence above; the size test fails with the words added. |
