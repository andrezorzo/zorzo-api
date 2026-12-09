# 12: Dashboard posts

**Status:** in progress

**What to build:** A visitor learns to read the public dashboard: what `/dash/` (the overview), the evals page, the defenses page, the sources page and the trace page each show, how to read them and where their numbers come from. It may be one post or a short series of short posts, read on the blog and answered from by the agent, with images of the pages where they help. Claude drafts; André reviews (spec "Corpus posts on the blog").

**Decisions owned:**
- One post or a series, and its parts.

**Decisions consumed from other tasks:**
- How a corpus document is marked as a post, as part of a series, and with images on its page (09).
- The test that holds every corpus post to `get_document`'s cap, and the form of a file and line reference (10).
- `/dash/evals` explained in the evals series' part 6; this series gives it one paragraph and links there (13).
- The failed-to-measure rule of the attack examples: `/dash/defenses` reads `eval_runs.metrics.failed_to_measure`, and in a run that stores no list an attack with no ended layer gets no mark; part 5 is reviewed after 14's plan commit (14).

**Blocked by:** 09 Corpus posts on the blog.

- [ ] **AC1** · The post or series (EN and PT) covers each public dashboard page: what it shows, how to read it and where its numbers come from, matching LLD "Dashboard pages" when it is reviewed.
- [ ] **AC2** · André reviews it (`reviewed_by_owner: true`, the review recorded in this task folder); it holds no interview questions or prepared answers.
- [ ] **AC3** · Each post ingests, and a golden eval case per language asks how to read a dashboard page and expects the post that explains it among its sources.
- [ ] **AC4** · The blog shows the post or the series in order, with its images, from the corpus files.
