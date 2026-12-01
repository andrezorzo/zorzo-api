# 18: Visitor-facing review nits

**Status:** in progress

**What to build:** Three review nits that change what a visitor sees get fixed. A claim that gives André's Instagram contact is never cut by the link check. The site's documents can no longer state a limit, budget, TTL or retention period that differs from the configuration the site runs with. A Portuguese question asked while the site is in a degraded mode gets the Portuguese version of a mirrored document, not the English one. This task was added after the breakdown, from the F01-T16 `review-nits.md` (the real-corpus review and the F01-T16 code review). Owner's decision, 2026-12-01.

**Decisions owned:**
- Whether Instagram becomes an allowed link host or contact links travel only in `done.contact`.
- How the corpus numbers are kept in step with the configuration: a check comparing them, or documents that state the rules without the numbers.
- Where degraded mode gets the question's language: the detection the cache lookup already makes, or a detection for every degraded question, follow-ups included.

**Decisions consumed from other tasks:**
- The allowed link hosts and the link check of the publish checks (06, LLD "6.4 Answer contract and verification").
- The contact options of the domain (14, `domain.yaml`).
- The mirrored-document rule and the `lang` argument of the search (16, LLD "6.3 Agent run", "Mirrored documents").
- Degraded mode and its cache lookup (09, LLD "6.9 Answer cache").

**Blocked by:** 16 Real eval cases and cross-lingual retrieval (merged, zorzo-api #60).

- [ ] **AC1** · A claim that cites a passage holding André's Instagram profile URL is not sent `unsupported` because of the link, or the reviewer finds the decision recorded that contact links travel only in `done.contact`. Either way, `domain.yaml`, the link check and the `site-verification` documents agree.
- [ ] **AC2** · A rule value the site's corpus documents state (rate limits, daily budget, answer cache threshold and TTL, request deadline, retention periods) cannot differ from `config/limits.yaml` or the other configuration that owns it without a test failing. The alternative is for the documents to stop stating that value. Any value removed from the corpus also leaves the eval cases that ask for it (for example `golden/en-rate-limit`, `multi_turn/pt-cache-follow-up`), or those cases change, with André's review.
- [ ] **AC3** · In a degraded mode, a question whose language is known searches with that language. The test is a mirrored pair where the other language's twin has the better fused hit: a Portuguese question keeps the Portuguese document. The reviewer finds the rule in LLD "6.3 Agent run", "Mirrored documents", replacing "the search-only path has no `route`, so the best hit decides".
