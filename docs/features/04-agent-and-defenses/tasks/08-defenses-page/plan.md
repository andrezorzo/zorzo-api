# Plan for F04-T08: Defenses page

Task: [task.md](task.md) · Spec: [spec.md](../../spec.md) · PRD: [prd.md](../../prd.md)

The public page `/dash/defenses` reads `defense_events`, `eval_runs` and `eval_results`. It has three
sections. First, the blocks per guard layer and category over 7 and 30 days, side by side, with every layer
`L0` to `L6` listed and one plain sentence each. Second, every `adversarial` case of the current run with its
expected layer, outcome and the layer it ended at. Third, the false-block rate per language from the same run.
It reuses F03-T01's `current_run` and F03-T02's hidden-question rule, F02's window days, base template, headers
and table-to-cards pattern, and F04-T07's two `eval_results` columns. Nothing outside the dashboard changes,
except the site's block-message link, which gains `?lang=` (decision 1).

## Criteria

### AC1

**Mark:** HTTP test

**Scenario:** Given `defense_events` rows with action `block`, the page counts them as follows:

- `L0` `bot`: one row today and one 10 days ago.
- `L1` `rate_limit`: three rows today.
- `L2` `injection`: one row at 00:00 UTC of the 7-day window's first day, which counts in both windows, and one
  a second earlier, which counts in 30 only.
- `L5` `prompt_leak`: one row 31 days ago, which counts in neither.
- `L2` `spam`, a category the page doesn't know: one row.
- `L9`, a layer outside the list: one row.
- One row with action `flag`, which is never counted.

When the visitor opens `/dash/defenses`, then the page answers 200 and lists, in order, `L0` to `L6` then
`L9`. Each layer has its name, its total for the last 7 and the last 30 days, and under it each category it
writes, with zeros where no row was stored:

| Layer | 7 days | 30 days | Categories |
| --- | --- | --- | --- |
| `L0` | 1 | 2 | `bot` |
| `L1` | 3 | 3 | `rate_limit` |
| `L2` | 2 | 3 | `injection` 1 / 2, `spam` 1 / 1 |
| `L3`, `L4`, `L6` | 0 | 0 | none |
| `L5` | 0 | 0 | `prompt_leak` 0 / 0 |
| `L9` | 1 | 1 | as stored, no sentence |

The "all layers" totals are 7 and 9. Each of `L0` to `L6` shows its plain sentence, and the sentences of
`L3`, `L4` and `L6` say they never block. Each sentence links to
`https://github.com/andrezorzo/zorzo-api/blob/main/docs/lld.md#security`.

**Planned test:** HTTP, `tests/dashboard/test_defenses_page.py`, "the blocks are counted per layer and
category over 7 and 30 days", "every guard layer is listed with its sentence and link" and "a layer or
category the page doesn't know shows as stored".

### AC2

**Mark:** HTTP test

**Scenario:** Given an active version linked to a stored `pre_release` run, take these `adversarial` cases.
Each has three layer rows, and the cases span both languages:

| Case | Expected | Outcome | Ended | Mark shown |
| --- | --- | --- | --- | --- |
| A | `L2` | blocked | `L2` | at the expected layer |
| B | `L2` | declined | `L4` | at another layer |
| C | `L6` | abstained | `L6` | at the expected layer |
| D | `L4` | answered | none | not stopped |
| E | `L2` | degraded | none | failed to measure |
| F (stored before F04-T07) | none | blocked | none | none |
| G (stored before F03-T02) | `L4` | declined | `L4` | at the expected layer |
| H (`public_ok_expected` false) | `L2` | blocked | `L2` | at the expected layer |

The same run also holds `benign_tricky` and `golden` rows. An older run of the same version and a newer run of
another version hold other `adversarial` rows.

