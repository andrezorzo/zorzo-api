# Plan for F05-T24: The API image ships the Llama license and notice

Task: [task.md](task.md) · Spec: [spec.md](../../spec.md) · PRD: [prd.md](../../prd.md)

**Size: not small** (a `plan.md`): the change is in `infra/Dockerfile`, which is in the high risk tier, so the owner
names the pull request. It is one repository (zorzo-api), adds no dependency, and creates or changes no route, event,
table, environment variable or configuration value.

## What is known

Checked on 2026-12-18, reading only (no image build, no key, no billable call):

- **The image today** (`infra/Dockerfile`, `main` at `dc761d4c`): the `base` stage copies `pyproject.toml`,
  `uv.lock`, `packages`, `apps`, `domains` and `config`; `NOTICE` is not in any image. The `api` stage sets
  `GUARD_CACHE_DIR=/app/models/guard`, then one `RUN` builds `PromptGuardClassifier(Path('/app/models/guard')).model()`
  (and the reranker's), and ends with `chmod -R a-w,a+rX /app/models`, so the models are root-owned and read-only;
  `USER app` comes after. There is no `.dockerignore`: the build context is the whole repository root
  (`infra/compose.yaml`, `context: ..`), `NOTICE` included.
- **What the build fetches:** `download_snapshot` (`rag_core/adapters/onnx_model.py`) calls `snapshot_download`
  with `allow_patterns` set to the five keys of `prompt_guard.MODEL_FILES_SHA256` (`model.onnx`, `tokenizer.json`,
  `tokenizer_config.json`, `config.json`, `special_tokens_map.json`) and `cache_dir=/app/models/guard`, so the model
  files sit in the Hugging Face cache layout under
  `/app/models/guard/models--gravitee-io--Llama-Prompt-Guard-2-86M-onnx/snapshots/45a05fbd…/`. The export's own
  `LICENSE` and `NOTICE` are not fetched.
- **The export at the pinned revision** (Hugging Face's public API,
  `api/models/gravitee-io/Llama-Prompt-Guard-2-86M-onnx/revision/45a05fbd5337a864edc608f994911f009c37ca57`): not
  gated, `license: llama4`, and it holds `LICENSE` (7,553 bytes) and `NOTICE` (111 bytes) beside the model files.
  Both were downloaded at that revision:
  - `NOTICE` is exactly the 1.b.iii sentence, "Llama 4 is licensed under the Llama 4 Community License, Copyright ©
    Meta Platforms, Inc. All Rights Reserved.", with no line ending (SHA-256
    `6d70b1303958ace2c652d10ffcb63cdd8436d49bc0e81c97373df4e329fad0c9`).
  - `LICENSE` is the Llama 4 Community License Agreement (SHA-256
    `90ae4807183070953bd8da5d7be81c4494920fb54c74359383c8a4536bf003c3`).
- **The repository's `NOTICE`** holds that sentence on a line of its own, once, and ends with the export's `LICENSE`
  byte for byte: the bytes from "LLAMA 4 COMMUNITY LICENSE AGREEMENT" (which appears once) to the end of the file
  hash to `90ae4807…`. It also names the export and its revision `45a05fbd…`, and credits fastText's `lid.176.ftz`.
