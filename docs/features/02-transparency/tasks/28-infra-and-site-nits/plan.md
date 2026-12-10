# Plan for F02-T28: Infra and site nits

Task: [task.md](task.md) · Spec: [spec.md](../../spec.md) · PRD: [prd.md](../../prd.md)

The task closes the open review nits in these places:
- zorzo-api `infra/` and `.github/`, with `.gitignore`;
- zorzo-site's `src/`, `tools/`, configuration, `docs/` and `AGENTS.md`;
- zorzo-api code no other cleanup's paths cover: `apps/api/`, `rag_core/tools.py`, `domain.py`, `ports/`,
  `rag_core/ingest/`, `agent/memory.py`, `config/rounds/`, `packages/core/pyproject.toml`;
- the domain tool code under `domains/**/*.py`.

Each item is fixed, kept with the reason, or marked obsolete. Items whose fix would change behavior are listed
for F02-T32 and not touched. Nothing a visitor sees changes. Task 18 named two items on the nightly eval unit;
they land before the F05 deploy.

The inventory was taken on 2026-12-10 from `main` at `33ff911`, so F05-T07's file is the merged one. The owner's
decisions of 2026-12-10 (the rules shared by the seven cleanup plans) are applied. This task closes **115
items** and sends **23** to F02-T32. Line numbers are each item's first line in its `review-nits.md` on that
commit; they shift as status lines are added, so implementation finds each item by its line and its text.

## Criteria

### AC1

**Mark:** document

**Scenario:** Given the inventory in this plan, when the reviewer opens each source `review-nits.md`, then
every item listed here for this task has a status with this task's id. The status is one of:
- `fixed in <repo> #<PR>`;
- `kept: <the item's own condition, not met>`;
- `obsolete: <why>`.

Placement:
- A table with a Status column gets the value in that column.
- A table without one gets `**Status (F02-T28):** …` appended to the row's last cell.
- A bullet gets a `**Status (F02-T28):** …` line under it.
- Each item in "Sent to F02-T32" gets `**Status (F02-T28):** sent to F02-T32: <the behavior it would
  change>`.

The check is `grep -rc "(F02-T28)" docs/features --include=review-nits.md`. Its total equals 115 + 23, and the
records PR's "Criteria" section gives the per-file counts next to this inventory's.

### AC2

**Mark:** human review, backed by each repository's full verification

**Scenario:** Given each PR of the task, when its full verification runs, then it passes:
- zorzo-api: `uv run ruff check . && uv run ruff format --check . && uv run mypy . && uv run pytest -q &&
  uv run pytest -m network -q` (`apps/api/AGENTS.md`, "Full verification"). The infra PR also runs
  `terraform -chdir=infra/terraform fmt -check -recursive && terraform -chdir=infra/terraform init
  -backend=false && terraform -chdir=infra/terraform validate` (`infra/AGENTS.md`, "Full verification"),
  with no credentials.
