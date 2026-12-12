# Plan for F02-T44: GLM eval judge

Task: [task.md](task.md) · Spec: [spec.md](../../spec.md) · PRD: [prd.md](../../prd.md)

## Criteria

### AC1

**Mark:** document

**Scenario:** Given `judge-agreement.md` in this folder, the reviewer finds the check of 2026-12-11 (from `main`
at `fd9ce63`, with an eval config whose judge is exactly the one `config/evals.yaml` ships with): the command,
the judge with its params, the sample's version, the time, the OpenRouter key usage before and after and the
reported spend, `passed` true with every item judged, the agreement per judgment and per language, and the
disagreeing labels. No new paid call: the config that ships is the one measured.

### AC2

**Mark:** unit test

**Scenario:** Given the repository's `config/evals.yaml` and `config/models.yaml`, when they are loaded, then the
judge is paid with a price, no chain holds its model (the existing test), and its recorded `agreement` reaches
`judge_agreement_min`.

**Planned test:** `tests/evals/test_zorzo_eval_set.py`, the existing "the production eval judge draws on no free
quota", and a new "the production eval judge's agreement reaches the minimum".

### AC3

**Mark:** document

**Scenario:** Given `docs/lld.md` section 6.12, "Eval judge", the reviewer finds the GLM judge with its params,
the owner's decision of 2026-12-11 (F02-T44) and its agreement, with the Mistral judge it replaces named as the
earlier decision.

## Contract

The contract doesn't change.

## Contract verification

None.

## Decisions

- **The judge, as measured.** `config/evals.yaml`'s judge becomes `provider: openrouter`, `model:
  "z-ai/glm-5.3-flash"`, `max_tokens: 1000`, `paid: true`, `price: {input_per_mtok: 0.0375, output_per_mtok:
  0.125}`, `structured_outputs: true`, `params: {reasoning_effort: low}`, `agreement: 0.9727` (107 of 110 labels).
  These are the values the 2026-12-11 check ran with, so its agreement describes this judge.
- **Price ceiling 0.0375 / 0.125.** The price is also OpenRouter's `max_price`, so it picks the providers: Relace
  (fp4, US$0.0356/0.0784) and Fireworks (US$0.0375/0.125) on 2026-12-11. The agreement was measured on them, so
  a higher ceiling would let in providers it wasn't measured on. If both fail, the judge's one entry cools down
  and the case is unscored (LLD 6.12, "Eval judge"), as with Mistral's one provider today.
- **No `sort`.** OpenRouter's default routing under the ceiling, as measured. Throughput doesn't matter to a
  judge that isn't latency-bound.
- **`max_tokens` 1000.** With `reasoning_effort: low` every item answered within it; 300 (Mistral's) leaves no
  room for reasoning. It costs nothing unspent: a run reserves `max_tokens` at the ceiling price per call
  (about US$0.0002 at most for output) and settles the actual.
- **`apps/evals/AGENTS.md` (Costs)** names the judge ("OpenRouter's paid Mistral Small 24B"); it becomes a pointer
  to the eval config's judge, so the next change of judge doesn't touch it. That file makes the task's PR
  high tier (AGENTS.md, "Merge, by risk"): the owner authorizes it by name.
- **The `config/evals.yaml` header** states the decision and its why (owner's decision, 2026-12-11, F02-T44;
  agreement 0.973; Mistral's before it), as the header does today for Mistral.
- **Library before own code:** nothing is built; config and records only.

## Files and interfaces

- `config/evals.yaml`: the judge's values above and its header comment.
- `apps/evals/AGENTS.md`: the Costs bullet points to the eval config's judge.
- `tests/evals/test_zorzo_eval_set.py`: the new AC2 test.
- `docs/features/02-transparency/tasks/44-glm-eval-judge/judge-agreement.md`: AC1's record.

## Existing tests that change

None.

## Data change

None. The next stored run records `judge_model` `openrouter/z-ai/glm-5.3-flash (reasoning_effort=low)`; at
activation that is a change of judge, accepted with its `judge_agreement` 0.9727 (LLD 6.1 "Corpus version").

## Documents updated

- `docs/lld.md`, section 6.12, "Eval judge": the owner's decision of 2026-12-11 (F02-T44), the GLM judge with
  its params and agreement, replacing Mistral Small.
