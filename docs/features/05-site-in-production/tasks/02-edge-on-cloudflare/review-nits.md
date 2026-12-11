# Review nits — F05-T02

Nits from the review rounds of the code PRs (simplify, code-review high, security), for a later cleanup task.

## zorzo-site

| File | Problem | Suggested fix |
| --- | --- | --- |
| `playwright.config.ts` / `tests/edge/serve.mjs` | the edge runtime is a second webServer with a SIGTERM/process-group shutdown spread over three files; a SIGKILLed serve.mjs leaks workerd on 4175, which `reuseExistingServer` then reuses | start/stop it from a Playwright globalSetup or an `edge` fixture with `startEdge()` (the plan fixed the second web server) |
| `playwright.config.ts` | the edge runtime starts on every run, even `--project=chromium` | start it only when the edge project is selected **Status (F02-T28):** fixed in zorzo-site #32 (`tests/edge/projects.mjs`, `tests/build/playwright-projects.test.mjs`) |
| `tests/edge/runtime.mjs` `makeProject` / `stop` | repeats `tests/build/helpers.mjs` `tempDir`/`cleanUp`, which only puts `dist`/`cache` prefixes in `.test-tmp` | let `tempDir` take an in-repo flag and reuse it **Status (F02-T21):** fixed: `tempDir` takes an in-repo flag, in zorzo-site #<n>. |
| `tests/edge/runtime.mjs` start loop / `stop` | the `exitCode`/`signalCode` check repeats | an `isRunning()` helper **Status (F02-T21):** obsolete: the exit check was already one helper (`running()`), renamed `isRunning`, in zorzo-site #<n>. |
| `src/components/NotFound.astro` | the 404 pages carry og:url and hreflang alternates and no noindex; `/404.html` answers 200 when asked directly | a `noindex` prop on Base, no alternates on 404 pages **Status (F02-T28):** sent to F02-T32: 404 pages would get `noindex` and lose their alternates |
| `src/lib/not-found.mjs` | throws when `pt/404/index.html` is missing even if Astro already wrote `pt/404.html` | accept the flat file; throw only when neither exists **Status (F02-T28):** sent to F02-T32: the build would accept a flat `pt/404.html` |
| `tests/edge/routes.test.mjs` `SCRIPT` | computed at module top level, so a missing dist-test/ gives a bare ENOENT, and no .js gives `/_astro/undefined` | compute it in `before()` and assert one was found **Status (F02-T21):** fixed: `SCRIPT` is computed in `before()` and asserted found, in zorzo-site #<n>. |
| `.github/workflows/ci.yml` | dist-test/ is built twice (the plan's `build:test` step, then Playwright's first web server) | let one of them build (needs the plan's CI line changed) **Status (F02-T28):** kept: it needs the frozen F05-T02 plan's CI line changed |
| `tests/edge/runtime.mjs` `makeProject` | after the guard went, a missing part makes cpSync throw ENOENT after mkdtemp, leaving `.test-tmp/edge-*` | try/catch that removes the folder, or check the parts first **Status (F02-T21):** fixed: `makeProject` removes its folder on failure, in zorzo-site #<n>. |
| `tests/edge/serve.mjs` / `runtime.mjs` | a signal before spawn exits before the backstop exists, leaving the temp folder; the comment says the backstop always covers startup | register cleanup right after makeProject, or fix the comment **Status (F02-T21):** fixed: the cleanup is registered right after `makeProject`, in zorzo-site #<n>. |
| `tests/edge/runtime.mjs` readiness `fetch` | no timeout: a port that accepts but never answers holds the loop ~300 s past START_TIMEOUT_MS | `signal: AbortSignal.timeout(...)` **Status (F02-T21):** fixed: the readiness fetch has a named `AbortSignal.timeout`, in zorzo-site #<n>. |
| `tests/edge/runtime.mjs` `stop()` | a non-ESRCH error from signalGroup rejects before the listener is detached and the folder removed | try/finally **Status (F02-T21):** fixed: `stop()` runs in try/finally, in zorzo-site #<n>. |
| `docs/lld.md` section 10 | the deploy item is settled but still under "Open questions" | move it to section 9 and drop it from section 10 **Status (F02-T28):** fixed in zorzo-site #32 |
| `tests/edge/runtime.mjs` `gone` flag | set in the same step that removes the backstop, so never read; a group that dies on its own still gets the backstop's SIGKILL at exit | set it from `child.on("exit")` plus a `signalGroup(0)` check in the backstop, or drop it **Status (F02-T21):** fixed: `gone` is set from the child's `exit` event and checked in the backstop, in zorzo-site #<n>. |
| `tests/edge/serve.mjs` | under Playwright a forced exit SIGKILLs serve.mjs's group; wrangler, in its own group, keeps running on 4175 and `reuseExistingServer` reuses it | have the runtime watch its parent (stdin pipe / ppid), or the globalSetup design **Status (F02-T21):** fixed: a watchdog on a stdin pipe kills wrangler when the parent dies, in zorzo-site #<n>. |
| `tests/edge/runtime.mjs` `stop()` | after SIGKILL, `rmSync` runs at once and can race workerd still writing `.wrangler/` (ENOTEMPTY) | poll `signalGroup(0)` briefly, or `maxRetries` on rmSync **Status (F02-T21):** fixed: `rmSync` retries (`maxRetries`), in zorzo-site #<n>. |
| `tests/edge/runtime.mjs` ANSI strip | only SGR codes; an OSC 8 hyperlink or line clear around the ready line would time out again | `util.stripVTControlCharacters` **Status (F02-T21):** fixed: `util.stripVTControlCharacters`, in zorzo-site #<n>. |

## zorzo-api

| File | Problem | Suggested fix |
| --- | --- | --- |
| `infra/terraform/zone.tf` | `ttl = 1` six times, `proxied = true` twice | a `locals` default, or accept **Status (F02-T28):** fixed in zorzo-api #207 (five `ttl`, two `proxied`, now `local.dns_ttl`/`local.dns_proxied`). |
| `.github/workflows/site-rebuild.yml` | `test -n ... && curl ...` on one long line | two lines (a guard step, then curl) **Status (F02-T28):** fixed in zorzo-api #207 (the guard and curl on two lines). |
| `infra/terraform/waf.tf` | `local.free_managed_ruleset_id` used once plus a `check` block validating a constant | inline the id once the owner's first plan confirms it **Status (F02-T28):** fixed in zorzo-api #207: the id is inlined and the `check` block dropped, since the first apply confirmed it (F05-T02's `terraform-plans.md`, 2026-12-10); the owner's `terraform plan` must say `No changes.` |
| `.github/workflows/site-rebuild.yml` concurrency comment | says no queued rebuild is cancelled; GitHub keeps one pending run per group and cancels the older pending one | say pending runs collapse into the newest, enough because the hook builds main's HEAD **Status (F02-T28):** fixed in zorzo-api #207. |
| `.github/workflows/site-rebuild.yml` | a missing `PAGES_DEPLOY_HOOK_URL` fails the step with an empty log | `test -n ... || { echo '::error::...'; exit 1; }` **Status (F02-T28):** fixed in zorzo-api #207 (an `::error::` line naming the secret). |
| `.github/workflows/ci.yml` | `hashicorp/setup-terraform@v4.0.1` is a mutable tag (release `immutable: false`); the LLD's delivery section pins actions by SHA | pin `@dfe3c3f87815947d99a8997f908cb6525fc44e9e # v4.0.1`, with the other actions, in F05-T05 **Status (F02-T28):** fixed in zorzo-api #207 (`@dfe3c3f87815947d99a8997f908cb6525fc44e9e # v4.0.1`, what `v4` resolves to today). |
| `.github/workflows/ci.yml` (pre-existing) | `actions/checkout@v4`, `astral-sh/setup-uv@v6`, `actions/cache@v4` float on major tags | pin by SHA with a version comment (F05-T05) **Status (F02-T28):** fixed in zorzo-api #207 (each at the release its major tag resolves to today: checkout v4.4.0, setup-uv v6.8.0, cache v4.3.0). |
| `.gitignore` | plan exports ignored only as `tfplan.json` / `*.tfplan.json`; `plan.json`, `*.out` stay committable | name the export file in infra/AGENTS.md, or widen under infra/terraform/ **Status (F02-T28):** fixed in zorzo-api #207 (`infra/terraform/*.json` and `*.out` ignored). |
| `infra/AGENTS.md` | tfvars and override files are visible on purpose but nothing says they never hold credentials / are never committed | a line in its practices **Status (F02-T28):** fixed in zorzo-api #207. |

## Owner's plans after the apply

| File | Problem | Suggested fix |
| --- | --- | --- |
| `infra/terraform/pages.tf` (`cloudflare_pages_project.site`) | Every `terraform plan` shows `1 to change` on the Pages project, with the provider-computed `build_config.root_dir`, `web_analytics_tag`, `web_analytics_token`, `build_image_auto_upgrade`, `source.config.path_excludes` and `preview_branch_excludes` as "(known after apply)". None of them is set in config. Provider 5.29.0 shows it, and so do these owner runs on 2026-12-11: a `plan` with the five in `lifecycle.ignore_changes`, which doesn't help because the unknowns come from the provider and not from config; and a targeted `apply` of the project, after which the next plan showed the same diff. It is a provider issue (the v5 changelog has several `pages_project` drift fixes, among them 5.13.0, 5.14.0 and 5.17.0), so no plan of this stack exits 0 for now. | Re-check at each provider upgrade, and read the Pages project lines of a plan as this known drift. Revisit before F05-T05's delivery pipeline relies on `plan -detailed-exitcode`. |
