# 04: Tool steps on the site and on the trace page

**Status:** to do

**What to build:** A technical evaluator watching an answer on the site sees each tool step with fixed text in their language ("checking the latest activity of zorzo-api") and a GitHub source with the time it was fetched; on `/dash/t/<id>` they see every tool call in the timeline, with its argument, status, latency and cache hit, and the tool passages next to the retrieved chunks (spec "Stream and trace"; zorzo-site answer panel).

**Decisions consumed from other tasks:**
- The `tool` event's payload and the tool span's shape (01).
- The source shape of a `github_activity` claim (03).

**Blocked by:** 01 Tool registry and the tool step, with `get_document`; 03 GitHub activity.

- [ ] **AC1** · The site's answer panel shows one fixed label per tool and argument, in English and Portuguese, for each `tool` event, with its status; no model-written text.
- [ ] **AC2** · A GitHub source shows as "GitHub, fetched at HH:MM" (Portuguese equivalent), in the visitor's time zone, with the repository link.
- [ ] **AC3** · `/dash/t/<id>` shows each tool span (name, argument, status, latency, cache hit, and `fetched_at` for GitHub) in the timeline, and the tool passages marked by tool; a trace with no tool span renders as before.
- [ ] **AC4** · The new parts are checked at 390, 820 and 1536 px with screenshots in the task folder.
- [ ] **AC5** · LLD "8. Client" records the tool label and the GitHub source in the front; LLD "Dashboard pages" records the tool spans on the trace page.
