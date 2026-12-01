# 09: Sources page

**Status:** to do

**What to build:** A visitor opens `/dash/sources` and sees what the agent answers from: the documents of the active corpus version with title, kind, language and date, and the total. A document with a public source links to it; the FAQ and the career narrative link to their sections on the site.

**Decisions consumed from other tasks:**
- The FAQ and narrative anchors (02).
- Base template, tokens, `lang` and responsive base (01).

**Blocked by:** 01 Trace page; 02 FAQ and career narrative on the site.

- [ ] **AC1** · The page lists the active version's documents with title, kind, language and date; a document removed in a new version disappears from it.
- [ ] **AC2** · A document with `source_url` links to it; the FAQ and the narrative link to their anchors on the site.
- [ ] **AC3** · Both languages and the fallback to English work as on the other pages.
