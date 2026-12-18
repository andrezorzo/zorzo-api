# Plan for F05-T25: The images ship their models' licenses

Task: [task.md](task.md) · Spec: [spec.md](../../spec.md) · PRD: [prd.md](../../prd.md)

**Size: not small** (a `plan.md`): the change is in `infra/Dockerfile`, which is in the high risk tier, so the owner
names the pull request. It is one repository (zorzo-api), adds no dependency, and creates or changes no route, event,
table, environment variable or configuration value.

## What is known

Checked on 2026-12-18, reading only (no image build, no key, no billable call):

- **The images today** (`infra/Dockerfile`, `main` at `2a09f400`): three targets, `dashboard`, `api` (also the
  `evals` service's image) and `ingest`, each `FROM base`. `base` copies `pyproject.toml`, `uv.lock`, `packages`,
  `apps`, `domains` and `config`, runs `uv sync --frozen --no-dev`, adds the `app` user and sets `HOME`. Since F05-T24
  the `api` stage copies the repository's `NOTICE` to `/app/models/guard/NOTICE` before the `RUN` that downloads both
  models and ends with `chmod -R a-w,a+rX /app/models`. No other stage holds `NOTICE`. There is no `.dockerignore`:
  the build context is the repository root. F05-T04's `backup` target is planned (its plan, "Files and interfaces")
  and not on `main`; no branch of it exists yet.
- **Which images carry which model:**
  - The rerank model, only in `api`: `RERANK_CACHE_DIR=/app/models/rerank`; `LocalReranker` downloads the five files
    of `local_reranker.MODEL_FILES_SHA256` at `MODEL_REVISION` `1427fd652930e4ba29e8149678df786c240d8825` into the
    Hugging Face cache layout under `/app/models/rerank/models--cross-encoder--mmarco-mMiniLMv2-L12-H384-v1/`.
  - fastText's `lid.176.ftz`, in every image: the root project depends on `rag-core`, which pins
    `fast-langdetect==1.2.0`, and `base`'s `uv sync` installs it into the one `.venv` all targets share.
- **The rerank model's repository at the pinned revision** (Hugging Face's public API,
  `api/models/cross-encoder/mmarco-mMiniLMv2-L12-H384-v1/revision/1427fd65…`, which is also `main` today): not gated,
  card `license: apache-2.0` (tag `license:apache-2.0`). Its 23 files hold no `LICENSE` and no `NOTICE`. Its
  `README.md` at that revision (SHA-256 `474736a6…fc11`) has no copyright line, no author and no attribution request.
  Its base model, `nreimers/mMiniLMv2-L12-H384-distilled-from-XLMR-Large`, declares no license on Hugging Face.
