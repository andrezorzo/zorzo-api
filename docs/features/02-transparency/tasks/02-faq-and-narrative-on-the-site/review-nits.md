# Review nits left for later

Findings the F02-T02 reviews rated as nits, left out of the PR on purpose: none of them changes behaviour
today. A later cleanup task picks them up.

| File (zorzo-site) | Problem | Suggested fix | Status |
| --- | --- | --- | --- |
| `assets/styles.css`, `.doc h4::before` | The decorative "> " before each FAQ question is part of the heading's accessible name, so screen readers read "greater than" on every question; the page's other prefix is `aria-hidden`. | Draw the marker outside the accessible name (a background image or a hidden span written by the tool), or keep it and accept it. | sent to F02-T32: screen readers would stop reading the "> " before each FAQ question (F02-T28); fix in F02-T37 (F02-T32); **Status (F02-T37):** fixed in zorzo-site #34 |
| `tools/build_sections.py`, `replace` | A page with CRLF line endings comes out mixed: CRLF outside the markers, LF inside the generated sections (the page is read byte for byte, the blocks join with "\n"). | Reuse the page's line ending when building a block, or document LF as the page's line ending. | obsolete: F05-T01 retired the file (F02-T18) |
| `tools/build_sections.py`, `_write_page` | The temp file is fsynced but the folder is not after `os.replace`, so the rename may not survive a power loss, while the LLD says "synced and renamed". | fsync the folder after the rename, or drop "synced" from the LLD. | obsolete: F05-T01 retired the file (F02-T18) |
| `tools/build_sections.py`, `_write_page` | In the `finally`, an unlink failure other than a missing file replaces the `RefusedError`, giving a traceback instead of exit 2. | Wrap the unlink in `try/except OSError: pass`. | obsolete: F05-T01 retired the file (F02-T18) |
| `tests/tools/test_build_sections.py`, `test_keeps_the_page_line_endings_and_writes_through_a_link` | The test checks exit codes and the symlink, but not that CRLF outside the markers survives or that the link target was the file rewritten. | Assert `b"\r\n"` outside the markers and the target's changed section. | obsolete: F05-T01 retired the file (F02-T18) |
| `.github/workflows/corpus-sections.yml` | `actions/checkout@v4` is pinned to a tag, while `setup-uv` is pinned to a SHA. | Pin checkout to a SHA too. | obsolete: F05-T01 retired the file (F02-T18) |
