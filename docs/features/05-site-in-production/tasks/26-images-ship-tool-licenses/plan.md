# Plan for F05-T26: The images ship their tools' licenses

Task: [task.md](task.md) · Spec: [spec.md](../../spec.md) · PRD: [prd.md](../../prd.md)

**Size: not small** (a `plan.md`). The change is in `infra/Dockerfile`, which is in the high risk tier, so the owner
names the pull request. It touches one repository (zorzo-api), adds no dependency, and creates or changes no route,
event, table, environment variable or configuration value.

## What is known

Checked on 2026-12-18 by reading only, with no key and no billable call. The pinned gitleaks tarball (7 MB) was
downloaded once and checked against its pinned hash. The pinned uv image was already in the local Docker store.

- **The images today** (`infra/Dockerfile`, `main` at `ae5ee903`):
  - `base` runs `COPY --from=ghcr.io/astral-sh/uv:0.12.7 /uv /usr/local/bin/uv`, then `RUN uv sync --frozen
    --no-dev`, then ends with F05-T25's `COPY --chmod=444 NOTICE /app/NOTICE`. `dashboard`, `api` (which the `evals`
    service also runs) and `ingest` are each `FROM base`.
  - The `ingest` stage's one `RUN` installs `curl` and downloads
    `gitleaks_${GITLEAKS_VERSION}_linux_x64.tar.gz` (`ARG GITLEAKS_VERSION=8.30.1`, `ARG GITLEAKS_SHA256=551f6fc8…70eb`).
    It checks the download with `sha256sum -c`, extracts only `gitleaks` into `/usr/local/bin`, deletes the tarball
    and purges `curl`.
  - `ci.yml` and `apps/ingest/AGENTS.md` read the two `ARG` lines with `sed` and extract only the binary.
- **uv is never run in a container.** Every container command calls `python` directly: the targets' `CMD`s,
  `compose.yaml`'s `migrate`, `dashboard-admin`, `ingest` and `evals` entries, and the `infra/systemd/` units. Every
  `uv run` in the repository is a developer or CI command run on the host. The only `uv` call in the Dockerfile is
  `base`'s `uv sync`.
- **The pinned uv image** (`ghcr.io/astral-sh/uv:0.12.7`, digest `95f2aa1f…5945`, label revision `61291a8c`, which is
  the tag `0.12.7`):
  - Its file system (`docker export`) holds only `/uv` (54,851,088 bytes) and `/uvx`, with no license file. This
    matches uv's `Dockerfile` at that tag: `FROM scratch`, `COPY --from=build /uv /uvx /`.
  - Every image therefore carries a 55 MB uv binary with no license text.
- **uv's license at tag `0.12.7`:**
  - `Cargo.toml` declares `license = "MIT OR Apache-2.0"`.
  - `LICENSE-MIT` reads "Copyright (c) 2025 Astral Software Inc." (1,077 bytes, SHA-256 `860e3d7a…176c`).
  - `LICENSE-APACHE` is Apache's canonical text without its first blank line (11,357 bytes).
  - The image's OCI label says only `Apache-2.0`.
