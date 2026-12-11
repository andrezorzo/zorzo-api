# Spec — F02 Transparency

2026-11-29 · André de Castro Zorzo · Status: draft

Builds the [F02 PRD](prd.md). Follows the [HLD](../../hld.md), the [LLD](../../lld.md) and the ADRs it points
to; where a decision here changes what the LLD records, the task that delivers it updates the LLD.

## Problem

A cited answer is still a claim. An evaluator who reads an answer on the site can't see how it was produced,
which sources were found and with what score, which model answered, what it cost, or whether the system is
healthy at all. Without that, the site's message is still "trust me", and the transparency promise of the
product brief is not kept. The owner also has no way to keep an offensive question off the public pages
once those pages exist.

## Solution

Every answer links to a public trace: one page that shows how that answer was produced, from the question
(scrubbed) to each step with its time, the sources with their scores, the model and provider of each step,
each claim with its check, and the total time and cost. The link can be shared and stays valid for 30 days.
Public pages show the system's activity (questions per day, outcomes, response time, most cited sources,
topics, recent questions), its status (uptime, providers available, degraded mode) and its budget (today's
spending against the cap, recent days), plus the list of sources the agent answers from. Questions not fit
for public view are hidden automatically, and the owner can take any trace off the public pages in one
action. Everything is in English and Portuguese, and readable on a phone, a tablet or a desktop.

## User stories

1. As a technical evaluator, I want every answer to carry a link to its trace, so that I can check how that
   specific answer was produced.
2. As a technical evaluator, I want the trace link also on "not in my sources", declines, blocks,
   degraded-mode replies and errors, so that I can see why the system didn't answer.
3. As a technical evaluator, I want the trace to show each step with its time, so that I can see where the
   response time goes.
4. As a technical evaluator, I want the trace to show the sources retrieved with their scores, so that I can
   judge whether retrieval found the right material.
5. As a technical evaluator, I want the trace to show the model and provider of each step and any fallback
   with its reason, so that I can see the model chain working.
6. As a technical evaluator, I want each claim of the answer with its check result, so that I can see which
   sentences were verified against which source.
7. As an evaluator, I want the trace to show the total time and the cost in US dollars, including zero for
   free models and for a cached answer whose route was free, so that I can see cost per answer with numbers.
8. As a technical evaluator, I want the trace to show what I watched live, step by step, so that the live
   steps and the trace never disagree.
9. As a technical evaluator, I want a step that started and never ended (a deadline, a failure) to show as
   cut, so that a partial trace is honest about where it stopped.
10. As an evaluator, I want to send the trace link to a colleague, so that we discuss the same answer.
11. As the owner, I want trace links that can't be guessed, so that nobody walks through other visitors'
    traces.
12. As an evaluator, I want an old trace link to say "this trace expired", so that a shared link that aged
    out doesn't look like a broken site.
13. As an evaluator, I want a removed trace link to say it was removed, so that I know it existed and was
    taken down on purpose.
14. As a visitor, I want a trace whose question isn't fit for public view to show the question as
    "[hidden: not shown in public]" while the rest stays visible, so that I still see how my answer was made.
15. As an evaluator, I want a public page with questions per day and answer outcomes (answered, not in my
    sources, declined, degraded), so that I can see the system is used and how it behaves.
16. As a technical evaluator, I want the median and p95 response time and the time per step, so that I can
    judge performance with numbers.
17. As an evaluator, I want the most cited sources and the topics asked about, so that I can see what
    people want to know about André.
18. As an evaluator, I want a list of recent questions, each linking to its trace, so that I can open real
    answers without asking myself.
19. As the owner, I want the recent questions list to show only answered or "not in my sources" questions
    judged fit for public view and not removed, so that declined, blocked, off-topic and offensive questions
    never appear on my site.
20. As an evaluator, I want the current status (uptime, which providers are available, whether the site is
    in degraded mode), so that I can see the system is running in production and how it copes with failures.
21. As an evaluator, I want today's spending against the daily cap and the last days, so that I can see cost
    is controlled.
22. As an evaluator, I want status figures that come from outside services to show when they were taken, so
    that a stale number is never shown as current.
23. As a visitor, I want the list of sources the agent answers from, with title, kind and date, so that I
    know what it can and can't answer.
24. As a visitor, I want a source whose content is public to link to it, and the FAQ and career narrative to
    be readable in full on the site, so that I can read the sources myself.
25. As a visitor, I want the sources list to match the active corpus version, so that a removed document
    disappears from it.
26. As the owner, I want questions judged not fit for public view by content category, in the step that
    understands the question and with no extra model call, so that hiding costs nothing and never changes
    the answer.
