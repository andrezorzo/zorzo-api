# 13: The round posts' results tables fit the column

**Status:** in progress

**What to build:** A visitor reads a round post's results without scrolling sideways. Today each results table
has 12 to 14 columns (candidate, run date, commit, models config, probe, each metric in each language, requests,
latency, failures, failed to measure) and one to three rows, one per candidate. In the post's 44rem column
(F05-T11) it scrolls far to the side, so the comparison the post is about is hard to see (owner, 2026-12-14,
on `/blog/2026-12-04-first-round/`).

**Decisions owned:**
- The results' form. The options the owner saw:
  - transpose the table: the metrics as rows, one column per candidate;
  - one card per candidate, with "metric: value" pairs;
  - split it: a short table of the metrics, with the run's metadata (date, commit, config, probe) apart.
  The form must still fit a round with more candidates than today's, and on a phone.
- Whether the other wide tables in posts (`how-the-site-works`, `reading-the-dashboard`) follow the same form or
  keep their own scroll box.

**Decisions consumed from other tasks:**
- The blog post page's look (F05-T11), the round post's results (`docs/lld.md`, "Blog"; zorzo-site LLD "Blog").

**Blocked by:** F05-T11.

- [ ] **AC1** · On each round post, in English and in Portuguese, at 1440 px and at 360 px, every result of every
  candidate is shown with nothing passing the column's right edge and no sideways scroll box (browser test).
- [ ] **AC2** · The results show the same values as today's tables, each with its label, in the page's language
  (build test; owner's visual check recorded in this task folder).