- **Apache License 2.0, section 4** (the canonical text, below): 4(a) "You must give any other recipients of the
  Work or Derivative Works a copy of this License"; 4(b) applies to modified files (the image ships them unmodified);
  4(c) to notices in the Work's Source form (there are none); 4(d) only "If the Work includes a "NOTICE" text file"
  (it doesn't). So the image owes a copy of the license, and the credit in `NOTICE` is ours, not a term.
- **The canonical Apache 2.0 text,** `https://www.apache.org/licenses/LICENSE-2.0.txt`, downloaded 2026-12-18:
  11,358 bytes, 202 lines, ASCII, LF line endings, no trailing whitespace, SHA-256
  `cfc7749b96f63bd31c3c42b5c471bf756814053e847c10f3eb003417bc523d30`.
- **`lid.176.ftz` ships inside the wheel, not at runtime.** The installed `fast-langdetect` 1.2.0 (wheel SHA-256
  `5a4046e1…4459` in `uv.lock`) holds `fast_langdetect/resources/lid.176.ftz` (938,013 bytes, in the wheel's
  `RECORD`), loaded from `Path(__file__).parent / "resources" / "lid.176.ftz"` (`infer.py`); only the `auto` and
  `full` models download `lid.176.bin`, and `rag_core.adapters.language` always uses `lite`. Beside the model file the
  wheel also ships `resources/NOTICE.MD` (340 bytes): "The models are distributed under the Creative Commons
  Attribution-Share-Alike License 3.0", with the license's URI and the fastText page, but no author name, and naming
  a stale path (`fast_langdetect/ft_detect/resources/lid.176.ftz`). The package itself is MIT (its `LICENSE` and
  `dist-info/licenses/`), and its `METADATA` credits "fastText language identification models by Facebook AI
  Research".
- **CC BY-SA 3.0 Unported, section 4** (`https://creativecommons.org/licenses/by-sa/3.0/legalcode.txt`):
  - 4(a): "You must include a copy of, or the Uniform Resource Identifier (URI) for, this License with every copy of
    the Work You Distribute", and "keep intact all notices that refer to this License". A URI suffices; no copy of
    the license text is owed.
  - 4(c): "keep intact all copyright notices for the Work and provide […] (i) the name of the Original Author […] if
    supplied […]; (ii) the title of the Work if supplied; (iii) […] the URI, if any, that Licensor specifies to be
    associated with the Work". The fastText page (`https://fasttext.cc/docs/en/language-identification.html`) names
    the models, says "The models are distributed under the Creative Commons Attribution-Share-Alike License 3.0",
    cites Joulin, Grave, Bojanowski, Douze, Jégou and Mikolov, and is "Copyright © 2022 Facebook Inc.".
- **The repository's `NOTICE`** (8,509 bytes): the guard's credit, the fastText credit (model, project page,
  "shipped unmodified inside the fast-langdetect package", CC BY-SA 3.0 with its URI, its use), "Built with Llama.",
  the Llama attribution sentence and, last, the Llama 4 agreement. No author for fastText, no fast-langdetect
  version, no rerank credit. F05-T24's test pins the bytes from "LLAMA 4 COMMUNITY LICENSE AGREEMENT" to the end of
  the file to the export `LICENSE`'s hash, so the agreement must stay last.
- **CI** (`.github/workflows/ci.yml`): no job builds an image; `paths-ignore` is `docs/**`, `*.md` and the PR
  template, so `NOTICE`, `LICENSES/` and `infra/Dockerfile` run CI. `tests/infra/test_dockerfile.py` (F05-T24) reads
  only the `api` stage.
- **Who publishes the images:** F05-T05's deploy workflow (plan committed, not implemented) builds `api`,
  `dashboard`, `ingest` and `backup` and pushes them to public GHCR packages, which keep every version. Its
  "Blocked by" already names F05-T24, not this task.

## Criteria

### AC1

**Mark:** unit test, backed by a one-time check of the built images recorded in this folder (`image-check.md`).

**Scenario:**

- Given `infra/Dockerfile`, when its stages are read, then `base` copies the repository's `NOTICE` to `/app/NOTICE`
  as a read-only file, and every other stage is `FROM base`, so each published image (`dashboard`, `api`, which the
  `evals` service also runs, `ingest`, and `backup` once F05-T04 adds it) holds it.
- Given `infra/Dockerfile`, when its `api` stage is read, then it copies `LICENSES/Apache-2.0.txt` to
  `/app/models/rerank/LICENSE`, in the folder its `RERANK_CACHE_DIR` names, before the `RUN` that makes
  `/app/models` read-only, and still copies `NOTICE` beside the guard model (F05-T24).
- Given `LICENSES/Apache-2.0.txt`, when it is hashed, then it is Apache's canonical License 2.0 text byte for byte.
- Given the repository's `NOTICE`, when it is read, then it credits the rerank model by the id and revision
  `local_reranker` pins, under the Apache License 2.0, naming where the license's text is; it credits fastText's
  `lid.176.ftz` to Facebook AI Research, with the CC BY-SA 3.0 URI and the fastText page, inside the
  fast-langdetect version the environment has installed; and the Llama agreement is still its last part.
- Given each target built from this branch, when its file system is read as the image's user, then `/app/NOTICE` is
  root-owned, `r--r--r--`, readable and identical to the repository's `NOTICE`, and `lid.176.ftz` is in the
  installed `fast_langdetect`; and in the `api` image `/app/models/rerank/LICENSE` sits beside the
  `models--cross-encoder--mmarco-mMiniLMv2-L12-H384-v1` folder, root-owned, `r--r--r--`, with the canonical text's
  SHA-256, and `/app/models/guard/NOTICE` still equals `NOTICE`.

**Planned tests:**

- Unit, `tests/infra/test_dockerfile.py` (F05-T24's file), module docstring "The images' Dockerfile and their
  third-party notices (F05-T24 AC1, F05-T25 AC1)":
  - `test_every_image_carries_the_notice`: `base`'s instructions hold `COPY --chmod=444 NOTICE /app/NOTICE` exactly
    once; every `FROM` line after `base`'s is `FROM base AS <name>`, and the names include `api`, `dashboard` and
    `ingest`; a missing `base` stage fails the test (no skip). Fails on `origin/main`: no such `COPY`.
  - `test_the_api_image_copies_the_apache_license_beside_the_rerank_model`: the `api` stage holds
    `COPY LICENSES/Apache-2.0.txt /app/models/rerank/LICENSE` exactly once, an `ENV` sets
    `RERANK_CACHE_DIR=/app/models/rerank`, and the `COPY` comes before the `RUN` holding
    `chmod -R a-w,a+rX /app/models`. Fails on `origin/main`.
  - `test_the_apache_license_is_the_canonical_text`: SHA-256 of `LICENSES/Apache-2.0.txt` equals
    `APACHE_LICENSE_SHA256 = "cfc7749b96f63bd31c3c42b5c471bf756814053e847c10f3eb003417bc523d30"` (comment:
    `https://www.apache.org/licenses/LICENSE-2.0.txt`, read 2026-12-18). Fails on `origin/main`: no file.
  - `test_the_notice_credits_the_rerank_model`: on `NOTICE`'s text with runs of whitespace collapsed to one space
    (so a wrapped line doesn't matter), `local_reranker.MODEL`, `local_reranker.MODEL_REVISION`, "Apache License,
    Version 2.0", `LICENSES/Apache-2.0.txt` and `/app/models/rerank/LICENSE` appear. Fails on `origin/main`.
  - `test_the_notice_credits_fasttext`: on the same collapsed text, `lid.176.ftz`, "Facebook AI Research",
    "CC BY-SA 3.0", `https://creativecommons.org/licenses/by-sa/3.0/`,
    `https://fasttext.cc/docs/en/language-identification.html` and `f"fast-langdetect
    {importlib.metadata.version('fast-langdetect')}"` appear. Fails on `origin/main`: no author, no version.
  - F05-T24's two tests stay, on the shared stage helper (Existing tests that change); its NOTICE test keeps proving
    the Llama agreement is the file's last part.
- Built-image check, once, by the implementer, recorded in `image-check.md` in this folder (decision 7).

## Contract

The contract doesn't change.

## Contract verification

None.

## Decisions

1. **Where the notices sit: the whole `NOTICE` image-wide at `/app/NOTICE`, the Apache text beside the rerank model
   at `/app/models/rerank/LICENSE`, and F05-T24's `/app/models/guard/NOTICE` kept.**
   - `/app/NOTICE`, copied in `base`, reaches every target with one line, including any later stage, which the test
     holds to `FROM base`. fastText is in every image, so its credit must be too; the rerank model's credit rides
     along. It is the place a reader of `/app` looks first.
   - The Apache text goes only where the Apache-licensed model is, beside it, like F05-T24's guard notice: someone
     who finds the model folder finds its license without walking the cache layout (`models--…/snapshots/<rev>/`).
     The `dashboard` and `ingest` images get no Apache text: they carry no Apache-licensed model.
   - `/app/models/guard/NOTICE` stays: it is F05-T24's frozen decision 1, the Llama license binds the copy "as a part
     of" the materials, and its test pins it. The `api` image then holds `NOTICE` twice, 8.5 KB, accepted.
   - Rejected, one line each:
     - Only files beside each model: fastText's model sits inside `site-packages`, where a file of ours would mix
       owners with the wheel (and its own `NOTICE.MD` is already there), so the credit still needs an image-wide
       place.
     - Only `/app/NOTICE`, with the Apache text inside it: see decision 3.
     - A trimmed `NOTICE` per image (no Llama text in `dashboard` and `ingest`): one file per image to keep in sync
       by hand, for 8 KB of text that harms no one; each paragraph says which images carry its model instead
       (decision 4).
2. **How the files get there and stay read-only.**
   - `base`, after `ENV HOME=/tmp`, its last line: a comment (the third-party models' credits and licenses travel
     with every image, F05-T25) and `COPY --chmod=444 NOTICE /app/NOTICE`. `base` has no `chmod` step to reuse, and
     `--chmod` makes the mode `r--r--r--` whatever the checkout's umask; the file is root-owned by `COPY`'s default.
     `--chmod` needs BuildKit, Docker's default builder since 23.0 and the builder of F05-T05's `build-push-action`;
     the classic builder fails the build loudly, never ships the file writable. Last in `base`, so a change to
     `NOTICE` never reruns `uv sync`; it reruns what each target builds after `base` (`collectstatic`, the model
     download, the gitleaks fetch), accepted since `NOTICE` rarely changes.
   - `api`: `COPY LICENSES/Apache-2.0.txt /app/models/rerank/LICENSE` beside F05-T24's `COPY`, before the download's
     `RUN`, so the existing `chmod -R a-w,a+rX /app/models` makes it read-only too (F05-T24 decision 3). The stage's
     comment line on the Llama notice gains the Apache text (Apache 2.0 4(a), F05-T25).
   - The name `LICENSE` can't collide with the cache layout (`models--…`, `.locks`, `CACHEDIR.TAG`, `blobs`, as
     F05-T24's check listed for the guard).
3. **The Apache 2.0 text: Apache's canonical `LICENSE-2.0.txt`, pinned by SHA-256, stored as
   `LICENSES/Apache-2.0.txt`.**
   - The model ships no license file at the pinned revision; its card declares `apache-2.0`, which names that text.
     The canonical file, appendix included, is what "a copy of this License" means; its hash is what the test pins.
   - `LICENSES/<SPDX id>.txt` is the REUSE specification's layout (decision 9), so a later third-party license
     (MIT for the binaries of decision 11, in F05-T26) lands beside it.
   - Rejected, one line each:
     - The text inside `NOTICE`: two license texts in one file, the Apache one landing in the guard's folder too, and
       it would have to sit before the Llama agreement, which F05-T24's test needs last.
     - Fetched by `download_snapshot`: the model's repository has no `LICENSE` to fetch.
     - Only the license's URL: Apache 4(a) asks for a copy, unlike CC BY-SA 3.0's 4(a).
4. **What `NOTICE` says** (the Llama part, from "Built with Llama." to the end, doesn't change and stays last):
   - The guard paragraph gains that the model is in the `api` image.
   - A rerank paragraph after it: `cross-encoder/mmarco-mMiniLMv2-L12-H384-v1`, its Hugging Face URL and revision
     `1427fd652930e4ba29e8149678df786c240d8825`, used unmodified as the local rerank model in the `api` image,
     licensed under the Apache License, Version 2.0, whose text is in `LICENSES/Apache-2.0.txt` and, in the `api`
     image, at `/app/models/rerank/LICENSE`.
   - The fastText paragraph gains its author ("by Facebook AI Research", the name fast-langdetect's metadata gives;
     the fastText site supplies no other, 4(c)(i)), the pinned version ("fast-langdetect 1.2.0", so the words
     `fast-langdetect 1.2.0` sit together on one line), and that every image carries it. It keeps the model's name
     (4(c)(ii)), the fastText page (4(c)(iii)), "unmodified" and the license's URI (4(a)).
   - URLs and the `fast-langdetect <version>` phrase are never split across lines; the exact wording is the
     implementer's, within these facts.
5. **fastText needs a credit, not a license copy, and the image-wide `NOTICE` gives it.** CC BY-SA 3.0 4(a) accepts
   the license's URI, which both the wheel's own `NOTICE.MD` (beside the file, kept intact) and our `NOTICE` carry;
   4(c) asks for the author's name, which only ours will carry. No CC BY-SA text is added to the repository.
6. **A new model revision or fast-langdetect version re-reads the license.** The tests tie `NOTICE` to
   `local_reranker.MODEL_REVISION` and to the installed fast-langdetect version, as F05-T24 tied it to the guard's
   revision: a bump fails CI until whoever bumps reads the new revision's card (or the new wheel's bundled model and
   its notice) and updates `NOTICE`. The cost is one `NOTICE` edit per bump of a package pinned with `==`. The LLD
   records the rule (Documents updated).
7. **How a test proves it: the static unit tests on every CI run, and one built-image check per target, recorded in
   `image-check.md`. No CI job builds an image** (F05-T24 decision 4, consumed: the `api` target downloads about
   1.25 GB of models).
   - The check runs on this machine before the pull request, one heavy run at a time (AGENTS.md, "Full
     verification"), at the branch's last code commit, downloading only public models and the pinned gitleaks
     tarball, with no key and no cost. Cheap targets first, so a failure stops before the 1.25 GB download:
     1. `docker build -f infra/Dockerfile --target <t> -t zorzo-api-f05-t25:<t> .` for `dashboard`, then `ingest`,
        then `api` (and `backup` after `ingest`, if F05-T04 has merged by then), each after the previous one ends.
     2. `sha256sum NOTICE LICENSES/Apache-2.0.txt` on the host.
     3. For every image: `docker run --rm zorzo-api-f05-t25:<t> sh -c 'id -un; stat -c "%U %G %A" /app/NOTICE;
        sha256sum /app/NOTICE; ls /app/.venv/lib/python3*/site-packages/fast_langdetect/resources'`.
     4. For `api` also: `docker run --rm zorzo-api-f05-t25:api sh -c 'ls -la /app/models/rerank; stat -c "%U %G %A"
        /app/models/rerank/LICENSE; sha256sum /app/models/rerank/LICENSE /app/models/guard/NOTICE'`.
     5. `docker image rm` of every tag built.
   - Pass: the user is `app`; `/app/NOTICE` is `root root -r--r--r--` with the host's `NOTICE` hash in every image;
     `lid.176.ftz` and `NOTICE.MD` are listed in every image; in `api`, `LICENSE` sits beside
     `models--cross-encoder--mmarco-mMiniLMv2-L12-H384-v1`, is `root root -r--r--r--` and hashes to `cfc7749b…3d30`,
     and the guard's `NOTICE` has the host's `NOTICE` hash. Any difference fails AC1 and goes back to the plan.
   - The record holds the commit, Docker's version, the commands, their output and the verdict, as F05-T24's does.
8. **Decisions consumed:** F05-T24's placement and test of the guard's notice (its decisions 1, 3 and 4): the file
   stays where it is, the new `COPY` follows its pattern, and its two tests keep their assertions. F05-T24 decision 8
   found this task's gap; F05-T20's reading of the Llama license is untouched.
9. **Libraries for third-party notices, weighed; none fits, so a `COPY` and a test.** None is installed; each verdict
   is from what the tool is for:
   - REUSE (the FSFE's `reuse` tool and specification): lints that every file of a repository declares its license
     (SPDX headers or `REUSE.toml`, texts in `LICENSES/`). It covers the repository's own files, not what an image
     holds, and adopting it means annotating the whole repository, a scope of its own. Taken: only its
     `LICENSES/<SPDX id>.txt` naming.
   - pip-licenses: lists the licenses of installed Python packages from their metadata. It would report
     `fast-langdetect` as MIT and miss that its bundled model is CC BY-SA 3.0, and it doesn't see the Hugging Face
     model files at all.
   - ScanCode Toolkit and Syft (SBOMs with license fields): they detect and inventory licenses, but neither writes a
     notice into an image or knows the Hugging Face cache; an SBOM of the images is F05-T05's and F05-T23's
     territory if ever wanted.
   - Ours: one `COPY` per file and the static tests above.
10. **Neighbors on the same file:**
    - F05-T04 adds a `backup` stage. If it is `FROM base`, it inherits `/app/NOTICE` with no edit; if it isn't,
      `test_every_image_carries_the_notice` fails it, on purpose, until the stage carries `NOTICE` (a new published
      image without the notices is the bug this task closes). Whichever merges second rebases.
    - F05-T05 doesn't edit the Dockerfile; its first deploy starts publishing images (decision 12).
    - F05-T23 audits the Dockerfile read-only; nothing to coordinate.
11. **Found while planning, outside this task's AC (decision 13): two binaries in the images ship without their
    license text.**
    - `base` copies `/uv` from `ghcr.io/astral-sh/uv:0.12.7` (uv is MIT or Apache-2.0, `LICENSE-MIT` and
      `LICENSE-APACHE` in its repository) into every image, with no license file.
    - `ingest` extracts only the `gitleaks` binary from its tarball and deletes the rest; gitleaks is MIT (its
      repository's `LICENSE`), whose permission notice "shall be included in all copies or substantial portions".
    - The Python packages carry their own license files in `site-packages`, and Debian's packages theirs in
      `/usr/share/doc`, so they need nothing from us. The rerank model's base, `nreimers/mMiniLMv2-…`, declares no
      license; the image ships the cross-encoder under the license its publisher declares, and that chain is not
      ours to audit.
12. **The order against F05-T05's first deploy: (a), closed by the owner (2026-12-18).** "25 The images ship their
    models' licenses" joins F05-T05's "Blocked by", in this plan commit (a line in its `task.md`; its frozen plan
    doesn't change), so no image reaches GHCR without the rerank license and the fastText credit. Why: GHCR keeps
    every version and making a package public exposes all of them, the same gap F05-T24 decision 11 closed for the
    Llama notice. Rejected: (b) no formal block, the order kept in mind; (c) private packages with the early
    versions deleted by hand before going public.
13. **The license text of the `uv` and `gitleaks` binaries (decision 11): (a), closed by the owner (2026-12-18).**
    It is registered as a task of its own, "26 The images ship their tools' licenses", outside this plan: AC1 is
    about models, and the change touches `base` and `ingest` differently. Rejected: (b) widen this task and amend
    AC1; (c) no action, the risk accepted.
14. **Left to the implementer:** the test helper's and constants' names, the wording of `NOTICE` within decision 4,
    and the comment lines, within the assertions above.

## Files and interfaces

- `infra/Dockerfile`: `base` ends with a comment and `COPY --chmod=444 NOTICE /app/NOTICE`; the `api` stage gains
  `COPY LICENSES/Apache-2.0.txt /app/models/rerank/LICENSE` beside F05-T24's `COPY`, and its comment line names the
  Apache text.
- `LICENSES/Apache-2.0.txt` (new): `https://www.apache.org/licenses/LICENSE-2.0.txt`, byte for byte.
- `NOTICE`: the rerank paragraph, the fastText paragraph's author, version and images, the guard paragraph's image
  (decision 4). The Llama part is unchanged and last.
- `tests/infra/test_dockerfile.py`: the helper `api_stage_instructions()` becomes `stage_instructions(name)` (the
  lines from `FROM <parent> AS <name>` to the next `FROM`, as today); a helper for the stage `FROM` lines; the five
  tests of AC1; constants at the top (the `base` `COPY`, the rerank `COPY`, `RERANK_CACHE_DIR`'s value,
  `APACHE_LICENSE` path, `APACHE_LICENSE_SHA256`, the credit phrases, the fastText URLs), importing `MODEL` and
  `MODEL_REVISION` from `rag_core.adapters.local_reranker` (aliased beside the guard's).
- `docs/features/05-site-in-production/tasks/25-images-ship-model-licenses/image-check.md` (new, in the task PR):
  decision 7's record.
- Decision 12: `docs/features/05-site-in-production/tasks/05-delivery-pipeline/task.md`,
  "Blocked by" gains this task, in this plan commit.

## Existing tests that change

- `tests/infra/test_dockerfile.py`: F05-T24's two tests move from `api_stage_instructions()` to
  `stage_instructions("api")`, and the module docstring names both tasks. Their assertions don't change, and both
  still pass: the guard's `COPY` stays, and `NOTICE`'s new paragraphs go before the Llama agreement, which stays last.
- `ci.yml`'s gitleaks step reads only the `ARG GITLEAKS_*` lines, which don't change.

## Data change

None.

## Documents updated

- `docs/lld.md`, section 1 "Code structure":
  - the paragraph under the heading: every image carries the repository's `NOTICE` at `/app/NOTICE`, root-owned and
    read-only, with each third-party model's credit and license terms, each naming the images that carry it
    (planned, F05-T25);
  - the components table, row "Local rerank", column "Why": Apache-2.0 from its card (no `LICENSE` or `NOTICE` in
    the model's repository); credited in `NOTICE` at its pinned revision; the API image carries the canonical text
    (`LICENSES/Apache-2.0.txt`, pinned by SHA-256) at `/app/models/rerank/LICENSE`, beside the model files,
    root-owned and read-only; a new revision re-reads the card's license and updates `NOTICE` (planned, F05-T25);
  - row "Injection classifier (guard layer L2)": the same `NOTICE` is also at `/app/NOTICE` (planned, F05-T25);
  - row "Language detection (degraded-mode cache lookup)": CC BY-SA 3.0 asks for the license's URI and a credit
    (4(a), 4(c)); the wheel's `NOTICE.MD` beside the model gives the URI, and `NOTICE` credits fastText to Facebook
    AI Research with the URI and names the pinned fast-langdetect version, so a new version re-reads the bundled
    model's license (planned, F05-T25).
- `docs/hld.md`: no change. It records neither the images' contents nor the models' licenses.
- `docs/features/05-site-in-production/tasks/05-delivery-pipeline/task.md`: "Blocked by" gains
  "25 The images ship their models' licenses" (decision 12).
