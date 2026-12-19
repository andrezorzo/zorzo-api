# 27: The images pin their source images by digest

**Status:** in progress

**What to build:** `infra/Dockerfile` takes two images by tag only: `python:3.13-slim`, the `base` every image builds
from, and `ghcr.io/astral-sh/uv:0.12.7`, mounted for `uv sync`, whose binary runs as root while the venv every
image ships is installed. A tag can be re-pushed, so a later build can take different bytes with no check, while
gitleaks is already pinned by its tarball's SHA-256. Found by the code review of F05-T26 (its `review-nits.md`);
registered by the owner's decision (2026-12-19).

**Decisions owned:**
- Which images get a digest (`<image>:<tag>@sha256:<digest>`): the two in `infra/Dockerfile`, and whether the
  images in `infra/compose.yaml` and the production compose (F05-T03) follow the same rule.
- How a digest is bumped: by hand with the tag, or by a tool that proposes the update (Dependabot's `docker`
  ecosystem, Renovate), weighed as `AGENTS.md` asks before building our own.
- How a test proves every image reference is pinned, in the way F05-T24 to F05-T26 test the Dockerfile.

**Decisions consumed from other tasks:** F05-T26's uv mount and its test (`test_uv_is_mounted_only_to_sync`).

**Blocked by:** none.

- [ ] **AC1** · Every image `infra/Dockerfile` builds from or mounts is pinned by digest, checked by a test.
- [ ] **AC2** · Every image `infra/compose*.yaml` or a CI workflow runs from a registry is pinned by digest, CI's
  Postgres is the local stack's, checked by a test.
- [ ] **AC3** · Dependabot proposes the pinned images' updates, each at least two weeks old (the Dockerfile's
  Python digest: 3 days, by the owner's decision of 2026-12-19, `docs/lld.md` "Image pins"), its configuration
  checked by a test.
