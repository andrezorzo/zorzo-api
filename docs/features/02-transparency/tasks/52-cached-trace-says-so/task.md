# 52: A trace served from the answer cache says so

**Status:** in progress

**What to build:** A visitor who opens the trace of an answer served from the answer cache sees plainly that it was
reused, and why the trace looks short. Today the page shows only a small "reused answer" mark in its title
(`trace.html`). Everything else reads like a normal answer that skipped steps: the timeline has `guard`, `route` and
`cache` and nothing after them, and "Sources found" says no source was found, while the claims above cite chunks
(`#7614`, `#7618`). Found by the owner in the local end-to-end test (2026-12-14, trace `efceb644`).

What the page gains:
- a line under the title saying the answer was reused from an earlier one: retrieval, the answer and its check
  did not run, and the claims are the stored ones, checked when they were first made (`docs/lld.md` 6.9 "Answer
  cache");
- the sources section showing the chunks the reused claims cite, not "no source was found";
- a link to the trace of the answer it reused, when that trace is still public (`answer_cache.trace_id`, its
  `public_ok`, `removed_at` and `expires_at`), and no link otherwise.

**Decisions owned:**
- Where the original trace's id comes from at page time (stored with the cached trace's payload when it is written,
  or looked up from `answer_cache`, whose row may have expired), and what the page says when it can't be found.
- How the sources section lists the cited chunks of a reused answer (the same rows as an answered trace's cited
  sources, marked as from the stored answer).
- Whether the activity figures and the recent questions mark a reused answer the same way (they already count it as
  `cached`).

**Decisions consumed from other tasks:**
- The answer cache and its lookup (`docs/lld.md` 6.9 "Answer cache"), the stored trace (section 4 "Data",
  `public_traces`), the trace page (section 8 "Dashboard pages").

**Blocked by:** none.

- [ ] **AC1** · The trace of a cached answer, in English and in Portuguese, says it was reused and which steps did
  not run, and its sources section lists the chunks its claims cite (page test).
- [ ] **AC2** · It links to the trace of the answer it reused while that trace is public, and shows no link when
  that trace was removed, expired or never public (page test).
