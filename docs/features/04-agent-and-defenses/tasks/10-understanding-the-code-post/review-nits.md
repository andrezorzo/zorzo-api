# Review nits (F04-T10)

Recorded during the task's reviews, for a later cleanup task; not fixed here.

## Simplify (2026-12-09)

| File | Problem | Suggested fix |
| --- | --- | --- |
| tests/ingest/test_corpus_posts.py `Ref.parts` | Re-runs `REF.fullmatch` on every access and is read by index (`parts[0]`, `parts[2]`) | Parse once in `__post_init__` into `repo`, `path`, `line` fields **Status (F02-T21):** fixed: `Ref` parses once in `__post_init__` into `repo`, `path`, `line`, in zorzo-api #<n>. |
| tests/ingest/test_corpus_posts.py anchor/line consistency loop | Validates only the table, inside a corpus test | Assert it in `Ref.__post_init__`, so a bad row fails at import **Status (F02-T21):** fixed: the anchor/line consistency is asserted in `Ref.__post_init__`, in zorzo-api #<n>. |
| tests/ingest/test_corpus_posts.py zorzo-api / zorzo-site tests | Two near-identical parametrized tests; ~25 skipped items when `ZORZO_SITE_DIR` is unset | One test picking the root by `row.repo`, or parametrize the site rows only when `SITE_DIR` is set **Status (F02-T21):** fixed: one test picks the checkout by `row.repo`; zorzo-site rows are parametrized only when `ZORZO_SITE_DIR` is set, in zorzo-api #<n>. |
| tests/ingest/test_corpus_posts.py `_check` | Reads and splits a file once per row (files with several rows are read again); `path.endswith("/")` evaluated twice | A cached `_lines(path)`; bind `want_dir` once **Status (F02-T21):** fixed: `_lines(path)` is cached and `want_dir` is bound once, in zorzo-api #<n>. |
| tests/ingest/test_corpus_posts.py `REF`, `REPO_CODE` | Two regexes name the repos twice | Build both from one `REPOS` alternation **Status (F02-T21):** fixed: `REF` and `REPO_CODE` are built from one `REPOS` alternation, in zorzo-api #<n>. |
| tests/ingest/test_corpus_posts.py `_documents`, duplicate check | Thin single-use wrapper; duplicate-row check is a second pass | Module-level comprehension; `len(set(...)) == len(REFS)` **Status (F02-T21):** fixed: a module-level comprehension, and the duplicate check is `len(set(...)) == len(REFS)`, in zorzo-api #<n>. |
| tests/ingest/test_corpus_posts.py `CORPUS` | Third copy of the corpus path (also in test_corpus_values.py and test_zorzo_eval_set.py) | `CORPUS` in tests/conftest.py next to `ROOT` **Status (F02-T21):** fixed: `CORPUS` lives in `tests/conftest.py`, used by the three files, in zorzo-api #<n>. |
| tests/ingest/test_corpus_posts.py size test | Calls `split` + `fitting`, not `GetDocument.run`/`fit_passages`, so a later header or budget change in `run` goes unnoticed | Feed `GetDocument.run` from a fake store **Status (F02-T21):** fixed: the size test feeds `GetDocument.run` from a fake store, in zorzo-api #<n>. |
| tests/ingest/test_corpus_posts.py `REPO_CODE` and anchor match | Only inline code spans are swept (a bare or fenced reference escapes); the anchor is a substring match, so a moved line whose text recurs nearby passes | Sweep fenced blocks too; match the anchor as the line's stripped prefix **Status (F02-T21):** fixed: fenced blocks are swept and the anchor must start the stripped line. With `ZORZO_SITE_DIR` set one zorzo-site row, `content.config.ts:312`, already points at a comment line: a corpus fix for F02-T32, not xfailed since it failed before the stronger check too, in zorzo-api #<n>. **Status (F02-T32):** fix in F02-T16 |
| docs/features/04-agent-and-defenses/spec.md "Notes" | Still names `site-code-map` for T10 | Point to the series when the spec is next edited **Status (F02-T19):** obsolete: the Notes already name the "Understanding the code" series as what absorbs `site-code-map`. |
| domains/zorzo/src/domain_zorzo/tools/search_corpus.py `KIND_LABELS["site_doc"]` | "pages about this site's evals" goes stale when F04-T13 removes `site-evals` | F04-T13 relabels it, as its plan says **Status (F02-T27):** obsolete: F04-T13 relabeled it "other pages about this site" (`1be8eed`). |