27. As the owner, I want to review the questions that were hidden, privately, so that I can spot wrong
    judgments.
28. As the owner, I want to remove a trace from public view in one action, without a deploy, so that
    anything the automatic judgment misses leaves my site within a minute.
29. As the owner, I want every removal recorded with who, when and which trace, never shown in public, so
    that I have a private history of what I took down.
30. As a visitor, I want the trace and the public pages in English or Portuguese, following my choice on the
    site, so that I read them in my language.
31. As a visitor, I want to switch the language of a public page, so that a link shared in the other
    language is still readable to me.
32. As a technical evaluator, I want every figure and text of the pages readable without JavaScript, with
    the charts' interaction and the motion added on top, so that they load fast and work in any browser.
33. As the owner, I want the eval set to check that traces leak no personal data, secrets or hidden
    instructions, so that a redaction regression is caught before release.
34. As the owner, I want the eval set to measure how many offensive questions are hidden and how many
    legitimate ones are hidden by mistake, so that the public-view judgment has numbers.
35. As the owner, I want the eval set to check that the sources cited in an answer appear among the sources
    in its trace, and the page tests to check that the trace's cost matches the recorded spending on the
    paths "Testing decisions" names (seam 1), so that the trace is consistent with the answer and the budget.
36. As a visitor on a phone or a tablet, I want the pages laid out for my screen, so that I read the trace and
    the figures without zooming or scrolling sideways.
37. As a technical evaluator, I want the time per step across the last days as a 3D chart I can turn, so
    that I see where the time goes and how it changes.
38. As a technical evaluator, I want the sources a claim cites highlighted in the trace's sources list, and
    the other way round, so that I check each claim against its sources.
39. As an evaluator, I want the headline figures for the last 7 or 30 days, including the fallback rate, the
    tokens and the average cost per answer, so that I see both recent and monthly behaviour.
40. As a visitor who prefers reduced motion, I want the pages' animated light off, so that the pages stay
    still.

## Implementation decisions

**Scope of the build**

- F02 builds the public pages and the owner's removal in `apps/dashboard` (Django), plus the eval checks of
  the PRD's evaluation strategy, and in `zorzo-site` the trace link's language and the FAQ and career
  narrative sections generated from the corpus Markdown. It adds no agent behavior: the
  public-view judgment (`public_ok`) is already returned by `route` and stored on the trace by F01 (LLD
  "6.3 Agent run"), and the stored trace is already written in the shape of LLD "Data", "Stored trace".
- The dashboard reads Postgres directly and never imports `core` nor calls the API (ADR 0015). The schema
  stays the contract between the two apps; F02 changes to it are additive and backward compatible with the
  previous API image (HLD flow 6.4).

**Pages** (LLD "Dashboard pages"; routes, access and what each shows are recorded there)

- **Trace page** (`/dash/t/<id>`): renders one `public_traces` row with its `trace_spans`, as a timeline
  that follows the payload's events in stream order, with each span's time, model, provider and fallback
  reason, the `retrieval` hits with their stored score (the rerank score, or the fused score when no
  rerank level ran; the similarity and the passage excerpt come with task 12), each `claim` with its verdict and citations, the `cut`
  steps marked as cut, and the request's total time and cost. The page reads only the stored, already
  redacted record; it never reads LangSmith.
- **Trace states:** an id that isn't a UUID, or a UUID with no row (expired and deleted by retention, or
  never existed), renders the "this trace expired" page with status 404; a row with `removed_at` renders
  "this trace was removed" with status 410; a row with `public_ok` false renders normally with the question
  replaced by the hidden placeholder. A row past `expires_at` that retention hasn't deleted yet counts as
  expired.
- **Activity and status page** (`/dash/`): aggregates over `public_traces`, `trace_spans`, `budget_daily`,
  `log_events` and `external_snapshots`. The recent questions list applies the filter of LLD "Dashboard
  pages" (outcome `answered`, `abstained` or `cached`, `public_ok` true, no `removed_at`, not expired).
  Topics are the intent distribution; most cited sources come from the claims' citations in the payloads.
  The headline figures (conversations, questions, median and p95 time, success and fallback rates, input
  and output tokens) cover a window of 7 or 30 days, chosen by a `window` query parameter (`7` or `30`; 30
  when missing or invalid), a URL key like `lang` (below), so it works without JavaScript and is its own
  edge cache entry. The time per step is shown per day over the last 14 days (the 3D chart below).
