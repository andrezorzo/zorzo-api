# Plan for F05-T22: CI flags dependencies with known vulnerabilities

Task: [task.md](task.md) · Spec: [spec.md](../../spec.md) · PRD: [prd.md](../../prd.md)

**Size: large** (a `plan.md`): it adds a workflow and an accepted-advisories file under `.github/` in both
repositories (high risk tier), changes both `AGENTS.md` files, adds a CI tool and bumps a dependency in each
repository. Each repository gets its own pull request; zorzo-site's records go in this folder.

"CI" in the criteria means the checks a pull request runs. The audit is a check of its own workflow, beside
zorzo-api's `CI` and zorzo-site's `CI` (decision "Its own workflow"). "Today's lockfiles" are `main` on 2026-12-18:
zorzo-api `uv.lock` and `tools/browser-check/package-lock.json`, zorzo-site `package-lock.json`.

## What is known

Checked on 2026-12-18 on this machine, against the public advisory databases (OSV, GitHub's advisory API, PyPI's
and npm's registries), with no key and no billable call:

- **uv 0.12.7** (the version `ci.yml` pins) has `uv audit`. It reads `uv.lock`, queries OSV, exits 1 on findings
  and takes `--ignore <id>` and `--ignore-until-fixed <id>` on the command line only. It prints "`uv audit` is
  experimental and may change without warning", its JSON output's schema is `"preview"`, and it reports no
  severity.
- **osv-scanner 2.7.1** (Google, released 2026-11-09; 2.8.0 is from 2026-12-17, too new), the
  `osv-scanner_linux_amd64` binary from the release, checked against the release's `osv-scanner_SHA256SUMS`
  (`fb7dab19a8bd9bbe5c3189f09d4b7ee1820c9553a23bac202648a56efd2f6ee8`), run here:
  - `scan source --recursive .` finds `uv.lock` (151 packages, dev group included),
    `tools/browser-check/package-lock.json` and zorzo-site's `package-lock.json` (554 packages, marked `(dev)`),
    and respects `.gitignore`. It also looks into the vendored three.js folders and finds no package there: the
    vendored copies are not audited.
  - Exit codes: 0 with nothing found, 1 with a finding, 127 on an error (a path it can't read).
  - The ignore list is a TOML file of `[[IgnoredVulns]]` entries with `id`, `effectiveUntil` (a date; the older
    `ignoreUntil` still works with a deprecation warning) and `reason`. A matching entry filters the advisory and
    its aliases and prints "… have been filtered out because: <reason>". An entry past its date filters nothing,
    so the advisory fails the run again. An entry that matches nothing prints "has unused ignores", without
    failing. `--config <file>` reads the file from any path, `.github/osv-scanner.toml` included.
  - It has no severity filter. An advisory with no severity (today's four orjson ones) is reported and fails
    like any other.
- **npm 11.12.1** `npm audit --package-lock-only` reports the same advisories with severities, has
  `--audit-level` and `--omit=dev`, and has no per-advisory exception. zorzo-site's only non-dev package is the
  root (`"prod": 1`): every dependency is a `devDependency`.
- **pip-audit 2.10.1** (PyPA, 2026-06-10) audits requirements, not `uv.lock` (it needs a `uv export` first), and
  takes exceptions only as `--ignore-vuln <id>` on the command line.
- **GitHub, both repositories:** public; Dependabot alerts off (`GET /repos/…/vulnerability-alerts` answers 404);
  Dependabot security updates off; no branch protection and no rulesets. Today's four orjson advisories are
  **unreviewed** in GitHub's advisory database (`type: unreviewed`, no affected package listed), so Dependabot
  alerts, which use reviewed advisories, would not raise them. OSV has them as `PYSEC-2026-4403` to `-4406`.
- **GitHub docs, not re-read today:** a scheduled workflow runs on the default branch; its failure notification
  goes to the user who last changed its cron line (the owner, who merges); a `workflow_dispatch` run's goes to the
  user who started it; Actions notifications default to email for failed runs only; scheduled workflows of a public
  repository are disabled after 60 days without activity in it.
- **Not verified:** whether GitHub's dependency graph reads `uv.lock` (the graph's SBOM endpoint answers 404 on both
  repositories), and whether GitHub warns before disabling an idle schedule.

**Today's advisories.** Both tools agree. Severities are GitHub's (CVSS 3), "none" where the advisory has none.

| Repository | Package (locked) | Advisories | Severity | Fixed in | Plan |
| --- | --- | --- | --- | --- | --- |
| zorzo-api | django 5.2.19 | GHSA-c7wh-8726-4mmj (SQL injection, `range` and `in` lookups) | critical 9.8 | 5.2.20 | bump |
| | | GHSA-fh3p-824r-m74q (GIS `RasterField` file creation) | high 8.8 | 5.2.20 | bump |
| | | GHSA-2q44-jvmf-fqjp, GHSA-6v66-qxmf-99r3, GHSA-hp5x-9rj6-742r, GHSA-863v-qwvv-xg3r, GHSA-q4vj-h54x-h77f | medium 2.7 to 6.1 | 5.2.20 | bump |
| zorzo-api | orjson 3.13.0 | PYSEC-2026-4403 (key hash collision in `loads`), -4404 (heap overflow in `dumps`), -4405 (use-after-free in `loads` of a released `memoryview`), -4406 (heap overflow in `dumps`, nested arrays) | none | no release | accept |
| zorzo-api | `tools/browser-check`: playwright | none | | | |
| zorzo-site | ws 8.21.0 (through wrangler 4.167.0 → miniflare) | GHSA-37g9-w4hg-h9qr (memory exhaustion by automatic pongs) | high 7.5 | ws 8.23.0; wrangler 4.171.0 | bump wrangler |
| zorzo-site | css-what 7.0.0 (through astro 7.4.13 → svgo 4.1.0 → css-select 6.0.0) | GHSA-4x64-245j-54h4 (raw delimiters re-emitted), GHSA-2xp8-p559-r942 and GHSA-9j36-46c5-8qff (stack exhaustion on deep nesting) | moderate 5.3 | css-what 8.1.0 only | accept |

- **Django 5.2.20** was released on 2026-12-02 (16 days old, so the two-week rule holds) and stays inside the
  dashboard's `django>=5.2,<6`. `uv lock --upgrade-package django==5.2.20`, run on a copy of the repository,
  changes only Django's three lines in `uv.lock`, and the scan of that lock finds only orjson.
- **orjson:** 3.13.0 (2026-10-07) is the latest release. PYSEC-2026-4403 covers 2.0.10 to 3.13.0, -4405 3.5.0 to
  3.13.0, and langgraph-checkpoint-postgres 3.2.1 requires `orjson>=3.11.5`, so no version is out of reach of all
  four. Read in the installed code: our code never imports orjson; the LangGraph checkpointer we use
  (`AsyncPostgresSaver`) doesn't call it, only LangGraph's `PostgresStore`, which we don't use; langsmith 0.14.17's
  serializer (`langsmith/_internal/_serde.py`) calls `dumps`, and our LangSmith sink feeds it the redacted run
  tree after the response (LLD section 1, "Tracing"); LiteLLM imports it only in its proxy server, which we don't
  run. The site isn't public yet, and F05-T23 audits both repositories before it is.
- **wrangler 4.171.0** (2026-12-03, 15 days old) is the first release outside the advisory's wrangler range
  (`3.108.0 - 4.170.0`). `npm install --package-lock-only --save-exact wrangler@4.171.0` on a copy of zorzo-site
  brings miniflare 5.20261201.0-beta, ws 8.23.1 and workerd 1.20261201.1, and the scan of that lock finds only
  css-what. Fallback: ws 8.23.1 alone (2026-11-27) through an npm `overrides` entry.
- **css-what:** svgo 4.1.0 (its latest) requires `css-what ^7.0.0` and `css-select ^6.0.0`; only css-what 8.1.0
  (2026-12-02) is fixed, and css-select 7.0.0 is the first to take css-what 8. No Astro release (7.5.2 is the
  latest) moves off svgo 4. svgo runs only at build, on the repository's own SVG files; nothing of it reaches a
  page.

## Criteria

### AC1

**Mark:** human review

**Scenario:**

- Given the task's pull request in each repository, when its first push holds the audit workflow and an accepted
  list with no entry, over today's lockfiles, then the `Dependency audit / audit` check fails and its log lists the
  advisories of the table above: in zorzo-api the seven Django ones (one critical) and the four orjson ones (no
  severity); in zorzo-site the ws one and the three css-what ones.
- When the next push adds the bump and the accepted entries, then the check passes, and its log shows each
  accepted advisory "filtered out because: <reason>".
- Given a copy of `.github/osv-scanner.toml` with every `effectiveUntil` set to yesterday, when the check's command
  runs on it locally with the pinned binary, then it exits 1 and lists the accepted advisories again.

The reviewer reads `dependency-audit-check.md` in this folder and finds, for each repository, the two runs' links
with the advisories each listed, and the local run's command, exit code and list. The accepted entries' reasons
are read in the diff of `.github/osv-scanner.toml` in each pull request.

### AC2

**Mark:** human review

**Scenario:** Given the audit workflow merged on `main` in each repository:

- when a day passes, then the Actions list shows a run of `Dependency audit` started by `schedule`;
- when a run started by hand with `rehearse_failure` scans without the accepted list, standing in for an advisory
  published after the last pull request, then it fails, listing the accepted advisories, and the owner receives
  GitHub's email for the failed run, with no pull request open.

The reviewer reads `dependency-audit-check.md` and finds, for each repository, the scheduled run's link, the
rehearsal run's link and the owner's confirmation that its email arrived (owner step 2).

## Contract

The contract doesn't change: no route, event, table, environment variable or `config/` value.

## Contract verification

None: the contract doesn't change.

## Decisions

**Libraries before our code**, one verdict per tool:

- **osv-scanner 2.7.1, the release binary, in both repositories: used.** One tool for `uv.lock` and
  `package-lock.json`, against OSV, which holds the PyPA (`PYSEC`), GitHub and npm advisories, unreviewed ones
  included. Its ignore list already has the three fields the task asks for, and it enforces the date: an expired
  entry fails the run again. It is downloaded and checked against its SHA-256 the way `ci.yml` installs gitleaks,
  so no third-party action runs in the job.
- **`uv audit`: not used.** No new tool, but experimental in uv 0.12.7, the version CI pins, with exceptions only as command-line
  flags (no reason, no date) and no severity. To look again when it leaves preview.
- **pip-audit: not used.** It audits requirements, so it needs a `uv export` step, and its exceptions are flags
  with no reason or date; OSV already serves the PyPA advisories it reads.
- **`npm audit`: not used.** It has severity levels, but no per-advisory exception: accepting one advisory would
  take a filter of our own over its JSON, or a wrapper (audit-ci's latest major is two days old). Its findings
  today equal osv-scanner's.
- **`google/osv-scanner-action`: not used.** Its reusable workflow uploads SARIF to code scanning and runs a
  container from a third party; one checked binary does the same scan.
- **Dependabot alerts: not used** (decision "Where a new advisory reaches the owner"). They miss unreviewed
  advisories, today's four orjson ones among them, and a dismissed alert would be a second list of accepted
  advisories beside `.github/osv-scanner.toml`.
- **Dependabot version and security updates: not used.** They open pull requests, the task's AC2 asks for news
  without one, and how often dependencies move is not this task's decision.

**The workflow:** `.github/workflows/dependency-audit.yml`, named `Dependency audit`, one job `audit`, the same in
both repositories but for how `actions/checkout` is pinned.

- **Its own workflow** rather than a job in `ci.yml`: zorzo-api's deploy (F05-T05) starts when `CI` passes on
  `main`, and an advisory published overnight against an untouched package must not stop an unrelated deploy;
  the schedule runs the scan without the test suite. A red audit still marks the pull request red, which is what
  the owner reads before a merge.
- **Triggers:** `pull_request` with `ci.yml`'s `paths-ignore` (a change to `.github/osv-scanner.toml`, a lockfile or
  the workflow still runs it); `schedule` daily at `23 9 * * *` (06:23 in Brasília); `workflow_dispatch` with a
  boolean input `rehearse_failure` (default false). No `push` trigger: the daily run audits `main`.
- `permissions: contents: read`; `concurrency` as in `ci.yml`; `timeout-minutes: 10`; checkout with
  `persist-credentials: false`. `actions/checkout` is pinned as each repository's `ci.yml` pins it: in zorzo-api
  `@11d5960a326750d5838078e36cf38b85af677262 # v4.4.0`, in zorzo-site `@v4`.
- **Install step:** `OSV_SCANNER_VERSION: 2.7.1` and `OSV_SCANNER_SHA256: fb7dab19…f6ee8` (the full hash above)
  in the step's `env`, `curl -fsSL --retry 3` of the release binary, `sha256sum -c`, then installed as
  `/usr/local/bin/osv-scanner`. A wrong hash stops the job before any scan.
- **Scan step:** `osv-scanner scan source --config .github/osv-scanner.toml --recursive .`, so a lockfile added
  later is audited with no change here. With `rehearse_failure` true it runs without `--config`, so every accepted
  advisory fails the run; the input reaches the script through `env`, never interpolated in it. The scanner's own
  exit code is the step's.
- **Upgrading osv-scanner** is a hand change of both values in both repositories, to a release at least two
  weeks old, as with gitleaks; Dependabot can't see a binary pinned this way.

**What fails the build:**

- **Threshold: every advisory fails** (decision "The threshold"), whatever its severity or with none, which is
  what osv-scanner does with no filter.
- **Dev-only dependencies are audited.** zorzo-api's dev group (pytest, ruff, mypy and the rest) runs in CI and on
  the owner's machine, where `infra/.env` holds the keys; zorzo-site's dependencies are all dev ones and run in CI,
  on Pages' build and on the owner's machine, so leaving dev out would audit nothing there.
- **A scanner error fails the run** (exit 127: OSV unreachable, an unreadable file, a broken accepted list). The
  run is started again by hand; a daily run that fails this way emails the owner a false alarm, accepted.

**How an advisory is accepted:** an entry in `.github/osv-scanner.toml` of the repository:

- `id`: the id osv-scanner prints (it matches the aliases too), with the aliases in a comment above the entry;
- `reason`: why it is accepted (no fixed release, or the fix only in a major that a dependent doesn't allow yet;
  where the package runs and what reaches it, as read in the installed code) and what would end it;
- `effectiveUntil`: at most 30 days ahead. On that date the daily run fails again, which reaches the owner
  (AC2's channel), and the entry is looked at anew: bumped, or renewed with a new date and what was checked.
- The file lives in `.github/`, so a change to it is high risk tier: accepting a vulnerability is the owner's
  call, and he reads it by name before the merge. The file's header comment says this format.
- An entry whose advisory no longer matches (bumped, withdrawn) is removed in the pull request that ends it; the
  "unused ignores" line in the log shows any left behind.
- A complete entry (all three fields) is checked in review, not by a check of our own.

**Today's advisories** (table in "What is known"; approved by the owner as written, 2026-12-18):

- **Django: bump** to 5.2.20 in `uv.lock` only; the dashboard's `django>=5.2,<6` stays. It fixes all seven.
- **orjson: accept** the four, until 2027-01-17, with the reason: no fixed release, and every release
  langgraph-checkpoint-postgres accepts is affected; our code never calls orjson; the one caller that sees
  visitor text is langsmith's serializer, over the redacted run tree, after the response; the site isn't public
  yet, and F05-T23 audits before it is.
- **ws: bump wrangler** to 4.171.0 (exact pin, as now), which brings ws 8.23.1. `wrangler.toml`'s
  `compatibility_date` stays `2026-11-23`, so the production function's runtime doesn't change; only the local
  runtime of the edge tests moves to workerd 1.20261201.1. If the edge tests fail on 4.171.0, the implementer keeps
  wrangler 4.167.0 and adds `"overrides": { "ws": "8.23.1" }` to `package.json` instead, without stopping, and
  records which one in `dependency-audit-check.md`.
- **css-what: accept** the three, until 2027-01-17, with the reason: build-time only, through Astro's svgo, on the
  repository's own SVG files; the fix needs css-what 8, which svgo 4.1.0's `css-select ^6` doesn't take, so an
  override would cross a major under svgo; it ends when Astro or svgo moves to css-select 7.

**Cases the plan decides:**

- **A new advisory on an unrelated pull request** fails that pull request's audit. The fix (a bump, or an accepted
  entry the owner approves) goes in its own pull request, and the other one is rebased on it.
- **A fix only in a new major** of a direct dependency is a task of its own; meanwhile the advisory is accepted.
- **A fix newer than two weeks:** the advisory is accepted until the fix is two weeks old, then bumped; the owner
  may waive the wait for a high or critical advisory in code that runs in production (decision "A fix newer than
  two weeks").
- **A merge whose lock no pull request audited** (two pull requests, each moving a different package) is audited
  by the next daily run.
- **An idle repository:** GitHub disables a public repository's schedule after 60 days without activity; the
  owner turns it on again. Accepted risk, in `residual-risk.md`.
- **The vendored three.js copies** (zorzo-site `src/vendor/three/`, zorzo-api's dashboard) carry no lockfile entry
  and are not audited. Accepted risk, in `residual-risk.md`; a new three.js is already a reviewed, hand-made change.
- **Out of scope:** the Docker base image and its system packages, the gitleaks binary, the Terraform providers'
  lock and the pinned actions. Named in `residual-risk.md` for a later task.

**Decisions the owner closed** (2026-12-18, each with the plan's recommendation):

- **The threshold: (a) every advisory fails**, whatever its severity or with none, and each is fixed or accepted.
  Why: osv-scanner does this with no filter of our own, and an advisory with no severity (today's four orjson
  ones; most PyPA ones carry none) would have to fail anyway to stay safe; the price is an entry for each
  moderate advisory nobody fixes. Rejected: (b) only high and critical fail (CVSS 7 or more), moderate and low
  printed: a filter of our own over osv-scanner's JSON plus a rule for advisories with no severity, which today
  would spare only the three css-what entries.
- **Where a new advisory reaches the owner between pull requests: (a) the daily scheduled audit on `main`**: a new
  advisory fails it, and GitHub emails the owner for the failed run; nothing to switch on in the repositories.
  Why: it sees every advisory OSV holds, unreviewed ones included, and the accepted list stays one file.
  Rejected: (b) (a) plus Dependabot alerts in both repositories: an email per new alert that would still arrive
  with the schedule disabled, but duplicated, blind to unreviewed advisories, and with its dismissals as a second
  accepted list; (c) Dependabot alerts alone: misses today's orjson advisories, so it doesn't meet AC2 for them;
  (d) Telegram, the server's alert channel: a bot token as a GitHub secret, for a CI job.
- **A fix newer than two weeks: (a) the two-week rule holds for security fixes too**: the advisory is accepted
  until the fix's release date plus 14 days, then bumped. **With (b) as the owner's waiver:** for a high or
  critical advisory in code that runs in production, the owner may grant an immediate bump of the fix, per
  advisory, in the pull request. Why: the rule guards against a compromised or broken fresh release, and the
  waiver keeps it from holding a serious hole open in production. Rejected: (b) as the rule (any patch release of
  the locked line that fixes an advisory bumped at once). Today neither applies: the Django and wrangler fixes are
  16 and 15 days old. The rule and the waiver go in both `AGENTS.md` files.

## Owner steps outside the repositories

1. Check github.com/settings/notifications, section "Actions": email on, for failed workflows (GitHub's default).
2. Confirm in `dependency-audit-check.md`, or in the chat, that the rehearsal run's failure email arrived, for each
   repository.
3. Read and authorize both pull requests by name (high tier).

Dependabot alerts stay off (decision "Where a new advisory reaches the owner").

## Files and interfaces

zorzo-api:

- `.github/workflows/dependency-audit.yml` (new): the workflow above.
- `.github/osv-scanner.toml` (new): the header comment with the entry format, and the four orjson entries.
- `uv.lock`: Django 5.2.19 → 5.2.20 (`uv lock --upgrade-package django==5.2.20`).
- `AGENTS.md`, "Secrets, costs and dependencies": a bullet "Known vulnerabilities" (the workflow, every lockfile,
  every advisory fails, a bump with a release two weeks old or an entry with id, reason and a date at most 30 days
  ahead, the owner's waiver for high or critical advisories in production code, unused entries removed). Written
  in the plan commit, with the HLD and LLD updates.
- `docs/features/05-site-in-production/tasks/22-dependency-audit-in-ci/dependency-audit-check.md` (new): AC1's and
  AC2's runs, the local expiry run, the ws path taken, the owner's email confirmation.
- `…/22-dependency-audit-in-ci/residual-risk.md` (new): the idle schedule, the vendored three.js, the out-of-scope
  pieces.

zorzo-site:

- `.github/workflows/dependency-audit.yml` (new): the same workflow, `actions/checkout@v4`.
- `.github/osv-scanner.toml` (new): the header comment and the three css-what entries.
- `package.json` and `package-lock.json`: wrangler 4.167.0 → 4.171.0 (or, as the fallback, the `ws` override).
- `AGENTS.md`, "Dependencies": the same rule as zorzo-api's "Known vulnerabilities" bullet, the waiver included,
  pointing to zorzo-api's LLD for the tool.
- `docs/lld.md`: the changes in "Documents updated" below.
- `.github/workflows/ci.yml`: the comment that calls `browser-tests` "the one check to read before a merge" says
  it is this workflow's, beside `Dependency audit`.

**Commit order, so AC1's red run happens in real CI:** in zorzo-api, the plan commit holds this plan, `task.md`'s
Status and the document updates (`AGENTS.md`, `docs/hld.md`, `docs/lld.md`). In zorzo-site, the first commit of
the task's pull request holds its document updates: `AGENTS.md` "Dependencies" and `docs/lld.md` (the wrangler row
at 4.171.0 and the audit pointer, "Documents updated" below); if the fallback is taken, the bump's commit changes
the wrangler row to the `ws` override. In each repository, after the whole diff is reviewed, the first push holds
those commits, the workflow and the accepted list with its header and no entry; the pull request is opened, and its
description says the first audit is red on purpose. Once that run has failed, the commit with the bump and the
entries is pushed. Nothing unreviewed is pushed.

## Existing tests that change

None. zorzo-site's edge tests (`npm run test:edge`) run unchanged on wrangler 4.171.0's local runtime; CI runs them
on the pull request.

## Data change

None.

## Documents updated

The zorzo-api items below are written in the plan commit (the LLD items marked planned, F05-T22); the task's pull
request flips them to existing.

- `docs/hld.md`, flow "6.4 Change delivery with the eval gate": a pull request on either repository also runs the
  dependency audit, which runs every day on `main` too, and a new advisory reaches the owner as a failed run's email.
- `docs/lld.md`, "Where each fact lives": a row "Accepted advisories (id, reason, date to look again)" owned by
  `.github/osv-scanner.toml` in each repository.
- `docs/lld.md`, section 1, libraries table: a "Dependency audit (F05-T22)" row: osv-scanner 2.7.1, the release
  binary checked by SHA-256, `--recursive` over each repository, every advisory fails, dev dependencies included;
  the verdicts on `uv audit`, pip-audit, `npm audit`, the osv-scanner action and Dependabot.
- `docs/lld.md`, section 7 "Background processes": a "Dependency audit" row: the daily schedule and the pull
  request trigger, what fails the run, the rehearsal input, and the email on failure.
- zorzo-site `docs/lld.md`, section 1 "Stack": the wrangler row moves to 4.171.0 and workerd 1.20261201.1, with
  `compatibility_date` kept at `2026-11-23` and why (or notes the `ws` override, if the fallback is taken); a row
  pointing to zorzo-api's LLD for the dependency audit. Not done in the plan commit: the implementer writes it,
  through the `lld` skill's update mode, in the first commit of zorzo-site's pull request ("Commit order").
- `AGENTS.md` (both repositories): listed in "Files and interfaces". zorzo-api's changes in the plan commit;
  zorzo-site's in the first commit of its pull request, with its LLD. "Full verification" doesn't change: the
  audit runs only in CI, so no machine needs the binary.
