# Plan for F02-T36: Admin cookies and middleware, tool warm-up bound

Task: [task.md](task.md) · Spec: [spec.md](../../spec.md) · PRD: [prd.md](../../prd.md)

Added after the breakdown by F02-T32's triage (owner's decision, 2026-12-11). The F02 spec predates it. The
task's three items (T32-13, T32-14, T32-51) and its "Decisions owned" are what this plan executes. Blocked by
nothing. High tier: the diff touches the admin's session and CSRF settings (authentication).

**What the code does today** (checked on `origin/main` 0ff6de1, Django 5.2.19, SQLAlchemy 2.1.9, both installed):

- `apps/dashboard/rag_dashboard/settings.py` sets no `SESSION_COOKIE_NAME` or `CSRF_COOKIE_NAME`, so the admin
  uses Django's defaults, `sessionid` and `csrftoken`. Cookies are scoped by host, not by port (RFC 6265
  §8.5). Any Django app the owner runs on `127.0.0.1` (a `runserver` on 8000, another project) reads and
  overwrites the same two cookies as the admin on `127.0.0.1:8002`.
- In the admin process, `MIDDLEWARE` is Security, WhiteNoise, Common, **Session**, CSRF, Auth, Messages,
  XFrameOptions, CSP. Django documents Session before Common. `CommonMiddleware.process_response` replaces a
  404 with a new `HttpResponsePermanentRedirect` (APPEND_SLASH). With Session inside Common, the 404's
  `Set-Cookie`/`Vary: Cookie` are lost with it.
- In the admin's URLconf, only `/dash/admin` reaches that path. Any path under `/dash/admin/` hits the admin's
  own `catch_all_view` (`final_catch_all_view = True`), which redirects from the view itself, after
  `admin_view`'s login check. A probe on the worktree (Django test client, `DASH_ADMIN=on`, no database
  touched) showed: `GET /dash/admin` with `Cookie: sessionid=x` answers `301 → /dash/admin/` with **no**
  `Set-Cookie` and **no** `Vary`. When the order is swapped, the same request answers `301` with the cookie's
  deletion (`max-age=0`) and `Vary: Cookie`.
- `apps/api/src/rag_api/main.py` `_warm_tools` awaits `vector_store.active_corpus()` first. Only after that
  does it set `deadline_at = now + TOOLS_WARM_UP_S` for `tools.warm`. `active_corpus` opens a plain
  `engine.connect()`. That connection has the 5 s connect and pool-wait bounds
  (`rag_core/adapters/postgres.py`) but no `statement_timeout` or `lock_timeout`. A `SELECT` queued behind an
  `ACCESS EXCLUSIVE` lock on `corpus_versions` (a migration, a stuck session) can wait without end. `_warm_up`
  runs the warm-ups in one `TaskGroup`, so this holds the lifespan, and the API never starts serving.

## Criteria

### AC1

**Mark:** integration test

**Scenario:** Given the owner's staff account and the admin process's settings (`DASH_ADMIN=on`), when a
browser opens the login form, logs in through it and opens the admin's index, then every `Set-Cookie` the
admin sends is named `zorzo_admin_session` or `zorzo_admin_csrf`, both names appear, and none is named
`sessionid` or `csrftoken`. When a browser sends only `sessionid=<the owner's live session key>`, the admin
treats it as logged out and redirects it to the login form, because it no longer reads the default name.
Given the public process, when its pages and its 400, 403, 404 and 500 answers get the cookies a browser that
used the admin holds (under the new names and the old ones), then none sets a cookie or varies on `Cookie`.