## Code review high, round 1 (2026-12-09)

Two important findings fixed in `30174eb` (the ingest gate doesn't check both languages of a pair; `zorzo-api/docs/`,
`src/components/` and `public/assets/fonts/` restored from the removed code map). Nits:

| File | Problem | Suggested fix |
| --- | --- | --- |
| corpus understanding-the-code-backend-{en,pt} §Ingest | "A gate checks the whole folder before anything is written": `run_ingest` writes the candidate `corpus_versions` row before the gate runs | "before anything is embedded", as the `run_ingest` docstring says **Status (F02-T19):** fixed: the gate checks the folder "before anything is embedded". |
| corpus backend and site parts (both languages) | "zorzo-site's tests check their recorded streams against `zorzo-api/contracts/sse-v1.schema.json`": they check a copy in `zorzo-site/tests/fixtures/`, refreshed by `tools/record_streams.py` | Say the tests check a copy the stream recorder refreshes **Status (F02-T19):** fixed: the parts say the tests check a copy of the schema that the stream recorder refreshes. |
| corpus understanding-the-code-request-{en,pt} | "The core never imports an app … import contracts hold this in CI": the contract doesn't list the dashboard's modules | Soften the sentence, or add `rag_dashboard`/`data`/`pages` to the contract in a later task **Status (F02-T19):** fixed: the sentence names the three apps the core contract forbids (API, ingest, evals) and the domain. |
| corpus backend-{en,pt} §Evals | The per-passage reason is given for both DeepEval and RAGAS; LLD "1. Code structure" gives it only for DeepEval, and RAGAS was rejected for other reasons | Name DeepEval for that reason **Status (F02-T19):** fixed: the part names DeepEval alone for the per-passage reason, and the LLD's import side effects. |
| tests/ingest/test_corpus_posts.py `REF`, `_check` | `:0` passes (reads the last line) and a leading `/` in the path resolves outside the checkout | Line group `[1-9]\d*`; assert the path isn't absolute next to the `..` check **Status (F02-T21):** fixed: the line group is `[1-9]\d*` and an absolute path fails, in zorzo-api #<n>. |

## Code review high, round 2 on `30174eb` (2026-12-09)

| File | Problem | Suggested fix |
| --- | --- | --- |
| corpus understanding-the-code-site-pt.md | "A única fonte, JetBrains Mono" reads as "the only source"; the corpus uses "fonte" for citation sources (two lines later: "O blog tem duas fontes") | "A única tipografia" **Status (F02-T19):** fixed: "A única tipografia". |
| corpus backend-{en,pt} §Configuration | The `docs/` sentence lists every document there, which F04-T11's workflow series also covers; calls the brief and roadmap "design documents" | Keep only the location, pointing to the workflow series **Status (F02-T19):** fixed: the sentence keeps the location and points to the "How this was built" series. |
| corpus site and backend parts | The fixed paragraphs aren't rewrapped (lines of ~195 characters, an orphan "one layout,") | Rewrap to the file's width **Status (F02-T19):** fixed: the paragraphs are rewrapped to the file's width. |
| corpus understanding-the-code-site-{en,pt} | The typeface sentence splits the "build reads zorzo-api" paragraph from the build trigger | Move it next to the pages/components sentence **Status (F02-T19):** fixed: the typeface sentence moved next to the pages and components sentence. |
| corpus understanding-the-code-site-{en,pt} | "their parts in `src/components/`" understates it: the page files are one-line wrappers, and the page bodies live in `src/components/` | Say the page files are thin per-language entries **Status (F02-T19):** fixed: the part says the page files are thin per-language entries and the page bodies live in `src/components/`. |

## Security audit, focused (2026-12-09)

Nothing found. The diff is corpus text, eval-set data and a test that reads files inside the two checkouts (refusing
`..`); the absolute-path gap above is test-only, on a hand-written table.
