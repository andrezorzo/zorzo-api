# 11: Development workflow post

**Status:** in progress

**What to build:** A technical evaluator asks how the site was built and gets an answer from "How this was built: the development workflow", which the blog also shows. The post tells, from start to end, how the project is made: product brief, PRD, spec, tasks, the plan and its plan commit, implementation, the review loop, the merge tiers, and the skills used (what each does, how it works, how and when it is called). Claude drafts it from the project's `AGENTS.md` files and the skills' `SKILL.md` files; André reviews it. If it grows long, it may be split into a short series (spec "Corpus posts on the blog").

**Decisions owned:**
- The sections of the post (or the posts of the series) and which skills it describes.

**Decisions consumed from other tasks:**
- How a corpus document is marked as a post and rendered on the blog (09).
- The form of a file reference in post text (10).
- The test that holds every corpus post to `get_document`'s cap, `tests/ingest/test_corpus_posts.py` (10).

**Blocked by:** 09 Corpus posts on the blog.

- [ ] **AC1** · The post (EN and PT) covers each step from the product brief to the merged code, the review loop, the merge tiers and each skill it names (what it does, how it works, when it is called), matching the `AGENTS.md` rules on `main` when it is reviewed.
- [ ] **AC2** · André reviews it (`reviewed_by_owner: true`, the review recorded in this task folder); it holds no interview questions or prepared answers and nothing the public repositories don't already show.
- [ ] **AC3** · The post ingests, and a golden eval case per language asks how the site was built and expects the post among its sources.
- [ ] **AC4** · The blog shows the post (or the series, in order) from the corpus file.
