# F04-T12 post review (AC1, AC2)

## The commit reviewed

zorzo-api `cd7113d` on `feature/f04-t12-dashboard-posts`: the ten files
`reading-the-dashboard-{en,pt}.md` and `dashboard-{overview-activity,overview-status,trace-and-sources,defenses}-{en,pt}.md`
in `domains/zorzo/src/domain_zorzo/corpus/`, all with `reviewed_by_owner: true` and `updated: 2026-12-09`.

**André's verdict, 2026-12-09:**

| Part | Portuguese | English |
| --- | --- | --- |
| 1, Lendo o painel / Reading the dashboard | approved as written, read in full | approved as the translation of the Portuguese he read |
| 2, A visão geral do painel: atividade / The dashboard overview: activity | approved as written, read in full | approved as the translation of the Portuguese he read |
| 3, A visão geral do painel: status e orçamento / The dashboard overview: status and budget | approved as written, read in full | approved as the translation of the Portuguese he read |
| 4, O trace de uma resposta e a página de fontes / The trace of an answer and the sources page | approved as written, read in full | approved as the translation of the Portuguese he read |
| 5, A página de defesas do painel / The dashboard's defenses page | approved as written, read in full | approved as the translation of the Portuguese he read |

**No sentence changed after his reading:** the reviewed commit changes only `reviewed_by_owner` in each file.

The code review's round 1 corrected four facts before his reading (`48789ca`), in both languages:

- part 4, "Reaching a trace": the trace page also reads `chunks` and `documents`, for the passages a tool returned;
- part 2, "The headline figures": the fallback rate also counts an entry skipped while it was cooling down;
- part 2, "The headline figures": conversations and questions show 0 when there are none, and only the times,
  rates and tokens show a dash;
- part 5, "Blocks per layer": only blocks and two gate refusals (a failed bot check as L0, too many questions as
  L1) write a defense event; the CDN's firewall, the size cap, the length cap and a decline write none.

None of the ten optional text changes recorded in `review-nits.md` was applied: André kept the text. They are one
from simplify (the window explained again in several parts), five from code review round 1 and four from round 2.
The pre-existing `trace.py` finding of round 2 (only a step's last fallback reason is kept) changes no text
either: the posts' "at least one step had to fall back" states the LLD's rule.

He kept the third-person "o André" / "André" phrasing, as the LLD's voice rule for corpus text asks.

**No interview questions or prepared answers** in any part: the ten files hold only what each page shows, how to
read it and where its numbers come from.

## Line references

The series has one file reference, `zorzo-api/apps/dashboard/`, a folder with no line, in part 1, "Where the data
comes from", in both languages. Its row is in the reference table of `tests/ingest/test_corpus_posts.py`.

The suite ran with `ZORZO_SITE_DIR` on zorzo-site `c8c5af3` (`main`, 2026-12-09):
`ZORZO_SITE_DIR=<zorzo-site checkout> pytest tests/ingest/test_corpus_posts.py`, 94 passed, none skipped. Every
reference row points at a line holding its anchor, and every folder reference names a path that exists.

## Size

Each part opens whole within `get_document`'s cap (`CONTEXT_MAX_TOKENS` 2,500 at the gateway's
`CHARS_PER_TOKEN` 3), checked by "every corpus post opens whole within get_document's cap". Chunk text, front
matter excluded, split by the ingest's `split` and counted by `fitting`:

| Part | English | Portuguese |
| --- | --- | --- |
| 1, Reading the dashboard | about 1,234 tokens, 4 chunks | about 1,285 tokens, 4 chunks |
| 2, the overview: activity | about 1,474 tokens, 7 chunks | about 1,570 tokens, 7 chunks |
| 3, the overview: status and budget | about 1,308 tokens, 6 chunks | about 1,381 tokens, 6 chunks |
| 4, the trace and the sources page | about 1,448 tokens, 6 chunks | about 1,523 tokens, 6 chunks |
| 5, the defenses page | about 1,621 tokens, 6 chunks | about 1,858 tokens, 7 chunks |

## Coverage

Each item LLD "8. Client", "Dashboard pages" holds for a public page, at zorzo-api `32b03ca` (`main`), against the
part and section that explains it. The admin (owner only) and `/dash/logs` (Phase 2, not built) aren't public
pages; part 1, "The pages", names both.

**The table's rows:**

