# Review nits for F02-T33

- `apps/dashboard/pages/templates/pages/eval_live.html`: the guard `{% if result.verdict %}` has no test for the
  live table's missing-verdict case. Suggested fix: a page test with a nightly metric stored with a target and no
  boolean `passed`.
  **Status (F05-T17):** fixed in zorzo-api #298