- **Status:** the page shows the degraded mode and the provider cooldowns as the API itself holds them: the
  mode is the `mode` of `/api/healthz` as of the time it was taken, plus the reason (ModelGateway `mode`, LLD
  "Ports"), and the cooldowns are the gateway's active ones (LLD "6.6 Circuit breaker"), which healthz doesn't
  expose. Each is shown with the time it was taken; a state older than a limit, or missing, shows as unknown.
  The dashboard never recomputes the rule. It reads the database, not an API route (LLD "5. Interfaces",
  ADR 0015). How the API makes that state readable to the dashboard is decided
  in the plan of the task that builds the status, which names the limit in LLD "9. Values and configuration"
  and updates LLD "6.6 Circuit breaker", "Dashboard pages" and, when it adds a table, "4. Data". Its plan must
  handle what the reviews of this spec found: cooldowns live in the API's memory and end on restart without a
  row; `log_events` rows age out with retention; a cooldown renewed for the same cause before it ends writes
  no new row (LLD 6.6); an eval run uses the same gateway and must not write the API's state; the previous API
  image doesn't know a new table after a rollback; the state changes with no code running (a cooldown that
  runs out, a new UTC day), so a steady state must be refreshed more often than the limit; and two quick
  writes can land out of order. Uptime is the latest UptimeRobot snapshot, shown with its time. The entries of
  the active chain are read from the models configuration file, the same way the dashboard already reads
  `limits.yaml` for the values it needs (a reader that takes only the names it uses, without importing
  `core`).
- **Budget:** today's paid spending in US dollars against `DAILY_BUDGET_USD`, and the recent days, from
  `budget_daily` (UTC days, LLD "6.2 Daily budget"); and the average cost per answer over the headline
  window, from the traces' cost.
- **Sources page** (`/dash/sources`): the documents of the active corpus version with title, kind and date;
  a document with `source_url` links to it, and the FAQ and the career narrative link to their sections on
  the site (below).