| LLD row | Series section |
| --- | --- |
| `/dash/` | Part 1: The pages. Part 2: every section. Part 3: every section |
| `/dash/t/<id>` | Part 1: The pages. Part 4: Reaching a trace; The header; Claims; Timeline; Sources found |
| `/dash/evals` | Part 1: The evals page (one paragraph, decision 4). Explained in full by F04-T13's part 6, "Reading the evals page" (`evals-reading-the-evals-page`), which part 1 links |
| `/dash/defenses` | Part 1: The pages. Part 5: every section |
| `/dash/sources` | Part 1: The pages. Part 4: The sources page |

The paragraph under the table (server rendering, the edge cache for `DASH_CACHE_TTL`) is in part 1, "What every
page does", with no number, since `DASH_CACHE_TTL` is an env value (decision 6).

**The bullets:**

| LLD bullet | Series section |
| --- | --- |
| Language | Part 1: What every page does |
| Window | Part 2: The window |
| Activity figures | Part 2: The window; The headline figures; Topics; Most cited sources; Questions per day × outcome; Recent questions |
| Status | Part 3: Status now; Uptime |
| Active chain | Part 3: Active chain |
| Budget figures | Part 3: Today's budget; Daily spending; Average cost per answer |
| Evals figures | Part 1: The evals page; F04-T13's part 6. Part 5, The run, states its current-run rule |
| Live results | Part 1: The evals page (the nightly run, one clause); F04-T13's part 6 |
| LangSmith figures | Part 1: The evals page (one clause); F04-T13's part 6 |
| Evals trend | Part 1: The evals page (one clause); F04-T13's part 6 |
| Defenses figures | Part 5: Blocks per layer (*Blocks*, *Layers*); The run; False blocks; Attack examples; No run yet |
| Tool calls on the trace | Part 4: Timeline; Sources found |
| Time per step | Part 2: Time per step × day |
| Reading without JavaScript | Part 1: What every page does. Part 2: Time per step × day (the 3D chart and its table). Part 4: Claims (the highlight) |

**Left out:** the bullets' implementation details that a reader of the page doesn't see: the edge function's cache
key and Cache API (Window), the Content Security Policy rules and the decorative light (Reading without
JavaScript), the escaping of stored text, and the one score of a trace stored before F02-T12. "Rule values of the
pages" appears only as part 3's sentence that the cap and the cutoff are read when the dashboard starts. André
approved the series as written (2026-12-09) and, asked about these items one by one, left them out
(2026-12-10).

The text matches the LLD at `32b03ca`, including F04-T14's failed-to-measure rule (part 5, "Attack examples"):
a case in the run's stored `failed_to_measure` list is marked "failed to measure", and in a run that stores no
list a case with no ended layer has no mark (decision 5).

## Sources

Each section against the LLD bullet, the dashboard module and function, and the template it was drafted from,
and the table or file its figures come from (decision 2). Modules are under `apps/dashboard/pages/` and templates
under `apps/dashboard/pages/templates/pages/` unless named.

