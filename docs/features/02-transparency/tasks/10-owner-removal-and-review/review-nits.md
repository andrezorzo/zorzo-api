# Review nits left for later

Findings the F02-T10 reviews rated as nits, left out of the PR on purpose: none of them opens a write path or
changes what a visitor sees. A later cleanup task picks them up.

| File | Problem | Suggested fix | Status |
| --- | --- | --- | --- |
| `apps/dashboard/data/admin.py` | The traces list loads each trace's whole `payload` (events, cut) only to show `payload.question`; a payload that is valid JSON but not an object makes `.get` raise and the list answer 500. | In `PublicTraceAdmin.get_queryset`, annotate `KeyTextTransform("question", "payload")` and `defer("payload")`, and show the annotation. | open |
| `infra/compose.yaml` | The comment repeats the `createsuperuser` command that `apps/dashboard/AGENTS.md` owns, and names another service (`dashboard-admin` vs `dashboard`). | Keep only the pointer to `apps/dashboard/AGENTS.md`. | open |
| `apps/dashboard/rag_dashboard/settings.py` | The admin's `sessionid` and `csrftoken` keep Django's default names on `localhost`, so other local services on other ports receive them, and another local Django app can overwrite them. | Admin-specific `SESSION_COOKIE_NAME`/`CSRF_COOKIE_NAME` in the admin process; document a dedicated loopback host for the tunnel. | open |
| `tests/dashboard/test_admin.py` | PEP 8 house rule: bare `timedelta(days=1)`, `timedelta(minutes=1)` and the latency `1000` in `seed_trace`. | Module constants after the imports. | open |
| `tests/dashboard/test_admin.py`, `test_activity_page.py`, `test_retention.py` | Three hand-written `INSERT INTO public_traces` seeders with the same payload shape (simplify). | One shared seeder in `tests/dashboard/conftest.py`. | open |
| `tests/dashboard/test_admin.py`, `test_retention.py`, `test_snapshots.py` | Three copies of the `manage.py` subprocess runner (simplify); F02-T08 adds `run_dashboard` in `tests/dashboard/conftest.py`. | Use one runner after both tasks merge. | open |
| `apps/dashboard/templates/admin/base_site.html` | The `userlinks` override copies Django's markup to hide the (refused) password-change link, so it can drift on a Django upgrade (simplify). | Re-check on each Django upgrade, or accept the dead link (it answers 403). | open |
| `apps/dashboard/rag_dashboard/settings.py` | In the admin process `SessionMiddleware` now runs after `CommonMiddleware`, against Django's documented order: an APPEND_SLASH redirect built in `CommonMiddleware.process_response` drops the session's `Set-Cookie`/`Vary: Cookie`. | Insert the session middleware before `CommonMiddleware` in the admin branch. | open |
| `tests/dashboard/test_trace_page.py` | `test_error_pages_set_no_cookie` covers 404 and 500 only; nothing proves the 400 (bad Host) and 403 handlers set no cookie. | A bad-Host request and a raising-PermissionDenied route, each with the admin cookies. | open |
| `apps/dashboard/pages/errors.py` | The plain-text 400/403/404/500 carry no `Cache-Control`, so an edge that caches by default could store a passing 500. | `Cache-Control: no-store` in `_plain`. | open |
| `tests/dashboard/test_trace_page.py` | The flood test hard-codes `TOO_MANY_FIELDS = 1001` and checks only the status; a raised `DATA_UPLOAD_MAX_NUMBER_FIELDS` would make it test nothing. | `settings.DATA_UPLOAD_MAX_NUMBER_FIELDS + 1` and assert the body. | open |
| `tests/api/test_trace.py` | Pre-existing: the `client` fixture's teardown resets only `budget_daily`, so the degraded case leaves a `budget_exhausted` row in `alert_states` for later tests on the shared database (what broke the admin's seeding; the admin fixture now empties its tables first). | Reset `"budget_daily", "alert_states"` there, as `test_cache.py` and `test_degraded.py` do. | open |
| plan deviation | Django's outcome filter links use `?outcome=`, not the contract's `outcome__exact` (both work); a refused `delete_selected` answers 302/200 (Django ignores an unknown action), not 403 — the test asserts nothing changes. | None; recorded. | recorded |
