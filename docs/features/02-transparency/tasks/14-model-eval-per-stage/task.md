# 14: Model eval per stage

**Status:** in progress

**What to build:** A local eval run compares the free model candidates of each stage of the model gateway (route, which also serves assess and reformulate; answer; judge; rerank) on the datasets that exercise that stage, one candidate at a time, and measures what the stage is for (the right intent and refusal in route, faithful and cited answers in answer, correct verdicts in judge), plus latency and failures. The production chain order follows the result. The result is published on the site as a static, dated post in English and Portuguese, with the table per stage, the chosen order and why; each later round (a new provider such as Groq, a new free model) is a new post, and older posts stay as history. Until this task, the chain order comes from the probes of the free-chain bugfix (zorzo-api #86). Owner's decision, 2026-12-02.

**Decisions owned:**
- Which datasets and metrics decide each stage, and how a candidate is pinned to one stage while the others stay fixed.
- Where the posts live on the site (a new section with one page per round, its name decided in the plan) and the results file the eval writes for them.
- Who writes a post: Claude drafts it from the numbers, André reviews it, as with the corpus (owner's decision, 2026-12-02).

**Decisions consumed from other tasks:**
- The production providers and the probe rule (ADR 0017; the free-chain bugfix).
- The full eval run and its record (13).

**Blocked by:** 13 Full eval run with the trace checks.

- [ ] **AC1** · Every free candidate of each stage that passed the probe rule (ADR 0017) is measured on that stage's datasets in both languages; the numbers, the request count and the run date are recorded in the task folder.
- [ ] **AC2** · `config/models.yaml` orders each stage's free entries by the result, and the reason for each order is recorded; a candidate that loses keeps its place only if it adds a provider the chain needs.
- [ ] **AC3** · The site has the first post, in English and Portuguese, generated from the results file and reviewed by André, linked from the site; a second round adds a new post without changing the first.
- [ ] **AC4** · Human review: the post at 390, 820 and 1536 px, with no sideways scroll at 360 px; the screenshots are in the task folder.
- [ ] **AC5** · A full eval run with the new order is recorded in the task folder; version 2 is activated only if it passes, and the causes the order can't fix go to a new task (owner's decision, 2026-12-03).
