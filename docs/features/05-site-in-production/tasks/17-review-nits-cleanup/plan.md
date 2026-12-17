# Plan for F05-T17: Review nits cleanup

Task: [task.md](task.md) · Spec: [spec.md](../../spec.md) · PRD: [prd.md](../../prd.md)

The task closes the open review nits (items with no status line) recorded since the F02 cleanups. The inventory was
taken on 2026-12-17 from `main` at `65babe96` (zorzo-api) and `de4c1e0` (zorzo-site). Each item is read against the
current code and gets one decision: **fix** (the change is named), **keep** (with the reason), **obsolete** (with the
evidence) or **open** (its fix would change behavior: the owner decided each, "Decisions", "Behavior changes").

The task names seven files and "about 43" items; they hold **43** (S1 to S36, A1 to A7). The sweep of every other
`review-nits.md` found **141** more open items in 19 files that the count missed, all written before it (2026-12-10
to 2026-12-15). They are inventoried and decided here too (S37 to S65, A8 to A119), and the owner kept them in this
task ("Decisions", "Scope").

Line numbers are each item's first line in its `review-nits.md` at `65babe96`; they shift as status lines are added,
so implementation finds each item by its line and its text. Paths in an item tagged **site** are in zorzo-site;
paths in **api** items are in zorzo-api. "R" names a source file under `docs/features/`.

## Criteria

### AC1

**Mark:** document

**Scenario:** Given the inventory in this plan, when the reviewer opens each source `review-nits.md`, then every item
listed here has a status with this task's id:
- **fix:** `fixed in <repo> #<PR>`;
- **keep:** `kept: <reason>`, the reason as written in this inventory;
- **obsolete:** `obsolete: <evidence>`;
- **open:** the owner's outcome ("Decisions", "Behavior changes"): `fixed in <repo> #<PR>`, `moved to F<NN>-T<NN>`,
  or `dropped: <reason>`.

Placement, as F02-T28 did it:
- a table with a Status column (F02-T21, T23, T34, T35, T36) gets the status in that column, in place of `open`,
  ending `(F05-T17)`;
- a table without one gets `**Status (F05-T17):** …` appended to the row's last cell;
- a bullet or numbered item gets a `**Status (F05-T17):** …` line under it, indented with the item.

The check is `grep -rc "(F05-T17)" docs/features --include=review-nits.md`: its total is 184, and the records commit
gives the per-file counts beside this inventory's.

### AC2

**Mark:** human review, backed by each repository's full verification

**Scenario:** Given each PR of the task, when its full verification runs, then it passes, and the reviewer, reading
every test file in the diff, finds no expected value changed outside the list below.

- **zorzo-site:** `ZORZO_API_DIR=<the zorzo-api worktree> npm run test:build && ZORZO_API_DIR=<same> npm test --
  --workers=2` (site `AGENTS.md`, "Commands").
- **zorzo-api:** `tools/verify.sh` (`apps/api/AGENTS.md`, "Full verification"), plus one dashboard browser check
  (`apps/dashboard/AGENTS.md`, "Browser check of the visual layer"), since A37 and A89 to A91 change the
  dashboard's templates, styles and scripts, A24 the seed, and A86 and A88 `check.mjs` itself. One heavy run at a
  time on the machine.

Changes to tests that are allowed:
- a refactor that keeps every assertion (helpers, fixtures, one test per post or per viewport, renamed locals);
- a new test an item asks for: A1, A3, A44 (faithfulness `None`), A52 (umask), A61 (probe `ConfigError`), A67
  (`RunOptions` fields);
- assertions moved between layers by S19 (from the browser to `tests/build`), each still checking the same limit or
  attribute;
- S29, the one expected value that changes: `refusesPosts` accepts either file of the twin pair, which the item asks
  for, since the content sync's order between the two is not fixed;
- literal expected values that replace computed ones (A23, A109, A116), with the same values.

Two more checks prove "nothing a visitor sees changes" where the suites can't:
- **Site HTML:** `npm run build` on `main` and on the branch (the same zorzo-api checkout), then `diff -r` of the two
  `dist/` folders with hashed asset names normalized. The only allowed differences are `class="post-page"` on the
  `<body>` of the post pages (S2) and the `aria-hidden` span around the blog bar's "/" (S10, the owner's call). The result goes in `dist-diff.md` in this folder.
- **Site styles:** for S2, S3 and S5, a one-off Playwright probe on `main`'s and the branch's built sites reads the
  computed style of the post title, the index and series `h1`, `body::before`, `.post`, `.blog-bar` and each direct
  child of `.content`, on the four fixture post pages, the blog index, a series page and the 404, at 1440 and 390 px:
  every value is equal. Its result goes in `dist-diff.md` too. The probe is not committed.

### AC3

**Mark:** human review

**Scenario:** Given the task's PRs, when the reviewer lists their files, then:
- **zorzo-site PR** (`feature/f05-t17-review-nits-cleanup`, medium tier): the site items' code, tests and tools, and
  nothing else (no status lines);
