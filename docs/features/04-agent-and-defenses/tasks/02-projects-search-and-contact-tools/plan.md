# Plan for F04-T02: Projects, search and contact tools

Task: [task.md](task.md) · Spec: [spec.md](../../spec.md) · PRD: [prd.md](../../prd.md)

The domain gains three tools, and the core the shapes they need. `list_projects` reads the corpus documents
that declare a project `status` (a new optional front matter field, stored in `documents`) and returns one
passage per project, in the answer's language, with its title, status and link (`source_url`). These are the
first passages that are not corpus chunks. The registry builds each one's id, `tool:<name>:<argument>`, and
its **tool source**, which a claim citing it carries in a new optional `claim` field, `tool_sources`. F04-T03
adds `fetched_at` to the same shape. `search_corpus` runs the retrieval pipeline again, for the standalone
question, with an optional `kind` among the domain's document kinds, under `TIMEOUT_SEARCH_CORPUS`. The
`contact` intent calls its declared tool, `contact_options`, through the registry in a `tools` step. That step
sends the `tool` events and makes no model call. `done.contact` carries the tool's options, in the order of
`domain.yaml`.

To do this, the `Tool` protocol changes in three ways, which F04-T03 consumes:
- `run` receives the request's scope (question, language, the intent's kinds), not only the corpus version;
- an argument may be optional;
- a result may hold records that aren't chunks.

## Criteria

All HTTP tests below drive `POST /api/v1/ask` with the zorzo domain, the fixture corpus and the scripted fake
OpenRouter, as `tests/api/test_tools.py` does. The tool step's model call is scripted by its schema title
(`ToolCalls`). Every stream is read with `tests/contract/sse.py`, so each one is also checked against the
regenerated schema and the ordering rules. The fixture document `site-design` gains `status: active` and a
`source_url` (front matter only: its chunks, and so every retrieval of the other tests, stay the same), so the
fixture corpus holds one project.

### AC1

**Mark:** HTTP test

**Scenario:** Given the fixture corpus active, when a visitor asks "what projects has he built?", `route` sends
it to `projects_live`, the tool step's first turn asks `list_projects` with a null argument and its second
turn chooses `done`, `assess` finds the evidence sufficient, the answer cites passage 1 and the judge labels
the claim supported, then:
- the tool step's request offered `list_projects`, `get_document` and `search_corpus`, in that order;
- the stream sends `tool` with status `start`, then `ok`, name `list_projects`, argument null and no chunks;
- the answer request's first passage is titled `list_projects`, with authority 1, and holds `site-design`'s
  title, its status `active` and its link;
- the claim has empty `sources` and one tool source: `{id: "tool:list_projects:", tool: "list_projects",
  argument: null, url: <site-design's source_url>}`, verdict `supported`, and the run ends `answered`;
- the stored trace keeps that claim event with its tool source, and a tool span `list_projects` with status
  `ok`.

When a new version adds a project mirrored in two languages (`proj-en`, `proj-pt`, each with a `status`), a
question answered in Portuguese gets one passage for that project, holding the Portuguese title. A version
with no project document ends the call `empty`.

**Planned test:** HTTP, `tests/api/test_tools.py`: "a projects question lists the projects with list_projects
and its claim cites a tool source", "a mirrored project is listed once, in the answer's language" and "with
no project the call ends empty". Also:
- `tests/evals/test_trace_checks.py`, "a cited tool source is consistent when a tool call of that name and
  argument ended ok" and "a cited tool source with no such call is inconsistent" (unit).
- `tests/evals/test_runner.py`, "a claim citing a tool passage is judged against its text and is a valid
  citation" and "a cited chunk a tool returned is a valid citation" (owner decision 4).
- `tests/api/test_cache.py`, "a cached answer replays its tool sources".
- `tests/ingest/test_frontmatter.py`: "a status outside the four is refused" and "a status without a
  source_url is refused".
- `tests/core/test_tools.py` (unit, fake tools): "records become passages with tool ids, one per record,
  numbered when there are several".

### AC2

**Mark:** HTTP test

