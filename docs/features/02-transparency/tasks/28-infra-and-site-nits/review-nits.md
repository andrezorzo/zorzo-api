# Review nits — F02-T28

Nits from the review rounds of F02-T28's branches, kept for a later cleanup task (AGENTS.md, "Review findings").

## zorzo-api `feature/f02-t28-code-nits`, simplify

| File | Problem | Suggested fix |
| --- | --- | --- |
| `domains/zorzo/src/domain_zorzo/tools/documents.py` (`VersionDocuments`) | A second per-version cache and lock under the registry's per-tool values cache, used by two tools only. | A cached `store.documents(version)` at the store adapter or on `ToolPorts`, which `list_projects` could use too. |
| `packages/core/src/rag_core/tools.py` (`ToolRegistry.menu`, `warm`) | `gather(..., return_exceptions=True)` makes both re-raise cancellation by hand. | A `TaskGroup`, or a per-item helper that catches `Exception`. |
| `apps/api/src/rag_api/main.py` (`_warm_up`) | The injection classifier is hard-coded as the one warm-up task whose failure stops startup. | A `critical` flag on each warm-up task. |
| `packages/core/src/rag_core/tools.py` (per-tool read lock) | A slow first reader under a tool's lock makes the callers waiting on it time out too (documented; a wider blast radius than one caller). | Bound the waiters separately from the reader, or let a waiter skip the tool when the read outlives its deadline. |