**Planned test:** integration (Django's test client, in-process, fixture corpus database):

- `tests/dashboard/test_admin.py`, "the admin's session and CSRF cookies have their own names". The two names
  are written out in the test as constants, not read from the settings, so a settings change that drops them
  fails the test.
- `tests/dashboard/test_admin.py`, "the admin ignores a session under Django's default name".
- For the public process, the existing `tests/dashboard/test_trace_page.py` tests "pages send the cache and
  security headers" and "error pages set no cookie", with `ADMIN_COOKIES` extended to the new names ("Existing
  tests that change").

### AC2

**Mark:** integration test

**Scenario:** Given the admin process's settings, its `MIDDLEWARE` is exactly Security, WhiteNoise, Session,
Common, CSRF, Auth, Messages, XFrameOptions, CSP. The public process's list is the same without Session, CSRF,
Auth and Messages. When `GET /dash/admin` (no trailing slash) arrives with a short `zorzo_admin_session`
cookie, which the session middleware deletes, then the answer is `301` to `/dash/admin/` and carries that
cookie's deletion (`max-age=0`) and `Vary: Cookie`.

**Planned test:** integration, `tests/dashboard/test_admin.py`, "the session middleware runs before
CommonMiddleware" (the two lists from `process_settings("on")` and `process_settings(None)`, written out) and
"the APPEND_SLASH redirect of /dash/admin keeps the session's cookie". The second fails on `origin/main`: the
probe above shows the 301 without the deletion or the `Vary`.

### AC3

**Mark:** integration test

**Scenario:** Given `TOOLS_WARM_UP_S` set short for the test and a vector store whose `active_corpus()` doesn't
return (it sleeps far past the test), when the API starts, then `_warm_tools` ends within `TOOLS_WARM_UP_S`
plus a scheduling slack and the lifespan finishes startup: the test client enters, and `GET /api/healthz`
answers. The registry's `warm` is never called, so the tools start cold. `tools_warmup_failed` is logged at
`warning` with `error: TimeoutError`.

**Planned test:** integration, `tests/api/test_startup.py`, "a stalled database ends the tools' warm-up at its
bound and startup goes on". It follows "a hung checkpoint setup stops the API after its timeout":
`monkeypatch` sets `main.TOOLS_WARM_UP_S` to a new `SHORT_WARM_UP_S`, a stalled `active_corpus` is set on
`app.state.vector_store`, `app.state.tools.warm` is replaced by a recorder, and `main._warm_tools` is wrapped
to time it. The existing `SLOW_WARM_UP_S` and `STOP_SLACK_S` are reused. On `origin/main` the test fails: the
stall's 60 s pass, `active_corpus` returns, and nothing is logged.

### AC4

**Mark:** document

**Scenario:** The reviewer opens the three source rows and finds each marked fixed by this task:

- `docs/features/02-transparency/tasks/10-owner-removal-and-review/review-nits.md`, the two
  `rag_dashboard/settings.py` rows (cookie names; middleware order). The Status cell goes from "fix in F02-T36
  (F02-T32)" to "fixed (F02-T36)".
- `docs/features/04-agent-and-defenses/tasks/01-tool-registry-and-tool-step/review-nits.md`, the `_warm_tools`
  item. It gains a `**Status (F02-T36):** fixed …` line.

### AC5

**Mark:** integration test

**Scenario:** Given the owner logged in to the admin process, when the owner runs "remove from public view" on
a trace and follows the redirect to the traces list, then no answer of that flow sets a `messages` cookie, and
the list shows the confirmation ("Removed from public view: 1. Already removed: 0.").

**Planned test:** integration, `tests/dashboard/test_admin.py`, "the removal's confirmation travels in the
session, not in a cookie". It runs `run_action(owner, trace_id, follow=True)` and checks every response in
`response.redirect_chain` and the final one. On `origin/main` it fails: Django's default `FallbackStorage` sets
the `messages` cookie on the action's redirect.

## Contract

No API route, stream event or table changes. The admin process's routes change only their cookies. They are
Django's admin, not in `openapi.json`, so the change is recorded here.

### `/dash/admin/*` (admin process) · altered

| Item | Before | After |
| --- | --- | --- |
| Request cookies read | `sessionid`, `csrftoken`, `messages` | `zorzo_admin_session`, `zorzo_admin_csrf` |
| Response cookies set | `sessionid`, `csrftoken`, `messages` (after an action) | `zorzo_admin_session`, `zorzo_admin_csrf` |

Everything else stays the same: path `/`, not `Secure`, `HttpOnly` on the session cookie only, `SameSite=Lax`,
Django's ages, and `never_cache` on every admin view.

### `GET /dash/admin` (admin process) · altered

| Item | Before | After |
| --- | --- | --- |
| Response headers of the `301` to `/dash/admin/` | Never a `Set-Cookie` or `Vary: Cookie` | The session middleware's `Set-Cookie` and `Vary: Cookie` when the session needs them (a stale cookie deleted, a session saved) |

## Contract verification

- The admin reads and sets its cookies only under the new names: AC1 (login flow; a default-named session
  is ignored).
- The public process sets no cookie and no `Vary: Cookie`, whatever cookies it gets: AC1 (existing tests,
  extended).
- The `/dash/admin` 301 carries the session's `Set-Cookie` and `Vary: Cookie`: AC2.
- The admin sets no `messages` cookie, and its confirmation still shows: AC5.

## Decisions

- **No library to choose:** no infrastructure. The fix uses Django's own settings and the standard library's
  `asyncio.timeout_at`.
- **The names are set at module level, for both processes.** Only the admin process runs the session and CSRF
  middleware, so the public one never reads or writes these cookies. The test process, which imports the
  settings without `DASH_ADMIN`, gets the names with no change to `process_settings`. A branch on
  `DASH_ADMIN` would add a condition and test plumbing for no behavior difference.
- **No `__Host-` prefix:** it requires `Secure`, and the LLD keeps the admin's cookies non-`Secure` because the
  tunnel ends in plain HTTP on localhost.
- **The middleware list:** the admin branch splits in two. `SessionMiddleware` goes between WhiteNoise and
  Common. CSRF, Auth and Messages stay after Common, in Django's documented order (Session → Common → CSRF →
  Auth → Messages). WhiteNoise stays right after Security, as its docs ask, so a static file is answered before
  the session middleware and never gets a cookie. The comment above the list is updated, and so is the module
  docstring's middleware sentence.