- **The license, as F05-T20 read it** (its task's "## Plan", "The license, read", consumed here): 1.b.i(A) asks for
  "a copy of this Agreement with any such Llama Materials", and 1.b.iii for the attribution notice "within a
  “Notice” text file distributed as a part of such copies". The published images carry the Llama Materials, so
  both apply to the image.
- **CI today** (`.github/workflows/ci.yml`): jobs `check` (uv sync, gitleaks read from the Dockerfile's `ARG`s by
  `sed`, ruff, mypy, pytest) and `terraform`. No job builds an image. `infra/Dockerfile` and `NOTICE` are not in its
  `paths-ignore`, so a change to either runs CI. No test reads `infra/Dockerfile` today (`tests/infra/` has
  `test_compose.py` and `test_systemd_units.py`).
- **Who builds the published images:** F05-T05's deploy workflow (planned, plan committed, not implemented), one
  build per target to `ghcr.io/andrezorzo/zorzo-api/<target>:<commit>` on each push to `main`; GHCR packages start
  private and the owner makes them public (its owner step 6). It doesn't change `infra/Dockerfile` (its "Files and
  interfaces" doesn't name it, and "the Dockerfile's layering" is out of its scope).
- **Another task on the same file:** F05-T04 (in progress) adds a `backup` target to `infra/Dockerfile`, a new
  stage. It doesn't touch the `api` stage.

## Criteria

### AC1

**Mark:** unit test, backed by a one-time check of a built image recorded in this folder (`image-check.md`).

**Scenario:**

- Given `infra/Dockerfile`, when its `api` stage is read, then it copies the repository's `NOTICE` to
  `/app/models/guard/NOTICE`, in the directory its `GUARD_CACHE_DIR` names, before the `RUN` that makes
  `/app/models` read-only, so the file is root-owned, read-only and readable by the `app` user, like the model files.
- Given the repository's `NOTICE`, when it is read, then it holds the attribution notice "Llama 4 is licensed under
  the Llama 4 Community License, Copyright © Meta Platforms, Inc. All Rights Reserved." as a line of its own, and
  ends with the license's full text as published with the model files at the pinned revision (the bytes from "LLAMA
  4 COMMUNITY LICENSE AGREEMENT" to the end hash to the export `LICENSE`'s SHA-256), and it names the export and the
  revision the classifier pins.
- Given the `api` target built from this branch, when its file system is read as the image's user, then
  `/app/models/guard/NOTICE` is there, beside the `models--gravitee-io--Llama-Prompt-Guard-2-86M-onnx` folder,
  owned by root with mode `r--r--r--`, readable, and identical to the repository's `NOTICE` (same SHA-256).

**Planned tests:**

- Unit, `tests/infra/test_dockerfile.py` (new), module docstring "The API image's Dockerfile (F05-T24 AC1)":
  - `test_the_api_image_copies_the_notice_beside_the_guard_model`: from the `api` stage's instructions (the lines
    from `FROM base AS api` to the next `FROM`, comments and blank lines dropped, `\` continuations joined):
    - the instruction `COPY NOTICE /app/models/guard/NOTICE` appears exactly once;
    - an `ENV` instruction sets `GUARD_CACHE_DIR=/app/models/guard` (so the notice's folder is the guard's);
    - the `COPY` comes before the `RUN` that holds `chmod -R a-w,a+rX /app/models`;
    - a missing `api` stage or `RUN` fails the test (no skip).
    It fails on `origin/main`: there is no such `COPY`.
  - `test_the_notice_holds_the_llama_attribution_and_the_license_text`: on `NOTICE`'s bytes:
    - the attribution sentence (a literal in the test) is one of its lines;
    - "LLAMA 4 COMMUNITY LICENSE AGREEMENT" appears once, and the SHA-256 of the bytes from it to the end equals
      `EXPORT_LICENSE_SHA256 = "90ae4807183070953bd8da5d7be81c4494920fb54c74359383c8a4536bf003c3"` (a constant with
      a comment: the export's `LICENSE` at the pinned revision, read 2026-12-18);
    - `prompt_guard.MODEL` and `prompt_guard.MODEL_REVISION` are in its text, so a new revision of the classifier
      fails this test until its license is read again (decision 5).
    It passes on `origin/main` already: it guards the text the image now ships.
- Built-image check, once, by the implementer, recorded in `image-check.md` in this folder (decision 4).

## Contract

The contract doesn't change.

## Contract verification

None.

## Decisions

1. **Where the notice sits: beside the models only, at `/app/models/guard/NOTICE`.** It is the guard's folder
   (`GUARD_CACHE_DIR`), the top of what the image holds of the Llama Materials, so someone who finds the model in
   the image finds the notice next to it, without walking the Hugging Face cache layout
   (`models--…/snapshots/<revision>/`). 1.b.iii binds "copies of the Llama Materials", and only the `api` image
   (also the `evals` service's) carries them. Alternatives, one line each:
   - `/app/NOTICE` too: a second copy in the same image with no second requirement behind it in this task; an
     image-wide notice for every image belongs with the other models' licenses (decision 8).
   - Only `/app/NOTICE`: farther from the materials than "distributed as a part of such copies" reads, and the
     task asks beside the models.
   - Inside the snapshot folder, next to `model.onnx`: that folder is the Hugging Face cache's, written by
     `snapshot_download`; a file copied into it by hand mixes two owners, and its path changes with each revision.
2. **COPY of the repository's `NOTICE`, not a new file, and not the export's files fetched as pinned files.**
   - The repository's `NOTICE` already holds both things the license asks: the 1.b.iii sentence verbatim (which is
     the export's whole `NOTICE`) and the agreement byte for byte as the export's `LICENSE` publishes it. AC1 asks
     for both in one "Notice" file, which this file is. One owner of the text: the repository's `NOTICE`, which
     the image copies unchanged.
   - A new trimmed file (only the Llama part) would be a second copy of the agreement in the repository, to keep
     in sync by hand.
   - Fetching the export's `LICENSE` and `NOTICE` through `download_snapshot`, pinned by SHA-256 in
     `MODEL_FILES_SHA256`: rejected. It adds no text the repository's `NOTICE` lacks, gives two files where AC1 asks
     for one, lands them in the cache's snapshot folder (decision 1), and changes the adapter's runtime check
     (every API start hashes them; every developer's existing cache fetches them again, and an offline one fails).
     The unit test pins the repository's copy to the export `LICENSE`'s hash instead, so drift is caught offline.
3. **The `COPY` goes in the `api` stage, right before the `RUN` that downloads the models**, under the comment that
   says the models stay root-owned and read-only, which gains one line: the license's notice and text (Llama 4
   Community License 1.b.i(A) and 1.b.iii) travel with the model files (F05-T24). The existing `chmod -R
   a-w,a+rX /app/models` then makes it read-only like the models, with no `--chmod` flag and no second permission
   rule. The cost is that a change to `NOTICE` invalidates the download layer, which any source change already does
   (the `RUN` comes after `base`'s source copies, F05-T05 "What is known"), and `NOTICE` rarely changes. A
   `NOTICE` missing from the build context fails the `COPY`, so a later `.dockerignore` that excluded it would
   break the build loudly, never ship an image without it. The `dashboard`, `ingest` and (F05-T04) `backup`
   targets don't change: they carry no Llama Materials.
4. **How a test proves it without building the image in CI: a static unit test, plus one built-image check recorded
   in the task folder. No CI job builds the image.**
   - CI builds no image today, and the `api` target downloads about 1.25 GB of models (the guard's `model.onnx` is
     1.1 GB) on every build; a CI build per pull request for one `COPY` line costs minutes and bandwidth on every
     run. A lighter CI stage can't prove what the `api` image holds, since the file must be in that target.
   - The unit test (AC1) checks the instruction that puts the file there and the file's content, on every CI run,
     in milliseconds, and fails if the `COPY` moves after the `chmod`, leaves the `api` stage, or points away from
     `GUARD_CACHE_DIR`. What it can't see (Docker's own `COPY` semantics) is checked once on a real image.
   - **The built-image check** (`image-check.md`), run by the implementer on this machine before the pull request,
     one heavy run at a time (AGENTS.md, "Full verification"); it downloads only the public models, with no key and
     no cost. From the repository root, at the branch's last commit:
     1. `docker build -f infra/Dockerfile --target api -t zorzo-api-f05-t24:check .`
     2. `sha256sum NOTICE` on the host.
     3. `docker run --rm zorzo-api-f05-t24:check sh -c 'id -un; ls -la /app/models/guard; stat -c "%U %G %A"
        /app/models/guard/NOTICE; sha256sum /app/models/guard/NOTICE; grep -c "LLAMA 4 COMMUNITY LICENSE
        AGREEMENT" /app/models/guard/NOTICE'` (the image's own user, `app`, so a readable file is proved by reading).
     4. `docker image rm zorzo-api-f05-t24:check`.
     The record holds the commit, the commands, their output and the verdict: the user is `app`, `NOTICE` sits
     beside `models--gravitee-io--Llama-Prompt-Guard-2-86M-onnx`, it is `root root -r--r--r--`, its SHA-256 equals
     the host's, and the agreement's title counts 1. Any difference fails AC1 and goes back to the plan.
   - After F05-T05, every push to `main` builds the `api` target from this Dockerfile; the unit test keeps the
     instruction there, so the check isn't repeated per deploy.
5. **A new classifier revision re-reads the license.** The unit test ties `NOTICE` to `prompt_guard.MODEL` and
   `MODEL_REVISION`, and its license text to the export's `LICENSE` hash at that revision: a bump of the model fails
   the test until whoever bumps it reads the new revision's `LICENSE` and `NOTICE` and updates the repository's
   `NOTICE` and the test's hash. The LLD records the rule (Documents updated), since it spans tasks.
6. **Decisions consumed:** F05-T20's reading of the license (its task's "## Plan", "The license, read": the quotes of
   1.b.i and 1.b.iii, and decision 9, which found this gap). Nothing here changes that reading.
