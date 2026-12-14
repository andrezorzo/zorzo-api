# F04-T12 review nits

Recorded for a later cleanup task; never fixed in this task (AGENTS.md, "Review findings").

## Simplify (2026-12-09)

| File | Problem | Suggested fix |
| --- | --- | --- |
| `tests/dashboard/test_post_values.py:20-34` | The `_Constants` lazy-import proxy exists only because the pages modules need Django bound first; to accept it, `Stated.owner` widens to `object`, which drops the type check on every row. | Make lazy resolution first-class in `Stated` (an owner thunk resolved in `assert_stated`), or move the dashboard constants to a Django-free module so the owner is a plain import. **Status (F02-T20):** fixed in F02-T20 (a `LazyModule` owner resolved in `assert_stated`) |
| `tests/dashboard/test_post_values.py:33-34` | It imports the private writers `_count` and `_word` from another test module. | Move `Stated`, the writers and `assert_stated` to a shared helper module (e.g. `tests/corpus_values.py`); both test files then declare only their rows. **Status (F02-T20):** fixed in F02-T20 (`tests/corpus_values.py`; the writers are public, `as_count`, `as_word`…) |
| `tests/dashboard/test_post_values.py:64-73` | The module fixture binds Django and a database only so two pages modules import; `_document` re-reads and re-normalizes the corpus file for every case. | With the Django-free constants above, drop the fixture; otherwise cache `_document`. **Status (F02-T20):** fixed in F02-T20 (`document` is cached; the fixture stays for the Django bind) |
| `tests/evals/test_zorzo_eval_set.py:41` | The golden size comment lists every task that added a case, so each post task edits it. | Drop the history, keep the "written out from the plan" note. **Status (F02-T22):** fixed. |
| `corpus/dashboard-*-{en,pt}.md` | "Whole UTC days, today included" and the 7/30-day window are explained again in several parts, which adds near-duplicate chunks that can crowd the top results. | Define them once in part 1 and point to it, at the owner's text review. **Status (F02-T19):** kept: `tests/dashboard/test_post_values.py` reads the defenses post's sentence on the 7 and 30 day counts, so moving the definition to part 1 would change a value test; it waits for André's text review. |

## Code review, high, round 1 (2026-12-09)

Four important findings, fixed (the trace page's sources of data, the fallback reasons, a dash versus 0, which
refusals write a defense event). The `reviewed_by_owner: false` finding is expected until André's review (AC2).

| File | Problem | Suggested fix |
| --- | --- | --- |
| `dashboard-overview-status-{en,pt}.md:46` | "The panel says the running chain is unknown" leaves out an unreadable models file, which shows "chain unavailable". | Add the unreadable-file case. **Status (F02-T19):** fixed: the unreadable-file case is added. |
| `dashboard-overview-status-{en,pt}.md:17` | `gateway_states` is said to be written "each time the gateway changed"; the API also rewrites it every `STATUS_REFRESH`. | Say it is rewritten regularly and at once when a cooldown changes. **Status (F02-T19):** fixed: the post says the state is written at once when a cooldown changes and again at regular intervals. |
| `reading-the-dashboard-{en,pt}.md:56` | The Overview row of the data table omits `chunks` and `documents`, which part 2 says the page reads (the gap comes from the LLD "Reads" column). | Add them to the row; the LLD row is the owner's call. **Status (F02-T19):** fixed: the Overview row names the corpus chunks and documents behind the most cited sources. |
| `dashboard-trace-and-sources-{en,pt}.md:69` | The tool-passage paragraph covers only chunk passages; cited non-chunk tool sources show the tool's link with no excerpt. | Add one sentence on them. **Status (F02-T19):** fixed: a sentence on non-chunk tool sources is added. |
| `reading-the-dashboard-{en,pt}.md:42` | "Without JavaScript or WebGL each figure is still there, as a table": only the charts have a table; the rest is plain HTML. | Say every figure is in the HTML and the charts also have a table. **Status (F02-T19):** fixed: the sentence says every figure is in the HTML and each chart also has a table. |

## Code review, high, round 2 (2026-12-09)

Clean on the fix `48789ca`: the four corrected facts match the code. One pre-existing issue and four nits:

| File | Problem | Suggested fix |
| --- | --- | --- |
| `packages/core/src/rag_core/services/trace.py:161` (pre-existing) | `_span` keeps only the last model call's `fallback_reason` per step, so a step whose first call fell back and whose retry was answered by the first entry isn't counted in the Fallback figure or shown on the timeline, though the posts say "at least one step had to fall back". | Record any fallback among the step's calls (the first non-null reason), in its own task; or reword the posts. **Status (F02-T27):** sent to F02-T32: keeping a step's first fallback reason would change the Fallback figure and the timeline. **Status (F02-T32):** fix in F02-T50 |
| `dashboard-defenses-{en,pt}.md:21` | The list of refusals that write no row reads as complete but omits the Access token, CORS and the empty-question 422. | Present it as examples ("such as …"). **Status (F02-T19):** fixed: the list is presented as examples ("such as …"). |
| `dashboard-trace-and-sources-{en,pt}.md:23` | `chunks` and `documents` are read only for passages a tool alone returned, and "written by the API" can read as covering them. | "for the passages only a tool returned", with "written by the API" kept on the trace row and spans. **Status (F02-T19):** fixed: "for the passages only a tool returned". |
| `dashboard-overview-activity-{en,pt}.md:37` | The reason is attributed to "the first" entry; the gateway stores the latest entry it moved past. | "because an earlier entry …" ("uma entrada anterior"). **Status (F02-T19):** fixed: "because an earlier entry …". |
| `dashboard-defenses-{en,pt}.md:19` | "a row for each block": past the writer's pending cap, rows in a flood are dropped. | "a row for a block …", or note the cap. **Status (F02-T19):** fixed: "a row for a block". |

## Security review (2026-12-09)

Not run: the diff touches only corpus text, eval cases and test tables, none of logs, secrets, configuration,
errors or authentication (AGENTS.md, "Review before push"). The figures text drafted for zorzo-site isn't
committed yet; it goes through the same loop when it is.

## zorzo-site: dashboard figures (`feature/f04-t12-dashboard-figures`, 2026-12-10)

**Simplify:** clean (reuse, simplification, efficiency, altitude). **Code review, high:** one important finding,
merge order: the zorzo-site PR's CI clones zorzo-api `main`, so its build refuses the three figure folders until
the zorzo-api PR with the dashboard posts is merged. Not a code change: the zorzo-api PR merges first and the
zorzo-site PR's CI runs again before its merge (PR notes). **Security review:** not run (images and figure text, none
of secrets, configuration, error handling, user input or model output rendering).

| File | Problem | Suggested fix |
| --- | --- | --- |
| `src/content/figures/*/figures.yaml:1` | The header comment repeats in all three files and restates the schema comment. | Trim or keep, as the fixture does. **Status (F02-T28):** fixed in zorzo-site #32 (one line each, as the fixture, without restating the schema comment) |
| `dashboard-trace-and-sources/trace.png` | 1568 px wide, 2.56× the 612 px column; at 360 px its text renders about 6 px tall. | Recapture narrower (1224 px) or in two crops. **Status (F02-T28):** sent to F02-T32: the trace figure would be recaptured narrower **Status (F02-T32):** fix in F02-T38; the figure was split into two crops, `trace-header-claims.png` and `trace-timeline.png`, each captured 360 CSS px wide (1080 px) **Status (F02-T38):** fixed |
| `src/components/CorpusPost.astro:46` (out of diff) | `<Image>` without `widths`/`sizes`: phones load the full-size file. | `widths={[612, 1224]}` and a `sizes`, once figures are common. **Status (F02-T28):** kept: figures are not common yet (three posts with one figure each) |
| `dashboard-overview-activity/overview-activity.png` | Fallback shows 100 % beside Success 84.3 %: the browser-check seed gives model spans to one trace only. | Seed several traces with model calls before a recapture. **Status (F02-T28):** sent to F02-T32: the activity figure would be recaptured with more seeded traces **Status (F02-T32):** fix in F02-T38 **Status (F02-T38):** fixed |
| `dashboard-overview-status/overview-status.png` | Paid spending today beside a chain with no paid entry (all `ollama/qwen3:1.7b`); "Uptime unavailable" where the alt says uptime; a small glyph at the gauge tip. | Capture with a models file that has a paid last entry and an uptime snapshot. **Status (F02-T28):** sent to F02-T32: the status figure would be recaptured with a paid entry and uptime **Status (F02-T32):** fix in F02-T38 **Status (F02-T38):** fixed |
| `dashboard-trace-and-sources/trace.png` | Intent `career`, which no intent in `intents.yaml` produces; a bare `#99` citation no post explains. | Seed the trace with a real intent and without the off-hits citation. **Status (F02-T28):** sent to F02-T32: the trace figure would be recaptured with a real intent **Status (F02-T32):** fix in F02-T38 **Status (F02-T38):** fixed |
| `src/content/figures/*` | The Portuguese posts show the English dashboard: one image per figure. | Per-language images in a later task. **Status (F02-T28):** kept: no later task has taken them on yet |
| `src/content/figures/*` | Each figure covers several sections but closes only the last (LLD rule). | Split each capture per section, if wanted. **Status (F02-T28):** kept: "if wanted", and the owner hasn't asked for them |
