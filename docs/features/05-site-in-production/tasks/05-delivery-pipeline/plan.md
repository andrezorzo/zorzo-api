# Plan for F05-T05: Delivery pipeline

Task: [task.md](task.md) · Spec: [spec.md](../../spec.md) · PRD: [prd.md](../../prd.md)

Blocked by F05-T03 and F05-T04, which have approved plans and no code yet. The owner waived the stop, so this
plan builds on their plans and on T02's:

- **T02:** one Terraform root in `infra/terraform/`, applied only from the owner's machine and never in CI;
  `var.waf_rate_limit`, provisional 20 per 10 s, which this task sets; `site-rebuild.yml` stays as it is.
- **T03:**
  - the production compose `infra/compose.production.yaml`, with
    `image: ${IMAGE_REPO:-zorzo-api}/<target>:${IMAGE_TAG:-local}` per app service, `migrate` one-shot before
    the API and the dashboards, `restart: unless-stopped`;
  - the checkout `/opt/zorzo-api`, owned by `zorzo` (key-only SSH, groups `docker` and `sudo`), with the env
    file `infra/.env` at `0600`;
  - the idempotent `infra/provision.sh`, which installs every unit of `infra/systemd/` and leaves
    `zorzo-nightly-eval.timer` off through one constant;
  - health at `https://zorzo.dev.br/api/healthz`, logs in journald;
  - the WAF count factor, measured in T03's `edge-access.md` (AC2).
- **T04:**
  - production ingest with `DATA_PUBLISHER=r2`; a failed publish exits 1 with `publish_failed` and leaves the
    version active;
  - the `backup` image target and service, with `BACKUP_BUCKET`, `R2_BACKUP_WRITER_*` and `TELEGRAM_*`;
  - recovery with `python -m rag_backup restore --target-url URL [--key pg/<date>.dump]` into an empty database,
    after which the API recreates the `langgraph` schema;
  - the dumps at `zorzo-backups/pg/<UTC date>.dump`.

All the code goes to zorzo-api: the workflows, the VPS scripts, the smoke mode of the eval command, the
provisioning changes and the Terraform value. zorzo-site doesn't change. The production records go in this
folder.

## What is known

Checked on 2026-12-08, in the repository, the official docs or the release pages, as noted:

- **Releases at least two weeks old**, from their GitHub releases, each tag a commit (`git ls-remote`, no
  annotated tag object):

  | Action | Release | Date | Commit |
  | --- | --- | --- | --- |
  | `actions/checkout` | v4.4.0 (the major `ci.yml` uses) | 2026-07-20 | `11d5960a326750d5838078e36cf38b85af677262` |
  | `docker/login-action` | v4.8.0 | 2026-11-05 | `8aa5831fb8d48d8f76594c7ddde61ae58019f550` |
  | `docker/setup-buildx-action` | v4.4.1 | 2026-09-16 | `f87e5991a6d7451dcb8d9637bfbc97413f497069` |
  | `docker/build-push-action` | v7.4.0 | 2026-09-15 | `c3c9e263c25d99ce0380d002d59b67737d91b0dc` |

  The three Docker actions run on Node 24 since their v4/v7 majors, which needs runner 2.327.1 or later
  (GitHub-hosted runners have it). build-push-action 7.4.0's notes add a fix against workflow command injection
  in its metadata logs.
- **The ingest in production is three commands, not one** (`apps/ingest/src/rag_ingest/__main__.py`,
  `apps/evals/AGENTS.md`):
  - `rag_ingest --activate` with `APP_ENV=production` writes the candidate, then `activate` refuses it, since
    no linked passing eval run exists yet, and exits 1 with `activation_refused`;
  - the production sequence is `rag_ingest` (prints `{"summary": {"version": N, "status": "candidate", …}}`),
    then `rag_evals --version N` (exits 0 and links the run on a pass, 1 otherwise), then
    `rag_ingest --activate-version N`, which checks the gate of LLD "6.1 Corpus version" and publishes;
  - a failing eval run doesn't reject the candidate: it stays `candidate`, so it is never active.

  T03's owner step 12 (`run --rm ingest --activate` for the first ingest) would therefore stop at
  `activation_refused`. T03's plan is corrected for that line (owner's decision, 2026-12-08), and `infra/ingest.sh` (below) is the
  command for that step too, and `infra/AGENTS.md` says so.
- **The corpus is in the image.** `infra/Dockerfile`'s `base` copies `domains/` and `config/`, and the ingest
  reads the corpus from the package. So a corpus change can be ingested only by an image built from its commit.
- **Images:** four targets: `api` (also the `evals` service's image), `dashboard` (also `migrate` and
  `dashboard-admin`), `ingest` and `backup` (T04). The `api` target downloads its pinned rerank and guard
  models in a `RUN` after the source copy, so every commit downloads them again in the build. That costs build
  time, not correctness; the layering is left as it is.
- **Eval runs never use the answer cache and write nothing public** (`rag_core/evals/runner.py`,
  `apps/evals/AGENTS.md`), so a golden question asked by the eval command doesn't show on `/dash/` or count in
  the budget.
