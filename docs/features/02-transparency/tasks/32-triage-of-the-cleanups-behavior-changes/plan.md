# Plan for F02-T32: Triage of the cleanups' behavior changes

Task: [task.md](task.md) · Spec: [spec.md](../../spec.md) · PRD: [prd.md](../../prd.md)

The cleanups (tasks 19 to 24 and 28) sent to this task the review items whose fix would change behavior or
visible output, or that a review left to the owner. Each gets one decision:
- **fix task:** a new F02 task, named below, or an item added to a planned task;
- **accepted risk:** a row in the source task's residual-risk file, with the condition that would reopen it;
- **dropped:** with the reason.

No item is a "later cleanup": a cleanup must not change behavior, and every item here does.

The inventory was read on 2026-12-11, on zorzo-api `cea9ac2` and zorzo-site `eb6b07b`. Every item's code was
read again: none is obsolete. **79 items**, decided as **33 fix**, **34 accepted risk** and **12 dropped**.
Tasks 25 to 27 have no plan yet; their items join in a second round (decision below).

Each item is found by its source and text; line numbers are a guide and shift as status lines are added.

## Criteria

### AC1

**Mark:** document

**Scenario:** Given the triage tables below, when the reviewer opens the records, then each of the 79 items has
its decision where the decision lives:
- each fix item is named in the scope of a new task (F02-T33 to F02-T38), or in F02-T16 for T32-08;
- each accepted risk has a row in the source task's `residual-risk.md`, created where missing, with
  "Risk | Why it is accepted | What would show it";
- each dropped item has its reason in its status (AC2).

### AC2

**Mark:** document

**Scenario:** Given each item's source `review-nits.md`, when the reviewer greps `F02-T32`, then the item carries
`**Status (F02-T32):** <fix in F02-T<NN> | accepted risk | dropped: <reason>>`.

The rule for placing it is the one the cleanups used:
- in the Status column when the table has one;
- appended to the last cell when it doesn't;
- under the bullet when the item is a bullet.

The 25 items whose cleanup wrote no status (F02-T21's 6 and F02-T23's 19) get one too. The check is
`grep -rc "(F02-T32)" docs/features --include=review-nits.md`, which totals 79.

## Contract

The contract doesn't change.

## Contract verification

None.

## Decisions

- The decision per item is in "Triage". The owner's values (a frame
  rate, a slop distance, cookie names, a link size, the provenance layout) are not set here: each fix task's
  plan asks for them.
- Fix items are grouped by area and shared decision into six new tasks, and the corpus item joins F02-T16's
  corpus version instead of paying for its own pre-release eval run ("Fix tasks").
- Plans are frozen, so the 37 mismatches between the cleanups' "Sent to F02-T32" sections and the
  `review-nits.md` statuses ("Discrepancies") are settled in the records, not in those plans.