- **uv's own Docker guide** (`docs/guides/integration/docker.md` at `0.12.7`): "If uv isn't needed in the final image,
  the binary can be mounted in each invocation: `RUN --mount=from=ghcr.io/astral-sh/uv,source=/uv,target=/bin/uv uv
  sync`". A probe build ran `FROM python:3.11-slim-bookworm` and `RUN
  --mount=from=ghcr.io/astral-sh/uv:0.12.7,source=/uv,target=/usr/local/bin/uv uv --version`. It succeeded, and
  afterwards the image had no `/usr/local/bin/uv`, not even an empty mountpoint.
- **The pinned gitleaks tarball** (`gitleaks_8.30.1_linux_x64.tar.gz`, hash verified) holds three entries, all owned
  `501/20` in the archive:
  - `LICENSE`, 1,069 bytes, ASCII, SHA-256 `e3884b252b3bfc045e55be43a34d1e80da070bc6f804ac95bf4660e97d62ebc6`. It is
    the MIT License with "Copyright (c) 2019 Zachary Rice". Its permission notice "shall be included in all copies or
    substantial portions of the Software".
  - `README.md`.
  - `gitleaks`, the binary.
- **GNU tar, run as root, keeps the archive's owner.** In a `python:3.11-slim-bookworm` container, as root:
  - `tar -xzf <tarball> LICENSE gitleaks` left both files owned `501:50`. The name `staff` mapped to Debian's group 50.
  - `--no-same-owner` left `LICENSE` owned `0:0`.
  - So today's `/usr/local/bin/gitleaks` is owned by uid 501, a user the image doesn't have. Its mode is
    `rwxr-xr-x`, so only root can change it.
- **What the base image brings:** `python:3.13-slim` installs CPython and pip under `/usr/local`. Its
  `lib/python3.X/LICENSE.txt` ships with it (seen in the local `python:3.11-slim-bookworm`, at
  `/usr/local/lib/python3.11/LICENSE.txt`). Debian's packages keep their `copyright` files under `/usr/share/doc`.
  Python packages keep their licenses in `site-packages`. None of these is this task's to add.
- **F05-T25's layout** (consumed):
  - `/app/NOTICE` in every image, from `base`. Its paragraphs each say which images carry the model they credit. The
    Llama agreement stays its last part, as F05-T24's test pins.
  - `LICENSES/<SPDX id>.txt`, REUSE's naming, holds the generic license texts. Only `Apache-2.0.txt` exists today.
  - The static tests in `tests/infra/test_dockerfile.py` use the helpers `stage_instructions(name)`,
    `dockerfile_lines()` and `assert_in_notice(*phrases)`.
  - A one-time built-image check is recorded in the task folder.
- **Neighbors:**
  - F05-T04 (in progress) adds a `backup` target, `FROM base` plus Debian's `postgresql-client-17`, with no other
    binary.
  - F05-T05 (plan committed, not implemented) builds `api`, `dashboard`, `ingest` and `backup` and publishes them to
    GHCR, which keeps every version. Its "Blocked by" names F05-T24 and F05-T25, not this task.

## Criteria

### AC1

**Mark:** unit test, backed by a one-time check of the built images, recorded in this folder (`image-check.md`).

**Scenario:**

- Given `infra/Dockerfile`, when every stage is read, no `COPY --from=` names an image. A stage may copy only from a
  stage defined earlier in the file. So no image takes a binary from another image without this test changing.
- Given `infra/Dockerfile`, when `base` is read:
  - its one `uv sync` runs with uv mounted from `ghcr.io/astral-sh/uv` at `/usr/local/bin/uv`;
  - so no image carries uv, and no uv license is owed.
- Given `infra/Dockerfile`, when the `ingest` stage's download `RUN` is read:
  - after `sha256sum -c` has checked the tarball, the `RUN` extracts the tarball's own `LICENSE` to
    `/usr/local/share/doc/gitleaks/LICENSE` with `--no-same-owner`, and makes it `444`;
  - it extracts the binary with `--no-same-owner` too;
  - both happen before the tarball is deleted.
- Given the repository's `NOTICE`, when it is read:
  - it credits gitleaks at the version `ARG GITLEAKS_VERSION` pins, with its copyright line, the MIT License, its
    repository URL and the license's path in the `ingest` image;
  - the Llama agreement is still its last part.
- Given the `dashboard` and `ingest` targets built from this branch, when their file systems are read as the
  image's user:
  - neither image has `uv` or `uvx`;
  - `/usr/local/bin` holds only CPython's and pip's entries, plus `gitleaks` in `ingest`;
  - the venv imports `rag_core`;
  - `/app/NOTICE` equals the repository's `NOTICE`.
- In the `ingest` image:
  - `/usr/local/share/doc/gitleaks/LICENSE` is root-owned, `r--r--r--`, and hashes to `e3884b25…ebc6`;
  - `/usr/local/bin/gitleaks` is `root root -rwxr-xr-x`;
  - `gitleaks version` prints the pinned version.

**Planned tests:**

- Unit tests, in `tests/infra/test_dockerfile.py`, with the module docstring "The images' Dockerfile and their
  third-party notices (F05-T24 AC1, F05-T25 AC1, F05-T26 AC1)":
  - `test_no_stage_copies_from_another_image`:
    - each instruction that starts with `COPY --from=` in any stage names a stage whose `FROM … AS <name>` line comes
      earlier in the file;
    - fails on `origin/main`, where `base` copies from `ghcr.io/astral-sh/uv:0.12.7`.
  - `test_uv_is_mounted_only_to_sync`:
    - `base` holds exactly one instruction containing `uv sync --frozen --no-dev`;
    - that instruction starts with `RUN --mount=from=ghcr.io/astral-sh/uv:`;
    - its first token after `RUN` ends with `,source=/uv,target=/usr/local/bin/uv`. The uv tag is not asserted, so a
      uv bump needs no test edit;
    - fails on `origin/main`.
  - `test_the_ingest_image_carries_the_gitleaks_license`:
    - the `ingest` stage holds exactly one `RUN` containing `sha256sum -c`;
    - that `RUN` contains, in this order: `sha256sum -c`; `tar -xzf
      gitleaks_${GITLEAKS_VERSION}_linux_x64.tar.gz --no-same-owner -C /usr/local/bin gitleaks`; `tar -xzf
      gitleaks_${GITLEAKS_VERSION}_linux_x64.tar.gz --no-same-owner -C /usr/local/share/doc/gitleaks LICENSE`;
      `chmod 444 /usr/local/share/doc/gitleaks/LICENSE`; `rm -f gitleaks_*`. Each appears once;
    - fails on `origin/main`.
  - `test_the_notice_credits_gitleaks`:
    - reads the version from the Dockerfile's `ARG GITLEAKS_VERSION=` line, the line `ci.yml` reads;
    - asserts with `assert_in_notice`: `f"gitleaks {version}"`, `Copyright (c) 2019 Zachary Rice`, `MIT License`,
      `https://github.com/gitleaks/gitleaks` and `/usr/local/share/doc/gitleaks/LICENSE`;
    - fails on `origin/main`.
  - F05-T24's and F05-T25's tests stay as they are (see "Existing tests that change").