- zorzo-site: CI's sequence, `npm ci && npm run fetch-api && npm run build && npm run test:build &&
  npm run build:test && npm run test:edge && npx playwright test` (site `AGENTS.md`, "Commands";
  `.github/workflows/ci.yml`).

The reviewer reads every test file in the diff and finds no expected value changed. Three kinds of change are
allowed:
- a refactor that keeps every assertion;
- a new test an item asks for, or a test for a tooling fix (decision "Tooling");
- the values task 18's named items change (`tests/infra/test_systemd_units.py`, timeout and probe).

Three more checks prove "nothing changes" where no test can:
- **Site HTML:** `npm run build` on `main` and on the branch, then `diff -r` of the two `dist/` folders with
  hashed asset names normalized. Every page's HTML is identical except where an item says otherwise, for
  example a removed redundant `lang`. The result goes in `dist-diff.md` in this folder.
- **Terraform:** the `zone.tf` and `waf.tf` refactors and the SHA pins change no resource. The owner's
  `terraform plan` says `No changes.`; agents never run plan (`infra/AGENTS.md`). His verdict goes in
  `terraform-plan.md` in this folder.
- **Units, compose and CI:** `docker compose -f infra/compose.yaml config -q` passes
  (`tests/infra/test_compose.py` renders it), the unit tests in `tests/infra/` pass, and the infra PR's own
  CI run passes with the pinned actions.

### AC3

**Mark:** human review

**Scenario:** Given the task's PRs, when the reviewer lists their files, then each PR holds only its group:
- **zorzo-api, high tier:** `infra/`, `.github/`, `.gitignore`, and the `tests/infra/` changes those items
  need.
- **zorzo-api, medium tier:** code and tests outside `infra/`.
- **zorzo-site, medium tier:** `src/`, `tools/`, `docs/`, plus the small test edits a row carries (rule A).
- **zorzo-site, high tier:** `.github/`, `package.json` scripts, `AGENTS.md`.
- **zorzo-api records PR:** the site items' statuses and the task's done state.

Each PR's description names its tier ("Merge, by risk" in both `AGENTS.md`). The zorzo-site PRs name
F02-T28 and point to this plan.

## Contract

The contract doesn't change.

## Contract verification

Nothing to verify: the contract doesn't change.

## Inventory

**Tags.** **fix**: the cleanup the item suggests. **keep**: the item's own fix is "keep", "accept", "revisit
if …" or "a later task", and its condition isn't met. **obs?**: the code moved or is gone, and implementation
confirms (decision "Obsolete"). **tool**: a fix to a dev server or a test-run config, with a test (decision
"Tooling"). **named**: task 18's named item, behavior change approved.

Paths are relative to `docs/features/`. Site items' paths are in zorzo-site; an `assets/…` path recorded before
F05-T01 now lives under `src/scripts/` or `src/styles/` (decision "Moved code").

### zorzo-api: `infra/`, `.github/`, `.gitignore` (21)

- `02-transparency/tasks/03-snapshot-pull` (1):
  - L9 snapshots and retention units, `COMPOSE_FILE` as one path: say one file is supported (F05-T03 names
    one file per drop-in). **fix**
- `02-transparency/tasks/07-status` (3):
  - L20 `compose.yaml` `x-models-file` comment. **fix**
  - L23 `.env.example` `MODELS_FILE` comment. **fix**
  - L25 `.env.example` and the test helpers, paid chains on a sourced env. **fix**
    - The main fix is the `.env.example` line telling host runs to unset `MODELS_FILE` (rule A).
    - The helper edit rides along only if a test helper still inherits it.
- `02-transparency/tasks/10-owner-removal-and-review` (1):
  - L9 `compose.yaml` comment repeats `createsuperuser`. **fix**
- `03-evals/tasks/05-nightly-run-and-live-results` (6):
  - L9 `compose.yaml` `ingest`: the `entrypoint` the `evals` service has. **fix**
  - L40 nightly unit timeout comment (26 cases). **fix**, rewritten with the named timeout
  - L45 wait loop bound. **fix**
  - L47 `TimeoutStartSec` above the wait plus three runs. **named**
  - L50 `docker compose config -q` once before the loop. **fix**
  - L52 probe with `-U`/`-d`, or the container's health. **named**
- `03-evals/tasks/06-langsmith-snapshot-pull` (1):
  - L47 `apps/dashboard/AGENTS.md` and `.env.example` restate the LLD's key rule: point both to the LLD. The
    main fix is `.env.example`, and the dashboard `AGENTS.md` line rides along (rule A). **fix**
- `05-site-in-production/tasks/02-edge-on-cloudflare` (9):
  - L31 `zone.tf`: `ttl`/`proxied` into `locals`. **fix**
  - L32 `site-rebuild.yml`: split the long line. **fix**
  - L33 `waf.tf`: inline the ruleset id once F05-T02's recorded apply confirmed it. **fix**, or **keep** until
    then
  - L34 `site-rebuild.yml` concurrency comment. **fix**
  - L35 `site-rebuild.yml`: an `::error::` line when the hook URL is missing. **fix**
  - L36 `ci.yml` `hashicorp/setup-terraform` pinned by SHA (`v4.0.1`, the version running today). **fix**
  - L37 `ci.yml` `actions/checkout`, `astral-sh/setup-uv`, `actions/cache` pinned by SHA. Each pin is at the
    release its major tag resolves to today, with a version comment. **fix**
  - L38 `.gitignore`: widen the plan-export patterns under `infra/terraform/`. **fix**
  - L39 `infra/AGENTS.md`: tfvars and override files never hold credentials. **fix**

### zorzo-api: code no other cleanup's paths cover (20)

- `01-grounded-answers/tasks/07-conversation-and-language-edges` (1):
  - L109 `rag_api/main.py`: a test for `CHECKPOINT_POOL_CLOSE_S`. **fix** (new test in `tests/api/`)
- `01-grounded-answers/tasks/08-guard-decline-and-block` (1):
  - L148 `main.py` `_warm_up` re-raises `exceptions[0]`: raise the classifier's own error. **fix**
- `01-grounded-answers/tasks/09-answer-cache` (1):
  - L90 `rag_api/ask.py` `DEGRADED_TURN_WRITE_S` ("a note"). **keep**
- `01-grounded-answers/tasks/11-eval-harness-and-activation-gate` (1):
  - L89 `agent/memory.py` `in_memory()` docstring. **fix** (rule B)
- `02-transparency/tasks/14-model-eval-per-stage` (2):
  - L95 `config/rounds/models-*.yaml` header. **fix** (rule B)
  - L108 `packages/core/pyproject.toml` `pydantic>=2.12` (the lock has 2.14.4). **fix**
- `04-agent-and-defenses/tasks/01-tool-registry-and-tool-step` (8):
  - L7 `tools.py` tenacity ("revisit if"). **keep**
  - L10 `argument_model` ("so it stays"). **keep**
  - L23 `menu()`/`warm()`: concurrent cold reads, one in-flight read per key. **fix** (four tools now, not
    one)
  - L32 `domain.py` re-wrapped errors. **fix**
  - L36 an `elapsed_ms` helper in `rag_core/units.py`. **fix**; the main fix is in `tools.py`, and the
    `services/stream.py` and `rag_api/errors.py` call sites ride along (rule A)
  - L48 `ports` `DocumentInfo.source_url`. **obs?**
  - L58 the dead `Literal[None]` branch. **fix**
  - L70 an `info` log line for a tool left out. **fix**
- `04-agent-and-defenses/tasks/02-projects-search-and-contact-tools` (5):
  - L33 `Passage` narrowing through a common protocol in `ports`. **fix**, or **keep** if it needs agent state
    keys (task 27's files)
  - L35 `Menu` carries the scope. **fix**
  - L41 `documents()` fields ("an observation"). **keep**
  - L42 `ToolRegistry.menu` cold reads. **fix**, with L23 above
  - L64 `ToolScope.vectors` read-only. **fix**
- `04-agent-and-defenses/tasks/09-corpus-posts-on-the-blog` (1):
  - L24 `ingest/frontmatter.py` helper ("when a third validator needs it"). **keep**

### zorzo-api: domain tool code under `domains/**/*.py` (7)

- `04-agent-and-defenses/tasks/02-projects-search-and-contact-tools` (4):
  - L14 `list_projects` reads every document of the version. **fix**
  - L19 `search_corpus` wrap ("kept so"). **keep**
  - L28 `contact_options` path ("on purpose"). **keep**
  - L55 `list_projects` ignores `scope.kinds`: record the exemption in a comment. **fix**; the filter would
    change behavior and isn't done
- `04-agent-and-defenses/tasks/15-search-kinds-in-the-corpus` (3):
  - L12 duplicate `documents()` query. **fix**
  - L23 cold cache, sequential reads. **fix**, with F04-T01 L23
  - L24 a failing store drops the tool ("accepted by the plan"). **keep**

### zorzo-site (67)

- `01-grounded-answers/tasks/08-guard-decline-and-block` (2):
  - L134 `docs/lld.md` contact fallback. **fix**
  - L136 `docs/lld.md` synthesized-failure exception. **fix**
- `02-transparency/tasks/01-trace-page` (1):
  - L13 `tools/serve.py`: forward `HEAD` and the bare `/dash`. **tool**
- `02-transparency/tasks/14-model-eval-per-stage` (4):
  - L18 same-date order, now in `src/lib/blog.mjs`: document the tie-break. **fix**
  - L23 `docs/lld.md` "Blog" restates the results contract: point to zorzo-api's LLD. **fix**
  - L32 the run-date comment in `content.config.ts` and `docs/lld.md`. **fix**
  - L34 refusal wording in `checkResults`. **fix**, unless a test pins the text, which moves it to F02-T32
- `04-agent-and-defenses/tasks/04-tool-steps-on-site-and-trace` (2):
  - L40 `showClaims` `{key, render}` items. **fix**
  - L44 lazy `docTitles`. **fix**
- `04-agent-and-defenses/tasks/08-defenses-page` (1):
  - L23 a `dashUrl` helper. **fix**; the parametrized e2e link test rides along (rule A)
- `04-agent-and-defenses/tasks/09-corpus-posts-on-the-blog` (10):
  - L12 `AUTHOR`. **fix**
  - L13 the `updated` schema type. **fix**
  - L14 `BlogIndex` guards. **fix**
  - L15 `twinNames`. **fix**, unless it refuses a build that passes today, which moves it to F02-T32
  - L16 `corpusDir()`. **fix**
  - L18 a comment pointing at the ingest gate. **fix**
  - L43 caches keyed on mtime under `astro dev`. **tool**
  - L45 a misplaced doc comment. **fix**
  - L46 `src/content/figures/.gitkeep`. **fix**
  - L62 wrap only the parse step. **fix**
- `04-agent-and-defenses/tasks/12-dashboard-posts` (4):
  - L56 figures header comment. **fix**
  - L58 `widths`/`sizes` ("once figures are common"). **keep**
  - L62 per-language images ("a later task"). **keep**
  - L63 per-section crops ("if wanted"). **keep**
- `05-site-in-production/tasks/01-site-built-by-astro` (27):
  - **fix:**
    - L9 a `renderedHtml` helper (its build test rides along);
    - L10 `AUTHOR`;
    - L11 `BlogShell`;
    - L12 unused `LOCALES` (`otherLocale` now has an importer, so that half is **obs?**);
    - L13 `hreflang` key;
    - L14 the `lang` on `.doc`;
    - L15 a `redirect` prop;
    - L16 the `i18n` block, if `dist/` is identical;
    - L17 one comparator;
    - L18 a `Locale` type;
    - L19 the `fixed()` comment;
    - L20 `expectLang`;
    - L21 `PathHeading`;
    - L24 blog stylesheet split, with the dist check;
    - L28 comment;
    - L31 `fixed()` above 1e21;
    - L33 site `AGENTS.md`;
    - L35 comment;
    - L36 the `date` type.
  - **keep:**
    - L27 `headings.mjs` and `tests/build/helpers.mjs` ("if the helpers grow"; fixed assignment);
    - L29 ("accepted deviation").
  - **tool:** L23, L34, L39, L40, L41, all `tools/serve.py`.
  - **fix, high-tier PR:** L22 the telemetry variable in one place (`package.json`, `.github/workflows/ci.yml`).
- `05-site-in-production/tasks/02-edge-on-cloudflare` (3):
  - L10 `playwright.config.ts`: start the edge runtime only for its project. **tool**
  - L16 CI builds `dist-test/` twice ("needs the plan's CI line changed"; a frozen plan). **keep**
  - L21 `docs/lld.md` section 10, the settled deploy item. **fix**
- `05-site-in-production/tasks/06-home-page-below-the-brain` (4):
  - L9 `reveal.js` `disconnect()`. **fix**
  - L12 section name from `allowlist.mjs`. **fix**
  - L13 `PROJECTS` fields in one place. **fix**
  - L14 `fade` start value, with the dist check. **fix**
- `05-site-in-production/tasks/07-blog-series-on-the-brain` (5):
  - L9 single-pass slug check. **fix**
  - L10 `SeriesNav` falls back to the whole text. **fix**
  - L11 a comment on the hub texts. **fix**
  - L12 `AUTHOR` and a `PostRow` component. **fix**
  - L14 share the path and the writer with `pack_brain.py`. **fix**
- `05-site-in-production/tasks/08-career-strip-points-to-its-cards` (4):
  - L9 delegated listeners. **fix**
  - L10 attach `pointerdown` on show. **fix**
  - L11 `clamp` helper in `util.js`. **fix**
  - L14 one transition property per selector. **fix**

### Sent to F02-T32 (23)

These items are not decided now and not fixed (rule E). Each gets the status line from AC1.

**zorzo-api:**
- `04-agent-and-defenses/tasks/01-tool-registry-and-tool-step` L41: a stalled database would stop holding API
  startup past `TOOLS_WARM_UP_S`, and the tools would start cold.
- `04-agent-and-defenses/tasks/09-corpus-posts-on-the-blog` L33: the ingest would refuse a series name of only
  spaces.
- `04-agent-and-defenses/tasks/09-corpus-posts-on-the-blog` L34: the ingest gate would refuse more image
  markup (`<svg>`, `<picture>`, `data:image/` …).

**zorzo-site, `02-transparency/tasks/`:**
- `02-faq-and-narrative-on-the-site` L8: screen readers would stop reading the "> " before each FAQ question.
- `14-model-eval-per-stage` L17: the results table would show commit and config per row.
- `14-model-eval-per-stage` L21: the build would refuse a results file older than the round.
- `14-model-eval-per-stage` L22: `metricCell` would mark the decimal cap, and the LLD wording would change.
- `14-model-eval-per-stage` L24: "-0" would print as "0".
- `14-model-eval-per-stage` L33: the run column would get a UTC label.

**zorzo-site, `04-agent-and-defenses/tasks/`:**
- `04-tool-steps-on-site-and-trace` L11: an `ok` tool step with no time would show the bare label instead of
  "null ms".
- `04-tool-steps-on-site-and-trace` L19: a tool source would stop being a focusable button.
- `04-tool-steps-on-site-and-trace` L24: `.src-link` would get larger at 390 px.
- `09-corpus-posts-on-the-blog` L41: a fence line with an info string would stop closing a fence, which
  changes the sections a post has.
- `09-corpus-posts-on-the-blog` L42: the build would refuse a figure section that matches two headings.
- `09-corpus-posts-on-the-blog` L44: a one-part series would render no `<nav>`.
- `09-corpus-posts-on-the-blog` L64: the `search_corpus` step labels would change text.
- `12-dashboard-posts` L57: the trace figure would be recaptured narrower.
- `12-dashboard-posts` L59: the activity figure would be recaptured with more seeded traces.
- `12-dashboard-posts` L60: the status figure would be recaptured with a paid entry and uptime.
- `12-dashboard-posts` L61: the trace figure would be recaptured with a real intent.

**zorzo-site, `05-site-in-production/tasks/`:**
- `01-site-built-by-astro` L30: the `/pt/` redirect would keep the query string.
- `02-edge-on-cloudflare` L13: 404 pages would get `noindex` and lose their alternates.
- `02-edge-on-cloudflare` L14: the build would accept a flat `pt/404.html`.

### Totals

| Group | This task closes | Sent to F02-T32 | Moved to another cleanup |
| --- | --- | --- | --- |
| zorzo-api `infra/`, `.github/`, `.gitignore` | 21 | 0 | 0 |
| zorzo-api uncovered code | 20 | 3 | 3 to task 27, 1 to task 19 |
| zorzo-api domain tool code | 7 | 0 | 4 to task 27 |
| zorzo-site | 67 | 20 | 31 to task 21 |
| **Total** | **115** | **23** | **39** |

Of the 115:
- 92 are **fix**, the 2 **named** items and L33's conditional fix included;
- 14 are **keep**;
- 8 are **tool**;
- 1 is **obs?**.

The tags are this plan's reading. Implementation may move an item to **obs?**, or to "Sent to F02-T32", with
the reason, but never the other way without the owner.

### Moved to another cleanup

- **Task 19 (prose item, owner's rule B):** `01-grounded-answers/tasks/11-eval-harness-and-activation-gate` L91
  (activation and the eval set version). F01-T17 has since made activation compare the eval set version (LLD
  6.1), so the owner call is settled and task 19 closes the record as obsolete.
- **Task 27 (rule A and the fixed assignments):**
  - `02-transparency/tasks/14-model-eval-per-stage` L25 (`graph.py` with `nodes.answer_contract_step`);
  - `04-agent-and-defenses/tasks/01-tool-registry-and-tool-step` L12 (`graph.py` and `nodes.py`);
  - `04-agent-and-defenses/tasks/02-projects-search-and-contact-tools` L59 (with `prompts.fitting`) and L16
    (the mirrored-pair rule, with `pgvector_store`);
  - the model-facing tool description text: `02-projects-search-and-contact-tools` L46 (`list_projects`'s
    description), `09-corpus-posts-on-the-blog` L35 (`get_document`'s description), and
    `10-understanding-the-code-post` L19 (`KIND_LABELS`).
- **Task 21 (zorzo-site tests under `tests/build`, `tests/edge`, `tests/e2e`):**
  - `01-grounded-answers/tasks/08-guard-decline-and-block` L137, L156, L158, L159, L161;
  - `02-transparency/tasks/14-model-eval-per-stage` L12, L93 (a test against the results fixture);
  - `04-agent-and-defenses/tasks/09-corpus-posts-on-the-blog` L17, L63;
  - `05-site-in-production/tasks/01-site-built-by-astro` L25, L26, L32, L37, L38;
  - `05-site-in-production/tasks/02-edge-on-cloudflare` L9, L11, L12, L15, L17, L18, L19, L20, L22, L23,
    L24, L25;
  - `05-site-in-production/tasks/06-home-page-below-the-brain` L10, L11;
  - `05-site-in-production/tasks/07-blog-series-on-the-brain` L13;
  - `05-site-in-production/tasks/08-career-strip-points-to-its-cards` L12, L13.

### Out of scope

- **Closed already:** marked fixed, obsolete, dropped, done, recorded, accepted risk, or "Fix in F02-T<NN>"
  for another task.
- **Deferred to a named place:**
  - F01-T15's retention unit hardening, "to the VPS bootstrap task";
  - the production database role's `DELETE` grant;
  - the production compose follow-up.

  Their destinations are F05-T03 to F05-T05, not a cleanup.
- **Other cleanups' paths:**
  - zorzo-api `tests/` (`tests/infra/` included) is tasks 20 to 22's, except the edits a row here carries
    (rule A);
  - `tools/browser-check/` is task 22's;
  - zorzo-api `docs/`, corpus and eval-set text, and the root and app `AGENTS.md` files are task 19's.

## Decisions

- **Owner's rules.** The owner's decisions of 2026-12-10 for the seven cleanup plans are applied as written:
  - **one owner per row (rule A):** the task holding the main fix closes the whole row and may edit the small
    part in a sibling's file, and the PR merging second rebases;
  - **comment-only items:** they go to the area task (rule B);
  - **AC1:** amended (rule D);
  - **behavior changes:** sent to F02-T32 (rule E);
  - **late files:** in scope up to the plan commit (rule F);
  - **this task's areas:** the fixed assignments above.
- **Scope date.** Every `review-nits.md` under `docs/features/` is in scope, including those written after the
  count of 2026-12-08:
  - F02-T29 to F02-T31;
  - F04-T11 to F04-T15;
  - F05-T02, F05-T06, F05-T07 and F05-T08.

  F04-T12, F04-T15, F05-T02, F05-T06, F05-T07 and F05-T08 have items here. The inventory is fixed at the plan
  commit; a nit recorded later goes to a later cleanup.
- **Obsolete.** An item is obsolete when the symbol or file it names no longer exists on `main` and no file
  carried its behavior over, or when the case it describes can no longer happen. The status names the commit
  or file that removed it. The check is a `grep` for the symbol in the current tree, not memory.
- **Moved code.** An item recorded on a zorzo-site `assets/` path or on `tools/build_posts.py` is looked up by
  its symbol under `src/`; task 18 already named where `build_posts.py`'s behavior went. Found: it stays open
  and is fixed there. Not found: it is obsolete.
- **Behavior rule.** A fix that changes what a visitor sees (text, markup, accessibility, images) is not a
  cleanup. Neither is one that changes what a build or the ingest accepts or refuses, what the edge or the API
  answers, or what the API does at startup. Such an item goes to "Sent to F02-T32". Build error wording that
  no visitor sees is a cleanup unless a test pins it. When implementation finds a claimed item crosses this
  line, it moves the item there with the reason.
- **Tooling.** Fixes to the local dev server (`tools/serve.py`), the `astro dev` cache and the Playwright
  config are cleanups: no visitor reaches them. Each one gets a test case, in `tests/build/serve.test.mjs`,
  the build tests or the edge tests, written in the same row (rule A).
- **Named items.** The nightly unit gets a `TimeoutStartSec` above the bounded wait plus three runs of the 26
  cases (about 29 min each), and the comment states the arithmetic. The probe becomes
  `pg_isready -U zorzo -d zorzo -h localhost`, or the unit reads the `postgres` service's health status if
  compose gives it a healthcheck (one probe, not two). The values in `tests/infra/test_systemd_units.py`
  change with them, as approved.
- **`ingest` entrypoint.** `infra/compose.yaml` `ingest` gets `entrypoint: ["python", "-m", "rag_ingest"]` and
  keeps its default arguments in `command:`. A plain `docker compose run --rm ingest` runs what it runs today,
  and the documented `… ingest --activate` stops replacing the command. `tests/infra/test_compose.py` gains the
  assertion it already has for `evals`. If F05-T03's `compose.production.yaml` has the same service, it is
  aligned in the same PR.
- **SHA pins.** Each action in zorzo-api `ci.yml` is pinned to the commit of the release it runs today (the
  release its major tag resolves to, read with `git ls-remote` at implementation), with a `# vX.Y.Z` comment.
  That pins the versions without changing them. F05-T05's new actions are already pinned by its own plan.
