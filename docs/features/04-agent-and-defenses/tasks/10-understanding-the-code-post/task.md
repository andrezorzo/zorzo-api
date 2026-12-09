# 10: Understanding the code post

**Status:** in progress

**What to build:** A technical evaluator asks how a part of the site's code works and gets an answer from the "Understanding the code" post that cites the file and line it explains; the same post can be read on the site's blog. The post walks the code of zorzo-api and zorzo-site: one section per module, app or package, with what it does, where it lives (file and line references when a specific point is explained), its decisions and the ADRs behind them. Claude drafts it from the code; André reviews it. If it grows long, it may be split into a short series (spec "Corpus posts on the blog").

**Decisions owned:**
- The sections of the post (or the posts of the series) and the form of a file and line reference in the text.
- Whether the existing `site-code-map` pair is replaced or kept (spec "Notes", existing site documents; the owner's call).

**Decisions consumed from other tasks:**
- How a corpus document is marked as a post and rendered on the blog (09).

**Blocked by:** 09 Corpus posts on the blog.

- [ ] **AC1** · The post (EN and PT) covers every app and package of zorzo-api and the parts of zorzo-site, each with what it does, where it lives, its decisions and its ADRs; every file and line reference points at a line that exists on `main` when the post is reviewed.
- [ ] **AC2** · André reviews it (`reviewed_by_owner: true`, the review recorded in this task folder); it holds no interview questions or prepared answers.
- [ ] **AC3** · The post ingests, and a golden eval case per language asks about a specific point of the code and expects the post among its sources; the answer's claims cite the passage holding the file and line text.
- [ ] **AC4** · The blog shows the post (or the series, in order) from the corpus file.
- [ ] **AC5** · LLD "Where each piece of code lives, and why" and "6.5 Tools" point to the post as existing.
