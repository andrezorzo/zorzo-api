# Review nits — F02-T28

Nits from the review rounds of F02-T28's branches, kept for a later cleanup task (AGENTS.md, "Review findings").

## zorzo-api `feature/f02-t28-code-nits`, simplify

| File | Problem | Suggested fix |
| --- | --- | --- |
| `domains/zorzo/src/domain_zorzo/tools/documents.py` (`VersionDocuments`) | A second per-version cache and lock under the registry's per-tool values cache, used by two tools only. | A cached `store.documents(version)` at the store adapter or on `ToolPorts`, which `list_projects` could use too. |
| `packages/core/src/rag_core/tools.py` (`ToolRegistry.menu`, `warm`) | `gather(..., return_exceptions=True)` makes both re-raise cancellation by hand. | A `TaskGroup`, or a per-item helper that catches `Exception`. |
| `apps/api/src/rag_api/main.py` (`_warm_up`) | The injection classifier is hard-coded as the one warm-up task whose failure stops startup. | A `critical` flag on each warm-up task. |
| `packages/core/src/rag_core/tools.py` (per-tool read lock) | A slow first reader under a tool's lock makes the callers waiting on it time out too (documented; a wider blast radius than one caller). | Bound the waiters separately from the reader, or let a waiter skip the tool when the read outlives its deadline. |

## zorzo-site `feature/f02-t28-site-nits` and zorzo-api `feature/f02-t28-infra-nits`, simplify

| File | Problem | Suggested fix |
| --- | --- | --- |
| zorzo-site `playwright.config.ts` (`selectsProject`) | The edge server starts by reading `process.argv`, which is fragile under UI mode, the VS Code extension or a wrapper. | A separate `playwright.edge.config.ts`, or a `globalSetup` for the edge project. |
| zorzo-site `src/scripts/scene.js` (lines 59, 74, 359) | `clamp` from `util.js` is only partly adopted: these still use `Math.max(0, Math.min(…))`. | Use `clamp` there too. |
| zorzo-site `src/components/LangSwitch.astro`, `src/content.config.ts` (`LANGS`) | The locale pair is still spelled out, next to the new `Locale`/`LOCALES`. | Use `LOCALES` and `Locale`. |
| zorzo-site `src/lib/allowlist.mjs` (`sectionName`) | Duplicates `src/content.config.ts` `SECTION_FILE`. | One mapping, imported by both. |
| zorzo-site `tools/serve.py` | `normalized(raw)` is computed twice, and `do_GET`/`do_HEAD` are near-copies. | Compute it once; one handler with a body flag. |
| zorzo-api `infra/systemd/zorzo-nightly-eval.service` (`ExecStartPre` wait) | The `pg_isready` loop runs `date +%s` twice per iteration. | `seq 60`, with `TimeoutStartSec` as the outer bound. |

## Full verification of zorzo-site `feature/f02-t28-site-nits`

| File | Problem | Suggested fix |
| --- | --- | --- |
| zorzo-site `tests/build/content.test.mjs` ("refuses a corpus post named like a round") | Failed in two full `test:build` runs on the site branch (the refusal's output didn't name the file), and passed alone and in a third full run, on the branch and on `main` alike: a flaky test, not this task's change. | Find what the case shares with its neighbours (the fixture api dir, the rebase of `notes-on-the-site`) and make it independent. |
