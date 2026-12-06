# Cancelled: F04-T03 GitHub activity

2026-12-05 · Owner's decision (André de Castro Zorzo)

**Decision:** the agent never reads GitHub while answering a question. The `github_activity` tool is not
built, and this task ends here, with its plan committed but never implemented.

**Why:** an answer should rest only on documents the owner reviewed. Questions about what André works on are
answered from the corpus: `list_projects` (each project's status and link, F04-T02) and the posts of
F04-T09 to F04-T12, the "Understanding the code" post among them, with file and line references when a
specific point is explained. Nothing reads code or activity on GitHub while a question is answered.

**What stays:** reading allowlisted repository READMEs and docs at ingest (HLD "4. System context").

**The record:** [plan.md](plan.md) stays as committed, frozen, as the record of what was approved. Its
decisions are not in force: the spec, the LLD and the HLD were updated in `docs/f04-drop-github-activity`
to drop the tool, the `CodeHost` port, the `github` domain block, the `GITHUB_*` values, `GITHUB_ENDPOINT`,
the answer prompt's `$tool_notes` slot and the answer cache's live-tool rule. The `trace_spans.fetched_at`
column, added by F04-T01 for this tool, stays in the schema, always null.
