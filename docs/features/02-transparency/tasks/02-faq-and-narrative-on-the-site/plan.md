# Plan for F02-T02: FAQ and career narrative on the site

Task: [task.md](task.md) · Spec: [spec.md](../../spec.md) · PRD: [prd.md](../../prd.md)

The FAQ and the career narrative, read in full on `zorzo-site` below the brain, in both languages and with no
JavaScript: a tool in `zorzo-site`'s `tools/` turns the corpus Markdown into the site's `en` / `pt` pairs between
markers in `index.html`, refuses unreviewed files, keeps only safe tags and allowed links, and has a check mode
that reports stale sections. The code lands in `zorzo-site`; this repository gets the LLD rule and the task
record.

## Criteria

### AC1

**Mark:** integration test

**Scenario:** Given a fixture domain folder (`domain.yaml` with `link_hosts`, and `corpus/` with `faq-en.md`,
`faq-pt.md`, `narrative-en.md`, `narrative-pt.md`) and a page with the markers, when the tool runs, then
the page holds, between each pair of markers, the English and the Portuguese document as the site's `en` / `pt`
pair, equal to the expected output, and nothing outside the markers changes. Given one file with
`reviewed_by_owner: false` (and, separately, without it), then the tool exits with an error naming the file
and the rule, and the page is unchanged. Given text holding `<script>`, `<img onerror=…>` and a raw `<div>`,
then they show as escaped text and no such tag is in the output. Given a blockquote, code, an image and a
rule, then the output's tags are only those of headings, paragraphs, lists, emphasis, tables and links,
each construct keeping its text. Given links to `https://github.com/…`,
`https://www.linkedin.com/…`, `https://evil.com/…`, `https://zorzo.dev.br.evil.com/`, `javascript:…`,
`mailto:…` and `/#faq`, then only the first two are links and the rest keep only their text.

**Planned test:** integration (the command run as a subprocess), `zorzo-site`
`tests/tools/test_build_sections.py`: "writes the expected en and pt sections between the markers", "refuses
a file not reviewed by the owner", "escapes HTML in the text", "keeps only the allowed tags" and "drops links
to hosts outside the link hosts".

### AC2

**Mark:** integration test

**Scenario:** Given a page the tool just wrote from the fixture folder, when the check mode runs, then it
exits 0. Given the same page after one corpus file changes, or after the text between a pair of markers is
edited by hand, then it exits non-zero and names the stale section (`faq` or `narrative`), and the page is
not rewritten. Where the check runs is decided below (Decisions, "The check runs in the site's CI").

**Planned test:** integration, `zorzo-site` `tests/tools/test_build_sections.py`: "the check passes when the
sections match", "the check fails when a corpus file changed" and "the check fails when a section was edited
by hand".

### AC3

**Mark:** Playwright test

**Scenario:** Given the site served as committed and the browser's JavaScript off, when the visitor scrolls
to `#faq` and `#narrative`, then the FAQ and the narrative read in full: every question heading and paragraph
of the committed sections is visible (with JavaScript off the page shows both languages, as all its content
below the brain does). Given the site's module blocked (only the inline language script runs, nothing builds
the sections) and `?lang=en`, then the English sections are visible and the Portuguese ones are hidden; with
`?lang=pt`, the other way round. At 360 px wide the page doesn't scroll sideways (the FAQ's table wraps).

**Planned test:** Playwright, `zorzo-site` `tests/e2e/corpus-sections.spec.ts`: "the FAQ and narrative read
with JavaScript off", "only the selected language shows" and "the sections fit a 360 px screen".

### AC4

**Mark:** integration test

**Scenario:** Given the task's site PR, which commits the sections the tool wrote from zorzo-api's real corpus
(`domains/zorzo/src/domain_zorzo/corpus/`), when its CI runs, then the check job, run against zorzo-api's
`main`, passes, and the diff between the markers is only the tool's output.

