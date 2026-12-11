# Review nits (F04-T04)

## code-review high, round 1

- **`tests/dashboard/test_trace_page.py`, `test_a_trace_with_no_tool_span_renders_as_before`:** the check
  `'class="via"' not in html` can never fail, because the template renders `class="via mono"`. Fix: assert on
  `'class="via'`.
  **Status (F02-T20):** fixed in F02-T20
- **`apps/dashboard/pages/trace_tools.py`, `TOOL_CHUNKS_SQL`:** the excerpt is built from
  `left(c.content, EXCERPT_READ_CHARS)`. When whitespace runs in those 640 characters flatten to 160 or fewer, a
  longer chunk loses the "..." mark. Fix: also select `length(c.content)` and add the mark when the read was cut.
  **Status (F02-T24):** sent to F02-T32.
  **Status (F02-T32):** fix in F02-T34
  **Status (F02-T34):** fixed
- **zorzo-site `assets/js/i18n.js`, `toolStatus`:** an `ok` end with `ms: null` is valid under the schema, and
  it renders "null ms". Fix: show the bare label (no time) when `ms` is null.
  **Status (F02-T28):** sent to F02-T32: an `ok` tool step with no time would show the bare label instead of "null ms"
  **Status (F02-T32):** accepted risk (residual-risk.md)
- **`apps/dashboard/pages/views.py`, timeline order `(started_at, id)`:** if a tool span and its `tools` span
  start at the same moment, the tool row can sort above its `tools` row. Fix: break ties with the stage
  first (non-tool spans before tool spans).
  **Status (F02-T24):** sent to F02-T32.
  **Status (F02-T32):** fix in F02-T34
  **Status (F02-T34):** fixed
- **`apps/dashboard/pages/trace_tools.py`, interface:** the plan's `tool_rows(spans, events) -> (rows,
  cut_rows)` became `cut_calls(events)` plus the tool fields filled in `views._row`. The behavior matches the
  plan, so nothing changes; recorded for whoever compares the code with the plan.
  **Status (F02-T24):** kept: a record of a plan deviation that asks for no change.
- **zorzo-site `assets/js/ui/ask.js`, `toolSourceItem`:** the item is a focusable `<button>` with no action (a
  tool source has no text to open). Fix: use a non-interactive element with the same styling.
  **Status (F02-T28):** sent to F02-T32: a tool source would stop being a focusable button
  **Status (F02-T32):** fix in F02-T37
  **Status (F02-T37):** fixed in zorzo-site #34
- **`apps/dashboard/pages/static/pages/styles.css`, trace sources table:** at 1536 px the cited number badge
  in the first column wraps ("[1" over "]"). This was already so before this task (seen in the AC4 screenshots).
  Fix: `white-space: nowrap` on the badge, or a wider first column.
  **Status (F02-T24):** sent to F02-T32.
  **Status (F02-T32):** fix in F02-T34
  **Status (F02-T34):** fixed
- **zorzo-site `assets/styles.css`, `.src-link`:** the link under a source item is small at 390 px. This was
  already so before this task (seen in the AC4 screenshots). Fix: a larger size in the narrow-screen rules.
  **Status (F02-T28):** sent to F02-T32: `.src-link` would get larger at 390 px
  **Status (F02-T32):** fix in F02-T37
  **Status (F02-T37):** fixed in zorzo-site #34

## code-review high, round 2

- **`apps/dashboard/pages/views.py`, `_Source.marks` comment, and `apps/dashboard/pages/trace_tools.py`, module
  docstring:** both describe only a tool passage's marks; since `fc22846` a retrieval hit a tool also returned
  carries marks too. Fix: say "a tool passage's or a hit's calls" in both.
  **Status (F02-T24):** fixed.
- **`apps/dashboard/pages/trace_tools.py` and `views.py`, `chunk_marks`:** computed twice per render, in
  `tool_passages` and in `_trace_context`. Fix: compute it once in `_trace_context` and pass it to
  `tool_passages`.
  **Status (F02-T24):** fixed.
- **`apps/dashboard/pages/trace_tools.py`, near `EXCERPT_READ_FACTOR`:** the reason "room for whitespace
  runs" is written twice (the block comment and the constant's comment). Fix: keep one.
  **Status (F02-T24):** fixed.

## simplify (skipped, recorded)

- zorzo-site `assets/js/ui/ask.js`, `showClaims`: build `{key, render}` items instead of branching on the
  key's type when drawing the sources.
  **Status (F02-T28):** fixed in zorzo-site #32
- `apps/dashboard/pages/views.py`, `_Row`: precomputed `detail` and `tip_lines` for the template.
  **Status (F02-T24):** fixed.
- `apps/dashboard/pages/views.py` and `trace_tools.py`: merge `_Source` and `ToolPassage`.
  **Status (F02-T24):** fixed.
- zorzo-site `assets/js/ui/ask.js`: build the `docTitles` map lazily.
  **Status (F02-T28):** fixed in zorzo-site #32

## code-review high, round 3

- **`apps/dashboard/pages/templates/pages/trace.html`, mark legend:** "a passage with no scores came only from a
  tool, and its excerpt is read from the corpus" is false for a cited tool source (a web link or a
  `list_projects` passage: no excerpt, not corpus text) and for a deleted chunk ("#<id>"). Fix: limit it again,
  "…came only from a tool; a document's excerpt is read from the corpus, which is public", EN msgid and PT
  msgstr, then rebuild the `.mo`.
  **Status (F02-T24):** sent to F02-T32.
  **Status (F02-T32):** fix in F02-T34
  **Status (F02-T34):** fixed
- **`apps/dashboard/pages/views.py`, `has_tool_passages`:** true also when the only mark is on a retrieval hit;
  rename to `has_marks` (views and the template's `{% if %}`), per AGENTS.md's "names that say what a thing is".
  **Status (F02-T24):** fixed.
- **`tests/dashboard/test_trace_page.py`, legend checks:** only the first clause is checked, and the absence
  check runs in EN only; check the whole sentence, and absence in PT too.
  **Status (F02-T20):** fixed in F02-T20
