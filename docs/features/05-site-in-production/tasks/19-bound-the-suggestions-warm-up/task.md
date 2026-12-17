# 19: A hung embed doesn't hold the API's startup

**Status:** to do

**What to build:** The API's startup warms the suggestions (`_warm_suggestions` in `apps/api/src/rag_api/main.py`)
with no time limit, so a hung embed call holds startup; the tools' warm-up already has one (`_warm_tools`). The
suggestions' warm-up gets its own time limit, so a hung embed logs a failure and startup goes on. Moved here from
F05-T17 by the owner (2026-12-17); from the F02-T36 review nits.

**Decisions owned:**
- The time limit's value, as a named constant beside the tools' warm-up limit, and what the API serves for
  suggestions after a warm-up that timed out.

**Decisions consumed from other tasks:** none.

**Blocked by:** none.

- [ ] **AC1** · With an embed that never returns, startup ends within the limit and logs the failed warm-up
  (unit test with a fake embedder).
- [ ] **AC2** · With a working embed, startup and the suggestions are as before (the existing startup tests).
