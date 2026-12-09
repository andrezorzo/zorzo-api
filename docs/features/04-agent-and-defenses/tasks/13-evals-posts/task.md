# 13: Evals posts

**Status:** in progress

**What to build:** A visitor understands how the site is evaluated, from a short series of posts on the blog that the agent also answers from: the eval set and its datasets, the layers and metrics, the judge, gates and corpus activation, nightly and pre-release runs, how to read `/dash/evals`, and the model rounds. Claude drafts; André reviews (spec "Corpus posts on the blog").

**Decisions owned:**
- The posts of the series and their order.
- Whether the series absorbs or replaces the existing `site-evals` pair (spec "Notes", existing site documents; the owner's call).

**Decisions consumed from other tasks:**
- How a corpus document is marked as a post and as part of a series (09).
- The test that every corpus post fits `get_document` whole, `tests/ingest/test_corpus_posts.py` (10).
- When an eval case failed to measure, and how the evals and defenses pages show it: the count in `eval_runs.metrics.failed_to_measure`, and, only for a run that stores no such list, no mark for an attack with no ended layer (14). This task's PR merges after 14's.

**Blocked by:** 09 Corpus posts on the blog.

- [ ] **AC1** · The series (EN and PT) covers the eval set and datasets, layers and metrics, the judge, gates and activation, nightly and pre-release runs, the evals page and the model rounds, matching LLD "6.12 Eval run" when it is reviewed.
- [ ] **AC2** · André reviews it (`reviewed_by_owner: true`, the review recorded in this task folder); it holds no interview questions or prepared answers.
- [ ] **AC3** · Each post ingests, and a golden eval case per language asks about an eval topic and expects the post that explains it among its sources.
- [ ] **AC4** · The blog shows the series in order from the corpus files; the eval round posts of F02-T14 stay as they are.
