# F05-T10: residual risk

Risks the owner accepted in this task (AGENTS.md, "Review findings").

| Risk | What reveals it | Decision |
| --- | --- | --- |
| The tool step's first call, on gpt-oss-20b (`route` chain's first entry), fails with a 400 (`tool_use_failed`, `json_validate_failed`) about half the time and falls back: about 0.4 s more per question on average, up to about 3 s, and more of gpt-oss-120b's free quota, which also serves the answer and the check. | The dashboard's Fallback share and the tool step's `fallback_reason`; `model_call_failed` lines with `call=tools` and their `code`. | Kept as it is by the owner (2026-12-14): the fallback works and stays visible as a demonstration. If it changes, a tool step with its own chain is a new task (models config schema, LLD 6.3). `tool-step-400.md`, "Cause and fix". |
