# Plan for F02-T10: Owner removal and review

Task: [task.md](task.md) · Spec: [spec.md](../../spec.md) · PRD: [prd.md](../../prd.md)

The owner's Django admin under `/dash/admin/`: Django's auth with one staff account, every table listed
read-only, the traces list with the hidden questions for review, and the "remove from public view" action,
the only write the admin makes. Plus the `trace_removals.removed_by` column. The 410 page (F02-T01) and the
recent questions filter (F02-T06) already read `removed_at`; this task only sets it.

## Criteria

### AC1

**Mark:** HTTP test

**Scenario:** Given a staff account made by the real `createsuperuser` command (non-interactive, with its
password in the test's environment) and two public traces seeded by SQL, one already removed, when the owner
logs in through the admin's login form and runs "remove from public view" on both from the traces list,
then the first trace has `removed_at` set and exactly one new `trace_removals` row naming it, with
`removed_by` the account's user name and `removed_at` equal to the trace's (one transaction's `now()`); the
already removed trace keeps its `removed_at` and gets no second row; the list page says one trace was
removed and one was already removed.

**Planned test:** HTTP, `tests/dashboard/test_admin.py`, "the removal action sets removed_at and records who,
when and which trace" and "a trace already removed keeps its first removal".

### AC2

**Mark:** HTTP test

**Scenario:** Given a public `answered` trace seeded by SQL that shows in the recent questions list of
`/dash/` and opens on `/dash/t/<id>` with 200, when the owner removes it through the admin action, then
`/dash/t/<id>` answers 410 with "This trace was removed" and `/dash/` no longer holds its question.

**Planned test:** HTTP, `tests/dashboard/test_admin.py`, "a removed trace answers 410 and leaves the recent
questions".

### AC3

**Mark:** HTTP test

**Scenario:** Given the logged-in staff account (a superuser, so Django's own permission checks would pass)
and one seeded row in every table of the `data` app, when the owner opens each table's list and a row's
page, then each answers 200 and shows no save, add or delete control; when the owner requests each table's
add page, posts to a row's change page, posts to its delete page, posts the `delete_selected` action, or
opens the admin's password change and the user and group admins, then each is refused (403, or 404 for the
pages the admin doesn't have) and every table's rows are unchanged (row count and content); the traces list
offers exactly one action, "remove from public view". Given no login, when the action is posted, then the
admin redirects to its login page and no row changes. Given seeded traces with `public_ok` false and true,
when the traces list is filtered on `public_ok` false, then it shows each hidden trace's question and none of
the public ones. Given the public pages (`/dash/`, `/dash/t/<id>`, `/dash/sources`) rendered with the admin's
middleware installed, then none sets a cookie or sends `Vary: Cookie`, so the edge cache is unchanged.

**Planned test:** HTTP, `tests/dashboard/test_admin.py`, "every table is listed read-only", "no other admin
write is allowed", "the admin needs a login" and "the hidden questions are listed for review";
`tests/dashboard/test_trace_page.py`, "pages send the cache and security headers", extended with no cookie and
no `Vary: Cookie`.

### AC4

**Mark:** integration test and document

**Scenario:** Given the migrated schema, when a `trace_removals` row is inserted with the column list before
this task (`trace_id` only), then it succeeds with `removed_by` null, and `trace_removals` has the columns of
the contract below. The reviewer opens `docs/lld.md` and finds, in "4. Data", the `trace_removals` row with
`removed_by` and the note on Django's own tables, and in "8. Client", "Dashboard pages", the `/dash/admin`
row with the traces list, the hidden-questions filter and the action.

**Planned test:** integration, `tests/schema/test_migrations.py`, "a removal written without who still
inserts", and `EXPECTED_COLUMNS["trace_removals"]` with `removed_by`.

### AC5

**Mark:** HTTP test

**Scenario:** Given the dashboard with its public settings (`DASH_ADMIN` unset), when a visitor requests
`/dash/admin/`, `/dash/admin/login/` and `/dash/admin/data/publictrace/`, then each answers 404 and none
shows the admin's login form; given the admin process (`DASH_ADMIN=on`), `/dash/admin/login/` answers 200 with
it.

**Planned test:** HTTP, `tests/dashboard/test_admin.py`, "the public dashboard has no admin".

## Contract

### GET, POST /dash/admin/ · new

Django's admin, served only by the admin process (`DASH_ADMIN=on`). Its routes are Django's
own; the contract is what this task allows on them.

| Item | What it is |
| --- | --- |
| Authentication | Django session, from the admin's login form (`/dash/admin/login/`, user name and password, CSRF token); only an active staff user gets in |
| Path and query parameters | Django's: `/dash/admin/data/<model>/` (list, with `public_ok__exact`, `outcome__exact` and the removed filter on traces), `/dash/admin/data/<model>/<id>/change/` (read-only page) |
| Request body | Only the login form, the logout form and, on the traces list, the action form: `action=remove_from_public_view`, `_selected_action=<trace id>` repeated, `csrfmiddlewaretoken` |
| Incoming headers | `Cookie` (session, CSRF), `Origin` / `Referer` (CSRF) |
| Success response | `200 text/html`: index, lists and read-only row pages; `302` back to the traces list after the action, with the result as an admin message |
| Response headers | `Cache-Control: max-age=0, no-cache, no-store, must-revalidate, private` (Django's `never_cache`); `Set-Cookie: sessionid` (HttpOnly) at login, `csrftoken`; the dashboard's CSP, `X-Frame-Options: DENY`, `nosniff`, `Referrer-Policy: same-origin` |
| Errors | `302` to the login page without a session; `403` on every add page, change post, delete page and on the password change; `404` on the user and group admins and on any path the admin doesn't have; an unknown action name is ignored by Django ("no action selected"), changing nothing; `403` on a post without a valid CSRF token |

### GET /dash/admin/ on the public process · new

`404`, Django's not-found page: the public process has no admin route.

### trace_removals · data · changed

- New column `removed_by`: `text`, null, no default. The admin user's name (`get_username()`) of who ran the
  action; null on rows written before the migration. Not a foreign key to `auth_user`.
- `removed_at` keeps its `now()` default; the action leaves it to the default, in the same transaction as the
  trace's `removed_at = now()`, so both are equal. `reason` stays as it is, not filled by the admin.
- No new key, unique, foreign key, index or `CHECK`; the `trace_id` foreign key and its `CASCADE` rule
  (migration `0002`) are untouched.
- Migration: the next free number at implementation (F02-T07 may add one in parallel),
  `<NNNN>_trace_removal_removed_by`, one `AddField` (`ALTER TABLE trace_removals ADD COLUMN removed_by text
  NULL`), additive, no table rewrite, no hand-written SQL.

### Django's admin, auth, contenttypes and sessions tables · data · new

Created by Django's own migrations for those apps, run by the same `migrate`: `auth_user`, `auth_group`,
`auth_permission` and their join tables, `django_content_type`, `django_session`, `django_admin_log`. Their
shape is Django's; nothing in this repository changes it. Nothing outside the admin process writes them, and
the API's reflection only gains their names. The previous dashboard and API images ignore them.

No stream event and no other route or table changes.

## Contract verification

- Login with the staff account, the action's `302` and its rows: AC1.
- The action on an already removed trace: AC1.
- The trace's 410 and its absence from `/dash/` after the action: AC2.
- `403` on add, change post, delete and password change; `404` on the user and group admins; `delete_selected`
  refused; rows unchanged: AC3.
- `302` to the login without a session, and no change: AC3.
- The hidden questions listed through the `public_ok` filter: AC3.
- No cookie or `Vary: Cookie` on the public pages: AC3.
- `trace_removals.removed_by` nullable with no default, so an insert without it works: AC4.
- `GET /dash/admin/` answering 404 on the public process: AC5.
- The `never_cache` header and the CSRF refusal are Django's own behavior on every admin view
  (`AdminSite.admin_view` in the installed 5.2.19 source): checked once in AC3's test on the traces list, not
  per page.
- The Caddy rule that refuses `/dash/admin` from the edge path is production infrastructure (spec, "Out of
  scope"); recorded in LLD "3. Security", not tested here.

## Decisions

- **Django's own admin, checked in the installed source (Django 5.2.19).** The admin is the read view and the
  one-action write the spec names; what it does by default, and how this task changes it:
  - `ModelAdmin.has_add_permission`, `has_change_permission` and `has_delete_permission` return
    `request.user.has_perm(...)`, which is true for any superuser (`contrib/admin/options.py`). A base
    `ReadOnlyAdmin` returns False from all three whatever the user, so: the add page raises `PermissionDenied`
    (`_changeform_view`, add branch); a post to a change page raises it (`_changeform_view`, POST without
    change permission), while the GET shows the read-only page through `has_view_permission`; the delete page
    raises it (`_delete_view`); a `list_editable` post raises it (`changelist_view`), and no list sets
    `list_editable` anyway.
  - The site-wide `delete_selected` action carries `allowed_permissions=("delete",)`
    (`contrib/admin/actions.py`), so `_filter_actions_by_permissions` already drops it; the site also disables
    it (`disable_action("delete_selected")`), and every admin but the traces' sets `actions = None`, so a
    posted action name finds nothing to run.
  - `django/contrib/auth/admin.py` registers the user and group admins on the default `admin.site`, with
    user add, change and password pages. The dashboard installs `django.contrib.admin.apps.SimpleAdminConfig`
    (no autodiscovery) and its own `OwnerAdminSite` instance, so those admins don't exist there (404).
  - `AdminSite.get_urls` has `password_change/`, a write to the account. `OwnerAdminSite.password_change`
    and `password_change_done` raise `PermissionDenied`, and the "change password" link is left out of the
    admin header (owner's decision below).
  - `AdminSite.has_permission` lets in an active staff user only; every admin view is wrapped in
    `never_cache` and `csrf_protect` (`AdminSite.admin_view`). Login and logout are Django's.
  - The writes left are the login's own (its `django_session` row and `auth_user.last_login`, through
    `update_last_login`), and the action. The action doesn't call `log_change`, so no `django_admin_log` row:
    `trace_removals` is the record (spec, "Owner removal and review").
- **Settings the admin needs, in every process.** `contrib/admin/checks.py` requires the contenttypes, auth
  and messages apps, `SessionMiddleware`, `AuthenticationMiddleware` and `MessageMiddleware`, and the `auth`,
  `messages` and `request` context processors; `migrate` runs these checks (`requires_system_checks` is
  `"__all__"`), so they go in the one settings module, not only in the admin process. `CsrfViewMiddleware`
  joins them (Django's default; the public pages only serve GETs). The public views never read the session,
  the user or messages, so no public response sets a cookie or varies on `Cookie`; AC3 holds that, since a
  cookie on a cached page would reach the edge.
- **The action:** `remove_from_public_view` on the traces admin, "Remove from public view". In
  `transaction.atomic()`: the selected traces with `removed_at` null, locked with `select_for_update`; their
  `removed_at` set to `Now()`; one `TraceRemoval(trace=…, removed_by=request.user.get_username())` each,
  `removed_at` from its database default. Postgres's `now()` is the transaction's start, so the two times are
  equal. Already removed traces are skipped and counted in the message (one record per removal, the trace
  keeps its first). Offered to every user the admin lets in (spec, seam 2: "a logged-in staff user"). No undo:
  the spec allows only this write; a mistaken removal is undone with SQL by the owner.
- **`removed_by` is text, the user name**, not a foreign key: the spec says "the admin user's name"; the
  `data` tables stay free of Django's auth tables, and the record outlives the account.
- **Every table of the `data` app is registered read-only** (LLD "Dashboard pages": "All tables"). The traces
  admin lists the scrubbed question (from `payload.question`, shown also when hidden: the admin is private),
  `created_at`, outcome, intent, language, `public_ok` and `removed_at`, newest first, with filters on
  `public_ok`, outcome and removed. **The hidden questions** are that list filtered on `public_ok` false: one
  list, no proxy model (a proxy would add a migration and a second traces admin for the same rows). Admin
  text is escaped by Django's templates, like the pages.
- **The removal record lives as long as its trace:** `trace_removals` rows go with their trace by the existing
  `CASCADE` rule (LLD "6.11 Retention", delete rules). No change here.
- **The CSP stays as it is.** `contrib/admin/templates` in 5.2.19 has no inline `<script>` body, `style`
  attribute or `on*` handler (searched), and the admin's static files are collected under `/dash/static/admin/`
  by the existing `collectstatic`. The implementation opens the admin locally in a browser once to confirm no
  CSP report, recorded in `manual-check.md`.
- **Staff account:** made by the owner with Django's `createsuperuser`, run in the dashboard image on the VPS
  (`docker compose run --rm dashboard python apps/dashboard/manage.py createsuperuser`), the password typed at
  the prompt, so it is in no env file or shell history; changed with `changepassword` the same way. The
  command goes in `apps/dashboard/AGENTS.md`. The test runs the same command with `--noinput` and
  `DJANGO_SUPERUSER_PASSWORD` in its environment.
- **Libraries.** The admin and the login are Django's own; nothing is written by hand. django-axes (login
  lockout, the maintained library for it) is not added: the admin is reachable only through the SSH tunnel,
  so whoever reaches the login already holds the VPS's SSH key. Recorded in LLD "1. Code structure",
  libraries.
- **Migration:** the next free number at implementation; renumbered before merge if F02-T07's lands first,
  which changes no behavior. Merge tier: high (authentication and a migration, AGENTS.md "Merge, by risk").
- **No interaction with F02-T07, F02-T08 or F02-T13:** they touch the activity page, its migration (if any) and
  the eval config; the LLD text they also change is merged by hand.
- **The admin runs in its own process** (owner's decision, 2026-12-02). The LLD said the admin "listens on a
  local port, reachable only through an SSH tunnel" and that Caddy refuses `/dash/admin` from the edge path;
  the production Caddyfile is not in this repository yet (spec, "Out of scope"). The same image runs with
  `DASH_ADMIN=on`, which picks a URLconf holding only `/dash/admin/`, as the compose service `dashboard-admin`
  bound to `127.0.0.1:8002` and never routed by Caddy; the public process has no admin route (404), so a Caddy
  mistake can't expose the admin's password-only login. Discarded: the admin in the public process, kept off
  the internet only by the future Caddy rule. AC5 (new, owner-approved text) proves the public 404.
- **Account and session settings** (owner's decision, 2026-12-02): the owner's account is a superuser made by
  `createsuperuser` (above); database sessions, Django's default (logout ends the session; one row per login,
  few enough that no cleanup is added); Django's four standard password validators (Django's own project
  template ships them; the global default is none, so `createsuperuser` would accept any password); Django's
  default session age (two weeks); session and CSRF cookies not `Secure`, since the tunnel ends in plain HTTP
  on localhost. Discarded: signed-cookie sessions (logout can't end a copied cookie), a shorter session age.
- **No password change in the admin** (owner's decision, 2026-12-02): `password_change` is refused and the
  password is changed only with `changepassword` on the VPS, so the action is literally the only write through
  the admin. Discarded: Django's default page, a write to the owner's own account.
- **The admin's link to the full LangSmith trace goes to a later task** (owner's decision, 2026-12-02). The LLD
  row named the admin "the only place with a link to the full LangSmith trace"; the task's criteria don't. The
  root run's id is the trace id (`LangSmithTracer.sink`), but the URL also needs the workspace and project ids,
  from new settings or a LangSmith API call. The row says "to detail", and LLD "12. Open questions" carries it.

## Files and interfaces

- `apps/dashboard/data/models.py`: `TraceRemoval.removed_by = TextField(null=True)`.
- `apps/dashboard/data/migrations/<NNNN>_trace_removal_removed_by.py` (new): the `AddField`.
- `apps/dashboard/data/admin.py` (new): `OwnerAdminSite(AdminSite)` (`site_url = None`, `delete_selected`
  disabled, `password_change`/`password_change_done` refused); `owner_site`; `ReadOnlyAdmin(ModelAdmin)`
  (`has_add_permission`, `has_change_permission`, `has_delete_permission` → False, `actions = None`);
  `PublicTraceAdmin(ReadOnlyAdmin)` with `list_display`, `list_filter`, `ordering`, the `question` column and
  `actions = ["remove_from_public_view"]`; `remove_from_public_view(modeladmin, request, queryset)`; every
  other `data` model registered on `owner_site` with `ReadOnlyAdmin`.
- `apps/dashboard/rag_dashboard/settings.py`: `INSTALLED_APPS` gains
  `django.contrib.admin.apps.SimpleAdminConfig`, `django.contrib.auth`, `django.contrib.contenttypes`,
  `django.contrib.sessions`, `django.contrib.messages`; `MIDDLEWARE` gains Session, Csrf, Authentication and
  Message; the three context processors; `AUTH_PASSWORD_VALIDATORS`; `DASH_ADMIN` choosing `ROOT_URLCONF`.
- `apps/dashboard/rag_dashboard/admin_urls.py` (new): `path("dash/admin/", owner_site.urls)`.
- `apps/dashboard/templates/admin/base_site.html` (new, or a `userlinks` override): no "change password" link.
- `infra/compose.yaml`: the `dashboard-admin` service (`DASH_ADMIN: "on"`, `127.0.0.1:8002:8002`), the same
  image and command with another bind.
- `apps/dashboard/AGENTS.md`: the `createsuperuser` and `changepassword` commands, serving the admin, the
  admin test file; the "schema of the whole system" line notes Django's own tables.
- `tests/dashboard/test_admin.py` (new): an `owner` fixture (`createsuperuser --noinput` against the test
  database, then a logged-in test client on the admin URLconf), the SQL seeding of traces and one row per
  `data` table.
- `tests/schema/test_migrations.py`, `tests/dashboard/test_trace_page.py`: the AC4 and AC3 cases.

## Existing tests that change

- `tests/schema/test_migrations.py`: `EXPECTED_COLUMNS["trace_removals"]` gains `removed_by`, so the creation
  and reflection tests expect it.
- `tests/dashboard/test_trace_page.py`, "pages send the cache and security headers": also asserts no
  `Set-Cookie` and no `Vary: Cookie`, since the admin's middleware is now installed for every page.

## Data change

None. Existing `trace_removals` rows keep `removed_by` null; the table is empty in production (nothing writes
it before this task). The owner's account is made by hand with `createsuperuser`, not by a migration.

## Updated documents

- `docs/lld.md`, "Where each fact lives": the database schema row names Django's own apps' migrations.
- `docs/lld.md`, "1. Code structure", libraries table: new "Owner's admin" row (Django's admin and auth,
  database sessions; django-axes discarded); components table: the dashboard row names the owner's admin.
- `docs/lld.md`, "3. Cross-cutting implementation concepts", "Security", "Admin": the admin process, login,
  staff account, the refused writes and the login's own writes, no cache, cookie flags.
- `docs/lld.md`, "3. Cross-cutting implementation concepts", "Transactions": new "Trace removal" bullet.
- `docs/lld.md`, "4. Data": a convention bullet on Django's own tables; the `trace_removals` row with
  `removed_by`, one row per removal and its lifetime.
- `docs/lld.md`, "8. Client", "Dashboard pages": the `/dash/admin` row (the admin process, every `data` table,
  the traces list and its filters, the action and its effect within `DASH_CACHE_TTL`, the LangSmith link "to
  detail").
- `docs/lld.md`, "9. Values and configuration": `DASH_ADMIN`; `DJANGO_SECRET_KEY` and `DJANGO_ALLOWED_HOSTS`
  for the admin process.
- `docs/lld.md`, "10. Development environment": the `dashboard-admin` compose service.
- `docs/lld.md`, "12. Open questions": the admin's LangSmith link.
- `docs/hld.md`, "5. Architecture", containers table: the dashboard's responsibility names the owner's admin
  (SSH tunnel only).
- `task.md`: Status "in progress"; new AC5 (owner-approved text, 2026-12-02).
