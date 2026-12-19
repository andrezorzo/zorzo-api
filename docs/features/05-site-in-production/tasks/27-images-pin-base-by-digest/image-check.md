# F05-T27 one-time check (AC1, AC2)

The one-time check of plan decision 9, run on 2026-12-19 on the owner's machine (Docker 29.1.3), at commit
`fe08c011866bce43e95240537c08734f49ea239b`, the branch's last code commit. It read registries and built one target,
with no key and no cost. The running local stack was not restarted.

## Commands and output

1. `docker buildx imagetools inspect <ref>` for each pinned reference: each is an OCI image index
   (`application/vnd.oci.image.index.v1+json`) whose digest is the pinned one and which lists `linux/amd64`:

   ```
   docker.io/library/python:3.13-slim-trixie@sha256:168d3a5d10f2152f8e8d77b6843ac82c22a846cfefeef7afdf9aa630404e82a7
   ghcr.io/astral-sh/uv:0.12.7@sha256:95f2aa1fe59274951cfe9b0cbc7972e879ff1004bc8945d130a32eb0dbd85945
   docker.io/pgvector/pgvector:0.8.7-pg17-bookworm@sha256:b513c48566e4777cd3370451400000c78eda6a08131d68f4c31d4a76f27bd8fd
   docker.io/ollama/ollama:0.40.17@sha256:ccc42bcd3d5fcf7ab0d532b300382154e1a4da56fc666bdb313b78ebdd912754
   ```

   The Python image's amd64 config carries no `org.opencontainers.image.version` label (the labels map is empty),
   so the version was read from the image itself instead: `docker run --rm python:3.13-slim-trixie@sha256:168d3a5d…
   sh -c 'python -V; . /etc/os-release; echo $PRETTY_NAME'` prints `Python 3.13.18` and
   `Debian GNU/Linux 13 (trixie)`.
2. `docker build -f infra/Dockerfile --target dashboard -t zorzo-api-f05-t27:dashboard --progress=plain .`: exit 0,
   and the log resolves both pins:

   ```
   #5 resolve ghcr.io/astral-sh/uv:0.12.7@sha256:95f2aa1fe59274951cfe9b0cbc7972e879ff1004bc8945d130a32eb0dbd85945 0.0s done
   #6 resolve docker.io/library/python:3.13-slim-trixie@sha256:168d3a5d10f2152f8e8d77b6843ac82c22a846cfefeef7afdf9aa630404e82a7 0.0s done
   ```

   `docker run --rm zorzo-api-f05-t27:dashboard python -c "import rag_core; print('rag_core ok')"` prints
   `rag_core ok`; `docker image rm` removed the tag.
3. `docker compose -f infra/compose.yaml config --images`, with the file's required variables set to the
   placeholder `placeholder` (the worktree has no `infra/.env`):

   ```
   zorzo-dashboard-admin
   ollama/ollama:0.40.17@sha256:ccc42bcd3d5fcf7ab0d532b300382154e1a4da56fc666bdb313b78ebdd912754
   zorzo-dashboard
   zorzo-migrate
   zorzo-api
   pgvector/pgvector:0.8.7-pg17-bookworm@sha256:b513c48566e4777cd3370451400000c78eda6a08131d68f4c31d4a76f27bd8fd
   ```

   The running local containers, read with `docker inspect <c> --format '{{.Config.Image}}'` and the repo digests of
   their image: `zorzo-postgres-1` was started from `pgvector/pgvector:pg17` and runs
   `pgvector/pgvector@sha256:b513c48566e4777cd3370451400000c78eda6a08131d68f4c31d4a76f27bd8fd`; `zorzo-ollama-1`
   runs `ollama/ollama@sha256:ccc42bcd3d5fcf7ab0d532b300382154e1a4da56fc666bdb313b78ebdd912754`. Both are already
   the pinned bytes, so the next `docker compose up` changes nothing under the local data.

## Verdict

Pass. Every pinned reference resolves to an image index that serves `linux/amd64`; the build takes both Dockerfile
pins and the image works; the compose file lists only pinned registry images besides our own; the local stack
already runs the pinned digests. One step differs from the plan's wording: the Python version came from the
image (`python -V`), because the image has no version label.
