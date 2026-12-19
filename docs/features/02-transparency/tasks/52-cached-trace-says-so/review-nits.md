# Review nits: F02-T52

Findings from the review loop that were not applied. None of them changes behavior.

## simplify (2026-12-19)

- `pages/views.py` (`_reused_trace`, `_find`) and `activity.py` (`allowed`): the "publicly visible trace"
  filter is repeated three times. A `PublicTrace.objects.visible()` queryset could share it.
- `insert_entry(trace_id: str | None)`: wider than production needs, because only the test helper passes
  `None`.
- Tests, `REUSED_TEXT`: it repeats the catalog strings.
- `trace.html`, `has_marks`: it uses `not reused`, and the `reused` flag is tested in about 6 places. The
  legend and the heading could be chosen once in the view context.
- Altitude: a cached trace's sources are rebuilt at render time from the claims, instead of being stored in
  the payload in the same shape as `hits`. The plan fixed the payload, so this is a possible follow-up.
- Altitude: the trace-store adapter imports the answer-cache adapter for the co-written entry. The single
  transaction is plan-fixed.
- Security review: `reused_passages` reads `claim["sources"]` by index, so a stored claim without the key would
  fail the page. `sources` is required on the core's `Claim`, and the same page already reads it this way in
  `views.py` (`_claim_refs`, `_numbered_claims`); a `.get` belongs to all three at once, if ever.
