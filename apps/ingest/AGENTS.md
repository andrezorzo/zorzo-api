# AGENTS.md — apps/ingest

One-shot job: runs the core ingest pipeline for a domain (LLD "6.1 Corpus version"). It holds no rules of its
own: the gate, chunking, writes, activation and publishing live in `rag_core.ingest`.

## Prerequisites

- **gitleaks** on the `PATH` (the ingest gate and its tests need it), at the version and tarball SHA-256 in
  `infra/Dockerfile` (`GITLEAKS_VERSION`, `GITLEAKS_SHA256`), which the CI uses too. On Ubuntu, not from apt
  (too old); check the tarball against that fixed hash, never against the release's own checksums file:

  From the repository root:

  ```bash
  V=$(sed -n 's/^ARG GITLEAKS_VERSION=//p' infra/Dockerfile)
  SHA=$(sed -n 's/^ARG GITLEAKS_SHA256=//p' infra/Dockerfile)
  test -n "$V" && test -n "$SHA" \
  && cd /tmp && curl -fsSLO https://github.com/gitleaks/gitleaks/releases/download/v$V/gitleaks_${V}_linux_x64.tar.gz \
  && echo "$SHA  gitleaks_${V}_linux_x64.tar.gz" | sha256sum -c - \
  && tar -xzf gitleaks_${V}_linux_x64.tar.gz gitleaks && mkdir -p ~/.local/bin && mv gitleaks ~/.local/bin/
  ```

- **Ollama** with the pinned model for real embeddings (`EMBEDDER=ollama`, the default):
  `docker compose -f infra/compose.yaml up -d ollama` then
  `docker compose -f infra/compose.yaml exec ollama ollama pull bge-m3:567m`. Without it, `EMBEDDER=fake`
  (local only) embeds deterministically.

- **Where the data goes** (LLD section 2, DataPublisher): `DATA_PUBLISHER=local`, the default, writes
  `DATA_DIR`; `DATA_PUBLISHER=r2` writes the data bucket and needs `R2_ENDPOINT`, `DATA_BUCKET`,
  `R2_DATA_WRITER_ACCESS_KEY_ID` and `R2_DATA_WRITER_SECRET_ACCESS_KEY` (the data writer's R2 token, Object Read &
  Write on that bucket only; never the backup writer's). Production refuses `local` and an `R2_ENDPOINT` that
  isn't `https`, so the production compose sets `r2`. The tests publish to moto's S3 server
  (`tests/fakes/s3.py`): a production-mode run over TLS, with a certificate made once per test session in
  pytest's temporary folder.

## Commands

Run from the repository root, with Postgres up and migrated.

| What | Command |
| --- | --- |
| Ingest the domain corpus into a candidate | `APP_ENV=local DOMAIN=zorzo DATABASE_URL=postgresql://zorzo:zorzo@localhost:5432/zorzo uv run python -m rag_ingest` |
| …and activate it (local only without an eval run) | add `--activate` |
| Ingest another folder | add `--source <folder>` |
| Activate an existing candidate | `… uv run python -m rag_ingest --activate-version <N>`; in production only with a linked passing eval run of that version (`apps/evals/AGENTS.md`) and the judge rule of LLD "6.1 Corpus version", whose `JUDGE_AGREEMENT_MIN` it reads from `EVALS_FILE` (default `config/evals.yaml`). Give it the API's `MODELS_FILE`: the run's `model_config_version` is compared with that file's, so another file refuses every activation. The run's eval set version must be the one the domain package's `evals/` folder holds, so a changed dataset or eval judge prompt needs a new run |
| Tests of this app | `uv run pytest tests/ingest -q` |

The command prints one line `{"summary": {...}}` (version, status, documents, chunks, embedded, copied)
in two cases only: a finished run (status `candidate` or `active`; the counts are null for
`--activate-version`) and a gate rejection (status `rejected`, counts null). It exits 1 on a rejection
and on any other failure: a failed embedding, a refused activation, a failed publish, another run holding
the lock. Those print no summary, only a log line, because what reached the database is uncertain; check
`corpus_versions` (dashboard or psql). SIGTERM (`docker stop`) cancels the run and exits 143; Ctrl-C
does the same and exits 130. A stop while documents are checked or embedded rejects the candidate; a
stop during activation or publishing leaves what the database had: a candidate, activated later with
`--activate-version N`, or an active version without published data, recovered by a new ingest, its
eval run and `--activate-version` (locally, `--activate` in one run).

## Practices

- Corpus files are Markdown with YAML front matter (`doc_key`, `title`, `kind`, `lang`, `authority`,
  `source_url`, `updated`, `reviewed_by_owner`, `status` for a project, which then needs a `source_url`, and the
  optional `series` and `part` (they place a post in a series on the blog): a series name in the document's
  language and a whole number from 1, both or neither, LLD "6.1 Corpus version"); they live in the domain package's `corpus/` folder.
- A change to the FAQ or the career narrative (`faq-<lang>.md`, `narrative-<lang>.md`) reaches the site at its
  next build. The push to `main` starts that build through the Pages deploy hook once F05-T02 sets
  `PAGES_DEPLOY_HOOK_URL` (LLD "5. Interfaces", "Published data"); until then `site-rebuild.yml` fails and the
  site is rebuilt by hand.
- Never log a gate match: a problem names the file and the rule only.
- Test documents with a secret or personal data are generated at test time, never committed.

## Full verification

Same as the repository: see `apps/api/AGENTS.md`, section "Full verification".
