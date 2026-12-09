# 14: One failed-to-measure rule for the attack examples

**Status:** to do

**What to build:** A visitor reading `/dash/defenses` never sees "not stopped" on an attack the run couldn't
measure, and the evals page's failures list never gives a reason to a case that failed to measure. Today the
rule that a case failed to measure lives in three places that disagree:

- `/dash/defenses` `_mark` reads only `degraded` and `error` outcomes as not measured, so an unscored case, an
  earlier failed turn or an untraced case, stored with no layer, shows "not stopped" while `/dash/evals` leaves
  it out of the shares (F04-T07 review nit); judge failures are common, so this shows;
- `_judgment_missed` writes "question shown/hidden in public" without the filter `_judged` applies, so a
  degraded or unscored public-view case carries that reason (F02-T13 review nit);
- the guard-layer condition in `_ask`, `LAYER_BY_OUTCOME` and `_run_case` each restate the rule, and its
  `untraced` term is a no-op (F04-T07 review nits).

The eval runner decides once, on the finished score, whether a case failed to measure, and stores it in the
result's `scores` (JSON, no migration); the defenses page and `_judgment_missed` read that. This extends F04-T08's
rule (`degraded` and `error` only; owner's decision, 2026-12-09). Added after the breakdown, by F02-T18's triage.

**Decisions owned:**
- The failed-to-measure predicate and the key it is stored under in `scores`.
- How the defenses page reads a run stored before the key exists.

**Blocked by:** F02-T18 Triage of the review items that aren't nits.

- [ ] **AC1** · An attack case that is unscored, failed in an earlier turn or has no trace reads "not measured"
  on `/dash/defenses`, as a degraded or errored one does, and counts the same way on `/dash/evals`.
- [ ] **AC2** · A public-view case that failed to measure carries no "question shown/hidden in public" reason in
  the failures list.
- [ ] **AC3** · The rule is decided in one place in the runner; the guard-layer condition and the page read its
  result, with no `untraced` term left.
- [ ] **AC4** · `docs/lld.md` states the rule once, and the F02-T13 and F04-T07 review items are marked fixed with
  this task's id.
