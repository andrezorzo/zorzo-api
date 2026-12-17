# Review nits — F02-T28

Nits from the review rounds of F02-T28's branches, kept for a later cleanup task (AGENTS.md, "Review findings").

## zorzo-api `feature/f02-t28-code-nits`, simplify

| File | Problem | Suggested fix |
| --- | --- | --- |
| `domains/zorzo/src/domain_zorzo/tools/documents.py` (`VersionDocuments`) | A second per-version cache and lock under the registry's per-tool values cache, used by two tools only. | A cached `store.documents(version)` at the store adapter or on `ToolPorts`, which `list_projects` could use too. **Status (F05-T17):** dropped (owner, 2026-12-17): a cached `documents(version)` at the store changes `list_projects`' failure path (it reads per call, so a failing store ends `unavailable` today) |
| `packages/core/src/rag_core/tools.py` (`ToolRegistry.menu`, `warm`) | `gather(..., return_exceptions=True)` makes both re-raise cancellation by hand. | A `TaskGroup`, or a per-item helper that catches `Exception`. **Status (F05-T17):** kept (owner, 2026-12-17): a helper that catches `Exception` lets a read's `CancelledError` escape `gather` while the other reads still run, breaking `warm`'s promise that every read ends; a `TaskGroup` cancels the siblings on the first failure, against `warm` keeping the healthy tools' values. Tried and reverted in zorzo-api #298. |
| `apps/api/src/rag_api/main.py` (`_warm_up`) | The injection classifier is hard-coded as the one warm-up task whose failure stops startup. | A `critical` flag on each warm-up task. **Status (F05-T17):** kept: one critical task today; a flag pays off with a second. |
| `packages/core/src/rag_core/tools.py` (per-tool read lock) | A slow first reader under a tool's lock makes the callers waiting on it time out too (documented; a wider blast radius than one caller). | Bound the waiters separately from the reader, or let a waiter skip the tool when the read outlives its deadline. **Status (F05-T17):** dropped (owner, 2026-12-17): bounding the waiters changes when a tool times out |

## zorzo-site `feature/f02-t28-site-nits` and zorzo-api `feature/f02-t28-infra-nits`, simplify

| File | Problem | Suggested fix |
| --- | --- | --- |
| zorzo-site `playwright.config.ts` (`selectsProject`) | The edge server starts by reading `process.argv`, which is fragile under UI mode, the VS Code extension or a wrapper. | A separate `playwright.edge.config.ts`, or a `globalSetup` for the edge project. **Status (F05-T17):** dropped (owner, 2026-12-17): a second config or a `globalSetup` changes how the suite starts, CI's shard command included (`.github/`, high tier) |
| zorzo-site `src/scripts/scene.js` (lines 59, 74, 359) | `clamp` from `util.js` is only partly adopted: these still use `Math.max(0, Math.min(…))`. | Use `clamp` there too. **Status (F05-T17):** fixed in zorzo-site #45 |
| zorzo-site `src/components/LangSwitch.astro`, `src/content.config.ts` (`LANGS`) | The locale pair is still spelled out, next to the new `Locale`/`LOCALES`. | Use `LOCALES` and `Locale`. **Status (F05-T17):** fixed in zorzo-site #45 |
| zorzo-site `src/lib/allowlist.mjs` (`sectionName`) | Duplicates `src/content.config.ts` `SECTION_FILE`. | One mapping, imported by both. **Status (F05-T17):** obsolete: they are not one mapping: `sectionName` (`src/markdown/allowlist.mjs`) strips the language from a file name, `SECTION_FILE` captures it, and the shared list is already `SECTION_NAMES`. |
| zorzo-site `tools/serve.py` | `normalized(raw)` is computed twice, and `do_GET`/`do_HEAD` are near-copies. | Compute it once; one handler with a body flag. **Status (F05-T17):** fixed in zorzo-site #45 |
| zorzo-api `infra/systemd/zorzo-nightly-eval.service` (`ExecStartPre` wait) | The `pg_isready` loop runs `date +%s` twice per iteration. | `seq 60`, with `TimeoutStartSec` as the outer bound. **Status (F05-T17):** dropped (owner, 2026-12-17): it is `infra/` (high tier), and the loop now calls `date` once per pass |

## Full verification of zorzo-site `feature/f02-t28-site-nits`

| File | Problem | Suggested fix |
| --- | --- | --- |
| zorzo-site `tests/build/content.test.mjs` ("refuses a corpus post named like a round") | Failed in two full `test:build` runs on the site branch (the refusal's output didn't name the file), and passed alone and in a third full run, on the branch and on `main` alike: a flaky test, not this task's change. | Find what the case shares with its neighbours (the fixture api dir, the rebase of `notes-on-the-site`) and make it independent. **Status (F05-T17):** dropped (owner, 2026-12-17): the fix needs a reproduction first (a flake hunt); it hasn't been seen since 2026-12-11; reopens as a new nit if the test fails again |