**Planned test:** the `corpus-sections` workflow of `zorzo-site`, step "check the corpus sections"
(`uv run tools/build_sections.py --check` against a checkout of zorzo-api's `main`), green on the task's PR.

## Contract

The contract doesn't change: no route, stream event or table. The anchors other pages link to are fixed here
(Decisions, "Anchors") and recorded in LLD "5. Interfaces", "Published data".

## Contract verification

- The `#faq` and `#narrative` anchors and the `?lang=` key: AC3 (the test opens them with each language).

## Decisions

- **Markdown library: markdown-it-py 4.3.0** (MIT, 2026-11-10), with its `commonmark` preset, `html` off and
  the `table` rule on. Checked in the installed code: with `html` off, the `html_inline` and `html_block`
  rules never run, so raw HTML stays text and the renderer escapes it (`escapeHtml`: `&`, `<`, `>`, `"`);
  `validateLink` refuses `javascript:`, `vbscript:`, `file:` and `data:` links, which stay literal text;
  `linkify` is off, so a bare `linkedin.com/in/…` stays text. It doesn't filter hosts or tags, so the tool
  walks its token stream before rendering: what stays is our code (below). Verdicts on the others:
  - **mistune 3.4.0, discarded.** `escape=True` escapes raw HTML and a harmful link becomes `#harmful-link`,
    so it is as safe, but its AST would need its own renderer for the token filter; markdown-it-py's token
    stream feeds its own renderer unchanged, and it follows CommonMark.
  - **Python-Markdown 3.11.3, discarded.** Checked: raw HTML (`<script>`, `<img onerror>`) and
    `javascript:` links pass through, as it dropped its safe mode in 3.0; it would need a sanitizer (nh3 or
    bleach) on top.
  - **A sanitizer (nh3) after rendering, not needed:** the token filter keeps an allowlist before any HTML
    exists, and the only attribute written is a checked `href`.
- **What stays our code** (`tools/build_sections.py`): the token filter (the allowed block and inline tokens;
  any other construct keeps only its text: an image its alt text, code its content as a paragraph, a blockquote
  its inner paragraphs; a rule is dropped), the link check (`http`/`https`, host equal to a `link_hosts` entry or a subdomain of it,
  case-insensitive; otherwise the link tokens go and the text stays), the heading shift, the front matter
  check and the markers. The link rule is the same as the answer's (LLD "6.4"), applied to a parsed `href`
  instead of free text.
- **Dependencies in the script header** (PEP 723, run with `uv run`, like `build_brain.py`):
  `markdown-it-py==4.3.0` and `pyyaml==6.0.3` (6.0.4 is from 2026-11-20, under two weeks), with
  `[tool.uv] exclude-newer = "2026-11-17T00:00:00Z"`, so the transitive `mdurl` resolves the same way on every
  run. The tests run with `uv run --with pytest==9.1.1 pytest tests/tools` (9.2.0 qualifies too; 9.1.1 is the
  older line).
- **Input:** `--domain DIR`, the domain package folder (default `../zorzo-api/domains/zorzo/src/domain_zorzo`,
  the sibling checkout `AGENTS.md` already uses), from which it reads `domain.yaml` (`link_hosts` only) and
  `corpus/faq-<lang>.md`, `corpus/narrative-<lang>.md`; `--page FILE` (default `index.html`). Front matter is
  split as the ingest does (`---` lines, `yaml.safe_load`, UTF-8 with an optional byte order mark) and the run
  is refused, before anything is written, when a file is missing, its front matter doesn't parse,
  `reviewed_by_owner` isn't `true`, or its `lang` isn't the file's language. Errors name the file and the
  rule, never a value. Exit codes: 0 written or up to date, 1 stale (check mode), 2 refused input or missing
  markers.
- **No other gate check:** the tool doesn't rerun gitleaks or the PII pass; the files it reads are the ones the
  ingest gates, and the spec asks only for the review flag.
- **Output:** between `<!-- corpus:faq -->` and `<!-- /corpus:faq -->` (and the same for `narrative`), a comment
  saying the block is generated by `tools/build_sections.py` and never edited by hand, then
  `<div class="doc en" lang="en">…</div>` and `<div class="doc pt" lang="pt-BR">…</div>`, which the page's
  existing `html[data-lang]` rule shows or hides. Headings shift down two levels (`#` → `h3`, `##` → `h4`,
  capped at `h6`), since each sits under the section's `h2`. No ids inside the generated HTML, so the two
  languages never repeat an id.
- **Anchors** (owned here; F02-T09 consumes them): the FAQ is a section of its own, `<section class="block"
  id="faq">`, between "projects" and "contact", with a hand-written `h2` (`~/andre/faq`, "perguntas" in
  Portuguese) like the other sections; the narrative is `<div class="narrative" id="narrative">` inside
  `#career`, after the roles list. A link to them carries the language: `https://zorzo.dev.br/?lang=<en|pt>#faq`
  and `#narrative`; the inline script in `<head>` already reads `?lang=` before the first paint.
- **The check runs against zorzo-api's `main`**, the corpus the ingest reads. Between a corpus merge and its
  activation the site may show text the active version doesn't have yet, for as long as that window lasts;
  accepted, since both are reviewed text.
- **Styles:** `.doc` headings, lists and the table in `assets/styles.css` with the site's existing tokens and
  JetBrains Mono; the table's cells wrap, so it fits 360 px with no sideways scroll (AC3). The "more" link
  under the brain gains "faq" ("career · work · faq · contact").
- **Allowed tags: headings, paragraphs, lists, emphasis (`strong`, `em`), tables (`table`, `thead`, `tbody`,
  `tr`, `th`, `td`) and links** (owner's decision, 2026-12-01). The corpus uses bold (`**Python**` in the FAQ's
  languages answer) and a table (the FAQ's "How long did he stay at each company?"); with only headings,
  paragraphs, lists and links, the bold would become plain text and the table would be lost or need code of our
  own to become a list. The spec's list names what the Markdown uses, and it uses these two more. AC1's text in
  `task.md` changed to match.
- **AC3 is proved in two cases** (owner's decision, 2026-12-01): with JavaScript off, both languages read in
  full; with only the site's module blocked and `?lang=` set, only that language shows. The language is chosen
  by script: with JavaScript off the `<head>` script never sets `data-lang`, and the page shows both languages,
  as all of its content below the brain does, so "the selected language with JavaScript off" can't happen.
  AC3's text in `task.md` changed to match.
- **The check runs in the site's CI** (owner's decision, 2026-12-01), as its own workflow,
  `.github/workflows/corpus-sections.yml`, on pull requests, on pushes to `main`, daily on a schedule and by
  hand (`workflow_dispatch`). It checks out zorzo-api at `main` (sparse, the domain folder only; both
  repositories are public, so no token), installs uv with `astral-sh/setup-uv` (pinned), and runs the tool's
  tests and `--check`. A check only by hand would be forgotten; with CI, a FAQ change merged in zorzo-api fails
  the next site PR and the daily run until someone runs the tool and commits, which is one command. zorzo-api's
  `apps/ingest/AGENTS.md` gains a line: after changing the FAQ or the narrative, regenerate the site's sections.
- **The documents' `source_url` stays as it is here** (owner's decision, 2026-12-01). The four documents point
  to `https://zorzo.dev.br/dash/sources#<doc_key>`, one hop away from the text; pointing them at the sections
  (`https://zorzo.dev.br/?lang=<en|pt>#faq`, `#narrative`) goes to F02-T09, which then links every document by
  its `source_url`. Not here, since a corpus change makes a new corpus version, which needs its own eval run
  before activation (LLD "6.1 Corpus version").

## Files and interfaces

- `zorzo-site` `tools/build_sections.py` (new): `uv run tools/build_sections.py [--domain DIR] [--page FILE]
  [--check]`; inside, `render(markdown: str, link_hosts: tuple[str, ...]) -> str` (the filtered HTML of one
  document), `read_document(path, lang) -> str` (the body, after the front matter check), `replace(page, name,
  block) -> str` and `stale(page, blocks) -> list[str]`.
- `zorzo-site` `index.html`: the `#faq` section and the `#narrative` block with their markers, filled by the
  tool from the real corpus; the "more" link's text.
- `zorzo-site` `assets/styles.css`: `.doc` and `.narrative` styles.
- `zorzo-site` `tests/tools/test_build_sections.py` (new) and `tests/fixtures/sections/` (new: `domain/` with
  `domain.yaml` and `corpus/`, `page.html`, `expected.html`).
- `zorzo-site` `tests/e2e/corpus-sections.spec.ts` (new).
- `zorzo-site` `.github/workflows/corpus-sections.yml` (new).
- `zorzo-site` `AGENTS.md`, "Commands": rebuild the sections, check them, run the tool's tests.
- `zorzo-site` `docs/lld.md`: section 1 "Stack" gains markdown-it-py (and PyYAML) for the tool; a new section
  "Corpus sections" (markers, output, filter, anchors, the check and where it runs, pointing to zorzo-api LLD
  "Published data" for the rules); section 7's deploy exclusions already leave out `tools/` and `tests/`.
- zorzo-api `apps/ingest/AGENTS.md`: the line about regenerating the site's sections after a FAQ or narrative
  change.

## Existing tests that change

None. No site test selects page-wide text or counts the content sections, and the new markup sits below the
brain.

## Data change

None.

## Updated documents

- `docs/lld.md`, "3. Cross-cutting implementation concepts", "Configuration" (domain values): `link_hosts` is
  also the allowlist of the site's FAQ and narrative sections.
- `docs/lld.md`, "5. Interfaces", "Published data": new paragraph "FAQ and career narrative on the site"
  (planned): not published data; the tool's rules (review flag, escaped output and allowed tags, links to
  `link_hosts`), the check in the site's CI against `main`, and the `?lang=` anchors.
- `docs/lld.md`, "8. Client", "Dashboard pages", `/dash/sources`: the FAQ and the narrative link to their
  sections on the site instead of "a page of their own" (closes that part of the first nit in
  `../../review-nits.md`).
- `docs/roadmap.md`: F02 "in progress" (the same line as F02-T01's plan, so whichever merges first sets it).
