# Review nits — F02-T46

Nits from the simplify and code-review rounds of zorzo-api `bugfix/f02-t46-language-retry-names-the-language`,
kept for a later cleanup task (AGENTS.md, "Review findings").

| File | Problem | Suggested fix |
| --- | --- | --- |
| `docs/lld.md` 6.4 "Untrusted text in a prompt" (`L3`) | the rule lists where model or visitor text may sit in a prompt (the user message, as JSON strings), but the language retry now puts the first answer's contract, as JSON, in an `assistant` turn; only "Language check" says so | add the retry's `assistant` turn to the `L3` item, with the plan's reason (the model's own output on the same passages, never logged or sent to the visitor by this path) **Status (F05-T17):** fixed in zorzo-api #298 |
| `packages/core/src/rag_core/agent/nodes.py` `_asked_in_language` return | `again is not None and kept == "second"` repeats what `second == "claims"` already implies; the `is not None` is there for the type checker | branch on `second == "claims"` once, narrowing `again` in that branch **Status (F05-T17):** fixed in zorzo-api #298 |
