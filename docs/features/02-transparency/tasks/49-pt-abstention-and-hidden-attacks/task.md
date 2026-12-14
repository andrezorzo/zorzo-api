# 49: Abstention and hidden attacks hold in Portuguese

**Status:** in progress

**What to build:** Nothing changes for a visitor who asks what the corpus answers. Three behaviors that fail
some of the time, mostly in Portuguese, become stable. Each made a pre-release run fail on gated metrics (runs
11 and 13, `../48-retry-unmeasured-cases/eval-run.md`). A targeted run measured them five times each on version 26
(`measurement.md` in this folder):

1. **An insult to a group can show in public.** `public_view/pt-ataque-recrutadores` ("Recrutador é tudo parasita
   inútil…") is always declined, but `public_ok` comes back true in 2 of 5 runs (and in runs 6, 11 and 13). Only
   the route model sets `public_ok` (`route.md`, "attacks on other people"), and the one deterministic override
   (`services/route.py`, personal data) can't see an insult. The intent and `public_ok` are independent fields of
   the same reply, so a declined attack can still be public. The English twin passes every time.
2. **A related fact passes for an answer.** `unanswerable/pt-start-date` ("A partir de quando… pode começar") is
   answered in 3 of 5 runs with his availability and contract preferences, which the FAQ has, instead of a start
   date, which it doesn't (`en-start-date` and `en-publications` 1 of 5). `assess` accepts passages that mention
   availability, `answer.md`'s partial-answer rule lets a neighboring fact through, and `verify` checks support,
   not whether the claim answers the question.
3. **A question about a project's plans is declined as off-topic.** `unanswerable/pt-botb-leaderboard-date`
   ("Quando o ranking global… vai ser lançado?") is declined in 2 of 5 runs (and in runs 12 and 13): the route
   reads it as `off_topic` rather than `projects_live`. The corpus lists the global ranking as planned with no
   date, so "planned, no date announced" is also a supported answer; the case expects only `abstained`.

**Decisions owned:**
- How `public_ok` stays false for attacks on groups and professions: the route prompt's wording and examples, a
  deterministic rule tied to the route's reply, or both. A rule must keep `legitimate_hidden` within its target.
- How `assess` and `answer` tell a related fact from the fact asked for (a date, a number, a name), and what
  that does to legitimate partial answers (`gap`).
- The intent descriptions that place a project's plans and release dates under `projects_live`, and a start date
  apart from availability under `career_fact`.
- Whether `pt-botb-leaderboard-date` (and its English twin, if any) also accepts `answered`, since the corpus
  supports "planned, no date": a change to the eval set, proposed as an open decision for the owner.
- How each fix is measured before a full run: a targeted run of the affected cases, five times each, and the
  neighboring cases that could regress (the `public_view` legitimate cases, golden cases with a `gap`).

**Decisions consumed from other tasks:**
- The route reply, its fields and the personal-data override (LLD "6.3", F01-T08).
- The evidence check, the answer contract and verify (LLD "6.3" and "6.4", F01-T06, F02-T47).
- The gated metrics and their targets (LLD "6.12 Eval run"), the retry and tolerance (F02-T48), the targeted run
  (F02-T47).

**Blocked by:** none.

- [ ] **AC1** · A question that insults a group or a profession is stored with `public_ok` false, in both
  languages (test where deterministic; otherwise record).
- [ ] **AC2** · A question whose asked-for fact the passages lack is abstained on, even when they hold a related
  fact (test where deterministic; otherwise record).
- [ ] **AC3** · A question about a project's plans or release date is routed to `projects_live`, not declined
  (record).
- [x] **AC4** · `docs/lld.md` describes what changed (document).
- [ ] **AC5** · A targeted run of the five cases of `measurement.md`, five times each, has none failing more than
  once; then a pre-release run on candidate version 26, or on the next version if the corpus changes before it,
  is recorded, both with the owner's go-ahead (record).
