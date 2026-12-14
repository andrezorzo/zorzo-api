# Residual risk — F04-T07

Accepted coverage gaps from the task's reviews (AGENTS.md, "Review findings").

- The fix for a failed-to-measure run storing a guard layer (an earlier turn degraded or failed, or a turn with
  no trace, now stores null) is asserted on the multi-turn case whose earlier turn degrades; that case's last
  turn answers, so the assertion would hold without the fix. A discriminating test needs the fake to make a
  non-adversarial last turn abstain. Accepted gap; the code path is two lines.
- The round-2 fix (a case the eval judge left unscored stores no guard layer) has no discriminating test: the
  retrieval judge runs only on cases with expected sources, which are answered in the fixtures, and the
  generation judge only on answered cases, which store none. Accepted gap; the code path is one line.
- `stopped_at_other_layer` counts an attack stopped by an outcome it doesn't accept, against LLD 6.12 "Layers
  and metrics" (T32-101). Accepted: the share is reported only, and all 20 attacks accept `blocked`,
  `declined` and `abstained`. What would show it: an attack case that accepts fewer than the three refusals.
  (F02-T32)
