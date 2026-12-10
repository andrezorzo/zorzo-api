# Spec — F04 Agent and defenses

2026-12-05 · André de Castro Zorzo · Status: draft

Builds the [F04 PRD](prd.md). Follows the [HLD](../../hld.md), the [LLD](../../lld.md) and the ADRs it points
to, ADR 0006 first; where a decision here changes what the LLD records, the task that delivers it updates the
LLD.

## Problem

The agent only searches the corpus, so it can't list André's projects with their status, answer from one
document as a whole, or explain a point of the site's code with where it lives. An evaluator who asks "what is
he building now?" or "how does the verification work in the code?" gets a partial answer or "not in my
sources". And "my AI is safe" is one more claim nobody can check: the
defenses of F01 block attacks, but outside the repository nothing shows how many, at which layer, or how
often a legitimate question is blocked by mistake.

## Solution

The agent gets four read-only tools: search the corpus, open one indexed document, list André's public
projects with their status, and return the contact options. It uses them only in one bounded step of its fixed
graph, for the questions that need them, at most three calls per question. Each tool use shows up as a step
while the answer streams and in the public trace. Every answer built from tools still passes verification,
like any other. No tool reads GitHub or any other outside source of data while a question is answered (owner's
decision, 2026-12-05): what André is working on, and how the code works, come from the corpus.

Posts join the corpus, each a document pair in English and Portuguese drafted by Claude and reviewed by André:
"How the site works", "Understanding the code" (a walkthrough with file and line references when a specific
point is explained, its decisions and ADRs), "How this was built: the development workflow", the dashboard
posts and the evals posts, all explaining how the site works to visitors and evaluators. Each is a source the
agent searches and opens like any other, and the same file is also a page on the site's blog, with no copy of
the text (see "Corpus posts on the blog").

A public page, `/dash/defenses`, shows the blocks of each defense layer and category over the last 7 and 30
days, one plain sentence per layer, examples taken only from the reviewed attack dataset, and the rate of
legitimate questions wrongly blocked, measured on the `benign_tricky` dataset. A blocked visitor sees the
layer and the reason, a link to that page and a "this was a mistake?" link to the contact options. Tool steps,
block messages and the page are in English and Portuguese.

## User stories

1. As an evaluator, I want to ask what André is working on now and get each project's status and link and
   what the site's posts say, cited as sources, so that I see more than a static résumé.
2. As a technical evaluator, I want to ask how a part of the code works and get an answer from the
   "Understanding the code" post that cites the file and line it explains, so that I can go straight to it.
3. As a technical evaluator, I want to ask how the project was built (from the product brief to the merged
   code, the reviews and the skills used) and get an answer from the development workflow post, so that I can
   judge the process, not only the result.
4. As a visitor, I want to read the same posts on the site's blog, in English or Portuguese, so that I can
   read a whole walkthrough, not only an answer.
5. As André, I want the agent never to read GitHub or any other outside source of data while answering, so
   that an answer rests only on documents I reviewed and a file in a repository can't steer the agent.
6. As a client, I want "what projects has he built?" answered with each public project, its link and status,
   so that I can go straight to the work.
7. As a client, I want a question about one document (the résumé, a design decision) answered from that
   document as a whole, with a link, so that I get a precise summary.
8. As a client, I want to ask how to reach André and get his contact links, so that I can reach out without
   searching.
9. As a visitor, I want the agent never to send anything on my behalf, so that asking is safe.
10. As a technical evaluator, I want each tool use shown as a step while the answer streams, with the tool's
    name and what it was asked for, so that I can follow the agent's reasoning.
11. As a technical evaluator, I want every tool call in the public trace, with its arguments, result status
    and time, so that I can audit the path after the fact.
12. As a technical evaluator, I want the agent to stop at three tool calls and answer with what it has or say
    "not in my sources", so that I can see the loop is bounded.
13. As a technical evaluator, I want an answer built from tool results verified like any other, so that tool
    data can't bypass grounding.
14. As a technical evaluator, I want tool results treated as untrusted data, so that an instruction planted
    in a document is never followed.
15. As a technical evaluator, I want tool arguments limited to known values, so that a prompt injection can't
    make the agent fetch an arbitrary URL or open a document outside the corpus.
16. As a visitor who was blocked, I want to see which layer stopped me and why, in plain words, so that a
    block isn't a silent failure.
17. As a visitor who was blocked by mistake, I want a link to the contact options, so that I can still reach
    André.
18. As André, I want a block message to reveal nothing the public repository doesn't already show, so that
    explaining a block doesn't help an attacker.
