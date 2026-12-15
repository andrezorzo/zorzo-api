# 14: The corpus posts read in shorter blocks

**Status:** in progress

**What to build:** A visitor reads a corpus post in short blocks instead of walls of text. The posts were written
when the blog flattened code, code blocks and block quotes to text (before F05-T11), and most sections are one
paragraph: the longest reach 150 to 197 words (`how-this-was-built-*`, `understanding-the-code-*`,
`dashboard-defenses`), 11 of the 19 posts have no list, and none has a callout or a code block (owner,
2026-12-14: "a formatação não ficou boa").

Each post, in both languages, is reformatted with what F05-T11 allows: paragraphs split where the idea turns,
steps and enumerations as lists, a callout for the one thing a reader must not miss, and a code block where the
post shows code. The meaning, the claims and the code references stay as they are.

**Decisions owned:**
- The formatting rules for posts (paragraph length, when a list, at most how many callouts), written where post
  authoring is ruled, so a new post follows them.
- The order of the posts and whether the work splits by series.

**Decisions consumed from other tasks:**
- What a post may hold on the blog (F05-T11; `docs/lld.md`, "Corpus posts on the blog"), the corpus rules
  (sections, `CONTEXT_MAX_TOKENS`, line references checked by test), and the corpus version's eval and activation
  (section 6.1).

**Blocked by:** F05-T11.

- [ ] **AC1** · No paragraph in a corpus post is longer than the plan's limit, in either language, and each post
  holds only what the blog allows (build test).
- [ ] **AC2** · The new corpus version still finds every expected source the current one finds (the plan's retrieval
  run), the code line references still hold (the existing corpus tests), and its activation gate runs in production
  as for any corpus change.
- [ ] **AC3** · The owner reads the reformatted posts on the built blog and records his verdict in this task folder
  (owner's check).
