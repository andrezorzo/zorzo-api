# Plan for F02-T37: Site texts, accessibility and 404 markup

Task: [task.md](task.md) · Spec: [spec.md](../../spec.md) · PRD: [prd.md](../../prd.md)

Six review items that F02-T32 sent to a fix task, all in zorzo-site. The code goes to one zorzo-site PR, with one
commit per item and the 404 item (T32-72) last (decision "The T32-72 gate"). The records (the `review-nits.md`
statuses, the screenshots, Status "done") go in the zorzo-api task PR after it.

**What the code does today** (read on zorzo-site `eb6b07b`, zorzo-api `0ff6de1`):

| Item | Where | Today |
| --- | --- | --- |
| T32-54 | `src/styles/styles.css` | `.doc h4::before { content: "> " }` marks every post heading at h4. The FAQ's questions sit in `<details><summary><h4>` since F05-T06, and there the rule `.doc summary h4::before, .repos .repo-name::before` draws a rotating `">"` instead. Either way the mark is part of the heading's and the summary's accessible name. |
| T32-55 | `src/components/Results.astro` | One provenance line per post: every distinct commit, eval set, corpus version and models config of the round, sorted and joined. The published round has 1 commit and 27 config hashes: each candidate's config hash is its own, since the pinned candidate is part of the config. |
| T32-59 | `Results.astro`, `src/i18n/{en,pt}.json` `blog.run` | The run column reads "Run date" / "Data da execução", and holds the run's UTC date (zorzo-site LLD "Blog"). |
| T32-61 | `src/scripts/ui/ask.js` `toolSourceItem` | A tool source's item is a `<button class="src src--tool">` with no listener: a Tab stop that does nothing. |
| T32-62 | `styles.css` `.src-link` | `font-size: calc(11 * var(--px))`, with `--px: min(100vw / 1280, 100svh / 716)` on `.stage`, and no rule in the phone block. At 390 × 844 that computes to about 3.4 px (11 × 390 / 1280), to be measured before the change. |
| T32-72 | `src/layouts/Base.astro`, `src/components/NotFound.astro` | Every page, the two 404 pages included, gets `og:url` and the `en`, `pt-BR` and `x-default` alternates (NotFound passes `path="/404.html"`), and none has a robots meta. |

## Criteria

The Playwright tests run against the fixture build (`npm test`; spec "Testing decisions", seam 5) at Desktop
Chrome's viewport unless a viewport is named. The build tests run with `npm run test:build` on the fixture rounds
and the fixture zorzo-api.

### AC1

**Mark:** Playwright test

**Scenario:** Given the home page in English and in Portuguese, when the FAQ's questions are read by role, then
each question's heading has the question's text as its accessible name, with no leading ">", and its `::before`
still draws the ">" (its computed `content` starts with `">"`). The same holds for the other CSS marks: the
answer panel's question, its example and suggestion buttons, the steps list's lines, and the projects' names.

**Planned test:** Playwright, `tests/e2e/home.spec.ts`, "the FAQ's questions are named without their mark".
The name is checked twice for one question per language: with `toHaveAccessibleName` (Playwright 1.64.1 computes
the name itself and reads the `/` alternative text: checked in the installed `playwright-core`, `getCSSContent`),
and in Chromium's own accessibility tree through a CDP session (`Accessibility.getPartialAXTree`), which is what a
screen reader gets. The answer panel's and the steps list's marks get "the answer's marks are not read" in
`tests/e2e/tools.spec.ts`, with the same two checks; the projects' names are checked in the AC1 case.

### AC2

**Mark:** build test

**Scenario:** Given the fixture rounds, where each results file has its own models config and one stage ran on
another commit, when the site is built, then each row of each stage table shows its own commit and config hash,
cut to 12 characters, in the "Commit" and "Models config" columns (decision "Provenance layout"), in English
and in Portuguese; and the page holds no line that lists the round's commits or config hashes together. The eval set and corpus version still show once per
post.

**Planned test:** build, `tests/build/site.test.mjs`, "each row shows the commit and config it ran on".

### AC3

**Mark:** build test

**Scenario:** Given the fixture build, when a round's post is read, then the run column's header is "Run date
(UTC)" in English and "Data da execução (UTC)" in Portuguese.

