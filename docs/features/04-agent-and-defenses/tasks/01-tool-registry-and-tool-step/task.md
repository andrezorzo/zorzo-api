# 01: Tool registry and the tool step, with `get_document`

**Status:** in progress

**What to build:** A visitor asks about one document ("summarize his résumé") and the agent opens it with `get_document`, in the new `tools` step between `route` and `answer`; the answer is built from the whole document and verified like any other. The step shows up live as a `tool` event and in the stored trace. Only the tools an intent declares can run; a call to any other tool, or an argument outside its enum, is refused; the loop stops at its caps (spec "Where tools run in the graph", "The tools" registry and `get_document`, "Stream and trace").

**Decisions owned:**
- The core `Tool` protocol and the registry built from the domain package.
- The `tools` field of an intent in `intents.yaml`.
- The `tool` event's payload (name, argument, status) in `sse-v1.schema.json`.
- The id of a tool passage (`tool:<name>:<arg>`) and how a tool result enters the prompt as passages.
- The shape of a tool span in `trace_spans`.

**Blocked by:** None (can start immediately).

- [ ] **AC1** · A question of an intent that declares `get_document` runs the tool with a `doc_key` from the active version's documents; the answer's claims cite the document's chunks and pass `verify`.
- [ ] **AC2** · The loop's model sees only the intent's tools; a call to an undeclared tool or with an argument outside the enum is refused without running, sends `tool` with status `refused`, and ends the loop.
- [ ] **AC3** · The loop stops at `MAX_TOOL_CALLS` tool calls and `MAX_LOOP_MODEL_CALLS` model calls, on a repeated call (memoized result), on a call that adds no passage, and at the `answer` reserve; the run then answers with what it has or abstains.
- [ ] **AC4** · A tool failure or a loop model failing on every entry leaves the retrieved passages in place; the run goes on to `assess` and `answer`, never to search-only because of it.
- [ ] **AC5** · Each tool call sends `tool` events at start and end, valid against `sse-v1.schema.json` and its ordering rules, and is stored as a tool span in the trace.
- [ ] **AC6** · `MAX_TOOL_CALLS`, `MAX_LOOP_MODEL_CALLS` enter the limits file; LLD "2", "5. Stream events", "6.3 Agent run" and "6.5 Tools" record the tool step, the registry, the event and `get_document` as existing.
