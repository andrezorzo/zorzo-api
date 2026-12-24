# F05-T34 review nits

Recorded for a later cleanup task, not fixed here (AGENTS.md, "Review findings").

- `tests/core/test_prompts.py`: the idiom `" ".join(text.split())  # the prompt's line breaks as spaces` is
  written inline in five tests (two of them F05-T34's). Suggested fix: one `_flat(text)` helper in the file, called
  by all five. (simplify, reuse and simplification angles)
