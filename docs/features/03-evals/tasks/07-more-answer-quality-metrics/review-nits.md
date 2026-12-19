# Review nits: F03-T07

Review findings left unfixed. None of them changes behavior.

## simplify (2026-12-19)

- `packages/core/src/rag_core/evals/optional.py`, `_pick` and `parse_picks`: the validation of
  `metrics.yaml` is written by hand, while the rest of the eval-set loader (`datasets.py`) uses pydantic
  models. Suggestion: a pydantic `Pick` model and a `TypeAdapter(dict[str, Literal["reported"] | Pick])`.
  The error messages would then match the other eval files.
- `packages/core/src/rag_core/evals/metrics.py`, `CaseScore`: `format_first_ok` and `format_miss` overlap,
  since `format_first_ok is False` exactly when `format_miss is not None`. Suggestion: store the first
  output's outcome and entry, and derive both from them.
- `packages/core/src/rag_core/evals/runner.py`, `_end_to_end_row`: `optional_reasons` is computed after
  the case ends, apart from the optional score fields it reads. Suggestion: build the reasons with
  those fields.