| Part · section | LLD | Module and function | Template | Data from |
| --- | --- | --- | --- | --- |
| 1 · The pages | the table | `urls.py` | `base.html` (the tabs) | — |
| 1 · What every page does | Language; the paragraph under the table; Reading without JavaScript | `language.py` `page_language`; `http.py` `public_page` | `base.html`; `activity.html` (the header's "updated … UTC · cached up to N s") | `DASH_CACHE_TTL` (env) |
| 1 · Where the data comes from | the table, "Reads" | `apps/dashboard/` | — | each page's tables, as the LLD's "Reads" column |
| 1 · The evals page | the `/dash/evals` row; Evals figures | `evals.py` `current_run` | `evals.html` | `eval_runs`, `eval_results`, the LangSmith snapshot |
| 2 · The window | Window; Activity figures | `activity.py` `page_window`, `window_start` | `activity.html` | `public_traces`, `trace_spans` |
| 2 · The headline figures | Activity figures | `activity.py` `HEADLINE_SQL`, `_headline`; `views.py` `_headline` | `activity.html` | `public_traces` joined to `trace_spans` |
| 2 · Topics | Activity figures | `activity.py` `_topics` | `activity.html` | `public_traces.intent` |
| 2 · Most cited sources | Activity figures | `activity.py` `CITED_SQL`, `_cited` | `activity.html` | the stored `claim` events, `chunks`, `documents` |
| 2 · Questions per day × outcome | Activity figures | `activity.py` `_days` | `activity.html` | `public_traces.outcome` |
| 2 · Time per step × day | Time per step; Reading without JavaScript | `activity.py` `STEPS_SQL`, `step_times`; `views.py` `_steps_context` | `activity.html` | `trace_spans.latency_ms` |
| 2 · Recent questions | Activity figures | `activity.py` `_recent` | `activity.html` | `public_traces` |
| 3 · Status now | Status | `status.py` `status`, `_state`, `_cooling`; `views.py` `_status_context`, `_providers` | `activity.html` | `gateway_states` |
| 3 · Uptime | Status | `status.py` `_uptime` | `activity.html` | `external_snapshots` (`uptimerobot`), pulled by `pull_snapshots` |
| 3 · Active chain | Active chain | `status.py` `_chain`; `rag_dashboard/models_file.py` | `activity.html` | the models file, `gateway_states.models_sha256` |
| 3 · Today's budget | Budget figures; Rule values of the pages | `budget.py` `budget`, `budget_limits`; `rag_dashboard/limits.py`; `charts.py` `gauge` | `activity.html` | `budget_daily`, `config/limits.yaml` |
| 3 · Daily spending | Budget figures | `budget.py` `budget`; `views.py` `_budget_context` | `activity.html` | `budget_daily` |
| 3 · Average cost per answer | Budget figures | `budget.py` `_per_answer` | `activity.html` | `public_traces.cost_usd` |
| 4 · Reaching a trace | the `/dash/t/<id>` row | `views.py` `trace_page`, `_find` | `trace.html`, `notice.html` | `public_traces`, `trace_spans`, `chunks`, `documents` |
| 4 · The header | the `/dash/t/<id>` row | `views.py` `_trace_context` | `trace.html` | `public_traces`, the stored `guard` events |
| 4 · Claims | the `/dash/t/<id>` row; Reading without JavaScript | `views.py` `_claims` | `trace.html` | the stored `claim` events |
| 4 · Timeline | the `/dash/t/<id>` row; Tool calls on the trace | `views.py` `_timeline`, `_row`; `trace_tools.py` `cut_calls` | `trace.html` | `trace_spans`, the stored `tool` events |
| 4 · Sources found | the `/dash/t/<id>` row; Tool calls on the trace | `views.py` `_sources`; `trace_tools.py` `tool_passages`, `chunk_marks` | `trace.html` | the last `retrieval` event; `chunks` and `documents` |
| 4 · The sources page | the `/dash/sources` row | `sources.py` `sources_page`, `_source` | `sources.html` | `documents` of the active version |
| 5 · Blocks per layer | Defenses figures (*Blocks*, *Layers*) | `defenses.py` `blocks`, `_layer`; `defense_catalog.py` | `defenses.html` | `defense_events` |
| 5 · The run | Defenses figures (*Run*); Evals figures | `evals.py` `current_run` | `defenses.html` | `eval_runs`, `corpus_versions` |
| 5 · False blocks | Defenses figures (*False-block rate*) | `defenses.py` `false_blocks` | `defenses.html` | `eval_runs.metrics` (`benign_tricky_not_refused`) |
| 5 · Attack examples | Defenses figures (*Examples*); 6.12 "Failed to measure" | `defenses.py` `examples`, `_example`, `_mark` | `defenses.html` | `eval_results` (`end_to_end` rows), `eval_runs.metrics.failed_to_measure` |
| 5 · No run yet | Defenses figures (*No run*) | `defenses.py` `defenses_page` | `defenses.html` | — |

## Rule values

Every value from `config/limits.yaml` the series states has a row in `tests/ingest/test_corpus_values.py`
(F01-T18's rule), and the test passes:

| Value | Stated as | Part |
| --- | --- | --- |
| `daily_budget_usd` | US$0.10 | 3, Today's budget |
| `budget_paid_cutoff` | 80% | 3, Today's budget |
| `retention_public_traces` | 30 days | 4, Reaching a trace |
| `retention_defense_events` | 90 days | 5, Blocks per layer |

The dashboard's own constants are held by `tests/dashboard/test_post_values.py`, read from `pages.activity` and
`pages.budget` (decision 6), and it passes:

| Constant | Stated as | Part |
| --- | --- | --- |
| `WINDOWS` (`DASH_WINDOWS`) | 7 or 30 days | 2, The window; 5, Blocks per layer |
| `DEFAULT_WINDOW` | 30 by default | 2, The window |
| `STEP_DAYS` | the last 14 | 2, Time per step × day |
| `CITED_SOURCES_MAX` | the top seven | 2, Most cited sources |
| `RECENT_QUESTIONS_MAX` | the six newest | 2, Recent questions |
| `SPEND_DAYS` | the last 14 | 3, Daily spending |

`DASH_CACHE_TTL` is an env value, so no part states it. `tests/ingest/test_corpus_values.py` and
`tests/dashboard/test_post_values.py` ran with the line references above: 54 and 14 passed.
