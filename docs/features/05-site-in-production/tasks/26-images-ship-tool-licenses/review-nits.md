# F05-T26 review nits

- **The uv image is mounted by tag, not by digest** (code review, pre-existing). `infra/Dockerfile` mounts
  `ghcr.io/astral-sh/uv:0.12.7`, and the uv binary runs as root in `uv sync`. A re-pushed tag would run a different
  binary while building every image, with no hash check, while gitleaks is pinned by SHA-256. The plan fixes the
  mount string, so pinning it (`ghcr.io/astral-sh/uv:0.12.7@sha256:…`, with the test accepting that form) is the
  owner's call, for a later task. The base image `python:3.13-slim` is pinned by tag the same way.
