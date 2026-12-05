# 05: Tool use eval

**Status:** to do

**What to build:** A technical evaluator sees the agent's tool use measured: a new `tools` dataset whose cases name the tools they require, the tools allowed and optionally the expected argument, and an eval run that reports per language whether the right tool was used, no forbidden tool was called, the run stayed within the limit and the argument was right (spec "Eval harness changes", tool use dataset).

**Decisions owned:**
- How the harness records each case's tool calls in its stored result.
- The `tools` dataset format (`tools_required`, `tools_allowed`, `args`) and its number of cases per language.

**Decisions consumed from other tasks:**
- The `tool` event and the tool span (01); the tool names and arguments (01, 02, 03).

**Blocked by:** 01 Tool registry and the tool step, with `get_document`; 02 Projects, search and contact tools; 03 GitHub activity.

- [ ] **AC1** · The `tools` dataset loads with the harness's validation (a case naming an unknown tool or argument stops it), with cases in each of the domain's languages, reviewed by the owner.
- [ ] **AC2** · The run records each case's tool calls and reports, per language, tool correctness, no forbidden tool, within `MAX_TOOL_CALLS` and argument correctness (cases with `args`), as reported metrics with no target.
- [ ] **AC3** · The eval set version includes the new dataset; a stored run holds the new metrics and rows.
- [ ] **AC4** · LLD "6.12 Eval run" records the dataset and the metrics; the agent metrics line of LLD "12. Open questions" is resolved (route accuracy stays open).
