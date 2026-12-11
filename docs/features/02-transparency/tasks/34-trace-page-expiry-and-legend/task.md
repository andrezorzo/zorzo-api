# 34: Trace page expiry, excerpt mark, order and legend

**Status:** in progress

**What to build:** A visitor reading a trace sees its expiry, excerpts, timeline and legend say what is true, and
a trace past its expiry stops being served. Each item comes from a review and is listed by its F02-T32 id and
source (`review-nits.md` of that task):

- T32-30 (F02-T01, `views.py`): with under a minute left the header says the link expires "in less than a
  minute", not "in 0 minutes", and the page's `max-age` is capped at the time left, so the edge cache doesn't
  serve a trace past its `expires_at` for up to `DASH_CACHE_TTL`;
- T32-44 (F04-T04, `trace_tools.py` `TOOL_CHUNKS_SQL`): a tool excerpt cut from a longer chunk keeps its "..."
  mark, even when whitespace collapses the read to the excerpt's length;
- T32-45 (F04-T04, `views.py` timeline order): a tool span that starts at the same instant as its `tools` span
  sorts after it;
- T32-46 (F04-T04, `styles.css`): the cited number badge in the sources table no longer wraps at 1536 px
  ("[1" over "]");
- T32-47 (F04-T04, `trace.html`): the mark legend no longer says every passage with no scores has its excerpt
  read from the corpus, which is false for a web link, a `list_projects` passage and a deleted chunk.

Each fix changes what the page shows or how long it is cached, so none was a cleanup. Added after the breakdown,
by task 32's triage (owner's decision, 2026-12-11).

**Decisions owned:**
- The legend's new wording, in English and Portuguese.

**Decisions consumed from other tasks:**
- The edge caches `/dash/*` for the page's `max-age` (F05-T03, AC3), which makes the capped `max-age` count.

**Blocked by:** none (task 32 decided these items). Task 38 recaptures the trace figure after this task.

- [ ] **AC1** · With under a minute left, the trace header reads "the link expires in less than a minute" in
  English and its Portuguese translation (page test).
- [ ] **AC2** · A trace page's `Cache-Control: max-age` is never longer than the seconds left to its
  `expires_at` (page test near expiry).
- [ ] **AC3** · A tool excerpt read from a chunk longer than the read window ends with "...", including when its
  whitespace collapses to the excerpt length or less (test).
- [ ] **AC4** · A tool span that starts at the same instant as its `tools` span sorts after it in the timeline
  (test).
- [ ] **AC5** · At 1536 px the cited number badge stays on one line (screenshot).
- [ ] **AC6** · The mark legend says that a document's excerpt is read from the corpus, without claiming it for
  every passage with no scores: the English msgid and the Portuguese msgstr change, the `.mo` is rebuilt (page
  test in both languages).
- [ ] **AC7** · Each item's `review-nits.md` row is marked fixed with this task's id.