- **Ordering with F05.** F05-T03, F05-T04 and F05-T05 (in progress, plans frozen) also change
  `infra/systemd/`, `.github/workflows/ci.yml` and `infra/AGENTS.md`. The infra PR is small and merges before
  F05-T05's launch step, which enables the nightly timer. Whichever PR merges second rebases. An item an F05
  change rewrote is re-read against the new text and marked obsolete if the case is gone.
- **Terraform.** The `zone.tf` and `waf.tf` refactors must give `No changes.` in the owner's plan. If the apply
  recorded in F05-T02's `terraform-plans.md` (unmerged on 2026-12-10) didn't confirm the ruleset id, L33 stays
  **keep** until it does.
- **Libraries.** The task builds no infrastructure piece and adds no dependency:
  - tenacity stays, since the item's "revisit" condition isn't met;
  - `unist-util-visit` and `hast-util-from-html` stay transitive until the helpers grow;
  - the `pydantic>=2.12` bound only states the version the lock already holds, 2.14.4.
- **PRs and commits.** Five PRs, in this order (AC3):
  1. zorzo-api `feature/f02-t28-infra-nits`, high tier: the `infra/`, `.github/` and `.gitignore` items, the
     `tests/infra/` changes they need, and their statuses. Commits by file: compose, `.env.example`, units,
     Terraform, workflows and pins, `.gitignore` and `infra/AGENTS.md`.
  2. zorzo-api `feature/f02-t28-code-nits`, medium tier: the uncovered code and domain tool items, and their
     statuses. Commits: `rag_api`, the tool registry and `ports`, the domain tools, ingest and config.
  3. zorzo-site `feature/f02-t28-site-nits`, medium tier: `src/`, `tools/` and `docs/`, plus the test edits
     the tooling rows carry. Commits by area:
     - `tools/serve.py`;
     - the blog components (`AUTHOR`, shell, row, heading);
     - `content.config.ts` and `src/lib/`;
     - the home, career, hub and answer scripts;
     - the site LLD.
  4. zorzo-site `feature/f02-t28-site-high-nits`, high tier: F05-T01 L22 (`package.json` and
     `.github/workflows/ci.yml`) and L33 (`AGENTS.md`).
  5. zorzo-api `docs/f02-t28-records`, low tier: the zorzo-site items' statuses, the "Sent to F02-T32" status
     lines, `dist-diff.md`, `terraform-plan.md`, the task's checkboxes and Status "done".

  Each diff goes through `simplify`, `code-review` high, and a `security-review` when it touches workflows,
  `infra/`, `tools/serve.py` or logs, before any push. Nits from those reviews go to this folder's
  `review-nits.md`.