- **zorzo-api PR** (`feature/f05-t17-review-nits-cleanup`, medium tier): the api items' code and tests, every status
  line (site items' included, naming the site PR), `dist-diff.md`, and the task's checkboxes and Status "done".

Each PR's description names its tier ("Merge, by risk" in `AGENTS.md`) and points to this plan. No item touches
`.github/`, `infra/` or an `AGENTS.md` (A78 and S37 are dropped).

## Contract

The contract doesn't change.

## Contract verification

Nothing to verify: the contract doesn't change.

## Inventory

### The seven named files (43)

**R `05-site-in-production/tasks/11-blog-post-page-design/review-nits.md` (12, site)**

- **S1** L8, glass fallback written twice. **keep:** CSS has no "or" between `@supports not` and `@media
  (prefers-reduced-transparency)`, so the opaque surface needs two blocks; the custom-property version moves the same
  values into variables without removing the second block, and a `border` variable would override the callout's
  `border-left` cascade. No browser the tests run can show the `@supports not` branch.
- **S2** L10, `body:has(.post-hero)`. **fix:** `Base.astro` takes an optional `bodyClass` (rendered on `<body>`, no
  attribute without it); `BlogPost.astro` and `CorpusPost.astro` pass `bodyClass="post-page"` through BlogShell (S30
  forwards Base's props); the two `body:has(.post-hero)` rules become `body.post-page`.
- **S3** L12, `.blog h1` against `.post-hero h1`. **fix:** `.blog h1` becomes `.blog > h1` (the index's and the
  series page's `h1` are children of `main.blog`; the post title is in the hero), and `.post-hero h1` gains the three
  declarations it inherits from `.blog h1` today: `color: var(--mint-hi)`, `letter-spacing: -.01em`,
  `overflow-wrap: break-word`. `.blog h1 .path` becomes `.blog > h1 .path`.
- **S4** L14, one article-column class for `.post .doc h2, .post-results h2`. **keep:** the item's gain is "any
  future section"; the article column holds two section kinds today.
- **S5** L16, `.content > *` cap undone twice. **fix:** `.content > :where(:not(.post, .blog-bar)) { max-width:
  1120px; }` (the same specificity, 0,1,0, so `.lede` and `.note` still win by order); `.content > .post { max-width:
  none; }` and the `max-width: none` in `.content > .blog-bar` go.
- **S6** L18, `PostToc.astro` writes the `<ol>` twice. **fix:** a `TocList.astro` (props `toc`) renders the `<ol
  role="list" class="toc-list">` once; both branches use it. The same HTML.
- **S7** L19, `tests/e2e/blog-post.spec.ts` loops. **fix:** one test per post (`for (const post of POSTS) test(…)`)
  in the two wide-screen loops and the phone loop, each assertion kept. The id-uniqueness scan stays on the whole
  page: scoping it to `article` would stop checking the bar's and the hero's ids.
- **S8** L21, `seriesSlug = slugOf`. **keep:** the item says the plan names it, so it stays.
- **S9** L23, `CorpusPost.astro`'s sections-count check. **obsolete:** the check moved to `PostProse.astro`
  (F05-T12, `969f140`) and compares the rendered `h2`s with the content sync's `sections`, a different list from
  `withHeadingIds`'s heading list; CorpusPost has no count check now.
- **S10** L24, `BlogBar.astro`: "/" inside the link's accessible name. **open:** an `aria-hidden` span around the
  "/" changes the name screen readers read, from "/ blog" to "blog".
- **S11** L25, `src/lib/zorzo-api.mjs` `path.resolve(".test-tmp")`. **keep:** the build runs from the repository
  root by the same rule `ZORZO_API_DIR` follows, and the comment at `TEST_COPIES` says so; deriving the folder from
  the module's own URL fails once Vite bundles the module into the build's chunks.
- **S12** L30, the blur on the hero pill and the sticky contents. **keep:** the owner kept it (F05-T11 plan,
  decision 7, 2026-12-14); removing it changes what a visitor sees.

**R `05-site-in-production/tasks/12-post-covers-and-figures/review-nits.md` (12: 10 site, 2 api)**

- **S13** L7, `checkSvg` nesting and whitespace. **open:** a per-element children map and HTML-only whitespace make
  the build refuse SVGs it accepts today.
- **S14** L10, `figures` and `roundFigures` repeat loader, schema and checks. **obsolete:** they already share
  `figuresSchema`, `resolveSvgs`, `checkFiguresFile` and `checkSections`; what differs is the base folder, the file
  naming in errors and the after-check, and Astro's `glob` loader takes one base, so one collection would need a
  loader of our own.
- **S15** L12, image extensions and the per-language test written several times. **fix:** in
  `src/content.config.ts`, the allowed extensions come from one list (`FORMAT_OF`'s keys): `RASTER`, `SVG` and the
  figure pattern in `checkImage` are built from it, `COVER_RASTER` from its cover subset. The per-language half is
  already one place (`imageFor` in `src/lib/blog.mjs`), so nothing more.
- **S16** L14, `tools/capture_figures.mjs` copies the e2e stubs. **fix:** `tests/e2e/outside.mjs` (plain ESM) holds
  `healthy`, `isHealth`, `isTurnstile` and `TURNSTILE_STUB`; `tests/e2e/fixtures.ts` and the capture import them,
  and the capture drops its trimmed stub and `HEALTHY` (the full stub hands out tokens the same way).
- **S17** L16, capture scaffolding copied across repos. **keep:** the two repositories share no module, and each has
  one box crop today (zorzo-api `crop()`, zorzo-site `answerPanel`); a second crop in one repo is the condition.
- **S18** L19, hide lists that fail silently. **fix:** zorzo-api `tools/browser-check/figures.mjs` throws `no
  <selector> to hide on <url>` when a figure's `hide` matches nothing, before staging it; zorzo-site
  `capture_figures.mjs` throws the same when `BRAIN_ONLY`'s selector matches no element. The api half goes in the api
  PR.
- **S19** L22, the figure and cover sweeps load every post several times. **fix:** the byte limits (every file under
  `dist-test/_astro/` a figure or a cover uses, against `FIGURE_MAX_BYTES`, `COVER_MAX_BYTES`, `COVER_SVG_MAX_BYTES`)
  and the static attributes (`loading`, `fetchpriority`, `data-cover`) move to `tests/build/site.test.mjs`, read from
  the fixture build's HTML; the browser keeps the drawn-size and lazy-load-on-scroll checks.
- **S20** L26, `getImage` once per locale page. **fix:** `src/lib/og-image.mjs` memoizes the `getImage` promise by
  the source's `src` (outside dev, as `defaultCards` does); the alt text stays per call.
- **S21** L27, `tools/import_cover.mjs` re-runs extract and resize per quality. **fix:** extract and resize once to
  raw pixels (`.raw().toBuffer({ resolveWithObject: true })`), and loop only the WebP encode over them.
- **S22** L29, raster figures' `src` fallback over `FIGURE_MAX_BYTES`. **open:** capping the fallback's width
  changes each figure's `src` and its image file.
- **A1** L34, `tools/browser-check/seed_evals.py` repeats the metric shape and the column lists. **fix:** a new test
  in `tests/dashboard/test_browser_check_seed.py`: `seed_evals.metric` equals `rag_core.evals.metrics`'s `_gated`,
  `_capped` and `_reported` for a passing, a failing and a target-less value, and the seed's `eval_runs` and
  `eval_results` column lists equal `eval_store.INSERT_RUN`'s and `INSERT_RESULT`'s (the seed adds `created_at` and
  leaves out `answer`).
- **A2** L37, `figures.mjs`: one context and navigation per figure. **keep:** grouping by page shares a page between
  figures whose hide styles differ, and only a capture run shows the PNGs unchanged; it waits for the next recapture.

**R `05-site-in-production/tasks/13-results-tables-fit-the-column/review-nits.md` (7, site)**

- **S23** L8, `stageView`'s metric lookup. **fix:** a `metricOf(row, name, lang)` helper in `src/lib/results.mjs`
  for the `find`, and `row.metrics.some((m) => m.name === name)` through a `hasMetric(row, name)`.
- **S24** L10, `tests/build/site.test.mjs` parses the FIRST and SECOND pages and reads SECOND's files twice.
  **fix:** the fixture files of each round are read once at module level, and the per-locale `resultsOf` of each page
  once in the describe's `before`.
- **S25** L12, the sideways-scroll check in about five specs. **fix:** an `expectNoSidewaysScroll(page, label)` in
  `tests/e2e/fixtures.ts`, used by `blog`, `home`, `corpus-sections`, `results` and `career` specs.
- **S26** L14, `tests/build/results.test.mjs` reads `en.json` and `pt.json` as `site.test.mjs` does. **fix:** a
  `STRINGS` export in `tests/build/helpers.mjs`, used by both.
- **S27** L15, the 360 px blog test opens the indexes only to collect links. **fix:** the links are read from
  `dist-test/blog/index.html` and `dist-test/pt/blog/index.html` (the browser tests' build), as `indexedPostPaths`
  does.
- **S28** L17, the `table-scroll` class check. **keep:** the item says AC1 of F05-T13 names both checks.
- **S29** L22, the flaky twin and `series` tests in `tests/build/content.test.mjs`. **fix:** `refusesPosts(change,
  names)` takes the list of files of which one must be named; the two tests pass both twins
  (`notes-on-the-site-{en,pt}.md`, `series-{en,pt}.md`). The content sync's order between the two is not fixed.

**R `05-site-in-production/tasks/16-search-and-ai-discovery/review-nits.md` (7, site)**

- **S30** L8, BlogShell's `jsonLd` required, `title` passed through. **fix:** BlogShell's `Props` are Base's props
  (`ComponentProps<typeof Base>`) plus `footer`; it forwards them as they are (`<Base {...rest}>`), so `jsonLd` is
  optional as in Base.
- **S31** L10, `checkSite` parses each page whole. **fix:** `src/lib/search-check.mjs` parses the text up to the
  first `</head>` (case-insensitive; the whole text if there is none) and collects the head lookups in one pass over
  its elements. `tests/build/search.test.mjs` proves the findings are the same.
- **S32** L13, `search.test.mjs` re-implements the head reading. **keep:** the item keeps it as an independent oracle
  while that is wanted.
- **S33** L16, `homeGraph(locale, { photo })`. **fix:** `homeGraph(locale, photo)`; `HomePage.astro` passes it.
- **S34** L17, `llms.txt.js` grouping. **fix:** `Map.groupBy(posts.filter((p) => p.series), (p) => p.series.slug)`;
  insertion order, so the same file.
- **S35** L18, `postSlugs()` per figures file. **keep:** the item's condition, "if figures files multiply", isn't met
  (three files with `related`).
- **S36** L20, `keepRelated` writes the file it is given. **fix:** `keepRelated` refuses a file whose real path lies
  under the repository's `src/content/` (resolved from its own module URL inside the function, so the bundled build
  never evaluates it), naming the file. Its two callers pass temporary copies.

**R `02-transparency/tasks/33-evals-page-texts-and-layout/review-nits.md` (1, api)**

- **A3** L3, the live table's missing-verdict case. **fix:** a new test in `tests/dashboard/test_evals_page.py`: a
  nightly run whose metric has a target and no boolean `passed` shows its row with no verdict mark.

**R `02-transparency/tasks/38-recapture-dashboard-post-figures/review-nits.md` (2, api)**

- **A4** L15, the two trace figures load the same page twice. **keep:** as A2, it waits for the next recapture.
- **A5** L18, `figures.mjs` argument handling repeats `check.mjs`'s. **keep:** the item's condition, a third script,
  isn't met (`check.mjs` and `figures.mjs` only).

**R `02-transparency/tasks/40-tests-in-parallel/review-nits.md` (2, api)**

- **A6** L5, `measurements.md`'s AC1 parallel row repeats AC2's run 1. **fix:** the row keeps the command, the
  workers and the largest process, and its other cells say "as AC2's run 1".
- **A7** L8, the `addopts` comment names its callers. **fix:** drop "(the full verification passes `-n 4`, CI `-n
  auto`)" from `pyproject.toml`'s comment.

### The items the count missed (141)

**R `02-transparency/tasks/20-dashboard-tests-nits/review-nits.md` (6, api)**

- **A8** L8, `run_dashboard(drop_prefixes=…)`. **fix:** `env: Mapping[str, str | None]`, `None` removing the key;
  `test_admin.py`'s `process_settings` and `test_models_file.py`'s `models_file_setting` use it.
- **A9** L9, `Target = str | Connection`. **keep:** about 98 call sites change; a redesign of the seed helpers, not
  a nit.
- **A10** L10, inline `INSERT INTO public_traces`. **fix:** `insert_public_trace` (`tests/dashboard/conftest.py`)
  gains `cost_usd=` and `payload=`; the inline inserts in `test_trace_page.py` (about nine; the item's line numbers
  are stale) and `test_budget_page.py` use it. One change with A82 and A111.
- **A11** L11, `test_retention.py`'s local `seed_version`. **fix:** with A83, one version helper in
  `tests/dashboard/conftest.py` under another name (`seed_version_with_chunks`), used by `test_retention.py` and
  `test_trace_page.py`'s `cut_chunks`.
- **A12** L12, `tests/api/test_trace.py`'s local `count_rows`. **fix:** renamed `trace_counts`.
- **A13** L13, hand-written `SELECT count(*)`. **fix:** `count_rows(conn, table)` in `tests/evals/test_probe.py`,
  `test_stage_candidate.py`, `test_agreement.py`, `test_targeted_run.py` and `tests/core/test_trace_store.py`.

**R `02-transparency/tasks/21-api-core-and-infra-tests-nits/review-nits.md` (5, api)**

- **A14** L7, ten local `LIMITS`. **fix:** the tests import `LIMITS` from `tests/fakes/agent.py`;
  `test_retrieval.py` keeps its `model_copy(update=…)` on it.
- **A15** L8, `test_ask.py`'s local `Recorder`. **fix:** `tests.fakes.agent.Recorder`.
- **A16** L9, `RecordingGateway`'s flags. **fix:** two fakes in `test_answer_deadlines.py`, one whose stream fails
  (with `before_failing`), one plain.
- **A17** L10, the `ToolCalls` default reply mid-wiring. **fix:** the default responder and its two constants move to
  a helper in `tests/fakes/openrouter.py` that `build_app` calls (not registered in `FakeOpenRouter.__init__`).
- **A18** L11, the posts cite code by line number. **open:** citing symbols changes corpus text visitors read (a new
  ingest) and the reference form the LLD fixes.

**R `02-transparency/tasks/22-evals-tests-and-browser-check-nits/review-nits.md` (7, api)**

- **A19** L7, per-test `ingest_fixture_corpus` in `test_sources_page.py`. **fix:** the module and function fixtures
  build on `create_corpus_database()`; the empty-database case keeps `create_migrated_database()`.
- **A20** L8, `Waits.sleep` classifies sleeps by duration. **fix:** it records every sleep (still waking the router)
  and drops the `WAIT_MIN_S` classification; the assertions read the recorded cooldown waits as before.
- **A21** L9, `_judge` sets `waits.router`. **fix:** an explicit `waits.watch(router)` in each test.
- **A22** L10, `_is_faults`, `_may_call_tools`. **fix:** compare with `FAULTS_DATASET` and `TOOL_DATASETS` inline.
- **A23** L11, counts recomputed from `harness.cases`. **fix:** literal expected counts per language, the same values.
- **A24** L12, `seed.py` parses `values.mjs` with a regex. **fix:** `SMALL_STEP_SHARE` in
  `tools/browser-check/small-step-share.json`, imported by `values.mjs` (`with { type: "json" }`) and read by
  `seed.py`.
- **A25** L13, `ingest_candidate` per test. **keep:** the item's condition, "where the test only reads", isn't met:
  each caller stores eval runs, and `test_zorzo_eval_set.py` ingests the real corpus.

**R `02-transparency/tasks/23-dashboard-views-nits/review-nits.md` (7, api)**

- **A26** L10, the "metrics is a dict" guard three times. **fix:** `run_metrics(run)` in `pages/eval_runs.py`, used
  by `failed_to_measure_list`, `defenses.false_blocks` and `evals._stored_languages`.
- **A27** L11, `_stored_languages` sorts. **fix:** it returns the read only; its two callers that need the order sort.
- **A28** L12, `failed_to_measure_list` and `unmeasured_cases` parse the same metrics. **fix:** with A26:
  `unmeasured_cases` already calls `failed_to_measure_list`, so the guard was the only copy.
- **A29** L13, `hidden_cases(dataset=…)`. **fix:** the parameter goes; `defenses.py` tests `(ADVERSARIAL, id) in
  hidden`.
- **A30** L14, `render_public(context: Callable)`. **fix:** it takes a dict; each of its six callers builds the
  dict inside `translation.override(language)`. The same pages, which the page tests prove in both languages.
- **A31** L15, `ActivityFrame`'s string fields. **keep:** ints would render through Django's localization, and
  keeping today's output needs `|unlocalize` at nine template spots: more code, not less.
- **A32** L16, `_iso`'s `assert`. **fix:** the assert goes; the three callers pass `datetime.now(UTC)` values and the
  docstring says "A UTC time".

**R `02-transparency/tasks/24-dashboard-templates-and-trace-nits/review-nits.md` (9, api)**

- **A33** L10, the AC4 skip in `_trace_context`. **keep:** the item says the LLD and AC4 fixed the behavior.
- **A34** L11, `_cited` walked twice. **fix:** `_sources` takes `cited = set(numbers)` from `_citation_numbers`.
- **A35** L12, `_Row.started`. **fix:** `functools.cached_property`.
- **A36** L13, `tool_passages(marks=…)`. **fix:** it computes `chunk_marks(events)` and returns `(passages, marks)`.
- **A37** L14, `.found, .catalog` in several selector lists. **fix:** a shared `found-table` class on both tables in
  their templates, used by the lists that name both; the same computed styles (a class, nothing visible).
- **A38** L15, `_NO_DATE` and `default_if_none:"—"`. **fix:** `sources.py` imports `NO_VALUE` from `pages.labels`;
  the four template literals stay (a context value for one dash adds more than it saves).
- **A39** L16, `MARK_SEPARATOR` and `views.SEPARATOR`. **fix:** one `SEPARATOR` in `pages/labels.py`, imported by
  both.
- **A40** L17, the citation numbering mirrored with no contract test. **open:** a cross-repo contract test needs a
  shared fixture and an export from the site's `ask.js`: a task's size, and a new test both repositories run.
- **A41** L18, four tab `{% if %}` blocks in `base.html`. **keep:** a loop needs each tab's translated name and URL
  in every page's context, more code than the four blocks, and its whitespace between the inline tabs must match.

**R `02-transparency/tasks/25-core-evals-nits/review-nits.md` (11, api)**

- **A42** L9, `local_publisher.publish`'s orphan temporary file. **fix:** a comment in `publish` that a publish
  killed between the write and the replace can leave a `.manifest.json.<hex>.tmp`, accepted. No cleanup.
- **A43** L10, the LLD "Faults" bullet doesn't say `cooldowns` marks the walk. **fix:** the LLD 6.12 "Faults" bullet
  gains it ("Documents updated").
- **A44** L11, `test_faithfulness_is_backed_claims_over_published_claims`. **fix:** it goes (it repeats the `rate`
  test), and a new runner test proves an answer with no published claim stores `faithfulness` `None`.
- **A45** L12, `expects_only`, `expects_public_ok`. **fix:** private helpers in `nightly.py`, the keyword
  `public_ok`.
- **A46** L13, the repeated-ids idiom. **keep:** the item's condition, a third copy, isn't met.
- **A47** L14, `_turns` deep-dumps events for chunk ids. **fix:** `returned_chunks` and `ok_calls` read the typed
  events; the dump goes.
- **A48** L15, `guard_layer_expected`. **fix:** a comment on `CaseScore.guard_layer_expected`: `None` also when the
  end-to-end layer didn't run; only `_layer_counted`, behind `_ran`, reads it.
- **A49** L16, `returned_chunks`'s `Sequence`. **fix:** a docstring line saying it walks `events` twice, and
  `events: Sequence[Mapping[str, Any]]` in `consistency`.
- **A50** L17, `atomic_write`'s failure path. **open:** `os.open` before the `try` and closing a descriptor
  `fdopen` leaves change what a failed write leaves behind (it would stop unlinking an entry it didn't create); the
  `fsync` half adds durability and time.
- **A51** L18, `RESULTS_FILE_MODE`'s comment. **fix:** "the owner only; `atomic_write` sets it exactly".
- **A52** L19, no umask case. **fix:** a new case in `tests/core/test_files.py`: under `os.umask(0o077)`,
  `atomic_write(…, mode=0o644)` leaves mode `0o644`.

**R `02-transparency/tasks/26-evals-app-nits/review-nits.md` (15, api)**

- **A53** L9, `_check_results_path` repeats `write_results`'s setup. **fix:** `check_writable(path)` in
  `rag_core.evals.stage`, beside `write_results`, sharing `atomic_write`'s folder creation and temporary naming; the
  app calls it, and the "results file <path>" prefix the tests pin stays.
- **A54** L10, `round(self.spent, 6)`. **fix:** `SPENT_DECIMALS` moves to `rag_core/adapters/run_budget.py`, used by
  `RunBudget` and imported by `rag_evals/wiring.py`.
- **A55** L11, `probe_candidate`. **fix:** it goes; its two callers call `run_probe(…, candidate_key(config, stage),
  …)`.
- **A56** L12, `selected` and `singles`. **fix:** one list of `(case, single)`.
- **A57** L13, the `ValueError` wrap for `refuse`. **fix:** `refuse` takes a message; the printed text is the same.
- **A58** L14, `run_eval(langs=…)` coverage. **open:** a coverage check adds a refusal `run_eval` doesn't make today.
  One decision with A62.
- **A59** L15, `wait_out_cooldown` returns a bool. **open:** returning the end changes the `probe_tries_ended` log
  line (`cooldown_until`). One decision with A64.
- **A60** L21, `exc.strerror` drops the cause. **open:** a message from the exception's class and file name changes
  the refusal text an operator reads.
- **A61** L22, the probe's `ConfigError` refusal untested. **fix:** a new test in `tests/evals/test_probe.py`:
  `EMBEDDER=fake` outside `APP_ENV=local` ends in `ConfigError`.
- **A62** L23, a `langs` that doesn't cover the cases. **open:** as A58.
- **A63** L24, `summary` takes a rounded spend. **fix:** it takes the budget and rounds inside.
- **A64** L25, `_warn_tries_ended` re-reads the cooldown. **open:** as A59; logging both end reasons adds a line.
- **A65** L26, `RunOptions` indirection. **keep:** the item says it is plan-fixed and stays while the pause test is
  built this way.
- **A66** L27, `Share.rounded`, `Share.percent`. **keep:** plan-fixed (F02-T15 L9, rule A), as the item says.
- **A67** L33, `**vars(options)`. **fix:** a new test: every `RunOptions` field is a parameter of `run_eval`.

**R `02-transparency/tasks/27-gateway-config-and-agent-nits/review-nits.md` (6, api)**

- **A68** L8, `_Text` and `_Shown`. **fix:** one `HasText` protocol in `services/verification.py`; `_Shown`
  extends it with `verdict`.
- **A69** L9, a bare `"repair"`. **keep:** the item's condition, a reader of the step by name, isn't met.
- **A70** L10, `NVIDIA_KEY_ENV`. **fix:** it moves to `tests/evals/test_warm_up.py`, its only reader.
- **A71** L11, the recording check twice. **fix:** `_record` takes the outcome or a callable it calls only when
  recording; `_relay`'s own check goes.
- **A72** L12, the tool-call schema built per call. **keep:** a cached schema dict is shared across calls, and
  nothing proves LiteLLM never mutates it; the gain is negligible beside a model call.
- **A73** L13, `_merged` twice in `scan`. **obsolete:** `8e639af4` ("one span-label rule in the redactor") left one
  merge per path.

**R `02-transparency/tasks/28-infra-and-site-nits/review-nits.md` (11: 5 api, 6 site)**

- **A74** L9, `VersionDocuments`. **open:** a cached `documents(version)` at the store changes `list_projects`'
  failure path (it reads per call, so a failing store ends `unavailable` today).
- **A75** L10, `gather(…, return_exceptions=True)` in `menu` and `warm`. **fix:** a per-item helper that catches
  `Exception` and returns it, so the hand-written cancellation re-raises go; `warm` still lets every read finish.
- **A76** L11, the classifier hard-coded as the one critical warm-up. **keep:** one critical task today; a flag pays
  off with a second.
- **A77** L12, the per-tool read lock's waiters. **open:** bounding the waiters changes when a tool times out.
- **S37** L18, `playwright.config.ts` reads `process.argv`. **open:** a second config or a `globalSetup` changes how
  the suite starts, CI's shard command included (`.github/`, high tier).
- **S38** L19, `clamp` partly adopted. **fix:** `src/scripts/scene/scene.js` uses `clamp` from `../util.js` at its
  three `Math.max(0, Math.min(…))` sites (`tier`, `circ`, `idle`); the same values.
- **S39** L20, the locale pair spelled out. **fix:** `src/i18n/locale.ts` exports `LOCALES = ["en", "pt"] as const`
  and derives `Locale` from it; `content.config.ts`'s `LANGS` and `llms.txt.js`'s local list use it.
  `LangSwitch.astro`'s Portuguese-first order stays (it is what a visitor sees).
- **S40** L21, `sectionName` duplicates `SECTION_FILE`. **obsolete:** they are not one mapping: `sectionName`
  (`src/markdown/allowlist.mjs`) strips the language from a file name, `SECTION_FILE` captures it, and the shared
  list is already `SECTION_NAMES`.
- **S41** L22, `normalized(raw)` twice. **fix:** `send_head` computes it once and passes it to `_send_repo_file`.
  The `do_GET`/`do_HEAD` half is already done.
- **A78** L23, the `pg_isready` loop's `date +%s`. **open:** it is `infra/` (high tier), and the loop now calls
  `date` once per pass.
- **S42** L29, the flaky "refuses a corpus post named like a round". **open:** the fix needs a reproduction first (a
  flake hunt); it hasn't been seen since 2026-12-11.

**R `02-transparency/tasks/34-trace-page-expiry-and-legend/review-nits.md` (7, api)**

- **A79** L8, the chunk row tuple. **keep:** the item says the tuple shape is the plan's interface.
- **A80** L9, `excerpt`'s packed conditional. **fix:** the uncut early return, then `if cut and len(flat) <= room:
  return flat + EXCERPT_MARK`.
- **A81** L10, `SECONDS_PER_MINUTE`. **fix:** `ONE_MINUTE = timedelta(minutes=1)`.
- **A82** L11, three more inline inserts. **fix:** with A10.
- **A83** L12, `cut_chunks` repeats the version inserts. **fix:** with A11.
- **A84** L13, `CUT_CHUNKS` unpacked twice. **fix:** two flat dicts, `CUT_CONTENTS` and `CUT_SHOWN`.
- **A85** L14, `max_age`. **keep:** the item's condition, another test needing a range, isn't met.

**R `02-transparency/tasks/35-dashboard-charts-and-taps/review-nits.md` (10, api)**

- **A86** L8, AC3's grid repeats `scanGrid`. **fix:** `scanGrid` takes the grid, the column order and an accept
  predicate; AC3 calls it with its own widths.
- **A87** L9, finger B's `h2` by hand. **keep:** F02-T35's plan names "the first `h2`".
- **A88** L10, a misplaced comment in `check.mjs`. **fix:** moved into the `daily`/`spend` loop above its regex.
- **A89** L11, `touches.has(id) && strayed(event)`. **fix:** `if (strayed(event)) touches.delete(event.pointerId)`.
- **A90** L12, `probe()` rebuilds the tip each probe. **fix:** the tip is rebuilt and measured only when the hit
  changes; a move reuses the stored width.
- **A91** L13, the failure path leaves listeners on the host. **fix:** one `AbortController` for the host's pointer
  listeners, `webglcontextlost` and the motion query; the failure path calls `abort()`. The host is hidden then.
- **A92** L14, `lastSway` not reset out of view. **open:** a reset changes the sway's phase on re-entry, a visible
  motion.
- **A93** L15, `Column.slot_width`. **keep:** the plan names both fields.
- **A94** L16, the seed's shared random stream. **keep:** the plan fixes it, and per-day streams change the measured
  figures.
- **A95** L17, AC4's serial sleeps. **keep:** the item's condition, parallel pages not skewing SwiftShader's frame
  counts, is unproven.

**R `02-transparency/tasks/36-admin-cookies-and-tool-warm-up/review-nits.md` (4, api)**

- **A96** L8, the `ADMIN_MIDDLEWARE` loop. **fix:** the loop and the constant go; the CSRF 403 check stays.
- **A97** L9, `ADMIN_COOKIES` written per name pair. **fix:** built from the two name pairs and the three malformed
  cases; the same six requests.
- **A98** L11, `_warm_suggestions` unbounded. **open:** a bound makes a hung embed log a failure instead of holding
  startup.
- **A99** L12, "`requires_csrf_token` replaces `csrftoken`". **fix:** the docstring and the comment say "a malformed
  CSRF cookie".

**R `02-transparency/tasks/37-site-texts-accessibility-and-404/review-nits.md` (10, site)**

- **S43** L8, `.src:hover` on a tool source. **open:** an override removes a hover tint a visitor sees; the item
  calls it the owner's.
- **S44** L9, the `content` pairs. **keep:** the item waits for the alt-text syntax to be Baseline Widely available
  (about January 2027).
- **S45** L10, `.doc h4::before` and `.doc summary h4::before`. **fix:** a comment on the second rule saying it wins
  by specificity.
- **S46** L11, `Results.astro` hash columns. **obsolete:** F05-T13 (`a7d7d06`) replaced the table with per-metric
  tables and a runs list; no hash column is left.
- **S47** L12, the `path` xor `noindex` union. **keep:** the item says the plan fixes the union.
- **S48** L13, `withNode` and `treeText` fail obscurely. **fix:** each throws a message naming the selector.
- **S49** L14, `toHaveAccessibleName` and `treeName`. **keep:** the item says the plan asks for both.
- **S50** L15, a nested ternary in `page.evaluate`. **fix:** a plain function returning `{ tag, inTool }`; the same
  strings.
- **S51** L16, the `expected` map repeats the fixtures. **keep:** reading it from the fixtures would repeat the
  12-character cut, so the test would stop pinning it.
- **S52** L17, `.ans-contact` and `.ans-restart` at about 3.4 px on a phone. **open:** a phone rule changes text a
  visitor sees.

**R `02-transparency/tasks/46-language-retry-names-the-language/review-nits.md` (2, api)**

- **A100** L8, LLD 6.4 `L3`. **fix:** the bullet gains the retry's `assistant` turn with the plan's reason
  ("Documents updated").
- **A101** L9, `_asked_in_language`'s return. **fix:** one branch on `second == "claims"`, narrowing `again`.

**R `02-transparency/tasks/50-step-fallbacks-and-cache-skip/review-nits.md` (4, api)**

- **A102** L7, `AnswerCacheService(…)` three times. **fix:** a `service(store)` helper.
- **A103** L8, the same assertions twice in `test_cache.py`. **fix:** a shared assertion helper.
- **A104** L9, `last_model.replace("m", "p")`. **fix:** a `provider` column in the parameters.
- **A105** L10, `skips` re-scans the question. **keep:** the item's condition, a profile showing the scans matter,
  isn't met.

**R `05-site-in-production/tasks/02-edge-on-cloudflare/review-nits.md` (1, api)**

- **A106** L45, the Pages project's `1 to change`. **keep:** the item's condition is a provider upgrade, and the
  provider is still 5.29.0; it is `infra/`, too.

**R `05-site-in-production/tasks/10-local-end-to-end-fixes/review-nits.md` (16: 7 api, 9 site)**

- **A107** L9, `DEFAULT_PORTS` and `WEB_SCHEMES`. **fix:** one `WEB_PORTS = {"http": 80, "https": 443}` in
  `pages/format.py`, for the scheme check and the port.
- **A108** L10, `_failed`'s log fields. **fix:** one dict and one filter, the same keys in the same order.
- **A109** L11, `on_this_origin` copies the rule. **fix:** literal expected links per stored document, the same
  values.
- **A110** L12, `test_a_providers_error_code_is_kept_and_its_message_isnt` reloads the file. **fix:** the models file
  is loaded once at module level; the per-case config stays (its base URL is per test).
- **A111** L13, `insert_public_trace` takes no payload. **fix:** with A10.
- **A112** L14, the module-scoped database and client pair. **obsolete:** only `test_home_link.py` has that pair now;
  the other modules bind other databases.
- **A113** L15, `RateLimitedError` carries no code. **open:** the `model_call_failed` line of a 429 gains a field
  (LLD "Logs").
- **S53** L21, `place()` reads rects per frame. **open:** caching them misplaces the card while the answer panel
  opens or moves.
- **S54** L22, `placeCite()` reads the body's rect per frame. **open:** caching or an `IntersectionObserver` changes
  when a source's line hides.
- **S55** L23, `FRONT_Z` and `z < -0.2`. **fix:** `LABEL_BACK_Z = -0.2` at the top of `hubs.js`, with a comment on
  why it differs from `scene.js`'s `FRONT_Z`.
- **S56** L24, `fillChunk`'s nested ternary. **fix:** a lookup keyed by `rel.kind`; the same text.
- **S57** L25, the clock freeze twice. **fix:** `freezeClock(page)` in `tests/e2e/fixtures.ts`, used by
  `brain-answer.spec.ts` and `blog.spec.ts`.
- **S58** L26, viewports defined per spec. **fix:** `DESKTOP` and `PHONE` exported from `fixtures.ts`, used by
  `answer-layout`, `home` and `career` specs.
- **S59** L27, `tappable`'s two evaluates and the fixed 300 ms. **fix:** one evaluate; the fixed wait becomes a short
  `expect.poll` on the same condition.
- **S60** L28, both answer-layout tests ask the long answer. **fix:** one test per viewport, AC1's then AC2's
  assertions after one ask (the `page` fixture is per test, so no shared page); the test titles change.
- **S61** L29, the card over the steps panel. **open:** a more opaque card, or a card kept clear of the panel,
  changes what a visitor sees.

**R `05-site-in-production/tasks/14-corpus-post-formatting/review-nits.md` (6, api)**

- **A114** L7, `formatting_findings`'s rules. **keep:** a rule table can't hold the chain's callout and list state
  without a redesign of the walk, not a nit.
- **A115** L8, `_top_blocks` second walk. **keep:** the same redesign as A114.
- **A116** L9, `BROKEN`'s hand-computed lines. **fix:** each snippet stores its offending line's offset; the test
  derives the expected line, the same values.
- **A117** L10, `_body_first_line` from string lengths. **keep:** the fix changes the return of
  `rag_core.ingest.frontmatter.parse` and its three callers, for a test helper.
- **A118** L11, footnote and task list as text patterns. **keep:** the item's condition, "if the dependency is
  wanted", isn't met (`mdit-py-plugins` isn't a dependency).
- **A119** L12, lines over 120 in the dashboard posts. **keep:** the item waits for a later corpus edit (a rewrap
  is a new ingest).

**R `05-site-in-production/tasks/15-post-author-byline/review-nits.md` (4, site)**

- **S62** L9, BlogShell's `footer` opt-out. **keep:** the item says it is the plan's decision.
- **S63** L10, the hero takes `locale` only for `PostAuthor`. **obsolete:** the hero also reads `locale` for the
  cover's default alt text, so the premise no longer holds.
- **S64** L11, `expectAuthorNamed` covers everything. **fix:** a hero helper and a byline helper.
- **S65** L12, each post page loads twice per width. **fix:** one test per width visits each post once and runs both
  helpers; `indexedPostPaths` once per worker.

### Totals

| Group | fix | keep | obsolete | open | Total |
| --- | --- | --- | --- | --- | --- |
| Named files, site (S1 to S36) | 22 | 9 | 2 | 3 | 36 |
| Named files, api (A1 to A7) | 4 | 3 | 0 | 0 | 7 |
| Missed, site (S37 to S65) | 14 | 5 | 3 | 7 | 29 |
| Missed, api (A8 to A119) | 72 | 24 | 2 | 14 | 112 |
| **Total** | **112** | **41** | **7** | **24** | **184** |

The tags are this plan's reading. Implementation may move an item to **obsolete** or **open** with the reason, never
the other way without the owner.

### Out of scope

- Items that already have a status, in every `review-nits.md`.
- The review nits this task's own reviews record: they go to this folder's `review-nits.md`, for a later cleanup.

## Decisions

- **Scope.** The seven named files and every other open item at the plan commit (the task's own rule for late
  files). The sweep is `grep` of each `review-nits.md` for items with no
  `Status`/status column value; a nit recorded after the plan commit goes to a later cleanup.
- **Behavior rule.** A fix is not a cleanup when it changes what a visitor sees or hears (rendered text, markup the
  accessibility tree reads, CSS pixels, motion and timing), what a build, the ingest or the API accepts or refuses,
  what a log line or an operator's message says, startup or failure behavior, or a test's expected value. Such an
  item is **open** ("Behavior changes"). A class attribute that no style or script reads differently (S2, A37) is not
  visible; the HTML diff names it.
- **Keep, beyond the item's own condition.** An item is also kept when its suggested fix proves not to apply: it
  can't keep the output (S1, A31), it is a redesign rather than a nit (A9, A114, A115, A117), or it would weaken a
  test (S51). The status says which.
- **Obsolete.** The symbol or case is gone on `main` (checked by `grep` or the commit named), or the item's premise
  no longer holds (S40, S63).
- **One change for twin items.** A10, A82 and A111 are one `insert_public_trace` change; A11 and A83 one version
  helper; A26 and A28 one `run_metrics`; A58 and A62, A59 and A64 one decision each. S18's api half and A2/A4 sit in
  zorzo-api's `figures.mjs`.
- **Tools without a test run.** S16, S18 and S21 change capture and import tools. `import_cover.mjs`'s `coverOf` is
  covered by `tests/build/content.test.mjs`; the two capture scripts are checked by `node --check` and the
  reviewer's reading, since no capture is due (A2, A4).
- **Libraries.** The task builds no infrastructure piece and adds no dependency (`Map.groupBy` and JSON import
  attributes are in the Node the repositories run, v24).
- **PRs and commits.** Two PRs (AC3):
  1. zorzo-site `feature/f05-t17-review-nits-cleanup`, medium tier, commits by area: styles and blog components
     (S2 to S7, S10, S30, S45), `src/lib/` and content config (S15, S20, S23, S31, S33, S34, S36, S39), scripts and tools
     (S16, S18 site half, S21, S38, S41, S55, S56), tests (S19, S24 to S27, S29, S48, S50, S57 to S60, S64, S65).
     `dist-diff.md`'s two checks run on this branch.
  2. zorzo-api `feature/f05-t17-review-nits-cleanup`, medium tier, opened after the site PR so its statuses can name
     it: commits by area (dashboard pages, core and evals, tests, browser-check tools, docs and records), the LLD
     edits approved through the `lld` skill, every status line, `dist-diff.md`, the task's checkboxes and Status.
  Each diff goes through `simplify`, `code-review` high, and `security-audit` (focused, on the diff): both diffs
  touch logs, errors or a dev server (A108, A99, S41, S36). Nits from those reviews go to this folder's
  `review-nits.md`.
- **Scope of the missed items (owner, 2026-12-17).** The count missed 141 open items in 19 files (F02-T20 to T28,
  T34 to T37, T46, T50; F05-T02, T10, T14, T15), all written before it. They stay in this task, as inventoried here
  (options were: keep them; move them to a new cleanup task; close only the named 43). Every item is already read
  and decided, and the task's goal holds only with them; the cost is a larger zorzo-api PR (76 fixes, most in
  tests).
- **Behavior changes (owner, 2026-12-17).** The 24 **open** items:
  - **fixed here (2):** S10 (one `aria-hidden` span; the bar reads "blog"); A50 without the `fsync` (a failed write
    stops unlinking an entry it didn't create and leaking a descriptor). AC2's list of allowed changes covers the
    tests these two need, if any.
  - **moved (3):** S52 and S61 to F05-T18, one visible-fixes task on the answer panel (text unreadable at 390 px;
    a card hard to read over the steps panel), with the owner's visual check; A98 to F05-T19, one small API task
    (a hung embed holds startup). This task registers both `task.md` files (Status "to do") with its records.
  - **dropped (19):** S13, S22, S37, S42, S43, S53, S54, A18, A40, A58 and A62, A59 and A64, A60, A74, A77, A78,
    A92, A113. Each status says "dropped" with the behavior it would have changed; S42 reopens as a new nit if the
    test fails again.

## Files and interfaces

No interface changes for callers outside the modules named, except:
- `Base.astro`: optional `bodyClass` prop; `BlogShell.astro`: Base's props plus `footer`, forwarded;
- `homeGraph(locale, photo)`;
- `src/i18n/locale.ts`: `LOCALES` exported, `Locale` derived from it;
- `rag_core.evals.stage.check_writable(path)` (new); `SPENT_DECIMALS` moves to `rag_core.adapters.run_budget`;
- `pages.http.render_public(request, template, context: dict, …)`; `pages.eval_runs.run_metrics(run)` (new),
  `hidden_cases(runs)` without `dataset`; `trace_tools.tool_passages(events) -> (passages, marks)`;
- `rag_evals.probe.probe_candidate` removed; `rag_evals.wiring.refuse` takes a message.

zorzo-site:
- `src/styles/styles.css`; `src/layouts/Base.astro`; `src/components/` `BlogBar` (S10), `BlogShell`, `BlogPost`,
  `CorpusPost`,
  `PostToc`, new `TocList`, `HomePage`;
- `src/lib/` `results.mjs`, `og-image.mjs`, `search-check.mjs`, `structured-data.mjs`, `post-slugs.mjs`;
  `src/content.config.ts`; `src/i18n/locale.ts`; `src/pages/llms.txt.js`;
- `src/scripts/scene/scene.js`, `src/scripts/ui/hubs.js`;
- `tools/capture_figures.mjs`, `tools/import_cover.mjs`, `tools/serve.py`;
- tests: `tests/build/` `helpers.mjs`, `site.test.mjs`, `results.test.mjs`, `content.test.mjs`; `tests/e2e/`
  `fixtures.ts`, new `outside.mjs`, `blog-post`, `blog`, `home`, `corpus-sections`, `results`, `career`, `figures`,
  `post-cover`, `tools`, `brain-answer`, `answer-layout`, `post-byline` specs.

zorzo-api:
- `apps/dashboard/pages/` `eval_runs.py`, `evals.py`, `defenses.py`, `http.py`, `views.py`, `trace_tools.py`,
  `sources.py`, `labels.py`, `format.py`, `errors.py`, the trace and sources templates (A37), `static/pages/styles.css`,
  `static/pages/js/trace.js`, `static/pages/js/steps3d.js`; `apps/dashboard/data/snapshots.py`;
- `apps/evals/src/rag_evals/` `__main__.py`, `probe.py`, `agreement.py`, `wiring.py`;
- `packages/core/src/rag_core/` `tools.py`, `models_config.py`, `adapters/local_publisher.py`,
  `adapters/run_budget.py`, `evals/` (`datasets.py`, `nightly.py`, `runner.py`, `metrics.py`, `trace_checks.py`,
  `stage.py`), `services/` (`gateway.py`, `verification.py`, `conversation.py`), `agent/nodes.py`;
  `files.py` (A50);
- `tools/browser-check/` `figures.mjs`, `check.mjs`, `seed.py`, `values.mjs`, new `small-step-share.json`;
- `pyproject.toml` (a comment);
- tests under `tests/api/`, `tests/core/`, `tests/dashboard/`, `tests/evals/`, `tests/ingest/`, `tests/fakes/`,
  `tests/conftest.py`, as the items name;
- `docs/features/02-transparency/tasks/40-tests-in-parallel/measurements.md`; every source `review-nits.md`; this
  folder's `dist-diff.md` and `task.md`; the new `tasks/18-answer-panel-visual-fixes/task.md` and
  `tasks/19-bound-the-suggestions-warm-up/task.md`.

## Existing tests that change

- **Expected value changed:** `tests/build/content.test.mjs`, the twin and `series` refusals accept either file of
  the pair (S29).
- **New tests:** A1, A3, A44, A52, A61, A67.
- **Removed:** `test_faithfulness_is_backed_claims_over_published_claims` (A44, a duplicate of the `rate` test); the
  `WAIT_MIN_S` classification in `test_judge.py` (A20).
- **Moved:** the figure and cover byte limits and static attributes, from `tests/e2e/figures.spec.ts` and
  `post-cover.spec.ts` to `tests/build/site.test.mjs` (S19).
- **Restructured, every assertion kept:** S7, S24 to S27, S48, S50, S57 to S60, S64, S65, A8, A10 to A17, A19, A21
  to A23, A82 to A84, A96, A97, A102 to A104, A109 to A111, A116. Test titles change in S7, S60 and S65.

## Data change

None.

## Documents updated

None in the plan commit. After approval, through the `lld` skill:
- zorzo-api `docs/lld.md`, 6.12 "Eval run", "Faults": the wrapped router's `cooldowns` marks the gateway's walk as
  started (A43);
- zorzo-api `docs/lld.md`, 6.4 "Untrusted text in a prompt" (`L3`): the language retry's `assistant` turn holds the
  first answer's contract as JSON, the model's own output on the same passages, never logged or shown by this path
  (A100);
- zorzo-site `docs/lld.md`, "Modules": `TocList` beside `PostToc` (S6), and `Base`'s `bodyClass` if the section lists
  Base's props (S2); "Testing": `tests/e2e/outside.mjs` shared by the e2e fixtures and the capture (S16), and the
  byte and attribute checks now in `tests/build` (S19).