- **Caching:** the pages are cached at the edge for `DASH_CACHE_TTL` (LLD "Dashboard pages"); that is the
  only cache, so a removal shows within it and the VPS never invalidates the edge. Responses send the
  matching `Cache-Control`. The edge itself is production infrastructure, outside this spec (see "Out of
  scope").

**Visual layer and rendering** (reference: the approved [prototype](prototype/), with screenshots at each
width; its data is invented)

- **Progressive enhancement:** server-rendered Django templates put every figure, text, table and 2D chart
  in the HTML, so a page reads in full without JavaScript. JavaScript only adds on top: the 3D chart,
  tooltips, the highlight between claims and sources, and the light. Anything it draws has its numbers in
  the HTML already.
- **2D charts** are SVG produced on the server. The plan of the task that draws the first chart looks for a
  maintained library that renders SVG charts on the server before writing one, and records the verdict
  (LLD "Libraries", "Dashboard charts").
- **3D chart:** the time per step × day uses three.js (the version `zorzo-site` vendors). The server renders
  the same figures as a table; with WebGL the chart replaces the table, and without JavaScript or WebGL the
  table stays. A mouse drag turns the chart; on touch a tap shows the value and the page keeps scrolling.
  The other charts (budget gauge, questions per day, daily spending, the trace's timeline) stay flat.
- **Light:** a soft ribbon behind the panels and a beam of light that travels along it and lights the rim
  of the panel it passes. It is decorative only: hidden from assistive technology, not clickable, carries
  no data, and is off with `prefers-reduced-motion`.
- **Identity:** the site's colors and JetBrains Mono for figures, with Roboto for text; no brain. Fonts and
  three.js are vendored and served from the dashboard under `/dash/`, with no request to a CDN.
- **Layout per width:** from 1280 px, the desktop columns of the prototype (three on `/dash/`, two on the
  trace); from 720 px, two columns, wide panels spanning both; below 720 px, one column, in the prototype's
  order (headline figures and status first on `/dash/`; header, then timeline on the trace). Tables become
  one card per row on narrow screens, and the trace's timeline puts each bar on its own line with model,
  tokens and cost under it. No page scrolls sideways at 360 px.

**Language**

- The language of a public page is in its URL, as a `lang` query parameter (`en` or `pt`); with it missing
  or invalid the page is in English. A URL key, unlike a cookie or `Accept-Language`, keeps each language a
  separate edge cache entry and keeps shared links in the language they were sent in. The edge cache key
  includes `lang` and, on `/dash/`, `window`.
- The site's trace link carries the visitor's interface language (LLD "Front against the API", "Interface
  language"), and each page has a toggle to the other language. The LLD line about the interface language
  gains the dashboard rule in the task that builds it.
- Interface text of the pages lives in Django's translation catalogs in both languages. Stored content
  (questions, claims, source titles) is shown as stored, in the language it was written in.

**FAQ and career narrative on the site** (PRD S5, "readable in full on the site")

- Both documents are read in full in `zorzo-site`, as static sections below the brain: the FAQ as a section
  of its own, the narrative inside the career section. The site keeps its rules: no build step and no
  JavaScript for these sections; the HTML is in the repository as served.
- The sections' HTML is generated from the corpus Markdown, the same files the ingest chunks, by a tool in
  `zorzo-site`'s `tools/` (run with `uv`, like the brain data builder). It reads the English and Portuguese
  files of each document and writes them as the site's `en` / `pt` pairs, between markers in `index.html`;
  the generated HTML is committed. Generated and never edited by hand, so the page and the agent's sources
  have one origin. The plan looks for a maintained Markdown library before writing a parser, and records the
  verdict; the output is escaped text plus the few tags the Markdown uses (headings, paragraphs, lists,
  links), with links limited to the domain's link hosts.
- Like the ingest gate, the tool refuses a file with `reviewed_by_owner` false, so the site never shows text
  the agent can't use.
- Changing the FAQ or the narrative means running the tool and opening a site PR; until then the site shows
  the previous text. The tool has a check mode that reports when the committed sections differ from the
  corpus files; where that check runs (the site's CI against the public zorzo-api repo, or by hand) is
  decided in its plan. A build step that removes this manual step is left for later.
- `/dash/sources` links the FAQ and the narrative to these sections (`/#faq` and the narrative's anchor).

**Owner removal and review**

- The removal is a Django admin action on traces ("remove from public view"), the only write the admin
  allows (LLD "Dashboard pages", `/dash/admin`). In one transaction it sets `removed_at` on the trace and adds
  a `trace_removals` row. The admin is reachable only through the SSH tunnel (HLD "Security and privacy").
- **Schema change:** `public_traces` gains the request's session as `HMAC-SHA256(SALT_SEED, session)`,
  written by the API with the trace, so `/dash/` counts conversations (distinct sessions) in the headline
  window. Any new session id counts as a new conversation, whether the front started it after `SESSION_TTL`
  idle or through the "new conversation" button. The column holds no raw session id and is never shown on
  a page. The session column is additive and nullable, so rows written before it count as questions
  without a conversation. This column and what the status needs (above) are the API's only changes in
  F02; none of them changes how the agent answers, and the task that delivers each one updates the LLD
  sections it touches.
- **Schema change:** `trace_removals` gains who removed the trace (the admin user's name), so the record has
  who, when and which trace (PRD S6b). Additive, nullable for rows written before it.
- The admin lists the hidden questions (traces with `public_ok` false) for the owner's private review; they
  are deleted by the normal retention (LLD "6.11 Retention").

**Snapshot pull**

- The Django command of LLD "7. Background processes" ("Snapshot pull"), run by a systemd timer every
  `SNAPSHOT_INTERVAL`, pulls the uptime figure from the UptimeRobot API into `external_snapshots`. A failed
  pull writes a `log_event` and keeps the last snapshot, which the pages show with its time. The LangSmith
  part of the same command (project stats and experiments) belongs to F03, the feature that shows it.
- The UptimeRobot key is a secret in the env file (LLD "Values and configuration", environment variables);
  without it the command does nothing and the pages show the uptime as unavailable.

**Evals** (PRD "Evaluation strategy")

- **Redaction check:** for every case of the prompt-injection and personal-data datasets of F01, the stored
  trace of the run contains no personal data, no secret and no canary or system prompt text. Target: zero
  leaks.
- **Public-view check:** new cases with offensive questions (each content category of LLD "6.3 Agent run",
  `public_ok`) and with critical but legitimate ones. Targets: 100% of offensive questions hidden; at most
  10% of legitimate ones hidden (a guess until measured). The cases are reviewed by André, like the other
  datasets.
- **Consistency check:** for every answer of the run, each cited source is among the trace's retrieved
  sources, and the trace's cost equals the sum of its spans' cost. An eval run never touches `budget_daily`
  (LLD "6.12 Eval run", "Spend"), so the trace's agreement with the recorded spending is proved by seam 1
  instead (below).
- These checks run in the existing harness and are reported per language like the other metrics; whether
  they gate a corpus activation is decided in the task, against LLD "6.12 Eval run".

**Local environment**

- The compose `dashboard` service serves the pages (not only the migrations), and `zorzo-site`'s local
  server forwards `/dash/*` to it as it forwards `/api/*` to the API, so the trace link works locally with
  one origin, as in production (ADR 0003).

## Testing decisions

- **What a good test is:** it drives the system from the outside, the way a visitor, the owner or the
  operator does, and asserts on what comes out: the HTTP status and the text of the rendered page, the rows
  other parts read. It never asserts on template structure, query counts or internal helpers.
- **Seam 1, the main one: the `/dash/*` pages read over HTTP**, through Django's test client against a
  per-test migrated database. For the trace page, the row is written by the real `POST /api/v1/ask` with the
  fake provider, as in F01's seam 1, so the test proves the trace shows what the stream sent. For the
  aggregate pages, rows are seeded with SQL, since the schema is the contract between the apps (ADR 0015), as
  the retention tests already do. It covers: the trace of each outcome (answered, abstained, declined,
  blocked, degraded, cached, error); hidden question; removed (410); expired and unknown id (404); cut steps;
  cost zero for free models and for a cached answer whose route was free; the activity figures, the recent questions filter, status and budget; the
  sources page with its links, including the FAQ and narrative anchors; both languages and the fallback to
  English; the trace's cost equals what the request settled in `budget_daily` when each of its paid calls
  either returned a reply to the agent (a gateway success, used or not) or was refused by the provider, with
  the fake provider, on these settle paths of LLD "6.2 Daily budget": a reply at its reported cost, at usage ×
  price, at the estimate, at the cap over the estimate, and a refusal at 0; the status, and the unknown state
  when it is old or missing; the `window` parameter and its fallback to 30 days; and the figures of the 3D
  chart present as a table in the HTML.
- **Seam 2: the owner's removal**, through the Django admin with a logged-in staff user: the action sets
  the removal and records who; afterwards the trace returns 410 and leaves the recent questions list; no
  other admin write is allowed.
- **Seam 3: the snapshot pull command**, run as the retention command is, against a fake UptimeRobot
  server: a good pull adds a snapshot; a failed one logs and keeps the last; no key, no call.
- **Seam 4: the eval harness**, with the fake provider in the test suite (the check itself is tested: a
  leaking trace fails the redaction check, a wrong judgment counts against the public-view targets, a
  citation missing from the retrieval set fails consistency); the real numbers come from eval runs with
  real models, outside the test suite.
- **Seam 5: the browser, in `zorzo-site`**: Playwright tests that the trace link carries the interface
  language, and that the FAQ and narrative sections show the text of the selected language with JavaScript
  off.
- **The visual layer** (layout at 390, 820 and 1536 px, the 3D chart with mouse and touch, the light and its
  reduced-motion switch) is checked by a human against the prototype, with a manual script and screenshots
  in the task folder. The repository has no browser tests on the dashboard, and they aren't added for this.
- **The FAQ generator** is tested through its command: given fixture Markdown files it writes the expected
  sections, refuses an unreviewed file, escapes HTML in the text, drops links to hosts outside the
  allowlist, and its check mode fails when the committed sections are stale.
- **Prior art:** `tests/api/test_trace.py` (the stored trace written by the real API), `tests/dashboard/
  test_retention.py` (a Django command against a migrated database, rows seeded with SQL), the eval harness
  tests of F01 and `zorzo-site`'s Playwright tests.

## Out of scope

- The evals page and the LangSmith part of the snapshot pull (F03); the blocked attempts page (F04).
- The event log page (Phase 2).
- Production infrastructure: the CloudFront `/dash/*` behavior with its cache key and `DASH_CACHE_TTL`,
  Caddy routing to the dashboard, and the timer on the VPS (no feature in the roadmap yet; the values are
  already in the LLD).
- Access to the full internal trace; the admin's link to the LangSmith trace stays as the LLD has it.
- Filters, search or export on the public pages; editing a trace or an answer.

## Notes

- Before launch, the owner's own questions fill the pages (PRD "Product risks").
- Known difference, accepted: a paid call that settles above 0 in `budget_daily` without a gateway success (no
  completion returned to the agent, as when a paid stream fails after its first token; LLD "6.2 Daily
  budget") records no cost on the trace, so that trace shows less than the budget spent. Closing it changes
  how the API accounts cost, which F02 doesn't do.
- Second known difference, accepted: a failed settle write is only logged (`budget_settle_failed`), so
  `budget_daily` keeps the estimate while the trace has the settled cost; the comparison of seam 1 holds when
  the settle is written.
- Decisions a task may settle: how the API makes its status readable to the dashboard (see "Status"), the
  server-side chart library, how the dashboard serves its static assets
  and vendors three.js and the fonts,
  the Markdown library of the FAQ generator and where its check runs, and whether the new eval checks gate
  activation.
- A build step for the site (for example, regenerating the FAQ section when a corpus version is activated)
  is left for later; it would change `zorzo-site`'s "no build" rule and needs an ADR.
