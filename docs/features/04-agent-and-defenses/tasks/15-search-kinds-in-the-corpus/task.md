# 15: `search_corpus` offers only the kinds the corpus holds

**Status:** in progress

**What to build:** The agent's tool step never spends a `search_corpus` call on a kind of document the active
corpus doesn't have. Today `search_corpus`'s `choices()` offers every kind the domain declares, whatever the
corpus version holds: with `site-evals` gone (F04-T13), no document has kind `site_doc`, yet the tool step can
still pick it, search, and get nothing back, spending a call of the per-request cap and up to
`TIMEOUT_SEARCH_CORPUS`. `choices()` offers only the kinds that have at least one document in the corpus version
it is asked about, each with its label as now; a domain kind with no document is left out of the enum, so a call
naming it is refused by the registry without running, as any value outside the enum is. Null still searches
every kind the intent reads. Added after the breakdown, by F04-T13's code review (owner's decision, 2026-12-09;
F04-T13 `post-review.md` and `review-nits.md`).

**Decisions owned:**
- How `choices()` learns which kinds a corpus version holds.

**Blocked by:** F04-T13 Evals posts.

- [ ] **AC1** · For a corpus version with no document of a domain kind, `search_corpus`'s choices leave that kind
  out, and a tool call naming it is refused without searching.
- [ ] **AC2** · For a corpus version that holds every domain kind, the choices and their labels are the same as
  before this task.
- [ ] **AC3** · `docs/lld.md`, section "6.5 Tools", says `kind` comes from the kinds the corpus version holds,
  and F04-T13's review item is marked fixed with this task's id.
