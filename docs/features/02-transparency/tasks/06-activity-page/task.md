# 06: Activity page

**Status:** in progress

**What to build:** An evaluator opens `/dash/` and sees the system in use: the headline figures (conversations, questions, median and p95 time, success and fallback rates, input and output tokens) for 7 or 30 days chosen by `?window=`, questions per day stacked by outcome, topics, the most cited sources, and the recent questions that may be shown in public, each linking to its trace. Conversations are counted from a new `public_traces` column the API writes with each trace, `HMAC-SHA256(SALT_SEED, session)`. The page follows the prototype's layout at each width.

**Decisions owned:**
- The server-side SVG chart library (or none), recorded in LLD "Libraries".
- The `/dash/` grid and the order of its panels at each width.
- The `window` parameter: values, fallback, and its place in the cache key.
- The session column and its hashing (LLD "Data").

**Decisions consumed from other tasks:**
- Base template, tokens, static assets, `lang`, responsive base and cost format (01).

**Blocked by:** 01 Trace page.

- [ ] **AC1** · With rows seeded by SQL, `/dash/` shows the headline figures for the window; `?window=7` and `?window=30` change them, and a missing or invalid value falls back to 30.
- [ ] **AC2** · Questions per day, topics and the most cited sources render as figures in the HTML, with charts as server-rendered SVG.
- [ ] **AC3** · The recent questions list shows only outcome `answered`, `abstained` or `cached` with `public_ok` true, no `removed_at` and not expired, each linking to its trace.
- [ ] **AC4** · The API writes the session HMAC with each trace (never the raw id, never shown); conversations count distinct values in the window, and rows without it count as questions only. The migration is additive and keeps the previous API image working.
- [ ] **AC5** · Human review: the panels this task builds match the prototype in their cells at 390, 820 and 1536 px with no sideways scroll at 360 px; screenshots in the task folder.
