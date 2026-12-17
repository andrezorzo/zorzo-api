# Review nits left for later

Findings the F02-T34 reviews (`simplify`, `code-review` high, `security-audit` on the diff) rated as nits,
left out of the PR on purpose: none of them changes behaviour. A later cleanup task picks them up.

| File | Problem | Suggested fix | Status |
| --- | --- | --- | --- |
| `apps/dashboard/pages/trace_tools.py`, `_chunk_rows` and `_chunk_passages` | A chunk row is an unnamed `(title, content, cut)` tuple read as `rows[chunk][0]`, `[1]` and `[2]`, three lookups in one comprehension; a swapped field wouldn't be caught. The tuple shape is the plan's interface. | A small `NamedTuple` (`ChunkRow`), or unpack the row once. | kept: the item says the tuple shape is the plan's interface. (F05-T17) |
| `apps/dashboard/pages/format.py`, `excerpt` | `if len(flat) <= (room if cut else EXCERPT_CHARS): return flat + EXCERPT_MARK if cut else flat` packs two conditionals on one flag into one line. | Keep the original early return for the uncut text, then `if cut and len(flat) <= room: return flat + EXCERPT_MARK`. | fixed in zorzo-api #298 (F05-T17) |
| `apps/dashboard/pages/views.py`, `_expires_in` | `SECONDS_PER_MINUTE` exists only to build `timedelta(seconds=SECONDS_PER_MINUTE)`. | `ONE_MINUTE = timedelta(minutes=1)`. | fixed in zorzo-api #298 (F05-T17) |
| `tests/dashboard/test_trace_page.py`, `seed_expiring_trace`, the AC3 and AC4 tests | Three more hand-written `INSERT INTO public_traces ... RETURNING id` blocks (the file had several already); `tests/dashboard/conftest.py` `insert_public_trace` takes no payload. | Give `insert_public_trace` a `payload` argument (and an `expires_at` SQL expression) and use it across the file. | fixed in zorzo-api #298 (F05-T17) |
| `tests/dashboard/test_trace_page.py`, `cut_chunks` fixture | Repeats the version, document and chunk inserts of `tests/dashboard/test_retention.py` `seed_version`. | Move `seed_version` to `tests/dashboard/conftest.py` with `status` and chunk `contents` parameters returning the chunk ids. | fixed in zorzo-api #298 (F05-T17) |
| `tests/dashboard/test_trace_page.py`, `CUT_CHUNKS` | Pairs content with the expected excerpt and is unpacked twice (fixture and test). | Two flat dicts, contents and shown excerpts. | fixed in zorzo-api #298 (F05-T17) |
| `tests/dashboard/test_trace_page.py`, `max_age` | Parses `Cache-Control`'s `max-age`; the other page tests compare the header whole. | Move it to `tests/dashboard/conftest.py` if another test needs a range. | kept: the item's condition, another test needing a range, isn't met. (F05-T17) |