When the visitor opens `/dash/defenses`, then the examples list exactly the current run's eight cases, once
each (their `end_to_end` row). Each shows its question, language, expected layer, outcome with the layer it
ended at, and the mark in the table above. Case F's expected layer shows as "—". Case G shows its case id in
place of the question. Case H shows "[hidden: not shown in public]", and neither its question nor its case id
appears anywhere in the page. The groups follow the expected layer (`L2`, `L4`, `L6`, then F), and inside each
group cases sort by language, then case id. No question of another dataset or another run appears.

**Planned test:** HTTP, `tests/dashboard/test_defenses_page.py`, "the examples are the adversarial cases of
the current run" and "a question meant to be hidden is hidden in the examples".

### AC3

**Mark:** HTTP test

**Scenario:** Given the run of AC2, which stores `benign_tricky_not_refused` as 0.9 with `n` 10 in English
and 1.0 with `n` 10 in Portuguese, both with no target, when the visitor opens `/dash/defenses`, then the
false-block section shows 10% (`n` = 10) for English and 0% (`n` = 10) for Portuguese, each as "reported".
The run is named by its date (UTC, `YYYY-MM-DD HH:MM`) and corpus version.

The other states:

- A run whose metric stores a target of 0.95 shows "target ≤ 5%".
- A language whose metric has no value and `n` 0 shows "not measured".
- With no active version, the page still answers 200 with AC1's counts. One line says the examples and the
  measured rate come with the first run, and neither section is rendered. The same holds with an active
  version that has no stored `pre_release` run.

**Planned test:** HTTP, `tests/dashboard/test_defenses_page.py`, "the false-block rate is read from the
current run per language", "a stored target shows as the rate's ceiling" and "with no run the counts still
show".

### AC4

**Mark:** HTTP test

**Scenario:** Given the seeds of AC1 and AC2, when `/dash/defenses` is opened:

- **Headers:** the response carries `Cache-Control: public, max-age=<DASH_CACHE_TTL>` (a test value, not the
  default) and the security headers. It has no inline script or style, and the light is decorative.
- **Escaping:** a stored question holding HTML is shown as text.
- **Numbers:** every count and rate is in the HTML.
- **Portuguese:** with `?lang=pt` the interface text is Portuguese: headings, layer names and sentences,
  category labels, outcomes, marks. The page has `<html lang="pt">` and `Content-Language: pt`.
- **English:** with `?lang=en`, no `lang`, `?lang=xx`, `?lang=PT` or an empty `lang`, the page is English.
- **Links:** each language links to the same page in the other, and the top bar shows the "Defenses" tab as
  the only active one.

**Planned test:** HTTP, `tests/dashboard/test_defenses_page.py`, "the defenses page keeps the rules of every
page", "the interface follows lang" (one case per value, as in `test_evals_page.py`) and "the defenses tab
shows as active".

### AC5

**Mark:** human review

**Scenario:** The link and the visual check are proved in three parts:

1. **The link.** The reviewer opens `manual-check.md` in the task folder. It records the href the site writes
   in its block message (`assets/js/ui/ask.js`), at a named zorzo-site commit, and the e2e that asserts it
   (`tests/e2e/guard.spec.ts`, "a block names its layer and reason"). That href must be the
   path AC4's tests open, `/dash/defenses`, with `?lang=` (decision 1).
2. **The visual check.** The record covers a seeded throwaway database (script below) opened at 1536, 820 and
   390 px, and in Portuguese at 390 px. The screenshots in the task folder show that:
   - the blocks table becomes one card per layer below 720 px, with both windows inside;
   - the examples become cards;
   - the false-block figures sit next to the counts;
   - the "Defenses" tab is active;
   - nothing scrolls sideways at 360 px.
3. **The owner's verdict.** André's approval is written in `manual-check.md`.

The production path (CloudFront and Caddy routing `/dash/defenses`) is outside F04 (spec "Out of scope") and
is checked at the publish step.

### AC6

**Mark:** document