- Tasks 25 to 27 get a second triage round in this task (owner's decision, 2026-12-11): this round's records
  merge now as a low-tier PR, and the task stays in progress until those three plans are committed and their
  items are decided here. One place keeps one rule for every behavior item.
- The triage below is approved as recommended (owner, 2026-12-11).
- The six new tasks F02-T33 to F02-T38, their scope and their order (F02-T38 after F02-T34 and F02-T35) are
  approved (owner, 2026-12-11).

## Triage

"rn L<n>" is the item's line in that task's `review-nits.md`. Size: S = one file, a few lines; M = several
files or a test; L = a mechanism or many files. The "Recommendation" column is the decision.

### From F02-T21 (API core and infra tests)

| ID | Source | What the fix would change | Size | Recommendation | Why |
| --- | --- | --- | --- | --- | --- |
| T32-01 | F02-T31 rn L15 | The migrations reversibility test would run in fewer subprocesses, in steps the F02-T31 plan didn't fix. | S | dropped | Test speed only: no user effect, and the steps are frozen in the F02-T31 plan. |
| T32-02 | F02-T31 rn L21 | The reversibility test would be pinned to `0014`, so a later `data` migration isn't reversed and reapplied inside it. | S | accepted risk | The newest `data` migration is `0014_growing_table_indexes.py`. Reopen when a `0015` `data` migration is planned. |
| T32-03 | F04-T13 rn L11 | `TRACE_LEAKS_TARGET`, `TRACE_CONSISTENCY_TARGET` and `RECOVERED_MIN` would move from `rag_core.evals.metrics` into `EvalTargets` in `config/evals.yaml`. | M | accepted risk | No visitor effect, and `test_corpus_values.py:94-98` already holds the corpus to the constants. Reopen when the owner wants to tune one of these targets without a code change. |
| T32-04 | F04-T13 rn L12 | The corpus's stated numbers would become value markers, rendered or checked from config, instead of prose plus a test row. | L | dropped | An ingest and corpus-writing redesign. The test already catches drift. |
| T32-05 | F04-T13 rn L13 | Corpus posts would cite code as `path::symbol` instead of `path:line`. Visitors read those references. | L | accepted risk | The anchor check catches drift, but only with `ZORZO_SITE_DIR` set, and CI doesn't set it (`.github/` has no match). T32-08 is the first drift. Reopen if another site reference goes stale unnoticed. |
| T32-06 | F05-T02 rn L9 | The edge runtime for the Playwright `edge` project would start from a globalSetup or fixture instead of a second `webServer`. | M | accepted risk | Only local test runs see it: a SIGKILLed `serve.mjs` leaves workerd on 4175. `playwright.config.ts:25-33` still has the second webServer. Reopen if a reused stale workerd gives a wrong test result. |
| T32-07 | F04-T09 rn L17 (status-only) | `tests/build/content.test.mjs` would run fewer `astro sync`s, with the check functions exported from `src/`. | M | dropped | Test speed only. F02-T21 kept it. |
| T32-08 | F04-T10 rn L17 (status-only) and T32 task.md | The corpus posts `understanding-the-code-site-{en,pt}.md` (L30/L31) and the `test_corpus_posts.py:149` row would cite `content.config.ts:338`, where `const corpusPosts` now sits. Line 312 is inside the series check. | S | fix task | A visitor-facing reference is wrong, and `test_corpus_posts` fails with `ZORZO_SITE_DIR` set. It needs a corpus version. |

### From F02-T22 (evals tests and browser check)

| ID | Source | What the fix would change | Size | Recommendation | Why |
| --- | --- | --- | --- | --- | --- |
| T32-09 | F02-T14 rn L80-84 (status-only) | `probe.py` would make its cooldown wait and `PROBE_COOLDOWN_WAIT_MAX_S` (L89) injectable, so a test can cover a cooldown past the cap ending the tries. | S | accepted risk | A heuristic coverage gap in owner-only eval tooling. It goes in F02-T14's residual-risk file. Reopen when F02-T26 (probe nits) touches `probe.py`'s wiring. |

### From F02-T23 (dashboard views)

| ID | Source | What the fix would change | Size | Recommendation | Why |
| --- | --- | --- | --- | --- | --- |
| T32-10 | F01-T15 rn L72 | The `retention` command would print "1 row" instead of "1 rows". `test_retention.py:347` pins the text. | S | dropped | A cron log line only the owner reads. Taste. |
| T32-11 | F02-T08 rn L10 | The gauge's cutoff label would be clamped or re-anchored near 0 and 1. | S | accepted risk | `budget_paid_cutoff: 0.8` puts the label at x≈202, inside the 220 viewBox. Reopen if the cutoff moves near 0 or 1 (owner's value). |
| T32-12 | F02-T08 rn L12 | Cost-axis tick precision would follow `top`, and a cap of 0 would get a sensible axis top. | S | accepted risk | `daily_budget_usd: 0.10` gives distinct ticks. Reopen if the cap is set to 0 or near it (owner's value). |
| T32-13 | F02-T10 rn L10 | The admin's cookies would get their own `SESSION_COOKIE_NAME`/`CSRF_COOKIE_NAME`. Today `settings.py` sets neither. | S | fix task | Owner-hit: the SSH-tunnel admin on `127.0.0.1:8002` and any local Django dev server share `sessionid`/`csrftoken`, which overwrite each other and are sent across ports. |
| T32-14 | F02-T10 rn L15 | In the admin process, `SessionMiddleware` would move before `CommonMiddleware`, so an APPEND_SLASH redirect keeps `Set-Cookie`/`Vary: Cookie`. | S | fix task | Correctness against Django's documented order (`settings.py:74` vs `:81`). Owner-only. |
| T32-15 | F02-T10 rn L17 | The plain-text 400/403/404/500 would carry `Cache-Control: no-store` (`errors.py` `_plain`). | S | accepted risk | It only matters with an edge that caches by default. F05-T03's plan never caches an answer without a public `max-age` (plan L176). Reopen if the edge's cache rule changes. |
| T32-16 | F02-T11 rn L8 | A throw in the 3D scene setup would dispose the renderer and lose the WebGL context instead of leaving an unhandled rejection. | S | fix task | `steps3d.js:82-88` guards only the import and `new WebGLRenderer`, and the setup from L89 is outside it. A cheap robustness fix in the file the group already edits. |
| T32-17 | F02-T11 rn L9 | The bar's tip and glow would hide when a mouse drag starts. | S | fix task | Visible UX: the tip stays while the chart turns (`steps3d.js:230`). |
| T32-18 | F02-T11 rn L10 | The tip's clamp would use its real `offsetWidth` instead of `TIP_WIDTH = 140`. | S | fix task | Visible at 360 px: a long tip is cut at the right edge (`steps3d.js:49,215`). Touch taps show it too. |
| T32-19 | F02-T11 rn L13 | The idle sway would render at a lower frame rate, or stop after some idle seconds (owner's value). | S | fix task | Visitors' battery and CPU: today it is a 60 fps `requestAnimationFrame` loop while on screen (`steps3d.js:170-177`). |
| T32-20 | F02-T11 rn L16 | A second finger would no longer cancel the first finger's tap on the trace page. | S | fix task | Mobile UX: `trace.js:56-65` tracks a single `tapping` id. |
| T32-21 | F02-T11 rn L17 | A swipe past a slop distance (owner's value) would stop counting as a tap. | S | fix task | Mobile UX: a horizontal swipe on a page that fits highlights or clears a node (`trace.js:64`). |
| T32-22 | F03-T01 rn L25 | The harness would store each target's bound (≤/≥), and the evals page would read it instead of `eval_catalog.py` `at_most`. | M | accepted risk | A harness and page change for drift that doesn't exist today: the catalog matches `metrics.py`. Reopen when a metric's direction changes or a new upper-bound metric is added (F02-T25 owns `rag_core/evals/`). |
| T32-23 | F03-T01 rn L68 | A group member named `value`, `target`, `passed` or `n` would stop reading as one metric (`evals.py:515`). | S | accepted risk | No stored group has such a member. Reopen if the harness adds one. |
| T32-24 | F03-T01 rn L70 | A top-level `group.name` key and a group member of that name would both be kept (`evals.py:519-533`). | S | accepted risk | The harness writes no such collision. Reopen if it can. |
| T32-25 | F03-T01 rn L72 | A catalog metric stored with a bare target would show as malformed or "other" instead of "reported". | S | accepted risk | Only hand-edited or malformed rows have it, because the harness writes a mapping. |
| T32-26 | F03-T02 rn L21 | An empty stored answer (`""`, a retrieval row with no hits) would read as missing, so the fold stops saying "expected and answer" over nothing. | S | fix task | Visible today on the public evals page: `_shown` (`evals.py:418`) tests `is not None`, and retrieval rows store `""`. |
| T32-27 | F03-T06 rn L29 | An unreadable newest LangSmith snapshot would fall back to an older readable one instead of "No LangSmith figures were pulled yet." | S | accepted risk | Only a hand-edited row can be unreadable (the pull validates it). |
| T32-28 | F04-T08 rn L42 | A stored share that isn't a number would show "not measured" instead of the raw value (`defenses.py:263`). | S | accepted risk | Only malformed stored data has it. |
| T32-29 | F03-T03 rn L14-16 (status-only) | `line_y` and `tick_y` would share one projection, which moves chart geometry after rounding (about 20,000 of 20,864 sampled values differ). | S | dropped | A simplify refactor whose only effect is chart output nobody asked to change. |

### From F02-T24 (dashboard templates and trace)

| ID | Source | What the fix would change | Size | Recommendation | Why |
| --- | --- | --- | --- | --- | --- |
| T32-30 | F02-T01 rn L11 | With under a minute left, the trace header would say "in less than a minute" instead of "in 0 minutes", and `max-age` would be capped at the time left. | S | fix task | A visible wrong text. An expired trace can also stay served up to `DASH_CACHE_TTL` (60 s) after `expires_at`, which matters once F05-T03's edge cache honors `max-age`. `views.py:509` uses `timeuntil`, and `http.py:20` uses a fixed `max_age`. |
| T32-31 | F02-T06 rn L12 | The activity page's 6 queries would become one CTE (the reviewer called it an owner call). | M | accepted risk | Bounded by retention, F02-T31's indexes and the edge cache. Reopen if the activity render shows in latency. |
| T32-32 | F02-T06 rn L13 | The activity window would start from the database's `now()` instead of Python's clock (or the `now=` parameter goes). | S | accepted risk | The dashboard and Postgres share one host clock in production. Reopen if they run on hosts with clock skew. |
| T32-33 | F02-T06 rn L14 | One render would read under one snapshot (`REPEATABLE READ`), so the day columns can't differ by one from the questions figure. | S | accepted risk | The review itself offered "or accept it". The mismatch is transient and rare. Reopen if the owner sees one. |
| T32-34 | F02-T06 rn L22 | Topic rows would share a fixed count column width (or `subgrid`), so bars and shares line up across rows. | S | fix task | Visible misalignment today whenever counts differ in width (`styles.css:408,614`). |
| T32-35 | F02-T11 rn L28 | A day with zero questions or spending would get a transparent hover/tap target for its tooltip, and the browser check would select only `rect.seg`. | M | fix task | Visible UX on two public charts (`activity.html:58,179` draw no rect for zero). |
| T32-36 | F03-T01 rn L39-42 | `n` and the dataset case counts would print with `format.count` (digit grouping at 1,000 and up). | S | accepted risk | No eval-set size or `n` reaches 1,000 today. Reopen when one does. |
| T32-37 | F03-T01 rn L47-50 | Each "definition" link would carry a visually hidden metric label (accessible name, WCAG 2.4.4), EN and PT. | S | fix task | Accessibility on a public page: a dozen identical link names (`evals.html:24`). |
| T32-38 | F03-T01 rn L51-54 | The verdict span would render only with a verdict, and the mobile dataset card's count would get a `data-label`. | S | fix task | Visible: an uneven gap on reported metrics, and an unlabeled number on mobile (`evals.html:29,98`). |
| T32-39 | F03-T01 rn L58-60 | `n = 28` would stop wrapping at 390 and 360 px (`white-space: nowrap` on `.e-n`). | S | fix task | Visible on mobile. `styles.css:284` has no nowrap. |
| T32-40 | F03-T02 rn L24-27 | A flipped career-fact row would print "not shown" once, in the question cell, instead of three times. | S | fix task | Visible repetition: `eval_texts.html` is included in the question cell and in both `eval_side.html` cells. |
| T32-41 | F03-T03 rn L54-57 | The trend legend's "blocked" and "live, blocked" entries would draw the chart's cross mark (inline SVG). | S | fix task | Visible mismatch between the legend and the chart (`eval_trend.html:7-9`). |
| T32-42 | F03-T03 rn L61-64 | With no active version at all, the no-results sentence would get a second wording. | S | accepted risk | Production always has an active version once the first ingest activates one. Reopen for a fresh install shown to visitors. |
| T32-43 | F03-T06 rn L16-17 | The LangSmith "taken" time would go through `views._clock` instead of `\|date:"Y-m-d H:i"`. | S | dropped | Both read as UTC times. The review left it as "if the difference isn't wanted". Taste. |
| T32-44 | F04-T04 rn L9-12 | A tool excerpt cut from a longer chunk would keep its "..." mark even when whitespace collapses (also select `length(c.content)`). | S | fix task | A visible correctness slip on the trace page (`trace_tools.py:32-36`). |
| T32-45 | F04-T04 rn L16-19 | A tool span starting at the same instant as its `tools` span would sort below it (stage tie-break). | S | fix task | A visible wrong order in the trace timeline (`views.py:484` orders by `started_at, id`). |
| T32-46 | F04-T04 rn L27-30 | The cited number badge in the trace's sources table would stop wrapping at 1536 px. | S | fix task | Visible ("[1" over "]"). |
| T32-47 | F04-T04 rn L63-68 | The trace's mark legend would stop claiming every tool-only passage's excerpt is read from the corpus. EN msgid, PT msgstr and `.mo` change. | S | fix task | Visible false text for web-link and `list_projects` sources (`trace.html:115`). |
| T32-48 | F04-T08 rn L44-46 | Defenses block counts would print with `format.count` (digit grouping at 1,000 and up). | S | accepted risk | Block counts per window are far below 1,000 at today's traffic. Reopen when one reaches it. |
| T32-49 | F02-T11 rn L14 (status-only) | The ribbon would `<use>` the beam's path. Done as a pure refactor, that needs `light.js` to change, or else the ribbon draws differently. | S | dropped | A simplify refactor with no user benefit, and the visual check showed a difference (`visual-check.md:66`). |
| T32-50 | F04-T08 rn L9-12 (status-only) | The defenses tables would carry `.e-table`, which changes their padding (9 vs 8 px) and adds row borders. | S | dropped | A CSS dedupe whose only effect is a visual change to approved screenshots. |

### From F02-T28 (infra and site)

| ID | Source | What the fix would change | Size | Recommendation | Why |
| --- | --- | --- | --- | --- | --- |
| T32-51 | F04-T01 rn L48-50 | A stalled database would no longer hold API startup past `TOOLS_WARM_UP_S`, and the tools would start cold. | S | fix task | Correctness: `main.py:154` awaits `active_corpus()` before the deadline is set, so a deploy could hang at startup. |
| T32-52 | F04-T09 rn L33 | The ingest would refuse a `series` of only spaces (`frontmatter.py:28` has only `min_length=1`). | S | accepted risk | Only the owner writes the corpus, and the site's sync already refuses an English series name that makes no slug (`content.config.ts:310`). |
| T32-53 | F04-T09 rn L34 | The ingest gate would also refuse `<svg>`, `<picture>`, `<image>`, `<object>`, `<embed>` and `data:image/` (`gate.py:21`). | S | accepted risk | The corpus is owner-written and reviewed. Reopen if it takes text from anyone else. |
| T32-54 | F02-T02 rn L8 | Screen readers would stop reading the "> " before each FAQ question (`styles.css:405`, for example `content: "> " / ""`). | S | fix task | Accessibility on the home page: "greater than" before every question. |
| T32-55 | F02-T14 rn L17 | The results table would show commit and config per row or per stage (owner's choice). | M | fix task | Visible today: the published round has 1 commit and 27 config hashes in one flat provenance list (`Results.astro:60-64`). |
| T32-56 | F02-T14 rn L21 | The build would refuse a results file whose round is older than the folder by more than N days (owner's value). | S | accepted risk | It guards only against the owner copying an old file. `checkResults` has the upper bound only. |
| T32-57 | F02-T14 rn L22 | `metricCell` would mark a hit decimal cap, and the LLD wording ("misses") would match the loop. | S | accepted risk | A difference under ~5e-7 between value and target is very unlikely. Reopen if a table prints a miss as equal. |
| T32-58 | F02-T14 rn L24 | A tiny negative value would print "0", not "-0". | S | accepted risk | No published metric is negative (no `"value": -` in `src/content/rounds`). Reopen if a metric can be negative. |
| T32-59 | F02-T14 rn L33 | The run column would be labelled UTC ("Run date (UTC)", EN and PT). | S | fix task | Visible: a run date can read as after the post (`en.json`/`pt.json` L78). |
| T32-60 | F04-T04 rn L13-15 | An `ok` tool step with `ms: null` would show the bare label instead of "null ms" (`i18n.js:36`). | S | accepted risk | The API always sends `ms` on an `ok` end (`tools.py:290,295`). Reopen if a replayed or recorded stream can lack it. |
| T32-61 | F04-T04 rn L24-26 | A tool source would become a non-interactive element instead of a focusable `<button>` with no action (`ask.js:244-250`). | S | fix task | Accessibility: an empty focus stop in the answer's sources. |
| T32-62 | F04-T04 rn L31-33 | `.src-link` would be larger at 390 px (owner's value). | S | fix task | Visible: 11 px links on mobile (`styles.css:172`). |
| T32-63 | F04-T09 rn L41 | A fence line with an info string would stop closing an open fence, which changes the sections a post has (`content.config.ts:240-243`). | S | accepted risk | No corpus post nests fences. The mismatch already fails the build at render (`CorpusPost.astro:27`). |
| T32-64 | F04-T09 rn L42 | The build would refuse a figure section that matches two headings. | S | accepted risk | No post has two `#` sections with the same text. |
| T32-65 | F04-T09 rn L44 | A one-part series would render no empty `<nav>` landmark (`SeriesNav.astro`). | S | accepted risk | Every series has 3 to 7 parts today. Reopen when a one-part series is published. |
| T32-66 | F04-T09 rn L64 | The site's `search_corpus` step labels (`i18n.js:19-24`) would take `KIND_LABELS`' wording. | S | dropped | The site's labels are short UI names for the same seven kinds, and `KIND_LABELS` are model-facing descriptions whose text F02-T27 owns (F04-T10 rn L19). |
| T32-67 | F04-T12 rn L57 | The trace figure would be recaptured narrower (1224 px) or in two crops. | M | fix task | Visible: 1568 px wide (checked), so its text is about 6 px tall at 360 px. |
| T32-68 | F04-T12 rn L59 | The activity figure would be recaptured with several seeded traces that have model calls. | M | fix task | The figure shows Fallback 100 % beside Success 84.3 %, a misleading picture in a post. |
| T32-69 | F04-T12 rn L60 | The status figure would be recaptured with a paid last entry and an uptime snapshot. | M | fix task | The figure contradicts its alt text and the chain it shows. |
| T32-70 | F04-T12 rn L61 | The trace figure would be recaptured with a real intent and without the off-hits `#99` citation. | M | fix task | Intent `career` matches no intent in `intents.yaml`. |
| T32-71 | F05-T01 rn L30 | The `/pt/` root redirect would keep the query string (minus `lang`) (`RootRedirect.astro:19`). | S | accepted risk | Nothing on the site reads a query parameter but `lang`. Reopen when analytics or a campaign reads one. |
| T32-72 | F05-T02 rn L13 | The 404 pages would carry `noindex` and lose `og:url` and the hreflang alternates (`Base.astro:37-43`, `NotFound.astro`). | S | fix task | SEO correctness once published: `/404.html` answers 200 when asked directly and is indexable. |
| T32-73 | F05-T02 rn L14 | The build would accept an Astro-written flat `pt/404.html` instead of throwing (`not-found.mjs:19`). | S | accepted risk | Astro writes `pt/404/index.html` today. Reopen on an Astro upgrade that changes it. |
| T32-74 | F02-T14 rn L34 (status-only) | The `checkResults` refusal would say "no later than <date>". `content.test.mjs` pins the text since F02-T21. | S | accepted risk | `MAX_RUN_DAYS_AFTER = 1`, so "at most 1 day" is grammatical today. Reopen if N changes. |
| T32-75 | F04-T02 rn L14-16 (status-only; F04-T15 rn L12 points here) | `list_projects` would keep one read per corpus version, so a failing store lets it answer from the kept read instead of ending `unavailable`. | M | accepted risk | The read is one query per call, with no latency measured (F04-T15 rn L12: "if it shows in latency"). Reopen if it shows. |
| T32-76 | F04-T02 rn L74-77 (status-only) | `ToolScope.vectors` would be read-only, so a tool's search stops storing the question's embedding and the answer-cache row embeds it again. | S | dropped | The fix costs an extra embed call per request, and the shared memo is F04-T02 round 2's own decision (`tools.py:62`). |
| T32-77 | F05-T01 rn L14 (status-only) | The corpus sections' `.doc` would lose its `lang`, which repeats `<html lang>` (`CorpusSection.astro:14`). | S | dropped | Redundant but harmless markup, and `site.test.mjs` pins it (`dist-diff.md:33`). |
| T32-78 | F05-T01 rn L24 (status-only) | Blog pages would load a split stylesheet, and `fonts.css` would be bundled through `/_astro/` with a new preload (`Base.astro:5,45-46`). | M | accepted risk | A performance item that must be measured first. Reopen if a post-launch Web Vitals or Lighthouse check flags render-blocking CSS. |
| T32-79 | F05-T01 rn L36 (status-only) | The posts' `date` type would narrow to string, which changes the build's error for a missing date that `content.test.mjs` pins (`content.config.ts:58`). | S | dropped | A type-only nicety. The other half is done in zorzo-site #32. |

### Evidence

- T32-08: on zorzo-site `eb6b07b`, `const corpusPosts = defineCollection(` is at `src/content.config.ts:338`. Line 312 is `const first =
  bySlug.get(slug);`. The stale reference is in `domains/zorzo/src/domain_zorzo/corpus/understanding-the-code-site-en.md:30`,
  `understanding-the-code-site-pt.md:31` and `tests/ingest/test_corpus_posts.py:149`. A line number will drift again (see T32-05).
- T32-55: `zorzo-site/src/content/rounds/2026-12-07-free-models-round-1/*.json` holds 1 distinct `commit` and 27 distinct
  `model_config_version`, with rounds 2026-12-04 to 2026-12-06.
- T32-30: `DEFAULT_DASH_CACHE_TTL_S = 60` (`settings.py:16`). Trace expiry is `timeuntil(..., depth=1)`.
- T32-65: corpus series and parts: "How the site is evaluated" 1-7, "How this was built" 1-3, "Reading the dashboard" 1-5,
  "Understanding the code" 1-3.

## Fix tasks

| New task | Items | Repo | Tier, order and owner's values |
| --- | --- | --- | --- |
| F02-T33 Evals page texts and layout | T32-26, 37, 38, 39, 40, 41 | zorzo-api | Medium. Public dashboard page; blocks nothing. |
| F02-T34 Trace page expiry, excerpt mark, order and legend | T32-30, 44, 45, 46, 47 | zorzo-api | Medium. Blocks F02-T38. T32-30's `max-age` cap pays off with F05-T03's edge cache. |
| F02-T35 Dashboard charts: 3D steps, taps, activity hit areas | T32-16 to 21, 34, 35 | zorzo-api | Medium. Blocks F02-T38. Owner's values: sway frame rate or idle stop, tap slop. |
| F02-T36 Admin cookies and middleware, tool warm-up bound | T32-13, 14, 51 | zorzo-api | High (session settings). Before F05-T03 AC7's tunnel check. Owner's value: cookie names. |
| F02-T37 Site texts, accessibility and 404 markup | T32-54, 55, 59, 61, 62, 72 | zorzo-site | Medium. T32-72 after F05-T02 merges (it owns the 404 pages). Owner's values: provenance layout, link size. |
| F02-T38 Recapture the dashboard posts' figures | T32-67, 68, 69, 70 | zorzo-site, with a zorzo-api seed | Medium. Blocked by F02-T34 and F02-T35. |
| F02-T16 (planned) gains one item | T32-08 | zorzo-api corpus | Medium. Rides F02-T16's corpus version and its pre-release eval run. |

## Overlaps with planned work

- T32-08 (FX-7) and F02-T16 "Provider names in the footer and privacy page" (to do, no plan yet). Its AC3 ingests a new corpus version.
  The reference fix can join that version instead of paying for its own eval run.
- T32-15 and F05-T03 plan L170-176. The edge function never caches an answer without a public `max-age`, which is why this item is
  an accepted risk.
- T32-30 and F05-T03 AC3. The edge caches `/dash/*` "for the page's max-age", so capping `max-age` at the trace's time left is what
  keeps an expired trace off the edge.
- T32-13, T32-14 and F05-T03 AC7 (plan L260-263): the admin only through `ssh -L 8002:127.0.0.1:8002`. The suggested "dedicated
  loopback host for the tunnel" belongs with that command.
- T32-09 and F02-T26 "Evals app nits" (`apps/evals/` probe). The neighbouring `probe.py` items (F02-T14 rn L76-L86) are in its scope.
  A seam added there would let the test be written.
- T32-22, T32-03 and F02-T25 "Core evals nits" (`rag_core/evals/` metrics, where the bound and the targets live), and F02-T26
  (`config/evals.yaml`).
- T32-66 and F02-T27 "Gateway, config and agent nits": `KIND_LABELS`' text (F04-T10 rn L19) moved there in F02-T28's plan.
- T32-75 and F02-T27: the mirrored-pair rule in `list_projects` and the pgvector SQL (F04-T02 rn L17) moved there. A per-version read
  would sit next to it.
- T32-06, T32-72, T32-73 and F05-T02 "Edge on Cloudflare" (in progress; it owns the 404 pages and the edge test server, and its plan
  fixed the second webServer).
- T32-02: F05-T05 runs migrations on deploy, but no task plans a `data` migration `0015` yet.

## Discrepancies

Plan lines with no review-nits status naming F02-T32 (25):
- F02-T21 (6): T32-01 to T32-06. The plan says "Not fixed and not marked here".
- F02-T23 (19): T32-10 to T32-28. The plan says "Items sent to F02-T32 get no line from this task", so the rows read `open` or carry no
  status. Their lines moved since `33ff911`: F03-T01 20→25, 57→68, 59→70, 61→72; F03-T02 18→21; F03-T06 21→29; F04-T08 33→42.

Review-nits statuses naming F02-T32 with no line in the plan's "Sent to F02-T32" section (12):
- From F02-T21: T32-07 (F04-T09 rn L17, "kept ... for F02-T32 if wanted") and T32-08 (F04-T10 rn L17). T32-08 has no plan line, but
  T32's own task.md lists it.
- From F02-T22: T32-09 (F02-T14 rn L84). The plan's section says "None at planning time" with a rule to add one, and it wasn't added.
- From F02-T23: T32-29 (F03-T03 rn L16).
- From F02-T24: T32-49 (F02-T11 rn L14) and T32-50 (F04-T08 rn L12). Both are conditional routes in the plan's inventory (plan L51,
  L82), not in its section. `visual-check.md:66` records them.
- From F02-T28: T32-74 (F02-T14 rn L34; commit `d58f46a`), T32-75 (F04-T02 rn L16), T32-76 (F04-T02 rn L77), T32-77 (F05-T01 rn L14;
  `dist-diff.md:33`), T32-78 (F05-T01 rn L24) and T32-79 (F05-T01 rn L36; `d58f46a`). The plan says implementation may move items,
  but its section still reads 23.
- Not counted: F04-T15 rn L12 names F02-T32 only as a pointer to T32-75's item.

Grep check: the 55 `F02-T32` lines in `review-nits.md` files are all accounted for. That is 54 item statuses plus the F04-T15 pointer:
the 23 of F02-T28's section, 19 of F02-T24's section, the 12 status-only items above, and F04-T15 L12.

## Files and interfaces

- `docs/features/**/review-nits.md`: a `(F02-T32)` status on each of the 79 items.
- `docs/features/**/residual-risk.md`: one row per accepted risk (34), in the source task's file, created where missing.
- `docs/features/02-transparency/tasks/{33..38}-*/task.md`: the six fix tasks, in the format of the other F02 tasks.
- `docs/features/02-transparency/tasks/16-*/task.md`: T32-08 added to its scope.
- This task's `task.md`: the checkboxes and the Status.

## Existing tests that change

None.

## Data change

None.

## Updated documents

None.
