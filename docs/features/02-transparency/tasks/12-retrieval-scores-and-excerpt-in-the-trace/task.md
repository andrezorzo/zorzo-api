# 12: Retrieval scores and excerpt in the trace

**Status:** in progress

**What to build:** The trace page shows, for each retrieved source, its vector similarity and its rerank score side by side, and a short excerpt of the passage, as the prototype does. Today each `retrieval` hit carries one `score` (the rerank score, or the fused score when no rerank level ran), so the stored trace and the SSE contract gain optional fields for the similarity and the excerpt, written by the API when it has them, and the trace page shows them when present. Older traces without the fields still render with the single score. Found while building task 01 (owner decision, 2026-12-01).

**Decisions owned:**
- The names and meaning of the new optional hit fields in the SSE v1 contract, and how long the excerpt is.

**Decisions consumed from other tasks:**
- The trace page's sources table (01).

**Blocked by:** 01 Trace page.

- [ ] **AC1** · A `retrieval` hit written by the real `POST /api/v1/ask` with the fake provider carries the similarity and the excerpt next to the score; the contract snapshot records them as optional fields.
- [ ] **AC2** · The trace page shows both scores and the excerpt for a trace that has them, and the single score for an older trace that doesn't.
- [ ] **AC3** · The excerpt passes through the trace redaction like the rest of the payload, and the eval trace checks (task 04) still pass.
- [ ] **AC4** · Human review: the trace page's sources table matches the prototype's columns at 390, 820 and 1536 px, with cards on narrow screens and each score labelled, and no sideways scroll at 360 px; the screenshots are in the task folder.