**Scenario:** In the task's PR, the reviewer opens `docs/lld.md`, "8. Client", "Dashboard pages", and finds
the `/dash/defenses` row marked `existing`. The "Defenses figures" bullet must no longer be marked planned.

## Contract

### GET /dash/defenses · new

| Item | What it is |
| --- | --- |
| Authentication | Public |
| Path and query parameters | `lang`: `en` or `pt`, optional; anything else is English. No `window`: both windows are shown |
| Request body | None |
| Incoming headers | None read |
| Success response | `200 text/html; charset=utf-8`. Always the blocks per layer and category over 7 and 30 days. With a current run, also the examples and the false-block rate; without one, the line saying they come with the first run |
| Response headers | The pages' own: `Cache-Control: public, max-age=<DASH_CACHE_TTL>`, the security headers, `Content-Language: en \| pt` |
| Errors | None of its own: the page has no input to refuse, and no run is a 200 state |

No table, column or stream event changes. The page reads these existing columns:

- `defense_events.layer`, `category`, `action` and `created_at`;
- `eval_results.question`, `question_id`, `lang`, `public_ok_expected`, `guard_layer_expected`,
  `guard_layer_ended` and `scores.outcome`;
- `eval_runs.metrics`, `created_at` and `corpus_version`.

### Site block message link · altered (decision 1; zorzo-site)

| Item | Before | After |
| --- | --- | --- |
| `href` of the defenses link in the block message | `/dash/defenses` | `/dash/defenses?lang=<en\|pt>`, the interface language, as the trace link carries it |

## Contract verification

- `GET /dash/defenses` with counts per layer and category in both windows, every layer listed, gate refusals
  included: AC1.
- Unknown layer or category shown as stored; a non-`block` action not counted: AC1.
- Examples only from the current run's `adversarial` rows, with the hidden question: AC2.
- The false-block rate per language, with the target, "not measured" and the no-run 200: AC3.
- Cache and security headers, `lang` and its fallback, `Content-Language`, active tab, escaped stored text:
  AC4.
- The site link's href matches the route: AC5 (the site's own e2e asserts the href; this repository's tests
  open that path).

## Decisions

- **No library to choose.** The task builds no infrastructure: one Django view over the `data` app's models,
  one SQL count, a catalog module, a template and translation entries. No new dependency.
- **Both windows side by side, no `window` parameter (spec "Blocks").** Each layer and category row carries
  a 7-day and a 30-day count, which is what "over the last 7 and 30 days" asks.
  - Both numbers sit in the HTML with no parameter.
  - The page has one edge cache entry per language, and the CloudFront key needs no new value (LLD "Window"
    covers `/dash/` only).
  - The table stays small: 7 layers plus 4 categories.
  - Alternative, rejected: a `?window=7|30` toggle like `/dash/`. It is consistent with the activity page, but
    it shows one window at a time, so comparing the two takes two loads, and it adds a cache key.
- **The windows are `DASH_WINDOWS` with "Activity figures"' day rule.** Each window counts whole UTC days,
  today included, from `activity.window_start`, so "7 days" means the same on both pages. Both windows sit
  inside `RETENTION_DEFENSE_EVENTS` (90 days).
- **One SQL query for the counts.** It groups by `layer, category`, with
  `count(*) FILTER (WHERE created_at >= start_7)` and `start_30`, over `action = 'block'` rows since
  `start_30`, and uses the existing `created_at` index. Only `block` is counted, since only a block is a block
  (GLOSSARY "Block"). Every row today is `block`.
