# F03-T09 review nits

Review findings left as they are, with the reason.

- **One `on_reply` call site** (simplify; `packages/core/src/rag_core/services/gateway.py`): the free and paid paths
  each call it, since moving it past settlement would skip a reply whose settlement raises.
- **`on_reply` before `_settle_success`** (security review; gateway.py, paid path): a callback that raised would leave
  the reservation unsettled. The only callback, `JudgeUsage.count_reply`, is a dict increment that can't raise.
- **Non-printable provider names** (security review; `litellm_models.py` `_served_by`): the 100-char cap doesn't strip
  control characters, but the name only reaches JSON sinks (metrics, the summary and report via `json.dumps`), which
  escape them. An `isprintable()` check would be needed only if a plain-text line ever prints it.