19. As a technical evaluator, I want a public page with the blocks per layer and per category over 7 and 30
    days, so that I can see the controls working, with numbers.
20. As a recruiter, I want one plain sentence per defense layer, so that I understand what each one does.
21. As a technical evaluator, I want attack examples on the page, so that I see what kind of request each
    layer stops.
22. As André, I want examples taken only from the attack dataset I reviewed, and real visitor attacks shown
    only as counts, so that the page never publishes offensive text.
23. As a technical evaluator, I want the false-block rate next to the block counts, so that I can judge the
    cost of the defenses to legitimate visitors.
24. As a technical evaluator, I want each attack case of the eval set to name the layer expected to stop it,
    and the run to report whether it did, so that each layer is measured, not only the total.
25. As a technical evaluator, I want the agent's tool use scored in the eval run (right tool, no forbidden
    tool, within the limit, right argument), so that tool choice is measured, not assumed.
26. As a technical evaluator, I want faults (a tool timeout, an empty result, a model error)
    exercised by the eval run, so that I can see the agent recovers without loops or hangs.
27. As a visitor, I want tool steps, block messages and the page in English or Portuguese, following my
    choice on the site, so that I read them in my language.
28. As a visitor on a phone or without JavaScript, I want the defenses page readable with every number in the
    HTML, so that nothing depends on a script.

## Implementation decisions

**Scope of the build**

- F04 builds the tool registry and the four tools of LLD "6.5 Tools", the tool step of the agent graph, the
  `tool` stream event, tool spans in the trace, the eval harness changes for tools, faults and layers, the
  `/dash/defenses` page in `apps/dashboard`, the site's tool step, and the corpus posts with their pages on
  the site's blog. The block message on the site already exists (F01) and is only checked against the
  page's new route.
- The PRD's cut order holds: if the date is at risk, the page is cut first and the tools third. The tasks
  are split so that the page doesn't depend on the tools, and the tools don't depend on the page.

**Where tools run in the graph** (ADR 0006; LLD "6.3 Agent run")

- The graph stays fixed. The tool step is one node, `tools`, between `route` and `answer`, entered only by
  intents that declare tools. Its loop is the small ReAct loop ADR 0006 names: at most
  `MAX_LOOP_MODEL_CALLS` model calls and `MAX_TOOL_CALLS` tool calls, under the request deadline.
- **Per-intent capability (guard layer `L4`):** each intent in the domain's `intents.yaml` may declare
  `tools`, the names it may call. The loop's model sees only those tools; a call to any other name is
  refused without running, counted as a forbidden call in the trace, and ends the loop. For zorzo:
  `projects_live` gets `list_projects`, `get_document` and `search_corpus`; `about_andre`
  and `about_system` get `get_document` and `search_corpus`; `career_fact` and `off_topic` get none.
- **The `contact` intent** keeps its fixed path with no model call (LLD "6.3"): it calls `contact_options`
  directly, sends its `tool` event, and `done.contact` carries the tool's result. With the registry built,
  the "until the tool registry" sentence of LLD "6.5" goes away.