- **What AC2 requests:** `/dash/admin`, the only admin path where `CommonMiddleware` itself redirects. A short
  session cookie is the request that changes the session without a database: Django drops a key under 8
  characters and deletes the cookie.
- **The warm-up's bound:**
  - `_warm_tools` computes `deadline_at` once, before `active_corpus()`.
  - It runs both calls inside `asyncio.timeout_at(deadline_at)` and passes the same `deadline_at` to
    `tools.warm`.
  - The timeout's `TimeoutError` is an `Exception`, so the existing handler logs `tools_warmup_failed` with
    `error=TimeoutError`. No new event name.
  - A cancellation from the `TaskGroup` (the classifier failing) is not the timeout's own, so it propagates
    unchanged. "a failed classifier warm-up cancels the others before the database closes" keeps proving that.
- **Cancelling `active_corpus` mid-query is safe:** in the installed SQLAlchemy 2.1.9, `AsyncConnection.__aexit__`
  runs `close()` to completion (`_run_to_completion`). The connection goes back to the pool or is invalidated,
  and `db.close` disposes the pool at shutdown, as before.
- **No production data to migrate:** there is no production admin yet (F05-T03 is in progress). A browser that
  used the local admin keeps its old `sessionid`/`csrftoken` until they expire. The admin ignores them, and the
  owner logs in once more.
- **Decision 1 (owner, 2026-12-11): the cookie names are `zorzo_admin_session` and `zorzo_admin_csrf`.**
  They are distinct from each other, as Django requires. The project prefix keeps them apart from other apps'
  names, and the suffix says which is which.
- **Decision 2 (owner, 2026-12-11): no dedicated loopback host.** Decided: (a).
  - (a) **No dedicated host** (decided): the tunnel's command stays F05-T03 AC7's
    `ssh -N -L 8002:127.0.0.1:8002 zorzo@<vps>`, browsed at `http://127.0.0.1:8002/dash/admin/`.
    - The task adds the command as a row in `apps/dashboard/AGENTS.md` "Commands", the commands' owner. Today
      only F05-T03's frozen plan names it.
    - The renamed cookies stop the overwrites that hit the owner.
    - What remains: other local services on `127.0.0.1` still receive the admin's cookies. The session cookie
      is `HttpOnly`. A page on another port that reads the CSRF cookie still can't post, because Django's
      `Origin` check compares scheme, host and port.
    - That remainder goes in this task's `residual-risk.md` (in the task PR), to reopen if the owner runs
      third-party services on loopback.
    - No production setting changes.
  - Alternative (b), cookie path `/dash/admin/`: a behavior the triage didn't name, widening a high-tier diff.
  - Alternative (c), a dedicated host (`admin.localhost` or `127.0.0.2`): the admin's `DJANGO_ALLOWED_HOSTS`
    would change. That touches the LLD "9. Values and configuration" row and F05-T03's production compose
    value (`localhost,127.0.0.1`, in a frozen plan). `127.0.0.2` also needs a loopback alias on macOS.
- **Decision 3 (owner, 2026-12-11): the admin's messages live in the session.**
  - The change: `MESSAGE_STORAGE = "django.contrib.messages.storage.session.SessionStorage"`, at module level
    and read only where the message middleware runs.
  - Why: with Django's default `FallbackStorage`, the removal action's confirmation travels in a cookie named
    `messages` at path `/`, which is just as generic as the other two. Another local Django app's `messages`
    cookie fails the admin's signature check, and the admin then deletes it; the reverse also happens.
  - The owner added **AC5** to the task to prove it.
  - The message middleware runs after the session middleware, as `SessionStorage` requires.