**Scenario:** Given a question routed to `about_andre`, which declares `get_document` and `search_corpus`:
- **One kind.** The step's request offers `search_corpus` with the domain's document kinds as its values,
  and null. When a turn asks `search_corpus` with `faq`, the call ends `ok` and its chunks are `faq-en`'s,
  in the rerank order. The answer request's passages start with them, and the run ends `answered`.
- **No kind.** When a turn asks `search_corpus` with null, the search reads every kind `about_andre` reads
  (all), and the call ends `ok`.
- **Outside the kinds.** When a turn asks `search_corpus` with `no-such-kind`, the stream sends `start` and
  then `refused`, with argument null. No search runs, and the run goes on to `assess`.
- **Timeout.** With `TIMEOUT_SEARCH_CORPUS` set small for the test, when the tool's search hangs on both
  attempts, the call ends `unavailable` after one retry. The retrieved passages stay, and the run ends
  `answered`.

**Planned test:** HTTP, `tests/api/test_tools.py`: "search_corpus searches one document kind",
"search_corpus with no kind searches what the intent reads", "a kind outside the domain's is refused without
searching", "a hanging search_corpus ends unavailable at its timeout". The rule that a tool never widens what
an intent reads (a `kind` outside the intent's own kinds returns no passage, without searching) has no zorzo
intent to show it: `tests/core/test_zorzo_tools.py`, "search_corpus with a kind the intent doesn't read
returns nothing" (unit).

### AC3

**Mark:** HTTP test

**Scenario:** Given a question that `route` sends to `contact`, then:
- the stages are `guard`, `route` and `tools`;
- the stream sends `tool` with status `start`, then `ok`, name `contact_options`, argument null and no
  chunks, and no `retrieval`, `token` or `claim`;
- the only model request is `route`'s;
- `done` has outcome `answered`, and its `contact` is the `contact` list of zorzo's `domain.yaml`, in order;
- the stored trace has a tool span `contact_options` with status `ok`.

At startup, a domain whose `contact` intent declares no tool, two tools or a tool that takes an argument
doesn't load.

**Planned test:** HTTP, `tests/api/test_guard.py`, "the contact intent sends the contact options" (changed:
the `tools` stage, the `tool` events and the span). Unit, `tests/core/test_domain.py`, "a contact intent
declares one tool with no argument".

### AC4

**Mark:** unit test

**Scenario:** Given zorzo's `intents.yaml`, when the domain loads, then the tools are:
- `projects_live`: `list_projects`, `get_document`, `search_corpus`;
- `about_andre` and `about_system`: `get_document`, `search_corpus`;
- `contact`: `contact_options`;
- `career_fact` and `off_topic`: none.

`github_activity` is the spec's other `projects_live` tool, which F04-T03 adds with the tool itself (open
decision 3). The API's startup with the zorzo domain, which every HTTP test above runs, refuses a name the
registry lacks.

**Planned test:** `tests/core/test_intents.py`, "zorzo's intents declare the spec's tools".

### AC5

**Mark:** document

**Scenario:** The reviewer finds:
- `timeout_search_corpus: 1.5` in `config/limits.yaml`, and the new limit of owner decision 2. The app
  refuses to start without them (`tests/core/test_limits.py` loads the real file);
- in `docs/lld.md`, the entries this plan writes (see "Updated documents"), turned from "planned (F04-T02)"
  to existing in the task's PR:
  - "6.5 Tools" records `search_corpus`, `list_projects` and `contact_options` as existing, and drops the
    "Until the tool registry" sentence;
  - "6.3 Agent run", "Routing", records the `contact` path through the tool.

## Contract

### claim · server → client · changed

| Item | Before | After |
| --- | --- | --- |
| `sources` | Chunk ids; empty for the `gap` sentence | Chunk ids; empty for the `gap` sentence and for a claim that cites only tool passages |
| `tool_sources` | — | **New, optional** (not in `required`, so streams recorded before stay valid; the API always sends it): `ToolSource[]`, the passages the claim cites that aren't chunks, in citation order, each once; empty for most claims and for the `gap` sentence |