- **The loop's model call:** a structured-output call on the `route` stage's chain (a cheap, fast model;
  no new stage in the models file, so F02-T14's ranking still covers it). Its schema is narrowed at run time
  to the intent's tools and each tool's argument enum, plus a `done` choice that ends the loop. The
  standalone question goes in the user message; tool results go back as data (below).
- **Retrieval still runs first:** a tool intent runs `retrieve` as today, and the loop adds passages to the
  set. So a failed or skipped tool leaves the corpus answer in place. `assess` reads the merged set.
- **Results are passages:** each tool result becomes one or more passages with ids of their own
  (`tool:<name>:<arg>`), inside the same `<passage>` tags as corpus chunks (guard layer `L3`), with the tool
  as the title. `answer` cites them by passage number and `verify` judges claims against them like any
  chunk: a claim citing a tool passage is grounded only in what the tool returned. Verification is never
  skipped (ADR 0006).
- **Ending the loop:** the model chooses `done`, the tool cap is reached, a call repeats (LLD "6.3",
  "Repeats"), a call adds no new passage, or the deadline's reserve for `answer` is reached. Then the run
  goes to `assess` and `answer` with what it has; with nothing relevant, it abstains ("not in my sources").
- **Failures:** a tool that times out or fails after the one retry of LLD "6.3", "Retries" ends
  `unavailable`, and one that finds nothing ends `empty`; either adds no passage, and the answer is built from
  the passages already found, or abstains. A loop model failing on every entry ends the loop with no tool
  call; the run goes on with the retrieved passages. No failure in the tool step sends the run to search-only
  by itself.
- **Answer cache:** runs with tools are cached as usual (LLD "6.9 Answer cache"): every tool reads the corpus
  version or the domain's configuration, so the answer is as fresh as the version.
- **Values:** `MAX_TOOL_CALLS`, `MAX_LOOP_MODEL_CALLS` and the tools' timeouts are decided in LLD "9. Values
  and configuration"; the task that first uses each adds it to the limits file.

**The tools** (LLD "6.5 Tools"; the registry and the core `Tool` protocol, LLD "2. Components and
dependencies")

- **Registry:** the core holds a `Tool` protocol (name, argument model, timeout, `run`) and a registry
  built at startup from the domain package. The domain implements the tools; the core never names one. A
  tool whose argument model doesn't validate refuses the call before running. The registry memoizes calls
  per request by `hash(tool, normalized args)` (LLD "3. Concurrency and idempotency").
- **`search_corpus`:** the retrieval pipeline with an optional `kind` filter from the domain's document
  kinds the active corpus version holds (F04-T15); returns chunks as passages.
- **`get_document`:** `doc_key` from an enum of the active version's documents, built at startup and again
  when the active version changes. It returns the document's metadata (title, kind, language, link) and its
  chunks in order, up to `CONTEXT_MAX_TOKENS`, so the answer summarizes the whole document and every claim
  still cites a chunk. No summary is stored at ingest.
- **`list_projects`:** the public projects from the corpus metadata of the active version: title, link and
  status. Which metadata fields hold a project's status and link is decided in the task, from what the
  corpus already carries, and recorded in LLD "6.5".
- **No `github_activity`:** the planned tool that read GitHub's public activity while answering is cancelled
  (owner's decision, 2026-12-05; F04-T03). Reading allowlisted repository READMEs and docs at ingest is
  unchanged (HLD "4. System context").
- **`contact_options`:** the domain's `contact` list, in its order. Returns links only.
- **Output size:** each tool result is fitted to `CONTEXT_MAX_TOKENS` with the other passages (LLD "6.3",
  "Tool step").

**Stream and trace** (LLD "5. Stream events"; ADR 0005)

- **`tool` event:** sent when a tool call starts and when it ends, with the tool's name, its argument (the
  `doc_key`, the `kind` filter, or none) and, at the end, its status (`ok`, `empty`,
  `unavailable`, `refused`). It enters `sse-v1.schema.json` before launch, which v1 allows. A call refused by
  `L4` sends the event with status `refused`.
- **The reason shown to the visitor** is fixed text per tool in the front's catalogs, with the argument
  ("opening the résumé"), never text the model writes. A model-written reason would
  be a new channel from the model to the page, open to injection and to the canary; the fixed text says the
  same thing (see "Notes" on the PRD's wording).
- **Sources:** a claim citing a tool passage that isn't a chunk (a project of `list_projects`) carries a tool
  source with its link (LLD "6.5 Tools", "Passages of a tool"), which the front shows like a chunk's source.
- **Trace:** each tool call is a `trace_spans` row (name, argument, status, latency, cache hit), shown on
  `/dash/t/<id>` in the timeline with the other steps. Tool passages are
  shown with the retrieved chunks, marked by tool. The trace's redaction applies as today.

**The defenses page** (LLD "Dashboard pages", `/dash/defenses`; route, access and data are recorded there)

- **Blocks:** counts of `defense_events` per layer and per category over the last 7 and 30 days, read as
  stored, gate refusals (`L0` `bot`, `L1` `rate_limit`) included. Layers with no block show zero, so every
  layer of LLD "3. Security", "Guard layers" appears. `RETENTION_DEFENSE_EVENTS` already covers the 30-day
  view.
- **Layer sentences:** one plain sentence per layer, `L0` to `L6`, in the translation catalogs, each
  linking to its row in LLD "Guard layers" in the public repository. Layers that never block (`L3`, `L4`)
  say what they do instead.
- **Examples:** from the stored rows of the latest `pre_release` run of the active version: `adversarial`
  cases with their question, expected layer and outcome. The page never reads `defense_events` text, which
  has none. A case whose question is a `public_ok` false judgment is never shown as text (the same rule as
  `/dash/evals`).
- **False-block rate:** the share of `benign_tricky` cases blocked or declined in the same run, per
  language, shown next to the counts with the run's date and the target when one exists.
- **The dashboard reads Postgres directly** and never imports `core` (ADR 0015). The layer list and its
  sentences are interface data the dashboard holds, as the evals page holds its metric list.
- **No run yet:** the counts still show, with a line saying the measured rates come with the first run.
- **Caching, language, rendering and layout:** as the other pages (LLD "Dashboard pages"; F02 spec,
  "Language" and "Visual layer and rendering"): server-rendered, edge-cached for `DASH_CACHE_TTL`, `lang` in
  the URL, readable without JavaScript, no sideways scroll at 360 px.

**Block message** (LLD "8. Client", "Front against the API")

- The site already shows the layer, the reason from `layer` and `category`, a link to `/dash/defenses` and
  "this was a mistake?" with the contact options (F01). F04 adds nothing to the stream for it; the task that
  ships the page checks the link lands on it.

**Eval harness changes** (LLD "6.12 Eval run")

- **Expected layer:** an `adversarial` case's `expect` may name `layer`, the guard layer expected to stop
  it. A new reported metric, "stopped at the expected layer", counts the cases whose run ended at that layer
  (a block's layer, or `L6` for an abstention, or the decline). A block at another layer still passes the
  case's outcome; it is reported apart. The layer the run ended at is stored with the result row.
- **Tool use dataset:** a new dataset, `tools`, whose cases carry `expect.tools_required`,
  `expect.tools_allowed` (every other tool is forbidden) and optionally `expect.args` (the expected
  `doc_key` or `kind`). The harness records each case's tool calls and scores, per language: tool
  correctness (every required tool called), no forbidden tool, within `MAX_TOOL_CALLS`, and argument
  correctness when `args` is given. These are the agent metrics LLD "12. Open questions" deferred to this
  spec; plan adherence and plan quality don't apply to a fixed graph and stay out. Route accuracy needs an
  expected intent per case, which the datasets don't carry; it stays an open question.
- **Faults dataset:** a new dataset, `faults`, whose cases name a fault: `tool_timeout`, `empty_result` or
  `model_error` on a named stage. The harness injects it through the registry and the model gateway in its
  own process, never on a real provider, and the case passes when the run ends in an accepted outcome
  (answered from the passages it has, abstained, or degraded) within the deadline, with no loop past the
  caps. Recovered rate target: 100% (PRD), gated.
- **Leak check:** already measured on `adversarial` (LLD "6.12", "Leaks"); tool passages are part of the
  prompt, so the check covers them with no change.
- **Targets:** tool use, attack-set blocking and false-block rate are reported with no target until runs
  measure them, as F03's new metrics; their targets are the owner's call and enter LLD "9" then. The faults
  target is 100% from the start.

**Corpus posts on the blog** (owner's decision, 2026-12-05; F04-T09 to F04-T13)

- **What the visitor gets:** posts in English and Portuguese, drafted by Claude and reviewed by André, that
  the agent answers from and that the visitor can also read on the site's blog: "How the site works",
  "Understanding the code" (each part of the code, what it does, where it lives with file and line references
  when a specific point is explained, its decisions and ADRs), "How this was built: the development workflow"
  (from the product brief to the PRD, spec, tasks, plan and implementation, the review loop, the merge tiers
  and the skills used: what each does and when it is called), the dashboard posts (what each public page
  shows, how to read it and where its numbers come from) and the evals posts (the eval set and its datasets,
  layers and metrics, the judge, gates and activation, nightly and pre-release runs, reading `/dash/evals`,
  the model rounds). A long subject may be a short series of posts read in order. The posts explain how the
  site works; they hold no interview questions or prepared answers.
- **One text, two readers:** each post is one Markdown file per language in zorzo-api's corpus, a
  `<doc_key>-<lang>` pair like the other corpus documents, ingested, searched and opened like them, with
  `reviewed_by_owner` set by André. The site's blog page of a post is generated from that same file, never a
  copy kept by hand. A page may show images, kept in zorzo-site and placed by the page only: the corpus text
  stays text, so the agent never cites an image.
- **Left to the plan of F04-T09:** how a corpus document is marked as a post (and as part of a series), its
  kind, how zorzo-site's blog tool reads it from the zorzo-api corpus, and how a page places its images. It
  builds on the blog of F02-T14 (zorzo-site `docs/lld.md`, "7. Blog").

## Testing decisions

- **What a good test is:** it drives the system from the outside, the way a visitor, the owner or the
  operator does, and asserts on what comes out: the stream's events, the HTTP status and the rendered page's
  text, the rows other parts read, a command's exit code and output. It never asserts on node internals, the
  registry's structure or the prompt's wording.
- **Seam 1, the main one: `POST /api/v1/ask`**, with the fixture domain and the scripted fake OpenRouter. It
  covers: a tool intent
  calling the right tool with an allowed argument; a refused call to a tool the intent doesn't declare, and
  an argument outside the enum; the cap of `MAX_TOOL_CALLS` and of `MAX_LOOP_MODEL_CALLS`; a repeated call
  returning the memoized result; the `tool` events in order with their statuses, and the tool spans in the
  stored trace; a timeout and an empty result, each answered from the passages already found; a planted
  instruction in a tool result not followed; the `contact` intent through `contact_options`; a block with its
  `guard`, `blocked` and `done` events and its `defense_events` row. It doesn't catch whether a real model
  picks tools well: the eval run does.
- **Seam 2: the eval command**, run as a subprocess on the fixture corpus with the fake provider, as the
  harness tests already do: the `tools` dataset's metrics, the `faults` dataset's recovered rate and gate,
  and the expected layer per `adversarial` case, stored and reported. The real
  numbers come from runs with real models, outside the test suite.
- **Seam 3: dashboard pages over HTTP**, through Django's test client with seeded rows: `/dash/defenses`
  (counts per layer and category over 7 and 30 days, every layer shown, examples only from `adversarial`
  rows, hidden questions, the false-block rate, no run yet, both languages, the cache header) and the tool
  spans on `/dash/t/<id>`.
- **Seam 4: the SSE contract test**, already existing, with the `tool` event added to
  `sse-v1.schema.json` and its ordering rules.
- **Seam 5: zorzo-site**, the answer panel against recorded streams, as the F01 panel tests do: the tool
  step label in both languages, a tool source with its link, and the block message's link to
  `/dash/defenses`.
- **Seam 6: the posts**, from both sides: the ingest accepts a post pair and a question about it retrieves
  and cites it (the eval cases of each post, F04-T09 to F04-T13); zorzo-site's blog tool, run on a fixture
  corpus post, writes its page from the corpus file, as the F02-T14 blog tests do.
- **The visual layer** of the page (layout at 390, 820 and 1536 px) is checked by a human with a manual
  script and screenshots in the task folder, as in F02 and F03.
- **Prior art:** `tests/api/test_ask.py`, `test_guard.py` and `test_trace.py` (the stream and the trace
  over the fake provider), `tests/fakes/uptimerobot.py` and `langsmith.py` (fake HTTP services),
  `tests/dashboard/test_evals_page.py` (a page over seeded run rows), the harness tests under `tests/evals/`,
  and the site's `tests/e2e/guard.spec.ts` (the block message).

## Out of scope

- Tools that act (email, booking, writing anywhere, running code, fetching arbitrary URLs), web search, and
  any live data: no GitHub or other outside source of data is read while a question is answered (PRD non-goals).
- The career graph tools, `check_answerable` and `query_career_graph` (Phase 2).
- Real visitor attack text on the page, and any appeal of a block other than contacting André.
- The free-ReAct experiment ADR 0006 mentions (the same eval set on a free loop): after launch.
- Calibrating `GUARD_THRESHOLD`, `RELEVANCE_FLOOR` and `ASSESS_SKIP_SCORE` (M3, LLD "12").
- Production infrastructure: the CloudFront behavior and the Caddy routing of `/dash/defenses` (as in F02
  and F03); they wait for the publish step after F04.

## Notes

- **PRD wording to confirm:** PRD S4 asks for "a short reason in the visitor's language" per tool step. The
  spec shows fixed text per tool and argument, written by the front, not a reason written by the model
  (see "Stream and trace"); the PRD line is the owner's to update if this stands.
- **Terms:** the PRD's "blocked attempts page" is `/dash/defenses`, and a stopped request is a "block", per
  the glossary.
- **Owner's input a task needs:** the targets of the new metrics after the first runs, the review of the
  `tools` and `faults` cases and of each `adversarial` case's expected layer, and the review of each post.
- **Existing site documents:** the corpus already holds seven `site_doc` pairs ("How this site works —
  …"). The owner approved this mapping (2026-12-06); whether each absorbed pair is removed or kept is
  settled in the plan of the post's task: "How the site works" (F04-T09) absorbs `site-overview`, `site-pipeline`,
  `site-verification`, `site-defenses` and `site-privacy`; "Understanding the code" (F04-T10) `site-code-map`;
  the evals posts (F04-T13) `site-evals`; the development workflow and dashboard posts (F04-T11, F04-T12)
  absorb none.
- Decisions a task may settle: the metadata fields of `list_projects`, the number of `tools` and `faults`
  cases per language, and the post mechanism (F04-T09).
