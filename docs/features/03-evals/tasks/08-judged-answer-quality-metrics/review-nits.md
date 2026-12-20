# F03-T08 review nits

Simplify findings left as they are, with the reason.

- **Stage-candidate wiring** (`apps/evals/src/rag_evals/wiring.py` `stage_wiring`): building the run once with a picks
  filter in `open_run`/`build_wiring` would be cleaner than rebuilding the judge afterwards, but the plan fixes
  `stage_wiring` ("a stage-candidate run's picks without the judged ones").
- **`load_judge_sample` loops** (`packages/core/src/rag_core/evals/agreement.py`): the two judgment × language loops
  stay apart; merging them changes which error a sample with several problems reports first.
- **`HelpfulnessItem.label` as a `Literal`**: pydantic's error would replace the loader's "label ... is not one of ..."
  message the plan fixes.
- **One table for the judged calls** (`runner.py` `_judged_optional`, `agreement.py` `_matches`): the three calls
  differ in payload and reducer, so the per-metric branches stay.
- **Catalog-driven report lines** (`runner.py` `report_lines`, `metrics.py` `harmful_answers`): outside the diff's
  scope; only harmful answers are listed, as the plan decides.
- **Tests**: `conciseness_only` keeps its `rmtree`, since the subprocess finds the copy only in the session's
  `domains_dir`; the judge tests aren't parametrized, since the payload shapes differ.

Code-review findings on the review fixes (config ceiling, conciseness prompt), left as they are, with the reason.

- **Derived figures the question asks for** (`domains/zorzo/src/domain_zorzo/evals/prompts/conciseness.md`, the
  `needed: false` rule): the review suggested "unless the question asks for that figure", so a count of years is
  needed when the question asks how many years. The owner kept the rule (2026-12-20): his labels
  `conciseness-en-1` and `-pt-1` mark the start date as needed and the count derived from it as a repeat.
