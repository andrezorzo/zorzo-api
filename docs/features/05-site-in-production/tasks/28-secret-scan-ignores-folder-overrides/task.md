# 28: The corpus secret scan ignores overrides inside the scanned folder

**Status:** in progress

**What to build:** the ingest gate's secret scan (`GitleaksScanner`, `docs/lld.md` "Secret scan") runs gitleaks with its
defaults over the corpus folder, so files and markers inside the folder it scans can change what the scan reports, and
the gate checks only the folder's Markdown files. The scan's result must depend only on the project's own rules and the
documents' content. Found by the security audit's run 1 (F05-T23), a `needs_validation` lead whose tool behavior the
parent confirmed locally with gitleaks 8.30.1 and dummy values; registered by the owner's decision (2026-12-20).

**Decisions owned:**
- Which rule set the scan uses, and how it is passed (a config file the image ships, read from outside the scanned
  folder, or gitleaks' built-in rules made explicit), and the flags that make it ignore inline allow markers and
  ignore lists.
- What the gate does with an entry of the source folder that isn't a corpus Markdown file (a hidden file, another
  extension, a subfolder): refused, with which gate problem.

**Decisions consumed from other tasks:** F05-T26's gitleaks pin and `ARG GITLEAKS_VERSION`.

**Blocked by:** none.

- [ ] **AC1** · A corpus folder holding a dummy secret fails the ingest gate whatever the folder also holds:
  a gitleaks configuration file, a gitleaks ignore file, or an inline allow marker on the secret's line, checked by a
  test that runs the real scanner on each case.
- [ ] **AC2** · The gate refuses a source folder with any entry besides the corpus Markdown files, naming the entry,
  checked by a test.
