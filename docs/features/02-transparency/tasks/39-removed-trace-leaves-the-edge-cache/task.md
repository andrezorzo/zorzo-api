# 39: A removed trace leaves the edge cache

**Status:** to do

**What to build:** When the owner removes a trace from public view, a visitor who opens its link no longer sees
it. Today the admin's removal makes `/dash/t/<id>` answer 410, but the trace page's 200 that the edge already
cached keeps being served for up to `DASH_CACHE_TTL` (LLD section 8, "Dashboard pages": no cache invalidation
from the VPS for `/dash/*`), so a trace removed for its content stays readable for that long. Found by F02-T34's
implementation, which only caps `max-age` at a trace's time left and leaves removal out of scope. Added after
the breakdown (owner's decision, 2026-12-11).

**Decisions owned:**
- How a removal reaches the edge: a purge of the trace's URLs through Cloudflare's API at removal, a
  revalidation the edge does on every request, a shorter `max-age` for trace pages, or another way; and, if it
  is a purge, where its token lives and what happens when the purge call fails.
- Whether the recent questions list on `/dash` follows the same rule, since it also keeps a removed trace's
  question for up to `DASH_CACHE_TTL` today.

**Decisions consumed from other tasks:**
- The edge in front of the dashboard and its cache rules (F05-T02 Edge on Cloudflare).
- The trace page's `max-age` capped at its time left (task 34).
- The admin's removal action (task 10).

**Blocked by:** F05-T02 Edge on Cloudflare with the static site. 34 Trace page expiry, excerpt mark, order and
legend.

- [ ] **AC1** · After the owner removes a trace, its page is no longer served with the trace's content, from
  the edge or the VPS, within the bound this task's plan sets (test of the removal path; manual check through
  the edge).
- [ ] **AC2** · A removal whose edge step fails still marks the trace removed, and the failure is logged
  without the token or the visitor's data (test).
- [ ] **AC3** · LLD section 8 "Dashboard pages" and the admin row say how and how fast a removal leaves the
  edge, replacing "no cache invalidation from the VPS for `/dash/*`" where it no longer holds (document).
