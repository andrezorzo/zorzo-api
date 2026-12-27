# One image definition, one target per app (ADR 0012).
# Every image is pinned by tag and index digest, so a build takes the same bytes until the pin moves. Dependabot
# proposes the updates (.github/dependabot.yml), except uv, bumped by hand with ci.yml's setup-uv version (F05-T27).
FROM python:3.13-slim-trixie@sha256:168d3a5d10f2152f8e8d77b6843ac82c22a846cfefeef7afdf9aa630404e82a7 AS base
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy PYTHONUNBUFFERED=1
WORKDIR /app
COPY pyproject.toml uv.lock ./
COPY packages packages
COPY apps apps
COPY domains domains
COPY config config
# uv only builds the image, so none carries it (F05-T26): it is mounted for this one step.
RUN --mount=from=ghcr.io/astral-sh/uv:0.12.7@sha256:95f2aa1fe59274951cfe9b0cbc7972e879ff1004bc8945d130a32eb0dbd85945,source=/uv,target=/usr/local/bin/uv uv sync --frozen --no-dev
ENV PATH="/app/.venv/bin:$PATH"
# Run as an unprivileged user, so a bug in the app cannot act as root inside the container.
RUN useradd --system --uid 10001 --no-create-home app
ENV HOME=/tmp
# The third-party models' credits and licenses travel with every image (F05-T25). Root-owned and read-only.
COPY --chmod=444 NOTICE /app/NOTICE

FROM base AS dashboard
# The hashed, compressed static files WhiteNoise serves under /dash/static/. Post-processing fails the build
# when a stylesheet's url() names a missing file; the templates' {% static %} paths are checked by the page
# tests. The settings need a database URL and a secret to load, never used by the step.
ENV STATIC_ROOT=/app/staticfiles
RUN DATABASE_URL=postgresql://unused/unused DJANGO_SECRET_KEY=collectstatic-only \
    python apps/dashboard/manage.py collectstatic --noinput
USER app
EXPOSE 8001
# Sync workers: the pages are plain WSGI views (F02-T01). `migrate` runs as its own one-shot service.
CMD ["gunicorn", "--chdir", "apps/dashboard", "--bind", "0.0.0.0:8001", "--workers", "2", "rag_dashboard.wsgi:application"]

FROM base AS api
# The local rerank and injection classifier models are baked in and loaded offline (LLD "Libraries"). They stay
# owned by root and read-only: a bug or an attacker in the app user can't swap a model file at runtime.
# The licenses' notices and texts travel with the model files: Llama 4 Community License 1.b.i(A) and 1.b.iii (F05-T24),
# and the Apache License 2.0 text, section 4(a), beside the rerank model (F05-T25).
ENV RERANK_CACHE_DIR=/app/models/rerank GUARD_CACHE_DIR=/app/models/guard ORT_DISABLE_TELEMETRY=1
# LiteLLM fetches its model cost map from GitHub at import unless told to use the bundled one (ADR 0016).
ENV LITELLM_LOCAL_MODEL_COST_MAP=True
COPY NOTICE /app/models/guard/NOTICE
COPY LICENSES/Apache-2.0.txt /app/models/rerank/LICENSE
RUN python -c "from pathlib import Path; from rag_core.adapters.local_reranker import LocalReranker; \
LocalReranker(Path('/app/models/rerank')).model()" \
 && python -c "from pathlib import Path; from rag_core.adapters.prompt_guard import PromptGuardClassifier; \
PromptGuardClassifier(Path('/app/models/guard')).model()" \
 && chmod -R a-w,a+rX /app/models
ENV HF_HUB_OFFLINE=1
USER app
EXPOSE 8000
CMD ["python", "-m", "rag_api"]

FROM base AS ingest
# gitleaks, pinned by version and by the tarball hash below (the owner of both values).
# The release's own license (MIT) travels with the binary (F05-T26).
ARG GITLEAKS_VERSION=8.30.1
# The tarball's SHA-256, fixed here: a checksums file from the same release can't vouch for a tampered one.
ARG GITLEAKS_SHA256=551f6fc83ea457d62a0d98237cbad105af8d557003051f41f3e7ca7b3f2470eb
RUN apt-get update && apt-get install -y --no-install-recommends curl ca-certificates \
 && cd /tmp \
 && curl -sSLO https://github.com/gitleaks/gitleaks/releases/download/v${GITLEAKS_VERSION}/gitleaks_${GITLEAKS_VERSION}_linux_x64.tar.gz \
 && echo "${GITLEAKS_SHA256}  gitleaks_${GITLEAKS_VERSION}_linux_x64.tar.gz" | sha256sum -c - \
 && tar -xzf gitleaks_${GITLEAKS_VERSION}_linux_x64.tar.gz --no-same-owner -C /usr/local/bin gitleaks \
 && mkdir -p /usr/local/share/doc/gitleaks \
 && tar -xzf gitleaks_${GITLEAKS_VERSION}_linux_x64.tar.gz --no-same-owner -C /usr/local/share/doc/gitleaks LICENSE \
 && chmod 444 /usr/local/share/doc/gitleaks/LICENSE \
 && rm -f gitleaks_* && apt-get purge -y curl && apt-get autoremove -y && rm -rf /var/lib/apt/lists/* \
 && mkdir /data && chown app /data
USER app
CMD ["python", "-m", "rag_ingest"]

FROM base AS backup
# pg_dump and pg_restore of the server's major version (pgvector/pgvector:pg17), from Debian trixie's own
# postgresql-client-17; the job refuses a pg_dump of another major version (F05-T04).
RUN apt-get update && apt-get install -y --no-install-recommends postgresql-client-17 \
 && rm -rf /var/lib/apt/lists/*
USER app
CMD ["python", "-m", "rag_backup", "dump"]
