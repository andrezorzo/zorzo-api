# 53: The dashboard posts show the estimated cost

**Status:** in progress

**What to build:** A visitor reading the "Reading the dashboard" posts learns what the estimated cost beside each
real cost means, and sees it in the figures. Task 51 adds the estimate at the paid price to the trace page (its
header and each model row) and to the overview's budget (the estimated cost per answer and the daily spending's
outlined columns), and after it these posts describe only the real cost:

- `dashboard-overview-status` (`en`, `pt`), sections "Today's budget", "Daily spending" and "Average cost per
  answer": what the estimate is, the price it uses (the paid model's, now), that it is never spending and never
  feeds the gauge or the cutoff, and why it is "—" when the models file has no paid price for every stage
  (`docs/lld.md` section 8, "Estimated cost");
- `dashboard-trace-and-sources` (`en`, `pt`), the header's costs and the timeline's rows: the "Estimated cost"
  fact, the "est." figure of each model row and the line under the timeline;
- their figures (`overview-status.png`, the trace figures of F02-T38), recaptured with the estimate shown.

The posts are corpus text the owner reviews (`reviewed_by_owner`), so a new corpus version and its eval run come
with them; the figures live in zorzo-site (`src/content/figures/`), captured from the scene
`tools/browser-check/seed.py` seeds. Added after the breakdown, by task 51's plan (owner's decision, 2026-12-19).

**Decisions owned:**
- The posts' wording in both languages, and whether "Reading the dashboard"'s overview post mentions the estimate.
- The figures' scene: the models file it is seeded with (one with a paid price for every stage, so the estimate
  shows).

**Decisions consumed from other tasks:**
- The estimate's rule and where it shows (`docs/lld.md` section 8 "Dashboard pages", "Estimated cost"; task 51).
- The figures' capture as task 38 left it.

**Blocked by:** 51 The dashboard shows what the answers would cost at the paid price.

- [ ] **AC1** · `dashboard-overview-status` and `dashboard-trace-and-sources`, in English and Portuguese, explain
  the estimated cost as the pages show it, and the owner approves their text (`reviewed_by_owner`).
- [ ] **AC2** · Their figures show the estimate beside the real cost, and the figures files' alt texts in both
  languages describe it (image; site build).
- [ ] **AC3** · The corpus change passes the local retrieval check (`golden` and `facts`, retrieval layer, the base
  and the branch's corpus as local candidates never activated): every case that found its expected sources on the
  base still finds them, and no language's MRR drops by more than 0.05 unless the owner accepts it; `eval-run.md`
  records it and says that the gated pre-release run and the activation are the first production ingest's
  (`docs/lld.md` "6.1 Corpus version") (reworded by the plan, D1; owner's decision, 2026-12-19).
