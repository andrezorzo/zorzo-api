# 38: Recapture the dashboard posts' figures

**Status:** in progress

**What to build:** A visitor reading the "Reading the dashboard" posts sees figures that are legible on a phone
and show what the post says: real intents, consistent shares, the chain the status panel describes. Each item
comes from a review and is listed by its F02-T32 id and source (F04-T12's `review-nits.md`):

- T32-67 (`dashboard-trace-and-sources/trace.png`): the trace figure is recaptured narrower (1224 px) or in two
  crops, since at 1568 px its text renders about 6 px tall at 360 px;
- T32-68 (`dashboard-overview-activity/overview-activity.png`): the activity figure is recaptured with several
  seeded traces that have model calls, so Fallback no longer shows 100 % beside Success 84.3 %;
- T32-69 (`dashboard-overview-status/overview-status.png`): the status figure is recaptured with a models file
  whose last entry is paid and with an uptime snapshot, so it matches its alt text;
- T32-70 (`dashboard-trace-and-sources/trace.png`): the trace figure is recaptured with an intent from
  `intents.yaml` and without the off-hits `#99` citation.

The figures live in zorzo-site (`src/content/figures/`); the scene they are captured from is seeded in zorzo-api's
dashboard. Added after the breakdown, by task 32's triage (owner's decision, 2026-12-11).

**Decisions owned:**
- The trace figure's form: one capture at 1224 px or two crops.
- The seeded scene: the traces, their intents and model calls, the models file and the uptime snapshot.

**Decisions consumed from other tasks:**
- The trace page as task 34 leaves it, and the charts as task 35 leaves them.

**Blocked by:** 34 Trace page expiry, excerpt mark, order and legend. 35 Dashboard charts: 3D steps, taps and
activity hit areas.

- [ ] **AC1** · The trace figure is at most 1224 px wide, or two crops, and its text reads at 360 px
  (image width; screenshot of the post at 360 px).
- [ ] **AC2** · The trace figure shows an intent `intents.yaml` produces, and no citation the post doesn't
  explain.
- [ ] **AC3** · The activity figure's shares agree with each other: several traces have model calls, and the
  fallback share is not 100 % beside a lower success share.
- [ ] **AC4** · The status figure shows a chain whose last entry is paid and an uptime figure, and its English
  and Portuguese alt texts describe what it shows.
- [ ] **AC5** · The figures files' alt texts match the new captures, the site build passes, and each item's
  `review-nits.md` row is marked fixed with this task's id.
