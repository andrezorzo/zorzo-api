# Review nits left for later

Findings the F02-T36 reviews rated as nits, left out of the PR on purpose (AGENTS.md, "Review findings"). A later
cleanup task picks them up.

| File | Problem | Suggested fix | Status |
| --- | --- | --- | --- |
| `tests/dashboard/test_admin.py` | `test_only_the_admin_process_has_the_admin_middleware`'s membership loop over `ADMIN_MIDDLEWARE` is now covered by the exact lists of `test_the_session_middleware_runs_before_common_middleware`, so the admin's middleware is written in two constants (simplify). | Drop the loop and `ADMIN_MIDDLEWARE`, keeping that test's CSRF 403 check. | fixed in zorzo-api #298 (F05-T17) |
| `tests/dashboard/test_trace_page.py` | `ADMIN_COOKIES` repeats the three malformed cases once per name pair, doubling the public-process requests of the two tests that use it (simplify). | Build the cases from the two name pairs, or put both names in each case's header. | fixed in zorzo-api #298 (F05-T17) |
| `packages/core/src/rag_core/adapters/pgvector_store.py` | `active_corpus()` has no statement bound of its own: the lock on `corpus_versions` that stalled startup can also hold a request or an eval run until its outer deadline (simplify, altitude). | A statement or deadline bound in the adapter, like `argument_values`' deadline. | sent to F02-T32: a statement bound would fail a request on a slow read sooner. (F02-T27); accepted risk: residual-risk.md (F02-T32) |
| `apps/api/src/rag_api/main.py` | `_warm_suggestions` is unbounded, the pattern this task fixed for the tools: a hung embed call holds startup (simplify, altitude). | Bound it like `_warm_tools`, with its own constant. | moved to F05-T19 (F05-T17); fixed (F05-T19) |
| `apps/dashboard/pages/errors.py`, `tests/dashboard/test_trace_page.py` (`test_error_pages_set_no_cookie` docstring) | Both still say Django's `requires_csrf_token` replaces a malformed `csrftoken`; the CSRF cookie is now `zorzo_admin_csrf` (security-audit). | Say "a malformed CSRF cookie". | fixed in zorzo-api #298 (F05-T17) |