**`ToolSource`** (new object in the schema's `$defs`, `additionalProperties: false`, every field required):

| Field | Type | Meaning |
| --- | --- | --- |
| `id` | string | The passage's id: `tool:<name>:<argument>`, the argument empty for a call with none, plus `:<n>` from 1 when one call returned several such passages (LLD "6.5 Tools") |
| `tool` | string | The registry's name of the tool that returned it |
| `argument` | string or null | The call's validated argument; null for a call with none |
| `url` | string or null | The link the passage stands for, taken from the tool's own data (for `list_projects`, the project's `source_url`), never model text; null when it has none |

**Shared with F04-T03.** `github_activity` adds one optional field, `fetched_at` (date-time or null), and
fills `url` with the repository's link. Nothing else changes in the shape.

### tool · server → client · unchanged shape

No field changes. The new uses:
- `argument` is `search_corpus`'s `kind`, or null;
- `chunks` is empty on a `list_projects` or `contact_options` end, since their passages aren't chunks;
- the `contact` intent sends one call (`i` 0) inside a `tools` stage.

The ordering rules hold as they are.

### documents · zorzo Postgres · changed

Migration `0013_document_status`: a Django model field and a `CheckConstraint`, no hand-written SQL.

| Column | Type | Null | Default | Note |
| --- | --- | --- | --- | --- |
| `status` | text | yes | — | The project's status from the front matter (`active`, `maintained`, `paused`, `archived`); null for a document that isn't a project |

Constraint `documents_status_check`: `status` is null or one of the four. Unlike `kind` and `lang`, the values
are the core's, not a domain's, so the database can check them. No new index or key. Rows written before keep
null: no project until the next ingest.

### public_traces.payload and answer_cache.answer · zorzo Postgres · changed (JSON content; no column or migration)

A stored `claim` event keeps its `tool_sources` as sent, redacted like every stored string. Stored before,
it has none, and it validates with the default. The trace page ignores the field until F04-T04.

### Tool interface · core (`rag_core.tools`) · changed · shared with F04-T03

This is not a route, event or table. It goes here because F04-T03 builds its tool on it:
- `Tool.run(argument, scope: ToolScope) -> ToolResult` (was `run(argument, corpus_version)`).
  `ToolScope(corpus_version, question, language, kinds)`: the request's version, the standalone question, the
  answer language and the intent's document kinds (empty means all). `choices(corpus_version)` is unchanged:
  the values stay per version, never per question.
- New member `argument_optional: bool`: True when a null argument is also a valid call. The registry then
  validates null, and the prompt's tool list says so. `get_document` and `github_activity`: False.
- `ToolResult(passages: Sequence[SearchHit] = (), records: Sequence[ToolRecord] = ())`.
  `ToolRecord(text: str, url: str | None = None)`, a result that isn't a chunk. F04-T03 adds `fetched_at`.
- The registry, not the tool, turns each record into a `ToolPassage(id, title=<tool name>, content=text,
  authority=1, source=ToolSource)`, numbering the ids as above. So no tool can forge an id or a source. A
  call ends `ok` with any passage or record, and `empty` with none.
- `ToolPorts(store, limits, search, document_kinds, contact)`. `search` is the core's retrieval pipeline
  (search and rerank of a question, with kinds and language, with no stream events), wired by the app.
  F04-T03 adds its GitHub client and allowlist.

## Contract verification

- `claim.tool_sources` with a `ToolSource` (`id`, `tool`, null `argument`, `url`): AC1. The stored claim
  keeps it: AC1. A cache hit replays it: AC1 (`test_cache.py`). Numbered ids (`:<n>`): AC1
  (`tests/core/test_tools.py`; the HTTP mirrored-project case has two projects in its version). A non-null
  `argument` on a tool source has no tool here: proved by F04-T03 (`github_activity`).
- `claim.sources` empty on a claim citing only a tool passage: AC1.
- `tool` events with `argument` a kind or null: AC2. `refused` on a kind outside the values: AC2. `unavailable`
  at `TIMEOUT_SEARCH_CORPUS`: AC2. Empty `chunks` on `list_projects` and `contact_options`: AC1, AC3. The
  contact call inside `tools`: AC3. `empty` on `list_projects`: AC1.