## Files and interfaces

No interface changes for callers; signatures change only inside the modules named.

- **zorzo-api `infra/`:**
  - `compose.yaml`: `ingest.entrypoint`, the comments, and the `postgres` healthcheck if the probe uses it;
  - `.env.example`: comments;
  - `systemd/zorzo-nightly-eval.service`: `ExecStartPre` and `TimeoutStartSec`;
  - `systemd/zorzo-snapshots.service` and `systemd/zorzo-retention.service`: a comment;
  - `terraform/zone.tf`, `terraform/waf.tf`: `locals`;
  - `AGENTS.md`.
- **zorzo-api `.github/workflows/`:** `site-rebuild.yml` and `ci.yml`.
- **zorzo-api root:** `.gitignore`.
- **zorzo-api `apps/`:**
  - `apps/api/src/rag_api/main.py` (`_warm_up`), and the `rag_api/errors.py` call site of `elapsed_ms`;
  - `apps/dashboard/AGENTS.md`: one pointer line.
- **zorzo-api `packages/core`:**
  - `src/rag_core/tools.py`: `Menu`, `ToolRegistry.menu`/`warm`, `ToolSession`, `ToolScope`,
    `argument_model`;
  - `src/rag_core/domain.py` (`load_tools`, `build_registry`);
  - `src/rag_core/ports/__init__.py` (`Passage`);
  - `src/rag_core/units.py` (`elapsed_ms`), with the `services/stream.py` call site;
  - `src/rag_core/agent/memory.py` (docstring);
  - `pyproject.toml`.
