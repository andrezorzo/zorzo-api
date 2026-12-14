# 50: A step's fallback always counts, and the cache skip reads hidden personal data

**Status:** in progress

**What to build:** A visitor reading the dashboard sees a step marked as having fallen back whenever one of its
model calls fell back, not only when its last call did. Today a step's span keeps its last call's fallback
reason (`services/trace.py` `_span`), so a step whose first call fell back and whose later call (a tool step's
next call, the language retry, the contract fallback) was answered by the first entry shows no fallback: the
activity page's Fallback share and the trace timeline undercount, while the corpus posts say "at least one step
had to fall back". Also, a question that hides personal data behind HTML entities or hidden characters stops
being stored in the answer cache: the cache's skip reads the raw question (`services/answer_cache.py` `skips`),
while the redactor reads the decoded text, so such a question is stored unredacted for `CACHE_TTL` (60 days),
against LLD 6.9's "every stored question then has nothing to scrub". Added after the breakdown by F02-T32's second
triage round (T32-129 and T32-119; owner's decision, 2026-12-14).

**Decisions owned:**
- None left open: the owner set the rule (2026-12-14). A step's span keeps the **first** non-null fallback reason
  among its model calls; its model stays the one that answered last.

**Decisions consumed from other tasks:**
- The span's fields and the Fallback figure (LLD section 4 "Data", `trace_spans`; section 8 "Dashboard pages").
- The answer cache's skip rule (LLD 6.9 "Answer cache") and the redactor's decoding of entities and hidden
  characters (`Redactor.personal_data`; found by F02-T17's review).
- The triage that sent both items here (F02-T32, `triage-round-2.md`).

**Blocked by:** none.

- [ ] **AC1** · A step whose model calls fell back for one or more reasons stores the first non-null reason in its
  span, whatever its later calls did; a step with no fallback stores null; its model is the one that answered
  last (test).
- [ ] **AC2** · A step whose first call fell back and whose last call was answered by the first entry counts in
  the activity page's Fallback share and shows its fallback on the trace timeline (test).
- [ ] **AC3** · A question whose personal data the redactor finds only after decoding (HTML entities, hidden
  characters) is neither looked up nor stored in the answer cache; a question with no personal data, or only
  allowlisted data, is cached as before (test).
- [ ] **AC4** · LLD section 4's `trace_spans` row says the span keeps its step's first fallback reason, and LLD
  6.9 says the skip reads personal data as the redactor does, after decoding (document, through the `lld`
  skill).