**Planned test:** build, `tests/build/site.test.mjs`, "the run column says its date is UTC" (it can share the
AC2 case's build and page reads).

### AC4

**Mark:** Playwright test; the look, human review

**Scenario:**
- Given an answer that cites a chunk and a tool source (the recorded `tools` stream), when the visitor tabs
  through the sources, then focus goes from the chunk's item to its link, then to the tool source's link, and
  never to the tool source's item, which is not a `button` and holds nothing focusable but its link; a citation
  still opens the tool source's item.
- Given the screenshots of the sources list before and after the change (desktop and 390 × 844), when the owner
  compares them, then the tool source's item looks the same.

**Planned test:** Playwright, `tests/e2e/tools.spec.ts`, "a tool source is no tab stop", in both languages like
the file's other cases. Screenshots in `screens/` in this folder.

### AC5

**Mark:** Playwright test

**Scenario:** Given the home page at 390 × 844 with an answer whose sources carry links (the `tools` stream),
when the link under a source is measured, then its computed `font-size` is `12px` (decision "`.src-link` at 390 px");
at 1440 × 900 it is unchanged.

**Planned test:** Playwright, `tests/e2e/tools.spec.ts`, "a source's link is readable on a phone".

### AC6

**Mark:** build test

**Scenario:** Given the fixture build, when `404.html` and `pt/404.html` are read, then each carries
`<meta name="robots" content="noindex">` and no `og:url` and no `<link rel="alternate">`; and every other HTML file
of the build carries `og:url` and the three alternates and no robots meta.

**Planned test:** build, `tests/build/site.test.mjs`, "only the 404 pages are noindex and have no alternates".

### AC7

**Mark:** document

**Scenario:** Given the source files, when the reviewer greps `F02-T37`, then each of the six items carries
`**Status (F02-T37):** fixed in zorzo-site #<n>`, placed by the rule F02-T32 used (the Status column when the table
has one, appended to the last cell when it doesn't, under the bullet when the item is a bullet):
- `docs/features/02-transparency/tasks/02-faq-and-narrative-on-the-site/review-nits.md` (T32-54, Status column);
- `docs/features/02-transparency/tasks/14-model-eval-per-stage/review-nits.md` (T32-55 and T32-59, last cell);
- `docs/features/04-agent-and-defenses/tasks/04-tool-steps-on-site-and-trace/review-nits.md` (T32-61 and T32-62,
  bullets);
- `docs/features/05-site-in-production/tasks/02-edge-on-cloudflare/review-nits.md` (T32-72, last cell).

## Contract

The contract doesn't change: no route, event or table. The results files' shape is zorzo-api LLD "6.12 Eval run",
"Stage-candidate run", and the page only reads fields it already validates.

## Contract verification

None (no contract item).

## Decisions

- **The marks keep drawing and leave the accessible name through CSS alternative text**, `content: ">" / ""`.
  CSS alternative text is not yet Baseline Widely available (Firefox added it last, in 2024; to be confirmed with
  modern-web-guidance at implementation), so each rule keeps its plain `content` declaration first: a browser
  that doesn't read the `/` form drops the second declaration and shows the mark as today (site `AGENTS.md`, "Web
  platform", progressive enhancement). Discarded: an `aria-hidden` span written by `src/markdown/disclosure.mjs`,
  which reaches only the FAQ, needs a second path for post headings and the script-drawn marks, and moves the
  rotating marker off `::before`.
- **Both FAQ rules change:** `.doc summary h4::before` (the FAQ's questions) and `.doc h4::before` (post headings
  at h4, the same "> " mark). The first rule's selector list also holds `.repos .repo-name::before`, so the
  projects' names lose the mark from their names too; splitting the list to keep it would be code with no reason.
- **The run column's header** is "Run date (UTC)" / "Data da execução (UTC)", the wording F02-T32 recorded.
- **A tool source's item is a `<div class="src src--tool">`** in its `<li>`, with the same children. `.src`
  already sets `display`, `width`, `text-align`, `padding`, `border`, `background`, `font: inherit` and `color:
  inherit`, so a `div` renders as the button did; `.src--tool` keeps `cursor: default`. The hover border stays: AC4
  asks for the same look, and a citation still opens the item (`openSource`, unchanged).
- **The 404 pages get a `noindex` prop on `Base.astro`**, as the F05-T02 nit suggested: with it, the head has the
  robots meta and neither `og:url` nor the alternates; `og:title`, `og:description` and `og:type` stay. `path`
  becomes required only without `noindex` (a union in `Props`). The meta tag, not an `X-Robots-Tag` in
  `public/_headers`: AC6 names the meta, and a header file is F05-T02's edge configuration.
- **The fixture rounds change** so AC2 can tell a row from a flat list: each results file gets its own
  `model_config_version`, and the first round's `answer` file another `commit`. The real data already looks like
  this.
- **Order:** one commit per item, T32-72 last, all in one zorzo-site PR.
- **Seen, not in scope:** `.ans-contact` and `.answer header .ans-restart` use the same `calc(11 * var(--px))`
  with no phone rule, so they are as small as `.src-link` at 390 px. Left as they are.
- **Overlaps with other tasks:**
  - F02-T33 to F02-T36 (planned in parallel) are zorzo-api dashboard and admin tasks: no shared file. F02-T33's
    T32-37 is the same kind of fix (accessible names) on `/dash/evals`.
  - F02-T38 (zorzo-site figures) and F02-T16 (the footer's providers, `footer.privacy` in
    `src/i18n/{en,pt}.json`) touch zorzo-site too. F02-T16 edits the same two JSON files, under another key: a
    merge conflict at most, no shared text.
  - F05-T02 owns the 404 pages; its code is merged (zorzo-site `aab6d1f`, `feature/f05-t02-edge` has nothing
    left to merge; zorzo-api #165), and it stays in progress for the owner's steps (`owner-steps.md`), none of
    which touches `Base.astro` or `NotFound.astro`. Its edge tests serve `404.html` by path and status, which
    this task doesn't change.
- **Provenance layout (owner's value):** per row. Two columns, "Commit" and "Models config" / "Configuração de
  modelos", right after "Run date (UTC)", each cut to 12 characters as today; the line above the tables keeps the
  eval set and corpus version ("Measured on eval set {eval_set} · corpus version {corpus}." / "Medido no conjunto
  de avaliação {eval_set} · versão do corpus {corpus}."). Per stage would not tie a config to its row, since every
  candidate has its own config hash: the published round's stages would each list 9 (owner, 2026-12-11).
- **`.src-link` at 390 px (owner's value):** `12px`, in the existing `@media (max-aspect-ratio: 17/20)` block, the
  size that block gives `.src-top` and `.ans-note` (`.src-text` is 13 px) (owner, 2026-12-11).
- **The T32-72 gate is met:** F05-T02's site code is merged, and what remains of it are owner steps outside these
  files, so T32-72 ships in this task's PR, as its last commit (owner, 2026-12-11).
- **AC1's text** now says "don't start with the '>' mark": since F05-T06 the FAQ's mark is a rotating ">" with its
  space drawn as margin, so "> " no longer matched the page. It also gains the clause on the answer panel's marks
  (next decision) (owner, 2026-12-11).
- **The other CSS marks are fixed too:** the answer panel's question (`.ans-q`), its suggestion and example buttons
  (`.ans-suggest`, `.ans-examples button`) and the steps list's lines (`.telemetry li`, "› ") carry the same mark
  in their names, and the panel and the list are `aria-live`, so a screen reader reads it on each update and on
  each focus. The task's goal is "no stray marks", and the fix is the same declaration per rule (owner,
  2026-12-11).

## Files and interfaces

zorzo-site:

- `src/styles/styles.css`: the `/ ""` declarations after the plain ones on `.doc h4::before`,
  `.doc summary h4::before, .repos .repo-name::before`, `.ans-q::before`, `.ans-suggest::before`,
  `.ans-examples button::before`, `.telemetry li::before`; `.src-link { font-size: 12px }` in the
  phone block.
- `src/scripts/ui/ask.js`: `toolSourceItem(source, n)` builds a `div` in place of the `button`; signature and
  return value unchanged.
- `src/components/Results.astro`: the provenance line without `{commit}` and `{config}`; per stage table, two
  cells per row after the run date (`short` on the row's own value, `HASH_SHOWN`), and their headers.
- `src/i18n/en.json`, `src/i18n/pt.json`: `blog.provenance` (without commit and config), `blog.run` with "(UTC)",
  new `blog.commit` and `blog.config`.
- `src/layouts/Base.astro`: `noindex?: true` in `Props`, with `path` required otherwise; the robots meta, and no
  `og:url` and no alternates, when set.
- `src/components/NotFound.astro`: `<Base … noindex>` without `path`.
- `tests/fixtures/rounds/2026-12-04-first-round/*.json`, `tests/fixtures/rounds/2026-12-18-second-round/*.json`:
  a distinct `model_config_version` per file; another `commit` on `answer-llama.json`.
- `tests/build/site.test.mjs`: the AC2, AC3 and AC6 cases; the provenance assertion changes (below).
- `tests/e2e/home.spec.ts`: the AC1 case. `tests/e2e/tools.spec.ts`: the AC4 and AC5 cases, and AC1's answer-panel case.
- `docs/lld.md`, with the code (see "Documents updated").

zorzo-api (the task PR, after the zorzo-site PR merges): the four `review-nits.md` files (AC7), `screens/` in this
folder (AC4, and the 390 px link), `task.md` checkboxes and Status "done".

## Existing tests that change

- `tests/build/site.test.mjs`, "a post shows its prose and the tables from its results files": it pins the flat
  line "Measured at commit abc1234 · eval set … · models config 1b7e1b7e1b7e.". It changes to the new line, and the
  commit and config move to AC2's case. `ownText` still finds the line by the text before its first placeholder.
- `tests/build/content.test.mjs`: its cases edit single fields of a fixture copy (`set("model_config_version",
  "abc1234")` and the like), so new fixture values don't change them; checked when the fixtures change.

## Data change

None. The fixture rounds are test data (above); the published round's files stay as they are.

## Documents updated

None in the plan commit: zorzo-api's HLD and LLD record none of these details (its LLD "6.12 Eval run" points to
zorzo-site LLD "Blog" for the page). The zorzo-site `docs/lld.md` changes go with the code, in the zorzo-site PR,
since the plan commit can't reach that repository:
- "Blog", Output: the run column "(UTC)", the commit and config columns, and the provenance line with only the
  eval set and corpus version;
- the answer panel's sources: a tool source's item is not a control;
- "Edge function", Static paths and 404, and "Routes, one language per page": the 404 pages are `noindex` and
  carry no `og:url` or alternates; every other page keeps them.
