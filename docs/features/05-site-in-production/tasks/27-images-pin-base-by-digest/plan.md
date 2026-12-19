# Plan for F05-T27: The images pin their source images by digest

Task: [task.md](task.md) · Spec: [spec.md](../../spec.md) · PRD: [prd.md](../../prd.md)

**Size: not small** (a `plan.md`). It changes `infra/Dockerfile`, `infra/compose.yaml` and `.github/` (a new
`dependabot.yml`, `ci.yml`'s service image), all in the high risk tier, so the owner names the pull request. It also
sets an LLD rule that later tasks keep. It touches one repository (zorzo-api), adds no package dependency, and
creates or changes no route, event, table, environment variable or configuration value.

## What is known

Checked on 2026-12-19 by reading only, with no key and no billable call. Digests were read with `docker buildx
imagetools inspect` (manifests only, no layers pulled). Each is the digest of the tag's **multi-arch index**, so one
reference serves amd64 (the VPS, CI) and arm64.

- **Every image reference in the repository today** (`main` at `9d698698`), all by tag only:
  - `infra/Dockerfile`: `FROM python:3.13-slim AS base`, and `base`'s `RUN
    --mount=from=ghcr.io/astral-sh/uv:0.12.7,source=/uv,target=/usr/local/bin/uv uv sync --frozen --no-dev`
    (F05-T26). No `COPY --from=` names an image (F05-T26's test).
  - `infra/compose.yaml`: `postgres` (`pgvector/pgvector:pg17`) and `ollama` (`ollama/ollama:0.40.17`). Every other
    service has `build:`.
  - `.github/workflows/ci.yml`: the `check` job's service `postgres`, `pgvector/pgvector:pg17`. No other workflow
    runs a container image; the actions are pinned by commit SHA already.
  - `infra/compose.production.yaml` doesn't exist on `main`: F05-T03 (in progress, another session) creates it. Its
    frozen plan gives its app services `build:` plus `image: ${IMAGE_REPO:-zorzo-api}/<target>:${IMAGE_TAG:-local}`,
    keeps "the local file's pinned images" for `postgres` and `ollama`, and pins `cloudflared` by digest
    (`cloudflare/cloudflared:2026.11.2@sha256:55c7e3e8…`).
- **The images, their digests and their age:**

  | Reference today | Pushed | Index digest | Notes |
  | --- | --- | --- | --- |
  | `python:3.13-slim` (same index as `3.13-slim-trixie`) | rebuilt 2026-12-19 | `608ead88b4be5e5f73e861b3fc7cc07076c9565a907051140a252e4d7be36534` | Python 3.13.18, Debian snapshot of 2026-12-17; under two weeks old |
  | the same tag, its previous value | 2026-11-28 to 2026-12-19 | `168d3a5d10f2152f8e8d77b6843ac82c22a846cfefeef7afdf9aa630404e82a7` | Python 3.13.18, amd64 built 2026-11-24 from Debian's 2026-11-22 snapshot; still resolves |
  | `ghcr.io/astral-sh/uv:0.12.7` | released 2026-08-27 | `95f2aa1fe59274951cfe9b0cbc7972e879ff1004bc8945d130a32eb0dbd85945` | the digest F05-T26 recorded on 2026-12-18 |
  | `pgvector/pgvector:pg17` | 2026-12-08 | `5b07d56d9dff59b4dcfa6bb385f1870c9c4a2f30389bab4444e8d361e0739061` | now pgvector **1.0.0** on trixie; under two weeks old |
  | `pgvector/pgvector:0.8.7-pg17-bookworm` (= `0.8.7-pg17`) | 2026-11-12 | `b513c48566e4777cd3370451400000c78eda6a08131d68f4c31d4a76f27bd8fd` | pgvector 0.8.7, Postgres 17.12, bookworm |
  | `ollama/ollama:0.40.17` | 2026-11-21 | `ccc42bcd3d5fcf7ab0d532b300382154e1a4da56fc666bdb313b78ebdd912754` | |

  - `python:3.13-slim` was re-pushed three times today; in the last two months the gaps between pushes ran from 4 to
    21 days (docker-library's `repo-info`, history of `repos/python/remote/3.13-slim.md`).
  - `pg17` moved from pgvector 0.8.7 to 1.0.0 on 2026-12-08 with no change in this repository: since then CI's
    Postgres runs 1.0.0 while the local stack, pulled earlier, runs 0.8.7 on bookworm (`zorzo-postgres-1` runs image
    `b513c485…`, read in the container: `VERSION_CODENAME=bookworm`, `vector--0.8.7.sql`). This is the risk the task
    names, already happening.
  - The local `zorzo-ollama-1` runs `ccc42bcd…`, the digest above.
- **BuildKit takes `tag@digest` in a mount.** A probe build (`FROM python:3.11-slim-bookworm`, `RUN
  --mount=from=ghcr.io/astral-sh/uv:0.12.7@sha256:95f2aa1f…5945,source=/uv,target=/usr/local/bin/uv uv --version`)
  resolved the reference by digest and printed `uv 0.12.7`.
- **Dependabot, read in dependabot-core's source** (`main` at `f34ccb45`):
  - The `docker` ecosystem parses Dockerfiles by `FROM_LINE` only (`docker/lib/dependabot/docker/file_parser.rb`):
    `FROM [--platform=…] <image>[:tag][@sha256:<digest>]`. It never reads `RUN --mount=from=` or `COPY --from=`, so
    it can't see the uv mount. It reads YAML only when it looks like a Kubernetes resource.
  - The `docker-compose` ecosystem (`docker/lib/dependabot/docker_compose/`) reads each service's `image:` (with
    `tag@sha256`, YAML anchors allowed, a `${VAR:-default}` taken at its default) in files matching
    `(docker-)?compose(-\w+)?(\.[\w-]+)?\.ya?ml`, so both `compose.yaml` and `compose.production.yaml`.
  - Neither reads a workflow's `services:` images.
  - With a digest beside the tag, the update checker proposes a new digest when the same tag is re-pushed
    (`digest_requirement_up_to_date?`), held back while the tag's push is inside the `cooldown`; a tag bump gets the
    new tag's digest. GitHub's options reference lists `cooldown.default-days` for both ecosystems (not the per-semver
    keys).
- **Renovate, read in its source** (`lib/modules/manager/dockerfile/extract.ts`): it reads `FROM`, `COPY --from=` and
  `RUN --mount=…from=`, and its GitHub Actions manager reads service images. It runs as the Mend app (a third party
  with write access to the repository) or as a self-hosted workflow with a token.
- **The repository has neither** `.github/dependabot.yml` nor a Renovate config. F05-T22 left Dependabot version
  updates out of its own decision ("how often dependencies move is not this decision"). Dependabot version updates
  need only the config file; alerts stay off (F05-T22).
- **uv moves in two places:** the Dockerfile's mount tag and `ci.yml`'s `astral-sh/setup-uv` `version: "0.12.7"`.
- **Neighbors on the same files:** F05-T04 (in progress) adds a `backup` stage `FROM base` and, likely, a compose
  service with `build:`; neither names an image. F05-T05 (planned) builds the targets in CI with
  `docker/build-push-action`, which resolves pinned references like any build.

## Criteria

### AC1

**Mark:** unit test, backed by a one-time check recorded in this folder (`image-check.md`).

**Scenario:**

- Given `infra/Dockerfile`, when every stage's `FROM` source, every `COPY --from=` source and every `RUN` mount's
  `from=` value is read, then each one that isn't a stage defined earlier in the file is
  `<image>:<tag>@sha256:<64 hex>`.
- At least the `base` stage's `FROM` and its uv mount are among them, so the check isn't empty.
- Given the pinned references, when each is resolved and `dashboard` is built from this branch, then each resolves to
  a multi-arch index with a `linux/amd64` image, and the build pulls the base image and uv by digest.

**Planned tests:**

- Unit test, `tests/infra/test_dockerfile.py`, `test_every_image_the_dockerfile_takes_is_pinned_by_digest`:
  - a helper, `dockerfile_image_references()`, walks `stage_names()` in order and, per stage, reads the `FROM` line's
    source (skipping a `--platform=` token) and, from `stage_instructions(name)`, each `COPY --from=` source and each
    `--mount=` option's `from=` key (comma-separated `key=value` pairs, any position, any number of mounts);
  - a reference that is the name of an earlier stage is skipped;
  - each remaining reference matches `PINNED_IMAGE`, `^[^@\s]+:[\w][\w.-]{0,127}@sha256:[0-9a-f]{64}$` (tag and
    digest both required);
  - the references include one starting `python:` and one starting `ghcr.io/astral-sh/uv:`;
  - fails on `origin/main`.
- The one-time check, decision 9.

### AC2

Added to the task in the plan commit (decision 1): "Every image `infra/compose*.yaml` or a CI workflow runs from a registry is pinned by digest, CI's
Postgres is the local stack's, checked by a test."

**Mark:** unit test.

**Scenario:**

- Given every `infra/compose*.yaml`, when each service is read, then a service without `build:` whose `image` doesn't
  start with `${IMAGE_REPO` has an `image` matching `PINNED_IMAGE`.
- Given every `.github/workflows/*.yml`, when each job's `services.*.image` and `container` (a string, or its
  `image`) are read, then each matches `PINNED_IMAGE`.
- Given `ci.yml`'s `postgres` service and `compose.yaml`'s `postgres` service, then their images are the same string.

**Planned tests:** unit tests, new `tests/infra/test_image_pins.py` (module docstring "The pinned images of the
compose files and the CI workflows, and the bot that proposes their updates (F05-T27 AC2, AC3)"):

- `test_every_image_the_compose_files_run_is_pinned_by_digest`: globs `infra/compose*.yaml` (asserts at least one
  file), loads each with `yaml.safe_load`; fails on `origin/main`.
- `test_every_image_a_workflow_runs_is_pinned_by_digest`: globs `.github/workflows/*.yml`, asserts at least one image
  was found; fails on `origin/main`.
- `test_ci_runs_the_local_stacks_postgres`: the equality; passes on `origin/main` too (both say `pg17`), and is
  what makes a Dependabot pull request that moves the local Postgres carry CI's line (decision 4).

### AC3

Added to the task in the plan commit (decision 2): "Dependabot proposes the pinned images' updates, each at least two weeks old, its configuration
checked by a test."

**Mark:** unit test.

**Scenario:** Given `.github/dependabot.yml`, when it is read, then it has one `docker` and one `docker-compose`
update over `/infra`, each with a `cooldown.default-days` of at least 14, the `docker` one ignoring `python`'s
`version-update:semver-minor` and `version-update:semver-major`.

**Planned tests:** unit test, `tests/infra/test_image_pins.py`, `test_dependabot_proposes_the_image_updates`; fails on
`origin/main` (no file). The live behavior (the first proposal) is GitHub's and is not a criterion; decision 5 says
where it shows.

## Contract

The contract doesn't change.

## Contract verification

None.

## Decisions

1. **Which images get a digest: every image the repository takes from a registry (owner's decision, 2026-12-19).**
   - **Chosen (b):** every image the repository takes from a registry: the Dockerfile's two (AC1), `compose.yaml`'s
     `postgres` and `ollama`, and `ci.yml`'s Postgres service, with AC2 added to the task in the plan commit.
     - Why: production's `postgres` and `ollama` are copies of the local file's (F05-T03's plan), so a tag there is
       pulled by the VPS, which holds the data and the secrets. And `pg17` already moved CI to pgvector 1.0.0 without a
       change here (What is known), so CI tests a database neither the local stack nor production runs.
     - F05-T03's file: this task doesn't edit `compose.production.yaml`. The LLD rule (Documents updated) is what T03
       follows, and the glob test holds it to the rule the day it reaches `main`. If T27 merges first, T03's
       `postgres` and `ollama` copy the local file's new references, which its frozen plan already says ("keep the
       local file's pinned images"); `cloudflared` is already pinned. If T03 merges first, T27 pins those two lines on
       rebase, with the same references as `compose.yaml`. The main session tells T03's session.
   - Rejected (a): only the two in `infra/Dockerfile`, as AC1 says, with the compose and CI images left by tag as an
     accepted risk, since the local stack and CI ship nothing.
   - Rejected (c): every image plus our own (`${IMAGE_REPO}/…`): they are built from this Dockerfile and named by
     commit, and F05-T05 owns how the VPS pulls them.
2. **How a digest is bumped: Dependabot version updates, with uv and CI's Postgres by hand (owner's decision,
   2026-12-19)**, with AC3 added to the task in the plan commit. Library verdicts (AGENTS.md, "Dependencies"):
   - **Dependabot (`docker` and `docker-compose` ecosystems): used.** GitHub-native, no third party or token, one
     config file. It proposes a new digest when a rolling tag is re-pushed (the Python image takes Debian's fixes
     that way) and a new tag with its digest, and its `cooldown` is the two-week rule. What it misses: the uv mount
     and workflow service images (What is known), which stay ours (below).
   - **Renovate: not used.** It reads all three kinds of reference, but it runs as the Mend app, with write access to
     the repository, or as a self-hosted workflow that needs a token: a third party or a secret, for two lines that a
     test and a hand bump cover.
   - **Everything by hand: not used.** A pinned rolling tag stops taking Debian's and Python's fixes until someone
     remembers, and nothing scans the images' OS packages (decision 11).
   - **A `FROM ghcr.io/astral-sh/uv:… AS uv` stage, so Dependabot reads uv: not used.** It undoes F05-T26's mount
     form (`test_uv_is_mounted_only_to_sync`, and `test_every_image_carries_the_notice`'s "every later stage is `FROM
     base`"), and uv moves with `ci.yml`'s `setup-uv` version anyway, which Dependabot can't pair.
   - **By hand:** uv (the Dockerfile's tag and digest, and `ci.yml`'s `setup-uv` version, in one pull request, to a
     release at least two weeks old, the digest read with `docker buildx imagetools inspect`), and CI's Postgres
     (decision 4).
3. **Which digest each reference pins.** The two-week rule (AGENTS.md, "Secrets, costs and dependencies") applies to
   each pinned value, since a pin is a release taken:
   - `python:3.13-slim-trixie@sha256:168d3a5d10f2152f8e8d77b6843ac82c22a846cfefeef7afdf9aa630404e82a7`: the tag's value
     from 2026-11-28 until today. Today's `608ead88…` is a day old. Same Python (3.13.18), older Debian packages;
     Dependabot proposes the newer digest once a push is 14 days old. The tag gains `-trixie` (the same index as
     `3.13-slim`), so a digest bump that changes Debian's release can't hide behind an unchanged tag. Runtime stays
     Python 3.13 (LLD "Runtime and packaging").
   - `ghcr.io/astral-sh/uv:0.12.7@sha256:95f2aa1fe59274951cfe9b0cbc7972e879ff1004bc8945d130a32eb0dbd85945`: unchanged
     bytes since F05-T26 read it.
   - `pgvector/pgvector:0.8.7-pg17-bookworm@sha256:b513c48566e4777cd3370451400000c78eda6a08131d68f4c31d4a76f27bd8fd`
     (in `compose.yaml` and `ci.yml`): the image the local stack runs, so the shared local database
     keeps its image (the container is recreated on the next `up` with the same image id and volume). `pg17` today is
     pgvector 1.0.0, eleven days old, on trixie, whose newer glibc would change text collation under the local data
     volume. CI goes back from 1.0.0 to 0.8.7, the version the code was developed on. The tag is versioned, so a move
     to 1.0.0 comes as a Dependabot pull request the owner reads, not as a silent digest.
   - `ollama/ollama:0.40.17@sha256:ccc42bcd3d5fcf7ab0d532b300382154e1a4da56fc666bdb313b78ebdd912754`:
     what the local stack runs.
   - If a digest no longer resolves at implementation, the implementer stops and asks; any other difference from
     these values is a plan change.
4. **CI's Postgres follows `compose.yaml`'s.** `test_ci_runs_the_local_stacks_postgres` makes a
   Dependabot pull request that moves `compose.yaml`'s Postgres fail `CI` until `ci.yml`'s service takes the same
   reference, pushed to Dependabot's branch by the agent or the owner. The failure is the reminder Dependabot can't
   give for a workflow image.
5. **The Dependabot configuration:** `.github/dependabot.yml`, `version: 2`, two updates:
   - `package-ecosystem: "docker"` and `package-ecosystem: "docker-compose"`, each `directory: "/infra"`,
     `schedule.interval: "weekly"`, `cooldown.default-days: 14`, `groups` with one group of every dependency (one pull
     request per ecosystem per run), `commit-message.prefix: "build"` with `include: "scope"` (conventional commits);
   - the `docker` one ignores `dependency-name: "python"` for `version-update:semver-minor` and
     `version-update:semver-major` (Python's minor is an LLD decision, not a bot's), keeping its digest refreshes;
   - the `docker-compose` one ignores `dependency-name: "zorzo-api/*"`, the default `IMAGE_REPO` of F05-T03's app
     services, which no registry holds;
   - no `open-pull-requests-limit`, `labels`, `reviewers` or `target-branch`: the defaults (`main`) fit.
   - A Dependabot pull request touches `infra/`, so it merges by the high tier, named by the owner. Its branch is
     `dependabot/…`, outside AGENTS.md's work-branch names, and its description is Dependabot's: both accepted, since
     the bot writes them; the agent adds nothing but the paired lines of decisions 2 and 4.
   - Where a run shows: the repository's Insights → Dependency graph → Dependabot page. The first run comes after the
     merge; the owner may look there once. It gates nothing.
6. **How the test reads the Dockerfile.** It reuses `dockerfile_lines()`, `stage_names()` and `stage_instructions()`.
   A `--mount=` option is split on commas and its `from=` pair read wherever it sits; a mount without `from=` (a cache
   or secret mount) has no image. `FROM` reads the first token after `FROM` that doesn't start with `--`.
   `PINNED_IMAGE` is defined once, in `tests/infra/test_dockerfile.py`, and imported by `test_image_pins.py`. The tag
   is required beside the digest: a bare digest says nothing to a reader and gives Dependabot no tag to follow.
7. **F05-T26's tests stay as they are.** `test_uv_is_mounted_only_to_sync` checks the prefix
   `RUN --mount=from=ghcr.io/astral-sh/uv:` and the suffix `,source=/uv,target=/usr/local/bin/uv`, and the digest
   sits between them. `test_every_image_carries_the_notice` reads `split()[-1]` of `FROM python:…@sha256:… AS base`,
   still `base`.
8. **Comment lines.** Above `FROM` in `infra/Dockerfile`: images are pinned by tag and index digest, updated by
   Dependabot, except uv, bumped by hand with `ci.yml`'s `setup-uv` (F05-T27). Above `compose.yaml`'s first `image:`
   and `ci.yml`'s service: pinned by digest; CI's Postgres is `compose.yaml`'s (F05-T27). Wording is the
   implementer's.
9. **One-time check, recorded in `image-check.md`** (F05-T24 decision 4: no CI job builds an image), at the
   branch's last code commit, one heavy run at a time:
   1. `docker buildx imagetools inspect <ref>` for each pinned reference: each is an OCI image index listing
      `linux/amd64`; the Python one shows `org.opencontainers.image.version` `3.13.18-slim-trixie`.
   2. `docker build -f infra/Dockerfile --target dashboard -t zorzo-api-f05-t27:dashboard --progress=plain .`: exits
      0, and its log shows `resolve docker.io/library/python:3.13-slim-trixie@sha256:168d3a5d…` and the uv mount
      resolved at `@sha256:95f2aa1f…`. Then `docker run --rm zorzo-api-f05-t27:dashboard python -c "import rag_core"`
      and `docker image rm` of the tag. `dashboard` alone: `base` holds both references, and the other targets add
      none.
   3. `docker compose -f infra/compose.yaml config --images` lists the pinned references, and
      `docker inspect zorzo-postgres-1 zorzo-ollama-1 --format '{{.Image}}'` shows the running local containers already
      on the pinned digests. The running stack is not restarted: other sessions share its Postgres.
   - Any failure fails AC1 and goes back to the plan. The record holds the commit, Docker's version, the commands,
     their output and the verdict, like F05-T26's.
10. **No block on F05-T05.** Unlike the licenses (F05-T26 decision 2), an image built from a tag before this task
    merges exposes nothing lasting: the next build takes the pinned bytes.
11. **Outside the criteria, recorded with no task proposed:** nothing scans the images' Debian packages for known
    vulnerabilities (the dependency audit reads lockfiles only). Dependabot keeps the base image's digest fresh
    within two weeks of a rebuild, which is what this task delivers; an image scanner is the owner's call for a later
    task.
12. **Neighbors on the same files:** F05-T04's `backup` stage is `FROM base` and its compose service, if any, has
    `build:`, so both tests pass it; F05-T03, decision 1; whichever merges second rebases.
13. **Decisions consumed:** F05-T26's uv mount and its test (the mount form is kept, decision 2), F05-T24 decision 4
    (no CI image build), F05-T22's verdicts on Dependabot alerts (they stay off; version updates are a different
    feature, owned here).
14. **Left to the implementer:** the helpers' and constants' names, the comment wording, the group name in
    `dependabot.yml`.

## Files and interfaces

- `infra/Dockerfile`: `FROM python:3.13-slim-trixie@sha256:168d3a5d… AS base`; the uv mount becomes
  `--mount=from=ghcr.io/astral-sh/uv:0.12.7@sha256:95f2aa1f…,source=/uv,target=/usr/local/bin/uv`; the comment of
  decision 8.
- `tests/infra/test_dockerfile.py`: `PINNED_IMAGE`, `dockerfile_image_references()`, the AC1 test; the docstring gains
  F05-T27 AC1.
- `infra/compose.yaml` (`postgres` and `ollama` images, decision 3), `.github/workflows/ci.yml` (the
  service image), new `tests/infra/test_image_pins.py` (AC2's tests).
- New `.github/dependabot.yml` (decision 5), and AC3's test in `tests/infra/test_image_pins.py`.
- `docs/features/05-site-in-production/tasks/27-images-pin-base-by-digest/image-check.md` (new, in the task PR):
  decision 9's record.
- In the plan commit: `task.md` gains AC2 and AC3 (decisions 1 and 2), and its Status becomes "in progress".

## Existing tests that change

- `tests/infra/test_dockerfile.py`: only the module docstring. F05-T24's to F05-T26's assertions don't change and
  keep passing (decision 7).
- `tests/infra/test_compose.py`: none; its render test (`docker compose config`) reads the pinned references as
  before.

## Data change

None. The local Postgres and Ollama keep the images they run (decision 3).

## Documents updated

- `docs/lld.md`, section 1 "Code structure", components table: new row "Image pins (F05-T27)": the rule (every image
  taken from a registry is `<image>:<tag>@sha256:<index digest>`: the Dockerfile's base and uv mount, the compose
  files' services that don't build ours, the CI workflows' service containers, CI's Postgres equal to
  `compose.yaml`'s), Dependabot's configuration, what is bumped by hand and the discarded options (planned, F05-T27).
- `docs/lld.md`, section 7 "Background processes": new row "Image updates": Dependabot's weekly run, what it
  proposes, the paired `ci.yml` line, its merge tier and what a failed run does (planned, F05-T27).
- `docs/hld.md`, section 6.4 "Change delivery with the eval gate": one sentence, every image the builds and the
  stacks take from a registry is pinned by digest and Dependabot proposes the updates, each release at least two
  weeks old.
