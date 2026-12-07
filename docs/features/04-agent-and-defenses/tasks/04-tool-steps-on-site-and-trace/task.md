# 04: Tool steps on the site and on the trace page

**Status:** in progress

**What to build:** A technical evaluator watching an answer on the site sees each tool step with fixed text in their language ("opening the résumé") and each tool source with its link (a project of `list_projects`); on `/dash/t/<id>` they see every tool call in the timeline, with its argument, status, latency and cache hit, and the tool passages next to the retrieved chunks (spec "Stream and trace"; zorzo-site answer panel).

**Decisions consumed from other tasks:**
- The `tool` event's payload and the tool span's shape (01).
- The tool source of a claim, `tool_sources` in the `claim` event (02).

**Blocked by:** 01 Tool registry and the tool step, with `get_document`; 02 Projects, search and contact tools.

- [x] **AC1** · The site's steps list shows one fixed label per tool and argument, in English and Portuguese, for each `tool` event, with its status; no model-written text.
- [x] **AC2** · ~~A GitHub source shows as "GitHub, fetched at HH:MM" (Portuguese equivalent), in the visitor's time zone, with the repository link.~~ (removed: owner decision 2026-12-05) Instead: a claim's tool source (`tool_sources`) shows with its link, in English and Portuguese, like a chunk's source.
- [x] **AC3** · `/dash/t/<id>` shows each tool span (name, argument, status, latency, cache hit) in the timeline, and the tool passages marked by tool; a trace with no tool span renders as before.
- [ ] **AC4** · The new parts are checked at 390, 820 and 1536 px with screenshots in the task folder.
- [x] **AC5** · LLD "8. Client" records the tool label and the tool source in the front; LLD "Dashboard pages" records the tool spans on the trace page.