- A built-image check, run once by the implementer and recorded in `image-check.md` in this folder (decision 7).

## Contract

The contract doesn't change.

## Contract verification

None.

## Decisions

1. **uv stays out of the images (owner's decision, 2026-12-19).**
   - **(b), chosen:** uv only builds them. `base` drops the `COPY --from=ghcr.io/astral-sh/uv:0.12.7` and runs
     `RUN --mount=from=ghcr.io/astral-sh/uv:0.12.7,source=/uv,target=/usr/local/bin/uv uv sync --frozen --no-dev`.
     - No image carries uv, so no license is owed and nothing needs re-reading when uv is bumped.
     - Every image is about 55 MB smaller.
     - The images lose a package manager no container runs (What is known).
     - It is the pattern uv's own Docker guide gives, and the probe showed the mount leaves nothing behind.
     - `--mount` needs BuildKit, which the build already needs for F05-T25's `COPY --chmod`.
     - The cost: AC1's parenthetical "(uv in every image, gitleaks in the `ingest` image)" stops being true. In the
       plan commit it becomes "(gitleaks in the `ingest` image; uv, which only the build runs, is mounted for `uv
       sync`, and no image carries it)". AC1's rule itself doesn't change.
   - Rejected (a): keep uv and ship its texts.
     - The uv image has none, so the repository would hold `LICENSE-MIT` and `LICENSE-APACHE` from uv's tag, pinned
       by SHA-256. They can't use REUSE's generic `LICENSES/MIT.txt`, because MIT needs uv's own copyright line.
     - The texts would be copied to `/usr/local/share/doc/uv/` with `--chmod=444`.
     - `NOTICE` would gain a uv paragraph, and a test would tie it to the Dockerfile's uv tag. Every uv bump would
       then mean re-downloading the two files and updating their hashes and `NOTICE`.
     - It costs a re-download and three edits on every uv bump, for a binary no container runs.
2. **"26 The images ship their tools' licenses" joins F05-T05's "Blocked by" (owner's decision, 2026-12-19).**
   - The line goes into `05-delivery-pipeline/task.md` in this plan commit; T05's frozen plan
     doesn't change. GHCR keeps every version, and making a package public exposes all of them. This is the same
     gap that F05-T24 decision 11 and F05-T25 decision 12 closed for the models' licenses.
   - Rejected: no formal block, with the order only kept in mind.
3. **Where the gitleaks text sits: `/usr/local/share/doc/gitleaks/LICENSE`, in the `ingest` image only. `NOTICE`
   names the path.**
   - The FHS puts the documentation of a program installed under `/usr/local` there, mirroring how Debian's packages
     keep `/usr/share/doc/<package>/copyright` in the same images. Someone who finds the binary through `NOTICE` or
     by convention finds its license.
   - The `ingest` image is the only one that carries gitleaks, so it is the only one that gets the text, as with
     F05-T25's Apache text.
   - Rejected, one line each:
     - Beside the binary in `/usr/local/bin`: a directory on the `PATH` holds executables.
     - Under `/app/LICENSES/`: in the repository, `LICENSES/` holds REUSE's generic texts named by SPDX id, and
       gitleaks's MIT text is its own (it carries its copyright line).
     - The text inside `NOTICE`: it would land in every image, and it would have to come from the repository
       instead of the release (decision 4).
4. **Where the text comes from: the release tarball's own `LICENSE`, extracted in the same `RUN`, after
   `sha256sum -c`.**
   - The pinned `GITLEAKS_SHA256` already fixes the tarball's bytes, and so the `LICENSE` inside it
     (`e3884b25…ebc6` for 8.30.1). The text is the one the release itself ships, and there is no second copy in the
     repository to keep in sync.
   - Rejected: a repository file pinned by SHA-256, such as `LICENSES/gitleaks-MIT.txt`. It duplicates bytes the
     verified tarball already carries, and a bump would update two pins instead of one.
5. **A gitleaks bump re-reads its license.**
   - `test_the_notice_credits_gitleaks` ties `NOTICE`'s `gitleaks <version>` to `ARG GITLEAKS_VERSION`. A bump
     fails CI until whoever bumps reads the new tarball's `LICENSE` (`tar -xzOf <tarball> LICENSE`), checks it is
     still MIT, and updates `NOTICE`'s version and copyright line.
   - The image picks up the new text by itself, from the new tarball.
   - This is the same rule F05-T25 decision 6 set for the models. The LLD records it (Documents updated).
6. **How the files get there and stay root-owned.** The `ingest` stage's `RUN`, after the `sha256sum -c` line:
   - the binary's `tar` gains `--no-same-owner`;
   - then come `mkdir -p /usr/local/share/doc/gitleaks`, then `tar -xzf
     gitleaks_${GITLEAKS_VERSION}_linux_x64.tar.gz --no-same-owner -C /usr/local/share/doc/gitleaks LICENSE`, then
     `chmod 444 /usr/local/share/doc/gitleaks/LICENSE`;
   - then the existing `rm -f gitleaks_*`.

   The reasons:
   - Without `--no-same-owner`, root's `tar` keeps the archive's `501:50` (What is known). The `LICENSE` would not
     be root-owned, unlike F05-T25's files.
   - The binary gets the same flag because it is the same `RUN` and the same one-flag cause. Today it is owned by a
     uid the image doesn't have, and nothing in it is writable by `app`. The change is tidiness, and the image check
     shows it.
   - `chmod 444` makes the file read-only whatever the archive's mode.
   - The `ingest` stage's comment above the `ARG`s gains one line: the release's own license travels with the binary
     (MIT, F05-T26).
   - The local install in `apps/ingest/AGENTS.md` and `ci.yml`'s step install a developer's or the runner's copy,
     not a published one, so they stay as they are.
7. **How a test proves it: the static unit tests on every CI run, plus one built-image check recorded in
   `image-check.md`. No CI job builds an image** (F05-T24 decision 4, consumed).
   - The check runs on this machine before the pull request, one heavy run at a time (AGENTS.md, "Full
     verification"), at the branch's last code commit. It downloads only the pinned gitleaks tarball and Debian's
     packages, with no key and no cost.
   - Only `dashboard` and `ingest` are built, plus `backup` if F05-T04 has merged by then. The `api` target is not
     built:
     - its stage adds models, not binaries, and this task doesn't touch it;
     - `base`, which this task changes, is proven by the two images that are built;
     - `test_every_image_carries_the_notice` holds `api` to `FROM base`;
     - building it would download about 1.25 GB of models again, because `NOTICE` changes and invalidates its model
       layer (F05-T25's review nit).
   - Steps:
     1. `docker build -f infra/Dockerfile --target <t> -t zorzo-api-f05-t26:<t> .` for `dashboard`, then `ingest`,
        each after the previous one ends.
     2. On the host: `sha256sum NOTICE`.
     3. For every image: `docker run --rm zorzo-api-f05-t26:<t> sh -c 'id -un; ls -la /usr/local/bin; command -v uv
        uvx || echo "no uv"; ls /usr/local/lib/python3.13/LICENSE.txt; python -c "import rag_core"; sha256sum
        /app/NOTICE'`.
     4. For `ingest` also: `docker run --rm zorzo-api-f05-t26:ingest sh -c 'stat -c "%U %G %A %n"
        /usr/local/share/doc/gitleaks/LICENSE /usr/local/bin/gitleaks; sha256sum
        /usr/local/share/doc/gitleaks/LICENSE; gitleaks version'`.
     5. `docker image rm` of every tag built.
   - Pass:
     - the user is `app`;
     - `/usr/local/bin` lists only CPython's and pip's entries, plus `gitleaks` in `ingest`;
     - `no uv` is printed;
     - CPython's `LICENSE.txt` is there;
     - `rag_core` imports;
     - `/app/NOTICE` has the host's hash;
     - in `ingest`, `LICENSE` is `root root -r--r--r--` with hash `e3884b25…ebc6`, the binary is `root root
       -rwxr-xr-x`, and `gitleaks version` prints `8.30.1`.
   - Any difference fails AC1 and goes back to the plan. The record holds the commit, Docker's version, the
     commands, their output and the verdict, like F05-T25's record.
8. **What `NOTICE` says.** A gitleaks paragraph goes after the fastText one and before "Built with Llama.", so the
   Llama part stays last.
   - It says: gitleaks 8.30.1 (`https://github.com/gitleaks/gitleaks`), Copyright (c) 2019 Zachary Rice, licensed
     under the MIT License, shipped unmodified as the ingest gate's secret scanner in the `ingest` image, with the
     release's license text at `/usr/local/share/doc/gitleaks/LICENSE` in that image.
   - URLs and the `gitleaks <version>` phrase are never split across lines. The exact wording is the implementer's,
     within these facts.
   - With decision 1, `NOTICE` says nothing about uv, because no image carries it.
9. **Libraries for third-party notices, weighed; none fits, so it stays a `tar` flag and a test.** This consumes
   F05-T25 decision 9 (REUSE, pip-licenses, ScanCode and Syft) and adds:
   - go-licenses and cargo-about: they build notices for a Go or Rust program's own dependencies, at the program's
     build. That is the publishers' step (decision 10), not something to apply to a release binary we only download.
   - Docker's `docker sbom` and Syft: they inventory an image, but they write nothing into it.
   - What stays ours: one extraction, one flag, one `chmod`, and the static tests.
10. **Outside AC1, recorded with no task proposed:** the gitleaks binary statically links Go modules with their own
    licenses, and the release tarball ships no notices for them.
    - The image redistributes the release exactly as gitleaks publishes it, with the one license file the
      publisher ships for it.
    - AC1 asks for the binary's license, and that is what this plan delivers.
    - With decision 1, the same question for uv's Rust crates disappears.
11. **Neighbors on the same file:**
    - F05-T04's `backup` stage is `FROM base`. It inherits the mounted uv and carries no new binary, so
      `test_no_stage_copies_from_another_image` passes it as planned.
    - Whichever of the two merges second rebases.
    - F05-T05 doesn't edit the Dockerfile (decision 2).
    - F05-T23 audits it read-only.
12. **Decisions consumed:**
    - From F05-T25: `/app/NOTICE` in every image and its paragraphs that name their images (its decisions 1 and 4),
      the `LICENSES/<SPDX id>.txt` layout (its decision 3, which this plan doesn't extend; see decision 3 here), and
      its built-image check pattern (its decision 7).
    - From F05-T24: its `NOTICE` test, which keeps the Llama agreement last, and its decision 4, no CI image build.
13. **Left to the implementer:** the test helpers' and constants' names, the wording of `NOTICE` within decision 8,
    and the comment lines, within the assertions above.

## Files and interfaces

- `infra/Dockerfile`:
  - `base` drops `COPY --from=ghcr.io/astral-sh/uv:0.12.7 /uv /usr/local/bin/uv`, and its `RUN uv sync --frozen
    --no-dev` becomes `RUN --mount=from=ghcr.io/astral-sh/uv:0.12.7,source=/uv,target=/usr/local/bin/uv uv sync
    --frozen --no-dev`, with a comment line: uv only builds the image, so none carries it (F05-T26).
  - In the `ingest` stage, the binary's `tar` gains `--no-same-owner`, and the `LICENSE` extraction and `chmod`
    follow it (decision 6). The `ARG` lines don't change.
- `NOTICE`: the gitleaks paragraph (decision 8). The Llama part is unchanged and stays last.
- `tests/infra/test_dockerfile.py`:
  - the four tests of AC1;
  - a helper that reads an `ARG`'s value from `dockerfile_lines()` (`ARG <NAME>=`, the form `ci.yml`'s `sed`
    reads);
  - a helper that lists the stage names from the `FROM` lines;
  - constants after the imports: the uv mount prefix and target, the gitleaks extraction strings, the license path,
    the gitleaks credit phrases. Numbers and strings are named, not bare (PEP 8 review).
- `docs/features/05-site-in-production/tasks/26-images-ship-tool-licenses/image-check.md` (new, in the task PR):
  decision 7's record.
- In the plan commit: AC1's parenthetical in `task.md` (decision 1).
- In the plan commit: the "Blocked by" line of
  `docs/features/05-site-in-production/tasks/05-delivery-pipeline/task.md`.

## Existing tests that change

- `tests/infra/test_dockerfile.py`: only the module docstring, which gains F05-T26 AC1. The assertions of F05-T24 and
  F05-T25 don't change, and they keep passing:
  - `base` still ends with `COPY --chmod=444 NOTICE /app/NOTICE`;
  - every later stage is still `FROM base AS …`;
  - the new `NOTICE` paragraph goes before the Llama agreement, which stays last.
- `ci.yml`'s gitleaks step reads only the `ARG GITLEAKS_*` lines, which don't change.

## Data change

None.

## Documents updated

- `docs/lld.md`, section 1 "Code structure":
  - The paragraph under the heading: `/app/NOTICE` also credits the third-party tool binaries the images carry
    (gitleaks, in the `ingest` image), each naming its images and where its license text is (planned, F05-T26).
  - The components table, row "Runtime and packaging", column "Why": uv only builds the images. `uv sync` runs with
    uv mounted from its pinned image, so no image carries uv or owes its license (planned, F05-T26).
  - Row "Secret scan", column "Why":
    - gitleaks is MIT;
    - the `ingest` image carries the release tarball's own `LICENSE`, verified through the pinned tarball hash, at
      `/usr/local/share/doc/gitleaks/LICENSE`, root-owned and read-only;
    - `NOTICE` credits gitleaks at the version `ARG GITLEAKS_VERSION` pins, so a bump re-reads its license (planned,
      F05-T26).
- `docs/hld.md`: no change. It records neither the images' contents nor the tools' licenses.