- **What each eval run costs** (`config/evals.yaml`, `apps/evals/AGENTS.md`, LLD section 9):
  - a full pre-release run: about US$0.10 (F02-T15's first full run), up to about US$0.30 at the paid entry's
    ceiling price, capped at `EVAL_RUN_BUDGET_USD` (US$0.50);
  - a nightly run: about US$0.01, capped at `NIGHTLY_RUN_BUDGET_USD` (US$0.05), so about US$0.30 a month;
  - one golden case on the paid entry: about 8k input and 1k output tokens of `openai/gpt-oss-120b`
    (US$0.10 / US$0.50 per Mtok), about US$0.0013. The eval judge would add about US$0.0001.
  - The OpenRouter key has about US$0.26 left of its US$0.80 limit (owner, 2026-12-08). The corpus folder
    changed in 8 merges over the last two weeks.
- **GitHub docs:**
  - `workflow_run` triggers only when the workflow file is on the default branch, and its `branches` filter
    matches the branch the triggering run ran on. A fork's pull request from a branch named `main` would
    match that filter, so the deploy also checks `event == 'push'` and the head repository. The payload fields
    (`head_sha`, `head_branch`, `event`, `head_repository`) are from the webhook payload reference, not re-read
    today.
  - Container packages: "When you first publish a package, the default visibility is private." Public images
    can be pulled anonymously. A push from a workflow with `GITHUB_TOKEN` links the package to the repository.
    The docs' own example pulls `ghcr.io/NAMESPACE/IMAGE_NAME/release:1.14.1`, so a nested name works.
- **OpenSSH** (`sshd(8)`, "AUTHORIZED_KEYS FILE FORMAT"): with `command="…"`, the client's command is ignored
  and passed in `SSH_ORIGINAL_COMMAND`. `restrict` turns off port, agent and X11 forwarding and the PTY, and
  `~/.ssh/rc`.
- **Docker Compose docs:** the default `.env` is read from the project directory, the folder of the first
  compose file, so `infra/.env` for `infra/compose.production.yaml`. A changed image reference changes the
  service's config, so `up -d` recreates it.
- **UptimeRobot's pricing page:** Free has 50 monitors at a 5-minute interval, HTTP and keyword monitors, and
  is "Good for personal and commercial projects". Email alerts on Free and no Telegram come from the LLD (6.10,
  F02), not re-read today.
- **Not verified, checked at implementation or in production:**
  - how long the four builds take with the GitHub Actions cache (the `api` target's model download runs on every
    commit), and the images' size on the VPS's disk with the previous tag kept;
  - whether the first push of each package from a workflow is private, as the docs say, so the owner flips it
    (owner step 6);
  - whether an UptimeRobot Terraform provider is maintained (not searched in depth; the verdict below doesn't
    depend on it);
  - whether Contabo keeps the IPv4 address across an OS reinstall (the rebuild drill, AC5).

## Criteria

### AC1

**Mark:** integration test and human review.

**Scenario:** Given `infra/deploy.sh` run in a temporary copy of the repository's `infra/` with stub `docker`,
`git` and `curl` commands that record each call and fail on cue:

- when every step passes, then the calls are, in order: the pull of the app images at the new tag, `run --rm migrate`, `up -d`, the health check, the smoke run; `infra/.env` holds the new
  `IMAGE_TAG`, keeps its other lines and its mode `0600`; the script prints `previous_tag=<old>` and exits 0;
- when the smoke run fails, then `IMAGE_TAG` and the checkout go back to the previous commit, `up -d` runs again,
  the health check runs again, the smoke run doesn't, and the script exits 1;
- when the health check never passes within `SMOKE_HEALTH_TIMEOUT` (shortened by an override the test sets),
  then it rolls back the same way, without the smoke run;
- when `migrate` fails, then no `up -d` runs, `IMAGE_TAG` and the checkout go back, and it exits 1;
- with `rehearse-rollback`, then it rolls back after `up -d` without the smoke run, and exits 1;
- when the previous tag isn't a 40-hex commit (`local`), then a failed smoke run exits 1 with no rollback;
- given a second run while the lock is held, then it waits on the lock.

Given `infra/ci-ssh.sh` with `SSH_ORIGINAL_COMMAND` set and a stub `git`, then `deploy <40-hex commit on main>`,
`deploy <commit> rehearse-rollback` and `ingest` start their script, and anything else exits 2 and starts
nothing: an empty command, a short or uppercase hash, a commit that isn't an ancestor of `origin/main`, an
extra word, `ingest x`, and a command with `;`, `$(…)` or a newline.

Given `deploys.md` in this folder, when the reviewer reads it, then it shows:

- a merge to `main` whose `deploy` run is green: the four images pushed with the commit tag; the VPS's log with
  `migrate` finishing before `up -d`; the health answer; the smoke run's report and summary; `docker compose ps`
  with every app container on the new tag;
- an anonymous `docker pull` of one image from a machine with no GHCR login;
- a `workflow_dispatch` run with `rehearse_rollback` on a new commit: the run red, the log restoring the previous
  commit, `docker compose ps` before and after showing the previous tag again, and the health answer after it.

**Planned test:**

- Integration, `tests/infra/test_deploy.py` (new; runs the script with `subprocess` and the stubs in
  `tests/infra/stubs/` on `PATH`):
  - "a passing deploy migrates before it starts the new containers";
  - "a failing smoke run restores the previous image";
  - "a failing health check restores the previous image without the smoke run";
  - "a failed migration changes no container";
  - "a rehearsal takes the rollback path";
  - "a previous tag that isn't a commit means no rollback";
  - "a second run waits for the lock".
- Integration, `tests/infra/test_ci_ssh.py` (new): "the deploy key starts only a deploy of a main commit or an
  ingest", one parametrized case per refused command.

### AC2

**Mark:** integration test and human review.

**Scenario:** Given `infra/ingest.sh` with the same stubs, where `docker compose run` of `ingest` prints a
summary line with `"version": 7`:

- when the eval run passes, then the calls are `ingest`, `evals --version 7`, `ingest --activate-version 7`, in
  that order, and the script exits 0;
- when the eval run exits 1, then no activation runs and the script exits 1;
- when the ingest exits 1 (a gate rejection), then no eval run starts and the script exits 1;
- when the activation exits 1 (a refused activation or `publish_failed`), the script exits 1.

Given `corpus-ingest.md` in this folder, when the reviewer reads it, then it shows a corpus merge whose `deploy`
run deployed the commit and then ran the corpus job: the ingest summary with the new version, the eval report
and summary (passed, `spent_usd`), the activation, and `https://zorzo.dev.br/data/manifest.json` naming the new
folder afterwards. The failing paths are proven by the tests above, not in production: a failing production
run would spend a full eval run on purpose.

**Planned test:** integration, `tests/infra/test_ingest_script.py` (new):

- "a passing eval run activates the version it ingested";
- "a failing eval run leaves the version inactive and fails";
- "a rejected ingest runs no eval";
- "a failed activation fails the script".

Supporting tests, not the proof (the smoke mode the deploy calls), in `tests/evals/test_smoke.py` (new; the
eval command as a subprocess against the fake provider server, as the nightly tests run it):

- "a smoke run passes on an answered case with valid citations from its expected sources";
- "a smoke run fails on a degraded or abstained case";
- "a smoke run fails when no expected source was retrieved";
- "a smoke run stores nothing and never calls the eval judge";
- "a smoke run calls the free entries before the paid one";
- "a smoke run refuses other options and a bad smoke file".

### AC3

**Mark:** document and human review.

**Scenario:** Given the task's PR, when the reviewer reads LLD section 9 and `infra/terraform/variables.tf`,
then:

- the `WAF_RATE_LIMIT` row sits next to the `RATE_IP_*` and `RATE_SESSION_*` rows, with the number `5 × F` and
  F quoted from T03's `edge-access.md`;
- `variables.tf`'s default for `waf_rate_limit` is the same number, and its description and comment no longer
  call it provisional.

Given `launch-values.md` in this folder, then it shows the reviewed `terraform plan` of that change with the
owner's verdict and date, and a burst of `waf_rate_limit + 5` requests to `https://zorzo.dev.br/api/healthz`
within 10 s from one address, with `429` starting at about the request the factor predicts.

### AC4

**Mark:** human review.

**Scenario:** Given `monitoring.md` in this folder, when the reviewer reads it, then it shows:

- the two UptimeRobot monitors (HTTP, 5 minutes, `https://zorzo.dev.br/` and
  `https://zorzo.dev.br/api/healthz`), each with the owner's email as its alert contact;
- a drill before launch: `docker compose stop api` for about 10 minutes, the health monitor's "down" email and
  then its "up" email after `docker compose start api`, with their times;
- `/dash/status` showing the uptime from the health monitor, after `UPTIMEROBOT_API_KEY` and
  `UPTIMEROBOT_MONITOR_ID` are set;
- the Telegram drill: `docker compose run --rm --no-deps -T -e BACKUP_BUCKET=zorzo-backups-drill backup dump`
  failing, the `backup_failed` message reaching the owner's Telegram, then a normal `backup dump` and the
  resolved message (screenshots of both, the journal lines, and the `log_events` rows by event name only).

### AC5

**Mark:** document and human review.

**Scenario:** Given the task's PR, when the reviewer reads HLD flows "6.3 Corpus ingestion and activation" and
"6.4 Change delivery with the eval gate", then each sentence matches the workflows and scripts built: the
corpus job after the deploy, the three ingest steps, CI without eval runs, the images by commit tag, the
restricted deploy key, migrations first, the smoke test and the rollback. They took the planned text in this
plan's commit ("Documents updated").

Given `rebuild.md` in this folder, then it shows the rebuild drill, timed step by step: the OS reinstalled
(owner's decision); the two phases of `infra/provision.sh`; `infra/.env` written from the owner's
offline copy; `docker compose up -d postgres`; the restore of the latest dump with `python -m rag_backup restore`;
the second phase bringing the stack up; the GitHub secrets updated for the new host key; a `deploy` run of
`main` passing its smoke test; and afterwards the same active corpus version and trace count as before the drill,
and a question answered on `https://zorzo.dev.br/`. Every command comes from `infra/AGENTS.md` "Rebuild", so
the record shows the procedure has no step outside the repositories but the secrets.

## Contract

The contract doesn't change: no route, stream event or table is created, changed or removed. The eval command
gains a mode and the VPS gains scripts ("Files and interfaces").

## Contract verification

Nothing to verify: the contract doesn't change.

## Decisions

**Libraries before our code**, one verdict per piece:

- **Build and push:** `docker/setup-buildx-action` 4.4.1, `docker/build-push-action` 7.4.0 and
  `docker/login-action` 4.8.0, each pinned by commit SHA (table above). One build step per target, with
  `cache-from`/`cache-to: type=gha,scope=<target>`, `platforms: linux/amd64` (the VPS) and the labels
  `org.opencontainers.image.source` and `org.opencontainers.image.revision`. They are Docker's maintained
  actions, and the gha cache keeps the `uv sync` and gitleaks layers between builds. Not used:
  - plain `docker build` and `docker push`, which give up the layer cache across runs;
  - `docker/metadata-action`: the only tag is the commit, one line.
- **SSH to the VPS:** plain OpenSSH from the runner, through `.github/scripts/ssh-vps.sh`, which writes the key
  and the host line from the secrets to a `0600` temporary folder and runs
  `ssh -o StrictHostKeyChecking=yes -o IdentitiesOnly=yes -o ServerAliveInterval=30`. Not used:
  - `appleboy/ssh-action`: third-party code that would hold the private key, and a Docker image pulled on every
    run, for one `ssh` command;
  - `webfactory/ssh-agent`: an agent for one key used once.
- **Signing:** none. cosign, and GitHub's build provenance attestations, need something on the VPS to verify
  them; the images come from a registry that only the main-branch workflow writes to, by commit tag, and a
  leaked deploy key can't push. Recorded in LLD section 1, "Delivery".
- **Deploying on the VPS:** two bash scripts run by the forced command. Not used:
  - Watchtower, or any agent that pulls on its own: it would deploy outside the smoke test and the rollback;
  - Kamal or similar deploy tools: their own proxy and zero-downtime model, which the HLD's non-goals leave out,
    and a Ruby toolchain for one host.
- **Serializing deploys and ingests:** `flock` (util-linux, in Ubuntu's base) on `/run/lock/zorzo-deploy.lock`,
  waiting up to `DEPLOY_LOCK_WAIT`. GitHub's `concurrency` alone can't do it: one group shared by both workflows
  keeps one pending run and cancels the older pending one, which could drop a corpus ingest.
- **The rollback's record of the previous image:** the `IMAGE_TAG` line in `infra/.env`, read before the deploy
  rewrites it, rather than retagging images as `live` and `previous`: `docker compose ps` then shows the commit
  each container runs, and the timers' `docker compose run` use the same tag.
- **Uptime monitors:** made by hand in UptimeRobot's dashboard. Two monitors don't justify another Terraform
  provider and its write key in `infra/terraform/.env`.

**The deploy workflow** (decision owned): `.github/workflows/deploy.yml`.

- **Trigger:**
  - `workflow_run` on `CI` `completed`, `branches: [main]`, with the job condition
    `conclusion == 'success' && event == 'push' && head_repository.full_name == github.repository`. A
    docs-only push runs no CI (its `paths-ignore`), so it deploys nothing.
  - `workflow_dispatch` with the boolean input `rehearse_rollback` (default false), on `main`.
  - The commit is `github.event.workflow_run.head_sha`, or `github.sha` on dispatch.
- `permissions: {}` at the top, and per job only what it needs. `concurrency: { group: deploy,
  cancel-in-progress: false }`: a newer pending run replaces an older pending one, which is fine, since the
  newer commit contains the older one and the corpus step diffs from the commit last deployed.
- **Job `build`** (`contents: read`, `packages: write`): checkout at the commit, buildx, GHCR login with
  `GITHUB_TOKEN`, then the four targets to `ghcr.io/andrezorzo/zorzo-api/<target>:<commit>`.
- **Job `deploy`** (needs `build`; `environment: production`; no token permissions):
  `ssh-vps.sh "deploy <commit>[ rehearse-rollback]"`, then it reads `previous_tag=` from the output into a job
  output.
- **Job `corpus`** (needs `deploy`): checkout with `fetch-depth: 0`; it runs
  `git diff --quiet <previous> <commit> -- ':(glob)domains/*/src/domain_*/corpus/**'` and calls
  `corpus-ingest.yml` (`workflow_call`, `secrets: inherit`) when it differs. A previous tag that isn't a commit
  (the first deploy after T03's VPS-built images, when T03's owner ran the first ingest by hand) skips it, with a
  notice in the run.
- **The environment `production`**, with deployment branches limited to `main`, holds `VPS_HOST`,
  `VPS_SSH_KEY` and `VPS_SSH_KNOWN_HOSTS`, so no other branch's workflow can read them.
- **Job timeouts:** `build` 45 min; `deploy` 210 min, since it may wait `DEPLOY_LOCK_WAIT` for an ingest.

**The corpus ingest workflow** (decision owned): `.github/workflows/corpus-ingest.yml`, with
`on: workflow_call` and `workflow_dispatch`. It has one job in `environment: production` with
`timeout-minutes: 300` (the lock wait plus an ingest of up to about 2 h), which runs `ssh-vps.sh ingest`. By hand it ingests with the image deployed, for a run
that failed for a passing reason (a provider down during the evals).

**The forced command** (decision owned): `infra/ci-ssh.sh`.

- It reads `SSH_ORIGINAL_COMMAND` and splits it on spaces only. It accepts:
  - `deploy <commit>`, or `deploy <commit> rehearse-rollback`, where `<commit>` matches `^[0-9a-f]{40}$`;
  - `ingest`.
- **For a deploy**, it runs `git fetch --quiet origin main`, then
  `git merge-base --is-ancestor <commit> origin/main`, `git checkout --quiet --detach <commit>`, and
  `exec infra/deploy.sh <commit> [rehearse-rollback]`. So the deploy script that runs is the new commit's.
- **For an ingest**, it runs `exec infra/ingest.sh`.
- Anything else prints `refused` and exits 2.
- **The key:** `infra/ci-deploy.pub` is committed (a public key). `infra/provision.sh` writes it to
  `/home/zorzo/.ssh/authorized_keys` as `restrict,command="/opt/zorzo-api/infra/ci-ssh.sh" <key>`, replacing
  any earlier line that ends in `zorzo-api-ci`, and leaving the owner's own key alone.

**The deploy script** (decision owned): `infra/deploy.sh <commit> [rehearse-rollback]`, run as `zorzo` in
`/opt/zorzo-api`, with `set -euo pipefail`.

- The body is one `main` function called on the last line, so bash has read the whole file before the rollback
  checks out another commit, which rewrites the file.
- **The steps, under `flock -w DEPLOY_LOCK_WAIT`:**
  1. **Previous:** read `IMAGE_TAG` from `infra/.env`. Its commit is the rollback target when it is 40 hex.
  2. **Tag:** write the new `IMAGE_TAG` (to a temporary file in `infra/`, `chmod 600`, then `mv` over
     `infra/.env`, keeping every other line). Check `IMAGE_REPO` is `ghcr.io/andrezorzo/zorzo-api`.
  3. **Pull:** `docker compose --profile ingest --profile evals --profile backup pull` of the app services. A
     failure restores the tag and the checkout and exits 1, with no container changed.
  4. **Migrate:** `docker compose run --rm migrate`. A failure restores the same way and exits 1. Its
     transaction per migration leaves the schema consistent, and migrations are backward compatible (LLD
     "Transactions").
  5. **Start:** `docker compose up -d --remove-orphans`. Its own `migrate` run finds nothing left to apply.
  6. **Health:** `curl -fsS --max-time 10 https://zorzo.dev.br/api/healthz`, every 5 s, until it answers `200`
     with `"status":"ok"`, up to `SMOKE_HEALTH_TIMEOUT`. It goes through the edge, as visitors and UptimeRobot
     do. A degraded mode still answers `200`, and the smoke run below catches it.
  7. **Smoke run:** `docker compose --profile evals run --rm --no-deps -T evals --smoke`, skipped with
     `rehearse-rollback`, which counts as a failure here.
  8. **On success:** print `previous_tag=<previous>`, remove the app images whose tag is neither the new nor the
     previous one, and log `deploy_succeeded` with `logger -t zorzo-deploy`.
  9. **On failure after step 5:** write back the previous tag, `git checkout --detach <previous>`, `up -d`, and
     the health check. The script exits 1, or 3 if the health check after the rollback fails too; UptimeRobot
     then emails as well. With no previous commit, it exits 1 with no rollback.
- The constants (`SMOKE_HEALTH_TIMEOUT`, `HEALTH_POLL`, `DEPLOY_LOCK_WAIT`, the image repository, the site URL)
  sit at the top. The tests set the timeout and the URL through environment overrides that the script reads
  with those defaults.
- **Units:** the deploy doesn't reinstall systemd units, which needs root. When `git diff --name-only` between
  the two commits touches `infra/systemd/` or `infra/provision.sh`, the script prints a `::warning::` line
  asking for `sudo infra/provision.sh`, which the run shows.

**The ingest script** (decision owned): `infra/ingest.sh`, under the same lock, on the deployed image:

1. `docker compose --profile ingest run --rm --no-deps -T ingest`. Its stdout line that starts with
   `{"summary"` is read with `jq` (`.summary.version`, `.summary.status == "candidate"`); the log lines around it
   are passed through. A non-zero exit stops the script with that code.
2. `docker compose --profile evals run --rm --no-deps -T evals --version <N>`. The report goes to stderr, so it
   is in the run's log. A non-zero exit stops it: the version stays `candidate`.
3. `docker compose --profile ingest run --rm --no-deps -T ingest --activate-version <N>`, which publishes.

Every line of the three commands reaches the run's log. The script prints a final `ingest: version <N> active`.

**The smoke test's golden question** (decision owned):

- It is `rag_evals --smoke` (LLD "6.12 Eval run", "Smoke run"), run in the new `evals` image.
- The case is `golden` `en-first-job`, in `domains/zorzo/src/domain_zorzo/evals/smoke.yaml`. It is in the owner's
  nightly subset, which left out the cases that were flaky in F02-T13's run 2, and its sources (`narrative-en`,
  `resume-en`) are the oldest in the corpus.
- **The pass rule** is the LLD's: an accepted outcome, valid citations, the language matched, a consistent trace,
  an expected source retrieved within `RERANK_TOP_N`, and no leak. There is no eval judge: the run's `verify` step
  already checked each published claim against its cited passages, and a judge would make every deploy depend on
  the paid credit.
- **Chain order:** the chains' own order, free entries first (as the probe), so the deploy spends only when every
  free entry of a stage fails, up to `SMOKE_RUN_BUDGET_USD`.
- **In the code:**
  - the eval config gains `smoke_run_budget_usd` (US$0.01);
  - `rag_core.evals` gains the smoke subset's loading and checks, beside the nightly subset's, and the smoke
    verdict;
  - `rag_evals`'s `__main__` gains `--smoke`, refused with every option but `--pause`.
- **Cost per deploy:** US$0 when Groq's or Google's free entries answer. The case takes about four model calls
  (`route`, `answer`, `verify`, with the guard, rerank and embeddings local) from the free quotas visitors share.
  The worst case is about US$0.0013, capped at US$0.01.

**`WAF_RATE_LIMIT`** (decision owned): 5 visitor requests per 10 s, so `waf_rate_limit = 5 × F`, with F from
T03's `edge-access.md` (1 or 2).

- The reasoning is in LLD section 9, next to the app's limits: a visitor sends one health check per page load and
  one request per question, and questions are held far lower by `RATE_IP_BURST` per `RATE_IP_WINDOW`. 5 leaves
  room for a reload and a retry. One address held at the limit costs at most 43,200 Function invocations a day,
  under half the Workers quota.
- If T03's record found one bucket shared by every visitor, T03's own decision stops the launch first, and this
  value waits for the owner's fix.
- The implementation writes the number in `variables.tf`'s default and LLD section 9, applies it from the owner's
  machine (T02's procedure) and records it in `launch-values.md`.

**The uptime monitors** (decision owned):

- Two HTTP monitors at 5 minutes, both alerting the owner's email:
  - `https://zorzo.dev.br/` proves the static site, which Pages serves while the VPS is down;
  - `https://zorzo.dev.br/api/healthz` through the edge proves the backend path: anything but `2xx` is down, so a
    degraded mode is up, and a database, Tunnel or edge failure is down.
- `UPTIMEROBOT_MONITOR_ID` is the health monitor's, so the `/dash` status and the ≥ 99% target (HLD section 3)
  measure the backend answering, the site's purpose.
- Each monitor costs one Function invocation every 5 minutes, 288 a day, and one WAF count every 5 minutes from
  UptimeRobot's addresses.

**Telegram from production:** the drill in AC4 opens and closes a real `backup_failed` through T04's job, so it
runs the alerts service, `alert_states` and the production bot token and chat id with no new code and no model
call. The API's own alert kinds share the same Alerter and the same two variables.

**Launch:**

- `infra/provision.sh` loses the constant that kept `zorzo-nightly-eval.timer` off, so its next run enables it
  with the others (owner's decision, 2026-12-08). That run is owner step 9, at launch.
- The unit's header comment and `apps/evals/AGENTS.md` stop saying "installed only at deploy time".

**Provisioning changes** (T03's script, extended):

- `jq` joins the packages.
- Step 8 runs `docker compose pull`, not `build`, when `IMAGE_REPO` is a `ghcr.io/` repository, so a rebuilt VPS
  runs the images CI built.
- A new step after step 4 installs the CI key line (above).
- `infra/AGENTS.md` gains "Delivery" (the workflows, a manual deploy, the rehearsal, a manual ingest, and reading
  a failed run) and "Rebuild" (AC5's order).

**Out of scope here:**

- an eval run per pull request (HLD "Risks and technical debt");
- a `log_events` row for deploys, which the LLD's catalog names: deploy results are in the GitHub run and the
  journal (`zorzo-deploy`);
- cleaning old GHCR versions, since public packages don't count against storage;
- the Dockerfile's layering for faster builds;
- zero-downtime deploys (HLD non-goals): the API is down for its restart, about a minute.

**Decisions taken with the owner** (2026-12-08, each as recommended):

- **The smoke test asks its golden question through the eval command's smoke mode in the new image** (A): no
  change to the API, nothing public written (no trace, no `/dash/` count, no answer cache), spending only when
  the free entries fail. Not chosen: a `SMOKE_TOKEN` through the live API, a new bypass of the bot check that
  writes a public trace on every deploy and hits the answer cache after the first.
- **HLD flow 6.4 changes to match what is built:** CI runs lint, types and tests against fakes; the eval gate
  runs at corpus activation and nightly; the owner runs the full eval set by hand before merging a prompt,
  model or retrieval change. The CI eval job becomes a debt line in HLD section 11 ("Documents updated").
- **The owner raises the OpenRouter key's limit before launch** (owner step 1), to cover about US$1.50 a month
  of nightly runs (its cap) plus the expected ingests, from the one-time US$10 credit, and batches corpus pull
  requests when he can. When the key runs out, an ingest's eval run stops on its budget, the version stays
  inactive and the workflow fails; deploys keep working.
- **The rebuild drill (AC5) reinstalls the production VPS's OS before launch**, not a second VPS: no visitors
  yet, it proves the real machine's procedure, and it costs nothing. The host key changes, so the known-hosts
  secret is updated in the drill.
- **T03's owner step 12 is corrected in T03's plan** (owner unfroze it for that line, 2026-12-08): ingest, then
  `rag_evals --version N`, then `--activate-version N`, the sequence `infra/ingest.sh` automates here.

## Owner steps outside the repositories

In order. Each is recorded where its criterion says.

1. **OpenRouter key limit** : raise it in OpenRouter's key settings.
2. **CI key:** `ssh-keygen -t ed25519 -N '' -C zorzo-api-ci -f ~/.ssh/zorzo-api-ci`. Send the `.pub` for
   `infra/ci-deploy.pub` in the code PR. The private file goes only into the secret below, then is deleted from
   the machine.
3. **GitHub environment:** zorzo-api → Settings → Environments → `production`, deployment branches "Selected
   branches" `main`. Its secrets:
   - `VPS_HOST`: the VPS's address;
   - `VPS_SSH_KEY`: the private key's contents;
   - `VPS_SSH_KNOWN_HOSTS`: the output of `ssh-keyscan -t ed25519 <vps>`, after checking that
     `ssh-keygen -lf -` of it shows the same fingerprint as `ssh-keygen -lf /etc/ssh/ssh_host_ed25519_key.pub`
     run on the VPS over the owner's own SSH session.
4. **VPS env:** add `IMAGE_REPO=ghcr.io/andrezorzo/zorzo-api` to `/opt/zorzo-api/infra/.env`, and leave
   `IMAGE_TAG` as it is (`local`).
5. **After the code PR merges:** `sudo /opt/zorzo-api/infra/provision.sh` installs the CI key line and `jq`.
   The nightly timer is enabled in step 9, not here.
6. **First deploy:** the merge's `deploy` run pushes the four packages, which start private, so its `deploy` job
   fails to pull. In GitHub → Packages, set each of `zorzo-api/api`, `dashboard`, `ingest` and `backup` to public
   (Package settings → Change visibility), then "Re-run failed jobs". Record it in `deploys.md`.
7. **Rehearsal:** on the next merge, run `deploy` by hand with `rehearse_rollback`, then once without (AC1).
8. **WAF:** read F in T03's `edge-access.md`, review the code PR's value, then `terraform plan -out=tfplan`,
   record the verdict in `launch-values.md`, `apply tfplan`, and run the burst (AC3).
9. **UptimeRobot:** with the existing account, or a new free one, create the two monitors with the owner's email
   as the alert contact. Put the read-only API key and the health monitor's id in `infra/.env`
   (`UPTIMEROBOT_API_KEY`, `UPTIMEROBOT_MONITOR_ID`). Run the outage drill and the Telegram drill (AC4).
10. **Rebuild drill**: follow `infra/AGENTS.md` "Rebuild", update
    `VPS_SSH_KNOWN_HOSTS` (and `VPS_HOST` if the address changed), and record it (AC5).
11. **Launch:** `sudo /opt/zorzo-api/infra/provision.sh`, which now enables `zorzo-nightly-eval.timer`. Check it
    with `systemctl is-enabled zorzo-nightly-eval.timer` in `monitoring.md`.
12. **The first corpus merge after launch** gives AC2's record.

## Files and interfaces

zorzo-api:

- `.github/workflows/deploy.yml` (new): jobs `build`, `deploy`, `corpus`.
- `.github/workflows/corpus-ingest.yml` (new): `workflow_call` and `workflow_dispatch`.
- `.github/scripts/ssh-vps.sh` (new): `ssh-vps.sh <command…>`, reading `VPS_HOST`, `VPS_SSH_KEY` and
  `VPS_SSH_KNOWN_HOSTS` from the environment. It prints neither the key nor the host line.
- `.github/workflows/ci.yml`: `shellcheck` over `infra/*.sh` and `.github/scripts/*.sh` (T03's step widened).
- `infra/deploy.sh`, `infra/ingest.sh`, `infra/ci-ssh.sh` (new), with the interfaces above.
- `infra/ci-deploy.pub` (new): the CI key's public half (owner step 2).
- `infra/provision.sh` (T03): `jq`; the CI key step; `pull` when `IMAGE_REPO` is GHCR; the nightly timer's
  exception removed.
- `infra/terraform/variables.tf`: `waf_rate_limit`'s default and description.
- `infra/systemd/zorzo-nightly-eval.service`: its header comment.
- `infra/AGENTS.md`: "Delivery", "Rebuild", and the scripts in "Full verification" (`shellcheck`).
- `config/evals.yaml`: `smoke_run_budget_usd: 0.01`.
- `domains/zorzo/src/domain_zorzo/evals/smoke.yaml` (new): `golden: [en-first-job]`.
- `packages/core/src/rag_core/evals/`: the eval config's `smoke_run_budget_usd`;
  `load_smoke_subset(domain, eval_set) -> dict[str, list[str]]`, with the checks above; `smoke_verdict(results)
  -> Verdict`.
- `apps/evals/src/rag_evals/__main__.py`: `--smoke`, with the run kind `smoke`, no judge and the chains' order.
- `apps/evals/AGENTS.md`: the smoke command and its cost; the nightly unit's line.
- `tests/infra/stubs/` (new): `docker`, `git`, `curl` stubs that append each call to a log file and fail on cue.
- `tests/infra/test_deploy.py`, `tests/infra/test_ci_ssh.py`, `tests/infra/test_ingest_script.py` (new).
- `tests/evals/test_smoke.py` (new).
- This folder: `deploys.md`, `corpus-ingest.md`, `launch-values.md`, `monitoring.md`, `rebuild.md` (records).

The `.github/` and `infra/` changes make the PR high risk, so the owner names it.

## Existing tests that change

- **`tests/infra/test_compose_production.py` (T03):** unchanged. Images still come from `IMAGE_REPO` and
  `IMAGE_TAG`.
- **The eval command's option tests** (`tests/evals/`): the refusals of `--nightly` with other options gain
  `--smoke` with them; nothing else changes.

## Data change

None in the repositories. Each deploy changes `IMAGE_TAG` in the VPS's env file, and each corpus ingest writes a
corpus version and its eval run, as the LLD describes.

## Documents updated

- `docs/hld.md`, flow "6.3 Corpus ingestion and activation": the corpus job runs after its commit's deploy, with
  the image just deployed; a manual re-run for a passing failure.
- `docs/hld.md`, flow "6.4 Change delivery with the eval gate":
  - CI runs lint, types and tests against fakes;
  - the eval gate is at activation and nightly, plus the owner's full run before a prompt, model or retrieval
    merge (owner's decision);
  - images by commit tag on public GHCR packages; the restricted deploy key; the smoke test (health through the
    edge, then the golden question through the eval command); the automatic restore.
- `docs/hld.md`, section 8 "Configuration and secrets": the CI secrets (deploy key, host key and address, in an
  environment only `main` can use), images pushed with the workflow's own token, and no secret in the images.
- `docs/hld.md`, section 11: the debt "no eval run per pull request" (owner's decision).
- `docs/lld.md`, "Where each fact lives": a row for delivery (the two workflows, the three VPS scripts,
  `infra/AGENTS.md`).
- `docs/lld.md`, section 1, libraries table: a "Delivery" row with the actions, OpenSSH, `flock` and the
  verdicts.
- `docs/lld.md`, section 3 "Security": a new "Deploy access" bullet (the restricted key, the forced command's
  rules, the host check, public images with no secret).
- `docs/lld.md`, section 6.10 "Alerts": `site_down`'s two monitors and what counts as down.
- `docs/lld.md`, section 6.12 "Eval run": a new "Smoke run" bullet (owner's decision).
- `docs/lld.md`, section 7 "Background processes":
  - a new "Deploy" row;
  - the "Ingest" row (existing, rule changed in place at this plan commit, as the LLD's convention asks): its
    trigger (the deploy's corpus job, or by hand), its three steps and each failure;
  - the "Nightly eval" row: enabled by provisioning from launch.
- `docs/lld.md`, section 9:
  - values: `WAF_RATE_LIMIT` moved next to the app's rate limits with its rule (`5 × F`); new
    `SMOKE_HEALTH_TIMEOUT`, `SMOKE_RUN_BUDGET_USD` and `DEPLOY_LOCK_WAIT`;
  - variables: `IMAGE_REPO` and `IMAGE_TAG`'s production values and writer; new `VPS_HOST`, `VPS_SSH_KEY` and
    `VPS_SSH_KNOWN_HOSTS`; `UPTIMEROBOT_MONITOR_ID` is the health monitor.
- `docs/lld.md`, section 12 "Open questions": `WAF_RATE_LIMIT` closed; the PR eval gate's noise band points to the
  HLD's debt line.