## Files and interfaces

- `apps/dashboard/rag_dashboard/settings.py`:
  - `SESSION_COOKIE_NAME = "zorzo_admin_session"` and `CSRF_COOKIE_NAME = "zorzo_admin_csrf"`, after
    `DASH_ADMIN`, with a comment pointing to LLD "3. Security", admin.
  - `MIDDLEWARE` with the admin's session middleware before `CommonMiddleware` and the other three after it
    (two `*([…] if DASH_ADMIN else [])` splices).
  - Comment and docstring updated.
  - `MESSAGE_STORAGE` set to `SessionStorage` (decision 3).
- `apps/api/src/rag_api/main.py`: `_warm_tools(app)` keeps its signature. Its body is bounded by one
  `asyncio.timeout_at`, and its docstring and the `TOOLS_WARM_UP_S` comment say the bound covers the corpus
  read.
- `tests/dashboard/test_admin.py`:
  - Constants `ADMIN_SESSION_COOKIE`, `ADMIN_CSRF_COOKIE`, `DEFAULT_COOKIES = ("sessionid", "csrftoken")`,
    and the two middleware lists written out.
  - `csrf_token` reads `ADMIN_CSRF_COOKIE`.
  - The AC1, AC2 and AC5 tests.
- `tests/dashboard/test_trace_page.py`: `ADMIN_COOKIES` gains the new-name variants.
- `tests/api/test_startup.py`: `SHORT_WARM_UP_S` and the AC3 test.
- `apps/dashboard/AGENTS.md`: the tunnel's command row (decision 2).
- `docs/features/02-transparency/tasks/36-admin-cookies-and-tool-warm-up/residual-risk.md` (new, in the task
  PR): decision 2's remainder.
- The two `review-nits.md` files of AC4.

## Existing tests that change

- `tests/dashboard/test_admin.py`, `csrf_token`: the CSRF cookie's name changes, so the helper that every
  CSRF-checked admin test uses reads the new one. No assertion changes.
- `tests/dashboard/test_trace_page.py`, `ADMIN_COOKIES`: "what a browser that used the admin sends" now
  includes the new names (`zorzo_admin_session=x`, `zorzo_admin_session=`, and the pair with a malformed
  `zorzo_admin_csrf`). The default-named variants stay, because a browser may still hold them. The two tests
  that use it keep their assertions.

## Data change

None. No production admin sessions exist yet. A local `django_session` row made under `sessionid` is never
read again and expires as Django's sessions do.

## Documents updated

Approved by the owner (2026-12-11, decisions 1 to 3) and written in the plan commit through the `lld` skill's
update mode.

- `docs/lld.md`, header: date 2026-12-11.
- `docs/lld.md`, "3. Cross-cutting implementation concepts", "Security", the **Admin** bullet:
  - It names the session and CSRF cookies (`zorzo_admin_session`, `zorzo_admin_csrf`, not Django's defaults)
    and says why (cookies don't keep ports apart on `127.0.0.1`).
  - It says the session middleware runs before `CommonMiddleware` in the admin process, so the `/dash/admin`
    APPEND_SLASH redirect keeps the session's `Set-Cookie` and `Vary: Cookie`.
  - The public-process reason now speaks of "an empty or short session cookie or a malformed CSRF cookie"
    instead of the default names.
  - It says the admin's messages live in the session, so it sets no `messages` cookie (decision 3).
- `docs/lld.md`, nothing for the warm-up: the LLD doesn't record `TOOLS_WARM_UP_S` or the tools' warm-up,
  which live in `main.py`'s constant and comment.
- `docs/hld.md`: no change. It records only that the admin is reachable through the SSH tunnel, which stays
  true.

## Overlaps with sibling tasks

- **F02-T34** (trace page expiry and legend, planned in parallel) will likely edit
  `tests/dashboard/test_trace_page.py`. This task changes only the `ADMIN_COOKIES` constant near its top, so
  the risk is a textual merge conflict, not a behavior one.
- **F02-T33, F02-T35, F02-T37:** no shared files. Their sources are other tasks' `review-nits.md` files, and
  their code is the evals and trace pages, the charts, and zorzo-site.
- **F05-T03** (in progress, plan frozen): AC7's tunnel command and the admin's `DJANGO_ALLOWED_HOSTS`
  (`localhost,127.0.0.1`). Decision 2 leaves both unchanged. Its
  `edge-access.md` record may also quote the tunnel command. The `apps/dashboard/AGENTS.md` row is the
  command's owner, and that record can point to it.
