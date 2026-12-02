# 09: Sources page

**Status:** in progress

**What to build:** A visitor opens `/dash/sources` and sees what the agent answers from: the documents of the active corpus version with title, kind, language and date, and the total. A document with a public source links to it; the FAQ and the career narrative link to their sections on the site.

**Decisions consumed from other tasks:**
- The FAQ and narrative anchors (02).
- Base template, tokens, `lang` and responsive base (01).

**Decisions owned:**
- The `source_url` of the FAQ and narrative documents: pointed at the site anchors, in a new corpus version (moved here by F02-T02's plan, owner's decision, 2026-12-01). Its eval run and activation ride the next full eval run, owned by F02-T13 (owner's decision, 2026-12-02).

**Blocked by:** 01 Trace page; 02 FAQ and career narrative on the site.

- [ ] **AC1** · The page lists the active version's documents with title, kind, language and date; a document removed in a new version disappears from it.
- [ ] **AC2** · A document with `source_url` links to it; the FAQ and the narrative link to their anchors on the site.
- [ ] **AC3** · Both languages and the fallback to English work as on the other pages.
- [ ] **AC4** · Human review: the page at 390, 820 and 1536 px has rows as cards below 720 px and no sideways scroll at 360 px; the manual script and screenshots are in the task folder.