- `documents.status`, written by the ingest from the front matter: AC1 (the fixture project is listed with
  its status). `documents_status_check`: `tests/schema/test_migrations.py`, "a document status outside the
  four is refused" (schema test, under AC1).
- The tool interface: AC1 to AC3 through the three tools, and `tests/core/test_tools.py` (records, the
  optional argument, the scope handed to `run`).

## Decisions

**Library verdict.** No infrastructure is built: the three tools read the corpus through ports and the
existing retrieval pipeline. LangChain's `create_retriever_tool` (a retriever wrapped as a `BaseTool`) is
discarded for the reasons the F04-T01 plan gives for `BaseTool`, and because it takes the query as a free-text
argument, which the spec forbids (arguments come from enums). The ids and sources of non-chunk passages are a
few lines in the registry. No library does them.

**The project's status and link** (the task's owned decision; owner decision 1)
- **Link: the existing `source_url`.** The corpus already carries it, the ingest validates it as an HTTP URL,
  and `corpus.json` and `/dash/sources` already treat it as the document's link. A front matter that declares
  a `status` must also declare a `source_url`: the ingest refuses it otherwise ("invalid front matter
  (source_url)"), so every listed project has its link.
- **Status: a new optional front matter field, `status`**, one of `active` (being worked on), `maintained`
  (finished and kept running), `paused` (stopped, may resume) and `archived` (ended). It goes in the
  `documents` table (a new column) and in `VectorStore.documents`. A document that declares it is a project,
  whatever its `kind`. So the owner marks a project in its own file. The core doesn't learn the kinds of a
  domain.
- **A core enum, not a domain list.** The statuses mean the same thing for any domain, and a fixed set lets
  the database check them. `kind` is the domain's because kinds differ from domain to domain.
- **Considered and discarded:**
  - Reading the status from each project's "Status" section (the corpus already has one, in prose). It
    needs no migration, but the heading differs by language, the text isn't a status, and the tool would
    pass a chunk off as metadata.
  - Dropping the status and showing `updated` instead. That fails AC1 and the spec's story 6.

**`list_projects`**
- **No argument.** It reads `VectorStore.documents` of the scope's version: the documents with a `status`.
- **One passage per project, in the answer's language.** Documents that form a mirrored pair (LLD "6.3",
  "Mirrored documents", the same `<base>-<lang>` rule) are one project. The tool keeps the document in the
  scope's language when the pair has one, otherwise the first by `doc_key`. As with retrieval, a mirrored
  corpus doesn't spend two passages on one fact, and the answer gets the title in its own language. That
  needs the scope's language, one reason for the protocol change.
- **The passage text** is one line per project: its title, `status: <status>` and `link: <source_url>`.
  Projects are ordered by `doc_key`. These are corpus metadata that the owner reviewed (titles, link, an enum
  value), and they sit in the same `<passage>` tag as chunks (guard layer `L3`). The record's `url` is the
  `source_url`, so the claim's tool source carries the link.
- **Size cap: whole passages up to `CONTEXT_MAX_TOKENS`**, like `get_document`, with no new value. A project
  passage has no body text, so the result grows only with the number of projects (two today).
- **Timeout:** owner decision 2.

**`search_corpus`**
- **The argument is `kind`, optional.** Its values are the domain's `document_kinds`, each labeled by the
  zorzo tool (a short description per kind, a constant of the tool, the kind's name when it has none). A kind
  with no document in the version is a valid call that ends `empty`. Null searches the intent's kinds (all,
  for every zorzo intent that declares the tool).
