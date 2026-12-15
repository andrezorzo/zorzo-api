# Plan for F05-T13: The round posts' results tables fit the column

Task: [task.md](task.md) · Spec: [spec.md](../../spec.md) · PRD: [prd.md](../../prd.md)

## Criteria

Every test below is in zorzo-site. The page tests run against the browser tests' build (`npm test`, the fixture
rounds; spec "Testing decisions", seam 1); the build tests run `astro build` on the fixture rounds and the fixture
zorzo-api (`npm run test:build`). "The round posts" are the fixture rounds `/blog/2026-12-04-first-round/` (FIRST)
and `/blog/2026-12-18-second-round/` (SECOND), each in English and under `/pt/`. The scenarios follow decided 1
and 3 ("Decisions taken by the owner").

**How wide the results really are.** The owner saw the fixture round (12 to 14 columns, one to three rows). The
real round `src/content/rounds/2026-12-07-free-models-round-1/` is wider: nine candidates in each stage, and in
route four of them carry 8 metrics × 2 languages, so its route table has 25 columns and 9 rows (answer: 19 × 9,
judge: 13 × 9). The form has to fit that round, not only the fixture. So the fixture round SECOND gains the real
round's nine route results files (copied as the eval wrote them, with `eval_set` and `corpus_version` set to the
fixture's, so SECOND keeps one provenance line): the browser tests then hold a stage of nine candidates, the
longest name (`openrouter/baidu/ernie-5.5-flash-preview:free`) and the longest failures cell.

### AC1

**Mark:** Playwright test

**Scenario:** Given each round post, in each language, at 1440 × 900 and at 360 × 740, when it loads, then:

- the measurements section (`.post-results`) holds no `.table-scroll` box and no element whose computed
  `overflow-x` is `auto` or `scroll`;
- every element in it that is drawn (has a client rect) ends at or before the article column's right edge
  (`.post-main`'s, + 0.5 px), and the document has no sideways scroll;
- every value of the results (each `td` of a metric table and each `dd` of the runs) is drawn: nothing in the
  results is collapsed or hidden. That the values are all there is AC2's build test.

**Planned test:** Playwright, `tests/e2e/results.spec.ts` (new), one test per page and viewport (review nit 7 of
F05-T11): "the results of <page> fit the column at <width> px". `tests/e2e/blog.spec.ts`, "on a 360 px screen",
loses its `.table-scroll` exception and its scroll-box assertion ("Existing tests that change").

### AC2

**Mark:** build test, plus the owner's visual check

**Scenario:**

- Given the fixture site, when FIRST is built, then in each language every value of today's tables is on the page
  with its labels: each metric value in the table captioned with its metric's name, on the row of its candidate,
  under the column of its language; each other value in its candidate's runs list after its label ("Run date
  (UTC)", "Commit", "Models config", "Probe", "Requests", "p50 / p95 ms", "Failures", "Failed to measure", in the
  page's language). The map (stage, candidate, label) → text equals the expected map written in the test, which
  holds today's cell texts ("0.95 · target 0.9 · passed", "0,95 · meta 0,9 · passou", "not measured · target 0.85 ·
  failed", "800 / 2100", "— / —", "rate limited 3, timeout 1, empty 1" …). The one difference from today is
  decided 3: `example/tiny-<b>model</b>`, which has no metric, is in no metric table, and the dashes today's table
  drew for it are not drawn; it keeps its runs list.
- Given SECOND, when it is built, then each stage lists every candidate of its results files once in its runs
  list, and the number of metric cells of the stage equals the (candidate, metric, language) cells decided 1
  gives for its files.
- Given `resultsView` (below) and a set of results, when it groups them, then the rules of "The results' form"
  hold: the metric order, the language order, the candidate order, the dash for a missing language, a candidate
  with no metric left out of the tables, a stage with no metric having no table, a stage with no candidate left
  out.
- Given screenshots of the real round post (`/blog/2026-12-07-free-models-round-1/`, the real build) in English at
  1440 px and in Portuguese at 360 px, full page, and (decided 2) of `/pt/blog/reading-the-dashboard/` at
  360 px, when the owner reads them, then he records his verdict in `visual-check.md` in this folder, with the
  screenshots beside it.

**Planned test:** build test, `tests/build/site.test.mjs`, "the results show every value with its labels" (new,
replacing the table-shape tests in "Existing tests that change"); unit test (`node:test`),
`tests/build/results.test.mjs` (new), "resultsView groups the results by stage and metric". The visual check is
the human part of the criterion.

## Contract

The contract doesn't change: no route, event or table. The results file is read as today (zorzo-api LLD "6.12 Eval
run", "Stage-candidate run"; zorzo-site LLD "Blog", "Refusals"); only how the page draws it changes.

## Contract verification

None (no contract item).

## Decisions

### The results' form (decided 1)

Per stage, in the order route, answer, judge, under today's `h3` ("Stage: route"):

- **Metrics:** an `h4` "Metrics" / "Métricas", then one table per metric (`table.results`), whose `<caption>` is
  the metric's name as written in the results file (as today's column heads, not translated). Its head row is
  "Candidate" / "Candidato" and then one column per language, headed by the language's code (`en`, `pt`), as
  today's `(en)` suffix. One row per candidate that has the metric in at least one language, its name as the row
  header (`th scope="row"`), sorted by name (`byText`, as today); each cell holds exactly today's text (`metricCell`:
  value, target and verdict, "reported", or "not measured"), and a language the candidate has no entry for is a
  dash, as today.
