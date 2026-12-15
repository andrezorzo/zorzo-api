# Review nits: F05-T14

Nits from the reviews of this task, left for a later cleanup task (AGENTS.md, "Review findings").

| File | Problem | Suggested fix |
| --- | --- | --- |
| `tests/ingest/test_corpus_posts.py`, `formatting_findings` | Some rules are data (the allowed and refused token sets) and others are branches of an `if`/`elif` chain, so adding a rule touches several places. | One table of (predicate, message) rules that the walk applies, lined up one to one with the `BROKEN` snippets. |
| `tests/ingest/test_corpus_posts.py`, `_top_blocks` | It is a second walk over the token stream, with its own item counter that is read back when the list closes. | Share one top-level block walk with `formatting_findings`, or count a list's items from the tokens between its open and close. |
| `tests/ingest/test_corpus_posts.py`, `BROKEN` | Each snippet's expected file line is a literal worked out by hand from the `# A heading` template and `SNIPPET_FIRST_LINE`. | Store the offending line's offset within the snippet and derive the expected line. |
| `tests/ingest/test_corpus_posts.py`, `_body_first_line` | It derives the body's first line from string lengths, which holds only while `parse` returns the body as the exact text after the front matter. | Have `rag_core.ingest.frontmatter.parse` (or a sibling) return the body's offset. |
| `tests/ingest/test_corpus_posts.py`, footnote and task list rules | They are text patterns because markdown-it's core doesn't parse those GFM extensions (plan, "Gap, accepted"). | Enable `mdit-py-plugins`' footnote and task list plugins, if the dependency is wanted, and refuse their tokens like the other constructs. |
| `domains/zorzo/src/domain_zorzo/corpus/dashboard-*.md` (both languages) | A few lines this task didn't touch are over 120 characters (list items and table rows from earlier tasks). | Rewrap the paragraph lines at 120 in a later corpus edit; table rows stay as they are. |