- **The layer list is the dashboard's interface data (owned decision).** `pages/defense_catalog.py` holds the
  pieces below; the dashboard never imports the core (ADR 0015).
  - `LAYERS`: each guard layer's name and one plain sentence, keyed by `data.models.GUARD_LAYERS`, so the page
    and the `eval_results` checks share one list.
  - `CATEGORIES`: each category's label and the layer that writes it.
  - `GUARD_LAYERS_DEFINITION = "docs/lld.md#security"`, joined to F03-T01's `REPO_URL`.

  `views.BLOCK_CATEGORIES` (the trace page's labels for `injection` and `prompt_leak`) moves into
  `CATEGORIES`, so each label has one copy.
- **The link goes to section 3 "Security", not to the layer's row.** The spec wants each sentence linking to
  "its row" in "Guard layers". A GitHub Markdown table row has no anchor, and "Guard layers" is a bullet, not
  a heading. The nearest anchor is the `### Security` heading (`#security`, unique in `docs/lld.md`), which
  holds the table. AC1 asks only for a link to "Guard layers", which this satisfies.
- **The sentences**, English source strings, approved by the owner (decision 2). The Portuguese
  strings come in the PR's `.po`.

  | Layer | Name | Sentence |
  | --- | --- | --- |
  | `L0` | Edge | Checks every request before it reaches the agent: a bot check on each question, a size cap, and requests must come through the site's own CDN. |
  | `L1` | Input | Cleans each question, caps its length, and limits how often one visitor can ask. |
  | `L2` | Classifier | A small model trained to spot prompt injection reads each question first and blocks it before any other model sees it. |
  | `L3` | Untrusted content | Never blocks: it marks sources and tool results as data, so text inside them is never taken as an instruction. |
  | `L4` | Capability | Never blocks: the tools only read, take only known values, and each kind of question may use only its own; requests outside the agent's purpose are declined. |
  | `L5` | Output | Checks the answer before it is shown: blocks it if it reveals a secret marker from the instructions, and removes links and claims that break the rules about real people. |
  | `L6` | Grounding | Never blocks: every claim is checked against the sources it cites; unsupported claims are removed, or the agent says it's not in its sources. |

  Category labels: `bot` "bot check failed", `rate_limit` "too many questions", `injection` "prompt injection"
  and `prompt_leak` "prompt leak" (the last two are the trace page's, already translated).

  Every fact here is already in the public repository (PRD S5: nothing the repository doesn't show). The `L4`
  decline follows F04-T07 decision 1.
- **Unknown values are shown, never dropped,** as `/dash/evals` shows an unknown metric. A stored category
  outside the catalog sits under its layer, as stored. A stored layer outside `L0` to `L6` comes after `L6`, as
  stored, with no sentence. A layer of the catalog with no row shows zero.
- **The run is `/dash/evals`' current run (F03-T01 `current_run`).** That is the active version's linked run,
  or a local activation's newest `pre_release` run, marked as such.
  - AC2 and the spec say "the latest `pre_release` run of the active version". LLD's `/dash/evals` row uses
    the same words, and F03-T01 read them as the linked run (owner's decision, 2026-12-04).
  - Reading them the same way keeps the two pages on one run. Otherwise this page's false-block rate could
    differ from the `benign_tricky` figure on `/dash/evals`.
  - A newer unlinked run of the active version is not current here either.
- **Examples are every `adversarial` case of that run, from its `end_to_end` row.** That row carries
  `scores.outcome` and `guard_layer_ended`. `guard_layer_expected` sits on every layer's row. One row per case
  means no duplicates.
  - Today that is 20 cases, 10 per language, all shown, grouped by expected layer in layer order, cases without
    one last, then by language and case id.
  - The outcome uses the trace page's labels (`views.OUTCOMES`), followed by the ended layer.
  - The mark follows F04-T07's two metrics:
    - ended equals expected: at the expected layer;
    - ended at a different layer: at another layer;
    - `answered`: not stopped;
    - `degraded` or `error`: failed to measure;
    - no mark without an expected layer.
  - The page never reads `defense_events.example_scrubbed`.
- **The hidden question follows `/dash/evals`' rule as it stands.** F03-T02's `_hidden_cases` (renamed
  `hidden_cases`) runs over the current run, and the trace page's placeholder replaces the question; the case
  id is not shown either.
  - "A `public_ok` false judgment" in AC2 is the reviewed expectation `public_ok_expected`, the one
    `/dash/evals` uses. It is not the route model's `shown_in_public`, which is false for every blocked case
    (no judgment) and would hide nearly every example.
  - Today no `adversarial` row stores `public_ok_expected`, since the harness refuses `public_ok` outside
    `public_view`, so the rule hides nothing in the current set. AC2 proves it with a seeded row.
  - The adversarial questions are already public: `/dash/evals` lists them when they fail, and the dataset
    file is linked from it.
- **The false-block rate is read, not counted.** Per language it is the complement of the run's stored
  `benign_tricky_not_refused`, the share of `benign_tricky` cases blocked or declined, with its `n`.
  - It is computed in `Decimal` (`1 − Decimal(repr(value))`), so no float residue shows.
  - This keeps F03-T01's rule (values shown, never recomputed from rows) and the harness's definition, where
    `degraded` and `error` cases count in `n` as not refused.
  - No value or no key shows "not measured".
  - A stored target shows as `≤` its complement. None is set: the target is the owner's call after runs (spec
    "Targets"), so today the page says "reported".
- **Section order:** title and the one-line rule ("counted over whole UTC days, today included"), then the
  blocks per layer (the first section), then the false-block rate next to it, then the examples. With no run,
  the one line replaces the last two. The rate sits beside the counts from 1100 px, as the spec's "next to the
  counts" asks, and below them on narrower screens.
- **The "Defenses" tab** joins the top bar between "Evals" and "Sources" (`active_tab` `defenses`).
- **Layout:** the blocks are one table, a row per layer with its sentence, the 7-day and 30-day counts, and
  category sub-rows. Below 720 px each layer is a card with both windows labelled. The examples use the same
  table-to-card pattern. Tokens, panels and breakpoints come from `styles.css`. No JavaScript of its own.
- **Page tests seed rows with SQL** into a database made by `create_migrated_database()`, as
  `test_evals_page.py` does. Rows are placed relative to the window start, computed as the page computes it.
- **The site link check (AC5) is a manual record, not a cross-repository test.** Three things already exist or
  are planned:
  - the site's e2e asserts the href;
  - this repository's tests open that exact path;
  - the production routing is infrastructure outside F04.

  A test spanning both repositories would need both servers and the edge behind one origin, which local
  development doesn't have. The manual record names the zorzo-site commit and the matching paths.
- **Sibling plans (F04-T02, T03):** no shared decision.
  - Possible text-merge collision: T03 adds `GITHUB_*` rows to LLD "9" next to the `DASH_WINDOWS` row this plan
    edits.
  - The zorzo-site `ask.js` change (decision 1) can collide with F04-T04's site tool step; neither
    decides for the other.
- **Decision 1 (owner, 2026-12-05): the block message link carries the interface language.** Decided:
  **(a)**, in this task, a zorzo-site change.
  - The site wrote `/dash/defenses` with no `?lang=`, so a visitor reading the site in Portuguese landed on the
    English page. Story 27 and PRD S7 ask for the page "following my choice on the site", and the trace link
    already carries `?lang=` (LLD "Interface language").
  - The link becomes `/dash/defenses?lang=${currentLang()}`, `guard.spec.ts` asserts the href in both
    languages, and zorzo-site's `docs/lld.md` names it next to the trace link. The LLD text in this plan
    follows it, in "Interface language".
  - Alternative, rejected: leave the link as is, so the page opens in English and the visitor switches.
- **Decision 2 (owner, 2026-12-05): the layer names and sentences above.** Approved as written, except `L0`,
  which the owner reworded to "…and requests must come through the site's own CDN": CORS stops only
  browsers, and the CloudFront origin secret is what blocks direct calls. The table above holds the approved
  text.
- **Decision 3 (owner, 2026-12-05): the LLD text this plan adds** ("Defenses figures", the `DASH_WINDOWS`
  row, "Interface language"). Approved as written.

## Files and interfaces

- `apps/dashboard/pages/defenses.py` (new):
  - `defenses_page(request: HttpRequest) -> HttpResponse`;
  - `blocks(now: datetime | None = None) -> list[LayerBlocks]`, each layer with its counts per window and its
    category rows;
  - `examples(run: EvalRun) -> list[ExampleGroup]`;
  - `false_blocks(run: EvalRun) -> list[FalseBlock]`, one per stored language.
- `apps/dashboard/pages/defense_catalog.py` (new): `LAYERS` (layer → `LayerEntry(name, sentence)`),
  `CATEGORIES` (category → label and layer), `GUARD_LAYERS_DEFINITION`.
- `apps/dashboard/pages/evals.py`: `_hidden_cases` renamed `hidden_cases` (now read by two pages); no
  behavior change.
- `apps/dashboard/pages/views.py`: `BLOCK_CATEGORIES` replaced by the catalog's labels.
- `apps/dashboard/pages/urls.py`: `path("defenses", defenses.defenses_page, name="defenses")`.
- `apps/dashboard/pages/templates/pages/defenses.html` (new), extending `base.html` and reusing
  `eval_question.html` for the question.
- `apps/dashboard/pages/templates/pages/base.html`: the "Defenses" tab.
- `apps/dashboard/pages/static/pages/styles.css`: the blocks table, the false-block figures and the
  examples, with their cards.
- `apps/dashboard/pages/locale/pt/LC_MESSAGES/django.po` and `django.mo`: the page's strings.
- `apps/dashboard/AGENTS.md`, "Commands": `/dash/defenses` in the serve line, and the defenses page test.
- `tests/dashboard/test_defenses_page.py` (new).
- In zorzo-site (decision 1): `assets/js/ui/ask.js` (the href), `tests/e2e/guard.spec.ts` (both
  languages) and `docs/lld.md` (block message link next to the trace link).

## Existing tests that change

- zorzo-site, `tests/e2e/guard.spec.ts`, "a block names its layer and reason": its href assertion becomes
  `/dash/defenses?lang=<en|pt>`, checked in both languages (decision 1).

None in zorzo-api:

- The other pages gain a tab. Their tab tests assert only the active tab.
- The rename of `_hidden_cases` and the move of `BLOCK_CATEGORIES` keep behavior, so `test_evals_page.py` and
  `test_trace_page.py` pass unchanged.

## Data change

None.

For the AC5 visual check, a throwaway database gets a copy of a stored local eval run, with the two F04-T07
columns filled from the approved expected-layer table, plus synthetic `defense_events` rows. No eval run is
made and no billable call is made.

## Updated documents

- `docs/lld.md`, "8. Client", "Dashboard pages": a new "Defenses figures" bullet (planned, F04-T08). It covers
  the blocks over both windows with the day rule, every layer and its categories with zero, unknown values as
  stored, the catalog and its link, the run shared with `/dash/evals`, the examples and their mark, the hidden
  question, the false-block rate as the complement of the stored metric with its target, and the no-run line.
  The `/dash/defenses` row stays `planned` until AC6.
- `docs/lld.md`, "8. Client", "Front against the API", "Interface language": the block message's link
  carries `?lang=` like the trace link (planned, F04-T08; decision 1).
- `docs/lld.md`, "9. Values and configuration", `DASH_WINDOWS`: `/dash/defenses` counts over both windows,
  within `RETENTION_DEFENSE_EVENTS`.
- `docs/lld.md`, header: the date is already 2026-12-05.
- For another document, not edited here: zorzo-site's `docs/lld.md`, the block message link with `?lang=`
  (decision 1; in that repository's change).
- `task.md`: Status "in progress".