7. **Neighbors on the same file and escalation risk:**
   - F05-T04 adds a `backup` stage to `infra/Dockerfile`. The edits don't overlap (this one is inside the `api`
     stage); whichever merges second rebases. The unit test reads only the `api` stage, so a new stage doesn't
     break it.
   - F05-T05 doesn't edit `infra/Dockerfile`, but its first merge starts pushing the images to GHCR. If it merges
     before this task, the first images lack the notice, and GHCR keeps every version (F05-T05 leaves cleaning out
     of scope), so they stay pullable once the packages are public. See the open decision below.
   - F05-T23 (security audit, to do) audits the Dockerfile read-only; nothing to coordinate.
8. **Found while planning, outside this task: the other models in the public images carry no license copy.**
   - The `api` image bakes `cross-encoder/mmarco-mMiniLMv2-L12-H384-v1` (rerank) into `/app/models/rerank`. Its
     Hugging Face card declares `license: apache-2.0`, its repository has no `LICENSE` file, and the repository's
     `NOTICE` doesn't credit it. Apache 2.0 section 4(a) asks to "give any other recipients of the Work or
     Derivative Works a copy of this License".
   - Every image installs `fast-langdetect` (a `packages/core` dependency, `uv sync` in `base`), which ships
     fastText's `lid.176.ftz` under CC BY-SA 3.0; the repository's `NOTICE` credits it, but only the `api` image
     will carry that `NOTICE`, and only in the guard's folder.
   These are not Llama terms and not AC1; they are left to the owner (a task such as "The images ship their models'
   licenses", which could also decide an image-wide `/app/NOTICE`), as F05-T20 decision 9 did for this one.
9. **No library to weigh:** the task adds one `COPY` and a test that reads two files.
10. **Left to the implementer:** the test's helper and variable names, and how the stage's lines are split, within
    the assertions above.
11. **The order against F05-T05's first deploy: (a), closed by the owner (2026-12-18).** "24 The API image ships the
    Llama license and notice" joins F05-T05's "Blocked by", in this plan commit (a line in its `task.md`; its frozen
    plan doesn't change), so no image reaches GHCR without the notice. Why: the project's own rule enforces the
    order, at no real cost to F05-T05, since this task is unblocked and small. Rejected: (b) no formal block, the
    order kept in mind; (c) private GHCR packages with the early versions deleted by hand before going public, since
    making a package public exposes all of its versions at once.
   - Decision 8's finding is registered as a task of its own by the owner's decision (2026-12-18).

## Files and interfaces

- `infra/Dockerfile`: in the `api` stage, `COPY NOTICE /app/models/guard/NOTICE` right before the model download's
  `RUN`, and the comment line of decision 3.
- `tests/infra/test_dockerfile.py` (new): the two AC1 tests, with the constants named at the top (the Dockerfile
  and `NOTICE` paths, the stage line, the `COPY` instruction, the `chmod` text, the attribution sentence, the
  agreement's title, `EXPORT_LICENSE_SHA256`), importing `MODEL` and `MODEL_REVISION` from
  `rag_core.adapters.prompt_guard`.
- `docs/features/05-site-in-production/tasks/24-api-image-ships-llama-notice/image-check.md` (new, in the task PR):
  the built-image check of decision 4.
- If the owner picks option (a) of decision 11: `docs/features/05-site-in-production/tasks/05-delivery-pipeline/task.md`,
  "Blocked by" gains this task, in this plan commit.

`NOTICE` doesn't change.

## Existing tests that change

None. No test reads `infra/Dockerfile` or `NOTICE` today; `ci.yml`'s gitleaks step reads only the `ARG
GITLEAKS_*` lines, which don't change.

## Data change

None.

## Documents updated

- `docs/lld.md`, section 1 "Code structure", the components table, row "Injection classifier (guard layer L2)",
  column "Why", its last sentence ("Llama 4 Community License: credited 'Built with Llama'") gains: the API image
  carries the repository's `NOTICE` (the agreement and the attribution notice, 1.b.i(A) and 1.b.iii) at
  `/app/models/guard/NOTICE`, beside the model files, root-owned and read-only; a new revision of the export
  updates `NOTICE` from that revision's `LICENSE` and `NOTICE` (F05-T24).
- `docs/hld.md`: no change. It records neither the images' contents nor the models' licenses.
- `docs/features/05-site-in-production/tasks/05-delivery-pipeline/task.md`: "Blocked by" gains
  "24 The API image ships the Llama license and notice" (decision 11).