- **zorzo-api `domains/zorzo/src/domain_zorzo/tools/`:** `list_projects.py`, `search_corpus.py`.
- **zorzo-api `config/rounds/`:** `models-*.yaml` headers.
- **zorzo-api tests:**
  - `tests/infra/test_systemd_units.py` and `test_compose.py`;
  - a new case in `tests/api/` for the pool close.
- **zorzo-site:**
  - `tools/serve.py`, `tools/hubs.py`;
  - `playwright.config.ts`;
  - `src/content.config.ts`;
  - `src/lib/` (`site.mjs` `AUTHOR`, `zorzo-api.mjs` `corpusDir`, `blog.mjs`);
  - `src/components/`: new `BlogShell.astro`, `PathHeading.astro` and `PostRow.astro`; changed `BlogIndex`,
    `BlogPost`, `CorpusPost`, `SeriesPage`, `SeriesNav`, `Results`, `HomePage`, `CorpusSection`;
  - `src/layouts/Base.astro`, `src/i18n/`;
  - `src/scripts/ui/` (`ask.js`, `career.js`, `reveal.js`, `disclose.js`, `hubs.js`, `util.js`);
  - `src/styles/styles.css`, `src/markdown/`, `src/content/figures/`;
  - `docs/lld.md`;
  - test edits carried by the rows above: `tests/build/serve.test.mjs`, the build test for `renderedHtml`,
    the defenses e2e test;
  - in the high-tier PR: `package.json`, `.github/workflows/ci.yml`, `AGENTS.md`.

## Existing tests that change

- **Named items:** `tests/infra/test_systemd_units.py` pins `TimeoutStartSec == "90min"` and the wait loop's
  text. Both change with the named items, as approved.
- **New or stronger tests:**
  - `tests/infra/test_compose.py` asserts `ingest.entrypoint`;
  - a zorzo-api test for `CHECKPOINT_POOL_CLOSE_S`;
  - the site build test that no `<h[1-6] id=` is left (F05-T01 L9);
  - one case per tooling fix in `tests/build/serve.test.mjs` and the edge tests.
- **Refactors that keep every assertion:** the defenses e2e test, parametrized by language for the link only.

## Data change

None.

## Documents updated

None in the plan commit. Nothing this task changes is recorded in zorzo-api's LLD or HLD; the nightly unit's
timeout and probe aren't there. The zorzo-site `docs/lld.md` items are corrections to match the code, and they
go in the zorzo-site PR, since the plan commit can't reach that repository.