- **What it searches:** the scope's standalone question, through `ToolPorts.search`. That is the same
  hybrid search and rerank as `retrieve`, with `kinds` the one kind (or the intent's), the scope's language
  for the mirrored documents, and `RERANK_TOP_N` passages as its size cap. It sends no `stage` event (the
  call is already a `tool` event inside `tools`). It finds what the first retrieval ranked out, which a
  narrower kind brings up.
- **A tool never widens what an intent reads.** A `kind` that isn't among the intent's kinds (when the intent
  declares some) returns no passage, without searching. No zorzo intent declares both kinds and the tool, so
  only a unit test shows this.
- **The search is handed in, not imported.** `ToolPorts.search` is a callable the app builds from the core's
  retrieval pipeline. So the domain calls no service by name, and the LLD diagram gains one labeled arrow.
- **Failures:** a store or embedder failure raises `ToolUnavailableError` (retried once). A hang is cut at
  `TIMEOUT_SEARCH_CORPUS` per attempt (1.5 s, LLD "9"). The local rerank never raises (ADR 0009).
- **Memo:** the key stays the tool and its argument. Within a request, the question the tool step passes is
  fixed (the standalone question), so the key is enough.

**The tool source** (deferred by F04-T01 to this task)
- **A separate field, `tool_sources`, not a wider `sources`.** Changing `sources` from integers to integers or
  strings would break every client that reads chunk ids (the site, the trace page, the cited-sources count of
  `/dash/`). An optional field is additive, which v1 allows before launch.
- **The source carries what the front can't look up:** the tool, its argument and the link. A chunk source
  needs only its id, since `corpus.json` holds the rest. A tool passage has no entry there. The visitor-facing
  label stays fixed text per tool in the front's catalogs (spec "Stream and trace"), so the source carries no
  title and no model text.
- **The registry builds ids and sources from the call.** The domain returns plain `ToolRecord`s, so the id
  format of LLD "6.5" holds for every tool, and the shape grows in one place. F04-T03 adds `fetched_at` to
  `ToolRecord` and `ToolSource`, and nothing else.
- **Verification is unchanged in kind.** `cite` maps passage numbers to passages of either sort. The judge
  reads a tool passage's text and authority (1), like a chunk's. A claim citing a tool passage is grounded
  only in what the tool returned (spec "Results are passages"). `apply_verdicts` splits the cited passages:
  chunk ids go to `sources`, and tool sources go to `tool_sources`. The link check of `L5` reads the claim's
  text as before. A tool source's `url` isn't held to `link_hosts`, just as a chunk's `source_url` in
  `corpus.json` isn't: it is the owner's data, never model text.
- **Trace consistency** (gated, LLD "6.12"): a cited tool source is consistent when the trace has a `tool`
  end with status `ok` and that tool and argument. The id encodes both, and a source is built only from a
  passage of the request's set, never from model text. The `tool` event needs no new field.
- **Stored trace and answer cache:** the claim event is stored as sent, tool sources included. The trace page
  numbers citations from the `retrieval` hits until F04-T04, so a claim citing only a tool source shows there
  with no number. A cache hit replays the stored claims as they are. A run that used `list_projects` or
  `search_corpus` is cached as usual: its data is the corpus version's (spec "Answer cache").
- **The passage type.** `ToolPassage(id: str, title, content, authority, source)` sits next to `SearchHit` in
  the ports, and `Passage = SearchHit | ToolPassage` is what the merged set holds (`passages`,
  `tool_passages`, `fit_passages`, `merge_passages`, `cite`, `judge_input`). Retrieved hits stay
  `SearchHit`, with their integer ids and scores. A `ToolPassage` has no score, which the evidence rules
  already handle (they read only the retrieved best).

**The `contact` intent**
- **The intent declares the tool:** `contact: {action: contact, tools: [contact_options]}`. The core calls
  the one tool the `contact` intent declares, without naming it. At startup, a `contact` intent that declares
  no tool, more than one, or a tool that takes an argument stops the API and the eval command (`DomainError`).
- **A `contact` node after `route`** (route → contact → end). It runs a `tools` stage with one call through the
  request's tool session, so its `tool` events, its tool span and the HUD step are those of any call. It
  makes no model call, and the path is still shorter than the longest, so `RECURSION_LIMIT` stays the same.
  The run ends `answered` before the cache lookup, as today. Contact replies are never cached.
- **`done.contact` carries the tool's options.** Each record's text is the label, and its `url` the link, in
  the tool's order, which is `domain.yaml`'s. When the call doesn't end `ok`, `done.contact` falls back to the
  domain's list, so a contact reply never comes without its options. Every other `done` carries the domain's
  list as today. The `done` payload doesn't change.
- **`contact_options`** reads `ToolPorts.contact` (the domain's list). It has no argument and no I/O. Its
  timeout is owner decision 2.

**Registry and graph**
- **The request's tool session lives in the context** (`AgentContext.tool_session`, built in
  `AgentServices.context`). The `tools` node and the `contact` node share it, so calls are numbered once per
  request. The eval runner reads, after a run, the tool passages the session returned, for faithfulness
  (owner decision 4).
- **The scope goes in the menu.** `ToolRegistry.menu(names, scope, deadline_at)` keeps the `ToolScope`
  (`Menu.scope` replaces `Menu.corpus_version`). `ToolSession.call` keeps its signature. The `tools` node
  builds the scope from the route's standalone question, the answer language and the intent's kinds.
- **`$tools` for an optional argument** reads "Argument `kind`, optional (null: every kind the question may
  read), one of: …". `tool_calls_schema` already allows null.
