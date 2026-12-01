# 02: FAQ and career narrative on the site

**Status:** in progress

**What to build:** A visitor reads André's FAQ and career narrative in full on the site, below the brain, in the language they chose, with JavaScript off. The sections are generated from the corpus Markdown, the same files the agent answers from, by a tool in `zorzo-site`'s `tools/` run by hand; the generated HTML is committed between markers in `index.html`, so the site keeps its no-build rule. A check mode reports when the committed sections are stale.

**Decisions owned:**
- The anchors of the FAQ and the narrative sections on the site.
- The Markdown library (or none) and where the check mode runs.

**Blocked by:** None (can start immediately).

- [ ] **AC1** · Given fixture Markdown files, the tool writes the expected `en` / `pt` sections between the markers; it refuses a file with `reviewed_by_owner` false, escapes HTML in the text, keeps only headings, paragraphs, lists, emphasis, tables and links, and drops links to hosts outside the domain's link hosts.
- [ ] **AC2** · The check mode fails when the committed sections differ from the corpus files and passes when they match; where it runs is recorded in the plan.
- [ ] **AC3** · A Playwright test shows the FAQ and narrative text with JavaScript off, and only the selected language's text when the language is set (seam 5).
- [ ] **AC4** · The site's committed sections are generated from the real corpus and the check passes.
