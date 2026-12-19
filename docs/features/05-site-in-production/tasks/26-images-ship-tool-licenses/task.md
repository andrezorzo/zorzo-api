# 26: The images ship their tools' licenses

**Status:** in progress

**What to build:** Two binaries in the public images ship without their license text. `base` copies `/uv` from
`ghcr.io/astral-sh/uv` into every image (uv is MIT or Apache-2.0, `LICENSE-MIT` and `LICENSE-APACHE` in its
repository) with no license file, and `ingest` extracts only the `gitleaks` binary from its release tarball and
deletes the rest; gitleaks is MIT, whose permission notice "shall be included in all copies or substantial
portions". The Python packages and Debian's packages carry their own license files, so they need nothing from us.
Found while planning F05-T25 (its decision 11); registered by the owner's decision (2026-12-18).

**Decisions owned:**
- Where each image carries the tools' license texts (beside `/app/NOTICE`, under `LICENSES/`, or beside each binary),
  and how the credits sit with F05-T25's `NOTICE` and `LICENSES/` layout.
- Where each text comes from (the release tarball's own `LICENSE`, or a file in the repository pinned by SHA-256),
  and how a version bump of uv or gitleaks re-reads its license.
- How a test proves each image holds them, in the way F05-T24 and F05-T25 settle for the models.

**Decisions consumed from other tasks:** F05-T25's `/app/NOTICE`, its `LICENSES/<SPDX id>.txt` layout and its test
of the images' notices.

**Blocked by:** 25 The images ship their models' licenses.

- [ ] **AC1** · Each published image holds the license text and copyright notice of every third-party binary it
  carries outside its Python and Debian packages (gitleaks in the `ingest` image; uv, which only the build runs, is
  mounted for `uv sync`, and no image carries it), checked by a test.
