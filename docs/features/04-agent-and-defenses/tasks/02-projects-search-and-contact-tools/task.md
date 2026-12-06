# 02: Projects, search and contact tools

**Status:** done

**What to build:** A client asks "what projects has he built?" and gets each public project with its link and status, from `list_projects`; the loop can also search the corpus again with a `kind` filter through `search_corpus`. The `contact` intent now gets its links from `contact_options` through the registry, with its `tool` event, and still makes no model call (spec "The tools", "Where tools run in the graph", the `contact` intent).

**Decisions owned:**
- The corpus metadata fields that hold a project's status and link.

**Decisions consumed from other tasks:**
- The `Tool` protocol, the `tools` field, the `tool` event, the tool passage id and the tool span (01).

**Blocked by:** 01 Tool registry and the tool step, with `get_document`.

- [x] **AC1** · A projects question calls `list_projects` and the answer lists the active version's public projects, each with link and status, every claim verified.
- [x] **AC2** · `search_corpus` runs the retrieval pipeline with an optional `kind` from the domain's document kinds, under `TIMEOUT_SEARCH_CORPUS`; a `kind` outside them is refused.
- [x] **AC3** · The `contact` intent calls `contact_options`, sends its `tool` event, and `done.contact` carries the domain's contact list in order, with no model call.
- [x] **AC4** · zorzo's `intents.yaml` declares the tools of each intent as the spec lists them, except `github_activity`, which F04-T03 adds with its tool. (F04-T03 was cancelled on 2026-12-05: no intent declares `github_activity`.)
- [x] **AC5** · `TIMEOUT_SEARCH_CORPUS` enters the limits file; LLD "6.5 Tools" records the three tools as existing and drops the "until the tool registry" sentence; LLD "6.3" records the `contact` path through the tool.
