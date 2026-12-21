# Plan for F05-T28: The corpus secret scan ignores overrides inside the scanned folder

Task: [task.md](task.md) · Spec: [spec.md](../../spec.md) · PRD: [prd.md](../../prd.md)

**Size: not small** (a `plan.md`). It changes an LLD rule later tasks keep (section 6.1, "Corpus version": what the
corpus folder may hold) and the secret scan's row in section 1. It touches one repository (zorzo-api), in the medium
risk tier (code, tests, the core's packaged rule file); no Dockerfile, workflow or `.github/` file changes. It adds no
dependency and creates or changes no route, event, table, environment variable or configuration value.

## What is known

Checked on 2026-12-20 with the pinned gitleaks 8.30.1 (`~/.local/bin/gitleaks`, the version `ARG GITLEAKS_VERSION`
pins), an empty environment and throwaway folders holding one `doc.md` with a dummy token-shaped value. No key, no
network, no billable call.

- **Today's call** (`GitleaksScanner.scan`): `gitleaks dir --no-banner --redact --log-level error --exit-code 3
  --report-format json --report-path - <folder>`. Plain folder: exit 3, one finding. With a `.gitleaks.toml` in the
  folder allowlisting `.*`: exit 0, no finding. With `# gitleaks:allow` on the secret's line: exit 0, no finding.
  With a `.gitleaksignore` holding the finding's fingerprint, in the folder or in the working directory: exit 0, no
  finding.
- **What the flags fix:**
  - `--config <file>` wins over every other source (gitleaks' order: `--config`, `GITLEAKS_CONFIG`,
    `GITLEAKS_CONFIG_TOML`, then `<target>/.gitleaks.toml`). A file holding only `[extend]` `useDefault = true` gives
    the default rules: the plain folder still exits 3.
  - `--ignore-gitleaks-allow`: the inline marker case exits 3.
  - `--gitleaks-ignore-path <dir with no .gitleaksignore>`: a `.gitleaksignore` in the working directory no longer
    applies (exit 3).
  - **No flag stops a `.gitleaksignore` inside the scanned folder:** with all three flags it still exits 0. Only the
    gate refusing that entry (AC2) closes it.
- **The gate** (`rag_core.ingest.gate.check`) reads `source.glob("*.md")` only, then scans the whole folder. A hidden
  file, another extension or a subfolder is never looked at by the gate itself.
- **The corpus folder** (`domains/zorzo/src/domain_zorzo/corpus`) holds 48 Markdown documents and one `.gitkeep`.
  `tests/fixtures/corpus` holds only Markdown documents. No code reads `.gitkeep`.
- **Packaging:** `rag-core` builds with hatchling, which ships every file under `src/rag_core/` (a `.toml` included);
  the image copies `packages/` and installs the workspace, so a packaged file is at the same place in every image and in
  CI.

## Criteria

### AC1

**Mark:** integration test.

**Scenario:** Given a corpus source folder whose `leak.md` holds a dummy secret, when the ingest runs over it with the
real gitleaks, in each of three cases (the folder also holds a `.gitleaks.toml` that allowlists everything; the folder
also holds a `.gitleaksignore` with the finding's fingerprint; the secret's line ends in `gitleaks:allow`), then the
candidate version is `rejected` and the secret's value is not in the output. In the configuration and marker cases the
output names `leak.md` with a `secret:` rule, proving the scan itself still found it; in the ignore-file case the output
names `.gitleaksignore` (AC2's refusal), since no flag stops gitleaks from reading it.

**Planned test:** integration, `tests/ingest/test_ingest.py`, "a secret is rejected whatever the folder carries to
silence the scan", parametrized over the three cases, built on the existing `source` fixture and
`test_rejects_a_document_with_a_secret`'s made-up key. Plus one scanner test,
`tests/ingest/test_gate.py`, "a gitleaksignore in the working directory doesn't hide a secret", which runs
`GitleaksScanner().scan` from a working directory holding one (the gate can't refuse that file, so the scan's flags
must), with the real gitleaks like the other ingest tests (CI installs the pinned binary). In the configuration
case the output also names `.gitleaks.toml` (AC2's refusal); the test asserts on `leak.md`'s secret rule.

### AC2

**Mark:** integration test.

**Scenario:** Given a source folder of valid documents that also holds one other entry, when the ingest runs over it,
then the candidate is `rejected` and the output names that entry with the rule "not a corpus document", for each of: a
hidden file (`.notes`), a file with another extension (`notes.txt`), a subfolder (`drafts/`), and a directory named
`old.md`. A folder of only Markdown documents passes as before.

**Planned test:** integration, `tests/ingest/test_ingest.py`, "rejects any entry besides the corpus documents",
parametrized over the four entries. The existing passing-ingest tests prove the clean case.

## Contract

The contract doesn't change: no route, stream event or table is created, changed or removed. The gate's new problem is
an ingest report line, like the rules it joins.

## Contract verification

Nothing to verify: the contract doesn't change.

## Decisions

- **The rule set is a file the core ships, `packages/core/src/rag_core/adapters/gitleaks.toml`** (`[extend]`
  `useDefault = true`, nothing else), passed with `--config`, found through the adapter module's own folder. Why: the
  explicit config is the only source gitleaks reads before the target's `.gitleaks.toml`, and a packaged file needs no
  Dockerfile, CI or settings change. Rejected: `GITLEAKS_CONFIG_TOML` in the subprocess's environment (the same effect,
  but an environment variable is easier to lose in a refactor than a flag on the command line); a file under `config/`
  (another path to wire through settings for a value nobody tunes).
- **`--ignore-gitleaks-allow`** is added, so an inline marker never silences a finding.
- **`--gitleaks-ignore-path` points at the rule file's folder,** which holds no `.gitleaksignore` (a test asserts it),
  so the working directory's ignore file doesn't apply. The default (`.`) made the result depend on where the ingest was
  started.
- **The gate refuses every entry of the source folder but regular `*.md` files,** before reading any: hidden files,
  other extensions, subfolders and a directory named `*.md`, each a `Finding(<entry name>, "not a corpus document")`.
  The symlink rule stays as it is, and a symlink named `*.md` keeps its own `symlink` problem. Why: it is the only
  control over a `.gitleaksignore` in the folder, and it also stops any other file the scan would read and the gate
  wouldn't. The finding names the entry, since the name is the owner's own file, never a document's content.
- **The corpus folder's `.gitkeep` is removed,** since the rule would refuse it and the folder isn't empty.
- **The secret's value never reaches the output:** `--redact` stays, and the tests assert the key is absent.
- **Library before code:** nothing to build besides flags; gitleaks is the scanner, and its own flags and the gate are
  the whole change. No other secret scanner is weighed: changing the scanner is not this task.
- **Out of scope:** a `.gitleaksignore` at the repository root, or a change to how CI calls gitleaks elsewhere: CI runs
  only the ingest tests' scans, through this adapter.

## Files and interfaces

- `packages/core/src/rag_core/adapters/gitleaks.toml`: new, the rule set.
- `packages/core/src/rag_core/adapters/gitleaks.py`: `GitleaksScanner.scan` adds `--config <rule file>`,
  `--ignore-gitleaks-allow` and `--gitleaks-ignore-path <its folder>`; a module constant names the rule file.
- `packages/core/src/rag_core/ingest/gate.py`: `check` refuses every entry of `source` that isn't a regular `*.md`
  file (a module constant names the rule text); the docstring states the folder rule.
- `domains/zorzo/src/domain_zorzo/corpus/.gitkeep`: removed.
- `tests/ingest/test_ingest.py`, `tests/ingest/test_gate.py`: the tests above.

## Existing tests that change

None. The existing secret test keeps passing; no fixture folder holds anything but documents.

## Data change

None.

## Documents updated

- `docs/lld.md`, section 1, "Secret scan" row: the rule file, the two flags, and the folder `.gitleaksignore` that only
  the gate can refuse (F05-T28).
- `docs/lld.md`, section 6.1, "Corpus version": the source folder holds only the corpus' Markdown documents; any other
  entry fails the run, named by its entry name (F05-T28).