- **Runs:** an `h4` "Runs" / "Execuções", then a list (`ul.runs`) with one item per candidate of the stage, sorted by
  name: the candidate's name, then a `<dl>` of eight pairs, each pair a `<div>` holding a `<dt>` with today's
  column label and a `<dd>` with today's cell text: probe, requests (successes), p50 / p95 ms, failures, failed to
  measure, run date (UTC), commit, models config. The run date, commit and config stay together and in that
  order, as F02-T37 asked; they come last, since the post compares the calls first.
- **Orders:** the metrics in the order today's columns take (first seen over the stage's candidates by name, each
  file's metrics in file order); the languages in first-seen order over the same walk, so a third language adds a
  column with no code change.
- **Edges:** a stage where no candidate has a metric has no "Metrics" heading and no table (the route stage of a
  round where every candidate failed the probe); a stage with no candidate is not drawn (as today); a metric whose
  value is null keeps "not measured · target …" (it is a value). Nothing is deduplicated: a commit or a run date
  every candidate shares is still shown per candidate, so no reader has to guess which run a value belongs to.
- **The provenance line** stays above the stages, unchanged.
- **Why this form:** it is the only one that fits both the real round (nine candidates, sixteen metric values) and
  a 360 px screen while keeping the comparison the post makes as a column read down ("who refused best in
  Portuguese"); a table has three columns (about 39 characters at 360 px, 87 at 44rem), whatever the number of
  candidates. The post's prose ("The tables below come straight from the results files") stays true, so no
  reviewed post text changes.

### How it is drawn

- **No scroll box.** `.table-scroll` and its `tabindex`/`role="region"` wrapper go; a metric table is
  `width: 100%; table-layout: fixed`, the candidate column about a third of it and the language columns sharing the
  rest, and every cell wraps (`white-space: normal; overflow-wrap: anywhere`), so a long name or a long cell wraps
  inside its column instead of widening the table. `font-variant-numeric: tabular-nums` stays.
- **Look:** the post's table look, as today (`--rule` lines, heads in `--lilac`, row headers in `--mint-hi`, 500);
  the caption on top, left-aligned, 500, `--mint-hi`, with the space of today's gap between tables. The tables are
  not on glass (the prose rule of F05-T11).
- **Runs list:** no bullets, a `--rule` line under each item; the candidate's name in `--mint-hi`, 500, wrapping
  anywhere; the `<dl>` pairs flow on one line and wrap between pairs (`display: flex; flex-wrap: wrap`), each
  `<dt>` in `--muted` with the `<dd>` beside it, so a candidate takes about three lines at 44rem and about eight at
  360 px.
- **No script and Baseline Widely available only:** `table`, `caption`, `dl` with `div` groups, flex wrap,
  `table-layout: fixed`, `overflow-wrap: anywhere`. Nothing loads from another origin and no image is added.
- **Escaping:** every string from a results file stays Astro-escaped text, as today (the fixture candidate named
  with markup stays text).

### Code shape

- The grouping and the formatting move out of `Results.astro` into `src/lib/results.mjs`, so the rules above have
  a unit test; `fixed`, `float`, `metricCell` and `failuresCell` move unchanged, and `STAGES` and `FAILURE_KINDS`
  with them. `Results.astro` only draws the view.
- **Library verdict** (AGENTS.md, "Dependencies"): not infrastructure. A responsive-table library or CSS framework
  would add a vendored file to do what three-column tables and a `<dl>` do; no new dependency.

### The corpus posts' tables (decided 2)

The two tables are Markdown tables of two columns: `how-the-site-works` ("Data | Kept for", six rows) and
`reading-the-dashboard` ("Page | What it reads", five rows), in each language. They are not in a scroll box today:
a post's Markdown table is `width: 100%` with wrapping cells (`.doc table`; zorzo-site LLD "Blog", "Styles"), so
they already fit 44rem and 360 px. They keep their form; the 360 px test covers every corpus post page
the index links, so a future table that overflows fails the site's CI; and zorzo-api's LLD records the rule for a
post's table ("Documents updated").

### Coordination with F05-T14

F05-T14 reformats the corpus posts' text in parallel. The agreed split (owner, 2026-12-14): the form of a table in a
post is this task's decision, and F05-T14 doesn't change tables. So this task changes no corpus file; for the
corpus posts it changes zorzo-site's tests and zorzo-api's LLD only (decided 2). F05-T14's formatting rules point to
the LLD's table rule instead of repeating it.

### The implementer's decisions

- Class names, the exact column share and spacing, within the look above.
- The expected map's layout in the AC2 test.
- Whether `resultsView` takes the strings or the locale.

### Decisions taken by the owner

The owner approved every recommendation below on 2026-12-15; the alternatives stay as the record.

- **Decided 1 (task, "Decisions owned"): the results' form.** Taken: d. Alternatives:
  - a. Transpose: metrics as rows, a column per candidate. Fits the fixture's one to three candidates, but the
    real round's nine candidates make ten columns, wider than 44rem and far wider than 360 px. Fails AC1 on real
    data.
  - b. One card per candidate, "metric: value" pairs (a `<dl>` per card). Fits any width and any number of
    candidates. Comparing one metric across candidates means scrolling between nine cards; the round post's
    "The tables below" would need a reviewed text change in both languages.
  - c. Split as stated: a table of candidates × metrics, the run's metadata (date, commit, config, probe) apart.
    Removes four columns, but route still has sixteen metric columns on the real round. Fails AC1 on real data.
  - d. Split by metric (described above): per stage, one three-column table per metric (candidate, then a column
    per language) and each candidate's run data as a short labelled list. Fits 360 px and any number of
    candidates; the per-metric comparison stays a column read down; cell texts as today.
- **Decided 2 (task, "Decisions owned"): the corpus posts' tables.** Taken: a. Alternatives:
  - a. Keep them as Markdown tables (two columns, wrapping, no scroll box; they fit today); every corpus post page
    joins the 360 px test; zorzo-api's LLD records that a post's table keeps to two or three short columns.
  - b. As a, plus the site build refuses a post table of more than three columns, naming the file: a guard before
    the deploy (a zorzo-api merge rebuilds the site with no browser test), at the cost of a new refusal in the
    content sync.
  - c. Give them the results' form (a caption and grouped rows). No gain for two columns, and the Markdown pipeline
    would have to rewrite tables.
- **Decided 3 (reading of AC2, "the same values as today's tables"): a candidate with no metric.** Taken: a.
  Alternatives:
  - a. It is in no metric table; its runs list (probe "failed", the failures) says why. The dashes today's table
    draws for it are not values, so AC2 holds. On the real round this leaves out five dash rows in each of route's
    eight tables.
  - b. Every candidate of the stage is a row in every metric table, with dashes, as today.

## Files and interfaces

zorzo-site:

- `src/lib/results.mjs` (new): `STAGES`, `FAILURE_KINDS`; `resultsView(results, t)` → `{ provenance, stages: [{
  stage, langs: string[], metrics: [{ name, rows: [{ candidate, cells: string[] }] }], runs: [{ candidate,
  fields: [label, text][] }] }] }`; the formatting helpers moved from `Results.astro`.
- `src/components/Results.astro`: draws `resultsView`: the `h2#results`, the provenance, per stage the `h3`, the
  metric tables and the runs list; no `.table-scroll`.
- `src/i18n/en.json`, `src/i18n/pt.json`: `blog.metrics` ("Metrics" / "Métricas"), `blog.runs` ("Runs" /
  "Execuções").
- `src/styles/styles.css`: `.table-scroll` removed; `.results` fixed layout and wrapping cells, its caption; the
  runs list (`.runs` and its `dl`).
- `tests/fixtures/rounds/2026-12-18-second-round/route-*.json` (new, nine files from the real round, `eval_set` and
  `corpus_version` set to the fixture's).
- `tests/build/results.test.mjs` (new); `tests/build/site.test.mjs`; `tests/build/helpers.mjs` (a helper that reads
  a `dl`'s pairs and the metric tables); `tests/e2e/results.spec.ts` (new); `tests/e2e/blog.spec.ts`.
- `docs/lld.md` (with the code; "Documents updated").

zorzo-api: this folder's `visual-check.md` and screenshots (AC2), written during implementation.

## Existing tests that change

- `tests/build/site.test.mjs`, "a post shows its prose and the tables from its results files": its cell
  assertions stay (the metric cells are still `td`s); the failures and latency texts move to the runs list, read as
  `dd`s.
- `tests/build/site.test.mjs`, "each row shows the commit and config it ran on" (F02-T37, AC2): reads each
  candidate's runs list: "Commit" and "Models config" are its own pairs, right after "Run date (UTC)"; the check
  that no line lists the commits or configs together stays.
- `tests/build/site.test.mjs`, "the run column says its date is UTC": the label is a `dt` of the runs list.
- `tests/build/site.test.mjs`, "the results table's stages and failure kinds are the results files'": imports
  `STAGES` and `FAILURE_KINDS` from `src/lib/results.mjs` instead of reading `Results.astro`'s source, and its files
  include SECOND's new route files.
- `tests/e2e/blog.spec.ts`, "on a 360 px screen": drops the `.table-scroll` exception and the "the wide table
  scrolls inside its own box" assertion; adds SECOND in each language and (decided 2) every corpus post page
  the index links in each language.
- `tests/e2e/blog.spec.ts`, the `.post table.results` checks: unchanged (the first metric table of FIRST holds
  "0.95 · target 0.9 · passed").

## Data change

None.

## Documents updated

- zorzo-api `docs/lld.md`, section 5 "Published data", "Corpus posts on the blog" (decided 2): a new bullet after
  "How a post's Markdown shows on its page", the planned rule that a table in a post keeps its Markdown form across
  the column, its cells wrapping, with no scroll box, so it keeps to two or three short columns, and a wider
  comparison is split or written as a list (planned, F05-T13). No build refusal (decided 2, not b).
- zorzo-site `docs/lld.md`, with the code, in the zorzo-site PR (spec "The site", Documents): section 2 "Modules"
  (`src/lib/results.mjs`); section 5 "Development data and tests" (SECOND's nine route files); section 7 "Blog"
  ("Output": the results' form replaces "per stage … a table with one row per candidate"; "Styles": no
  `.table-scroll`, "A table's cells don't wrap … scrolls inside its `.table-scroll` box" replaced by the wrapping
  three-column tables and the runs list; "Tests": `results.test.mjs`, `results.spec.ts`).