- **zorzo's `tools.md`** gains one line per new tool: call `list_projects` for a question about his projects
  as a whole, and `search_corpus` with a kind when the passages lack one kind of source. With the intents and
  the limits, `model_config_version` changes, so the answer cache starts empty at deploy.

**intents.yaml now and in F04-T03.** The registry refuses an unknown tool name at startup, so `intents.yaml`
declares only tools that exist. Here `projects_live` gets `[list_projects, get_document, search_corpus]`.
F04-T03 puts `github_activity` first in that list, in the spec's order, in the same PR as the tool.

**A gap of F04-T01 that this task closes** (owner decision 4): the eval's citation validity reads only the
`retrieval` hits. So a cited `get_document` chunk already counts as an invalid citation against
`CITATION_VALIDITY_MIN` (100%, gated). A cited tool source would do the same, and a claim citing one would be
judged unfaithful (the runner reads only chunk texts).

**Owner decisions** (approved as recommended, 2026-12-05)
- **Decision 1, decided: the status field and the corpus values.** As above: optional `status` in the front
  matter (the core's four values), the `documents.status` column (migration `0013`, which puts the task's PR
  in the high merge tier), and `source_url` required with it. Corpus values: `project-botb-en`/`-pt`:
  `active` (live, and still developed on weekends, by its own "Status" section); `project-prosa-en`/`-pt`:
  `paused` ("not ongoing, may resume"). No other document declares one now: the site itself is described by
  `site_doc` documents whose `source_url` points to the HLD or LLD, not to a project page.
- **Decision 2, decided: the timeouts of the two tools that had none in LLD "9".**
  - `TIMEOUT_LIST_PROJECTS` = 1.5 s, new in `limits.yaml`: the same store as `get_document`, with a lighter
    query (no chunk read);
  - `contact_options`: a code constant of the zorzo tool, `CONTACT_OPTIONS_TIMEOUT_S` = 0.5 s, recorded in
    LLD "9" like `TOOL_RETRY_JITTER`. It reads memory only, and every tool needs a timeout.

  Reusing `TIMEOUT_GET_DOCUMENT` for `list_projects` would have saved a value, but would tie two tools that
  may diverge.
- **Decision 3, decided: AC4's text.** AC4 asked for the tools "as the spec lists them", but the spec lists
  `github_activity`, which exists only with F04-T03, and the registry refuses it before then. AC4 now reads
  "…declares the tools of each intent as the spec lists them, except `github_activity`, which F04-T03 adds
  with its tool". F04-T03's AC1 already implies the addition.
- **Decision 4, decided: the eval reads tool results, in this task**, so that the eval gate stays passable:
  - citation validity counts the chunks the `tool` events returned, and the tool sources whose tool and
    argument an `ok` `tool` end names (the trace consistency rule);
  - faithfulness judges a claim against its chunk texts plus its tool passages' texts, read from the run's
    tool session.

  LLD "6.12" changes in two rows. Without this, the first eval run of any version would fail the gate on
  tool citations. Deferring it to F04-T05 would have left `main` unable to activate a version in between.

The tools' labels in the front are F04-T04's.

