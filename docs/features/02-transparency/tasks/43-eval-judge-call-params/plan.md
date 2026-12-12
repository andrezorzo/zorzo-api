# Plan for F02-T43: Eval judge call params

Task: [task.md](task.md) · Spec: [spec.md](../../spec.md) · PRD: [prd.md](../../prd.md)

## Criteria

### AC1

**Mark:** unit test

**Scenario:** Given an eval config whose judge has `params: {reasoning_effort: low, sort: throughput}` and a
price, when the judge's stage is built for the eval judge's gateway, then its one entry carries those params, so
the gateway sends `reasoning_effort` and OpenRouter's provider sort as it does for a chain entry (F02-T14's and
F02-T15's tests prove the entry-to-request part); given a judge without params, its entry has none, and a judge
with `structured_outputs: false` still gets JSON mode.

**Planned test:** `tests/evals/test_config.py` (new), "the judge's params reach its entry" and "a judge without
params keeps its entry as before".

### AC2

**Mark:** unit test

**Scenario:** Given an eval config whose judge params hold `json_mode: true`, or a field outside the entry params
(`top_p`), when it is loaded, then loading raises; `structured_outputs` alone decides JSON mode.

**Planned test:** `tests/evals/test_config.py`, "judge params that ask for JSON mode are refused" and "judge
params with an unknown field are refused".

### AC3

**Mark:** document

**Scenario:** Given `docs/lld.md` section 3 "Configuration", "Eval config", the reviewer finds the judge's
optional `params`, the fields it takes and why `json_mode` is left to `structured_outputs`.

## Contract

The contract doesn't change. (The eval config's shape changes; the LLD owns it, see "Documents updated".)

## Contract verification

None.

## Decisions

- **Reuse `EntryParams`.** The judge gets `params: EntryParams | None`, the type a models-config entry uses, so
  the judge's call takes the same fields with the same checks (strict, no extra field) and the gateway needs no
  change: `EvalJudge.stage()` puts them on the judge's entry.
- **JSON mode stays with `structured_outputs`.** Params with `json_mode: true` are refused at load: two fields
  for one fact could disagree. `stage()` adds `json_mode` when `structured_outputs` is false, keeping the params'
  other fields.
- **`sort` needs a price.** The entry's own check (a sorted entry needs a price) applies, since the judge's entry
  is built from it; no new check.
- **No judge change.** `config/evals.yaml` keeps the Mistral judge with no params; switching to a reasoning
  judge is a later decision with its own agreement check.
- **Library before own code:** nothing new is built; the params already travel through LiteLLM (F02-T14).

## Files and interfaces

- `packages/core/src/rag_core/evals/config.py`: `EvalJudge.params: EntryParams | None`, a validator refusing
  `json_mode`, and `stage()` merging the params with JSON mode.
- `tests/evals/test_config.py`: new, AC1 and AC2.

## Existing tests that change

None.

## Data change

None.

## Documents updated

- `docs/lld.md`, section 3 "Configuration", "Eval config": the judge's optional `params`.
