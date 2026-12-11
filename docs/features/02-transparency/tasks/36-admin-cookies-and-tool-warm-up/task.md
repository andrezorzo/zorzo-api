# 36: Admin cookies and middleware, tool warm-up bound

**Status:** in progress

**What to build:** The owner's admin keeps its own session through the SSH tunnel, and the API starts within its
bound even when the database stalls. Each item comes from a review and is listed by its F02-T32 id and source
(`review-nits.md` of that task):

- T32-13 (F02-T10, `rag_dashboard/settings.py`): the admin process's session and CSRF cookies get their own
  names, so the admin on `127.0.0.1` and any other local Django app no longer share and overwrite `sessionid`
  and `csrftoken`;
- T32-14 (F02-T10, `rag_dashboard/settings.py`): in the admin process `SessionMiddleware` runs before
  `CommonMiddleware`, as Django documents, so an APPEND_SLASH redirect keeps the session's `Set-Cookie` and
  `Vary: Cookie`;
- T32-51 (F04-T01, `apps/api/src/rag_api/main.py` `_warm_tools`): the whole warm-up, `active_corpus()`
  included, runs under `TOOLS_WARM_UP_S`, so a stalled database no longer holds startup past it, and the tools
  start cold.

High tier: the diff touches session settings. Lands before F05-T03's AC7 check of the admin through the tunnel.
Added after the breakdown, by task 32's triage (owner's decision, 2026-12-11).

**Decisions owned:**
- The admin's session and CSRF cookie names (owner's value).
- Whether the tunnel's documented command names a dedicated loopback host.

**Blocked by:** none (task 32 decided these items).

- [ ] **AC1** · The admin process sets its session and CSRF cookies under the owner's names, never `sessionid`
  or `csrftoken`, and the public process still sets no cookie (test).
- [ ] **AC2** · In the admin process `SessionMiddleware` comes before `CommonMiddleware`, and an APPEND_SLASH
  redirect under `/dash/admin` that changes the session carries its `Set-Cookie` and `Vary: Cookie` (test).
- [ ] **AC3** · With a store whose `active_corpus()` never returns, the tools' warm-up ends within
  `TOOLS_WARM_UP_S`, startup goes on with the tools cold, and `tools_warmup_failed` is logged (test).
- [ ] **AC5** · After the removal action, the admin's answers set no `messages` cookie, and the confirmation
  still shows on the list (test).
- [ ] **AC4** · Each item's `review-nits.md` row is marked fixed with this task's id.