## Files and interfaces

- `packages/core/src/rag_core/tools.py`:
  - `ToolScope`, `ToolRecord`;
  - `Tool.run(argument, scope)` and `Tool.argument_optional`;
  - `ToolResult(passages=(), records=())`;
  - `ToolPorts(store, limits, search, document_kinds, contact)`;
  - `ToolRegistry.menu(names, scope, deadline_at)`; `Menu.scope`;
  - `ToolSession`: wraps records into `ToolPassage`s with ids and sources, validates a null argument for an
    optional one, and `tool_passages() -> Mapping[str, ToolPassage]` (what the request's calls returned).
- `packages/core/src/rag_core/ports/__init__.py`:
  - `ToolPassage`, `Passage`;
  - `DocumentInfo` gains `status` and `source_url`;
  - `DocumentRow` gains `status`.
- `packages/core/src/rag_core/events.py`: `ToolSource`; `Claim.tool_sources` (default empty, optional in the
  schema).
- `packages/core/src/rag_core/services/retrieval.py`: `pipeline(embedder, store, rerankers, limits) ->
  Search`, the search and rerank of a question with kinds and language, with no stream events, for
  `ToolPorts.search`.
- `packages/core/src/rag_core/services/tool_loop.py`: `Passage` in `ToolStep`, `merge_passages` and
  `_unique`; `tools_text` says when an argument is optional.
- `packages/core/src/rag_core/services/prompts.py`: `passages_text` and `fit_passages` take `Passage`.
- `packages/core/src/rag_core/services/verification.py`:
  - `CitedClaim.passages: tuple[Passage, ...]`;
  - `CheckedClaim.tool_sources`;
  - `apply_verdicts` and `enforce_links` split and keep the two kinds of source.
- `packages/core/src/rag_core/agent/`:
  - `context.py`: `AgentContext.tool_session`;
  - `state.py`: `Passage` in `passages` and `tool_passages`; the contact options of the `contact` node;
  - `nodes.py`: `tools_step` builds the scope and uses the context's session; new `contact_step`;
    `route_step` hands a `contact` intent to it; `claim_events` fills `tool_sources`;
  - `graph.py`: the `contact` node and its edges; `done.contact` from the node's options, else the domain's.
- `packages/core/src/rag_core/domain.py`: `check_domain` checks the `contact` intent's one tool with no
  argument, against the registry.
- `packages/core/src/rag_core/limits.py`: `timeout_search_corpus` (> 0) and, with owner decision 2,
  `timeout_list_projects` (> 0).
- `packages/core/src/rag_core/ingest/frontmatter.py`: `status: Literal[…] | None`, and `source_url` required
  with it; `ingest/pipeline.py` writes it.
- `packages/core/src/rag_core/adapters/pgvector_store.py`: `documents()` reads `status` and `source_url`; the
  `documents` insert writes `status`.
- `packages/core/src/rag_core/evals/trace_checks.py`: `consistency` checks tool sources.
- `packages/core/src/rag_core/evals/runner.py` and `evals/metrics.py`: citation validity and faithfulness with
  tool results (owner decision 4).
- `apps/api/src/rag_api/main.py`, `apps/evals/src/rag_evals/__main__.py`: build `ToolPorts` with the pipeline,
  the document kinds and the contact list.
- `apps/dashboard/data/models.py` and `data/migrations/0013_document_status.py`: `Document.status` and its
  `CheckConstraint`.
- `domains/zorzo/src/domain_zorzo/tools/`:
  - `list_projects.py` (new): `ListProjects`;
  - `search_corpus.py` (new): `SearchCorpus`, with its kind labels;
  - `contact_options.py` (new): `ContactOptions`, `CONTACT_OPTIONS_TIMEOUT_S`;
  - `get_document.py`: `run(argument, scope)` and `argument_optional = False`;
  - `__init__.py`: builds the four.
- `domains/zorzo/src/domain_zorzo/intents.yaml`: the tools of AC4.
- `domains/zorzo/src/domain_zorzo/prompts/tools.md`: the new tools' lines.
- `domains/zorzo/src/domain_zorzo/corpus/project-*.md`: `status` (owner decision 1).
- `config/limits.yaml`: `timeout_search_corpus: 1.5` and owner decision 2's value.
- `contracts/sse-v1.schema.json`: regenerated (`uv run python -m rag_core.events`).
- `apps/ingest/AGENTS.md`: the front matter field list gains `status`.
- `tests/fixtures/corpus/site-en.md`: `status: active` and a `source_url`.
- Tests: `tests/core/test_zorzo_tools.py` (new), plus the cases above and the changes below.

## Existing tests that change

- `tests/api/test_guard.py`, "the contact intent sends the contact options": the stages gain `tools`, plus
  the `tool` events and the span (AC3).
- `tests/api/test_tools.py`: the menu of a tool intent now offers `search_corpus` too, and `projects_live`'s
  offers `list_projects`. The assertions on the offered tools follow.
- `tests/core/test_tools.py`: the fake tools take `run(argument, scope)` and declare `argument_optional`;
  `menu` takes a scope.
- `tests/core/test_graph.py`, `tests/core/test_stream_draft.py`: `AgentContext` gains the tool session.
- `tests/core/test_intents.py`: zorzo's pinned intents gain the tools (AC4).
- `tests/core/test_domain.py`: the `contact` intent's tool check.
- `tests/core/test_vector_store.py`: `documents()` returns status and link.
- `tests/core/test_verification.py`: claims keep tool sources.
- `tests/ingest/test_frontmatter.py`: `status` is a known field.
- `tests/schema/test_migrations.py`: `documents` expected columns gain `status`.
- `tests/contract/test_sse_schema.py`: the `claim` payload gains `tool_sources`.
- `tests/evals/test_trace_checks.py`, `tests/evals/test_runner.py`: the tool sources and the tool chunks.
- `tests/test_architecture.py`: unchanged contracts. The domain still imports no adapter.

## Data change

The four project files gain `status` (owner decision 1). That is a corpus change, so the next ingest makes a
new candidate version. No backfill: the active version's `documents` keep null, and `list_projects` lists
nothing (`empty`) until a version with statuses is active. `model_config_version` changes (intents, `tools.md`,
limits), so the answer cache starts empty at deploy.

## Updated documents

- `docs/lld.md`, section 2:
  - the VectorStore `documents` row (status and link) and the domain package's ports (`ToolPorts.search`);
  - the diagram arrow from the domain to the retrieval pipeline.
- `docs/lld.md`, section 3:
  - "Security", guard layer `L4`: `search_corpus`'s optional enum;
  - "Configuration", "Domain values": the `contact` intent's one tool.
- `docs/lld.md`, section 4: `documents.status` (planned).
- `docs/lld.md`, "5. Stream events": the `claim` row (tool sources) and the `done` row (the `contact` intent's
  options).
- `docs/lld.md`, "6.1 Corpus version": the `status` front matter rule.
- `docs/lld.md`, "6.3 Agent run":
  - "Routing": the `contact` path through the tool, as an alteration `planned`;
  - "Tool step": the scope.
- `docs/lld.md`, "6.4 Answer contract and verification", "Contract": how passage numbers map to the two kinds
  of source.
- `docs/lld.md`, "6.5 Tools":
  - "Registry": the scope, the optional argument, records;
  - "Passages of a tool": the tool source;
  - the three rows, planned (F04-T02), and the `contact_options` sentence as an alteration `planned`.
- `docs/lld.md`, "6.12 Eval run": the citation validity, faithfulness and trace consistency rows (open
  decision 4).
- `docs/lld.md`, section 9:
  - `TIMEOUT_SEARCH_CORPUS` row;
  - `TIMEOUT_LIST_PROJECTS` and `CONTACT_OPTIONS_TIMEOUT` (owner decision 2);
  - `CONTEXT_MAX_TOKENS` also caps `list_projects`, and `RERANK_TOP_N` caps `search_corpus`.
- `docs/hld.md`: no change. The tools, the graph's tool step and the read-only rule are already recorded.
  The contact path, the tool source and the status field are implementation detail.
- `task.md`: Status "in progress".
