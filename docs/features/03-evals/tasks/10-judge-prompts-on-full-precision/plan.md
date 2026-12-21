# Plan for F03-T10: The eval judge kept off 4-bit builds

Task: [task.md](task.md) · Spec: [spec.md](../../spec.md) · PRD: [prd.md](../../prd.md)

**Size: not small** (a `plan.md`). It changes the eval set (the conciseness prompt, maybe the correctness prompt and
the judge sample), the eval judge's config (`config/evals.yaml`) and the agreement report's lines, and makes paid
calls. One repository (zorzo-api), medium risk tier: prompts, sample, config, a few lines of code and tests; no
migration, workflow, Dockerfile or secret.

## What is known

- F03-T09's check 1 (its `judge-agreement.md`): the filtered judge (Hyperbolic, bf16, every call) missed
  `conciseness-en-1`, `-en-2`, `-pt-1`, `-pt-2` (one claim each) and `correctness-en-3`, `-pt-3`. The same items in
  both languages: a systematic reading, not noise.
- The report names the failed items but not which claim missed or what the judge said, so the cause can't be read from
  it today.
- Reading the items against the prompts (no paid call):
  - `correctness-*-3`: the expected answer has "which overlaps well with US and European business hours" and
    "Rio Grande do Sul"; the claims leave both out. The prompt says `stated: false` when the claims "leave out part of
    the expected answer", so a literal judge answers false where the label says true. The label and the prompt
    disagree; the judge may be right.
  - `conciseness-*-1` ("How many years of experience…"): claim 2, "more than 20 years", is labeled not needed (a
    figure derived from claim 1's start date, the prompt's own rule), but it is the only claim that gives the count
    the question asks for. Likely miss.
  - `conciseness-*-2` ("Since when…", after "Does André work for US companies?"): claim 2, "mostly for US-based
    companies", is labeled needed (it answers the carried part). Likely miss on the earlier-question rule.
- The conciseness prompt was reworded three times in F03-T08 against Wafer's nvfp4 build on this same sample
  (F03-T08's `judge-agreement.md`, "Measured on the tuned sample"), so a fourth rewording on the same items fits the
  sample again unless something new holds it in check.
- The prompts are hashed into the eval set version, so the next activation needs a pre-release run on the new
  version; the filter and ceiling change the judge's name, so it is a change of judge at activation (allowed with
  agreement ≥ `JUDGE_AGREEMENT_MIN` and `config/models.yaml` unchanged in the same release, F03-T09's
  `residual-risk.md`).
- The ceiling 0.10 / 0.50 doubles the judge's price ceiling. At Hyperbolic's listed price (0.06375 / 0.2175) a nightly
  run's judge spend grows about 10–30% over today's (~US$0.021 estimate, F03-T08 `run-cost.md`), well under
  `NIGHTLY_RUN_BUDGET_USD`.

## Criteria

### AC1

**Mark:** document.

**Scenario:** Given the reworded prompt(s), the judge config with `quantizations: [int8, fp8, fp16, bf16, fp32]` and
the 0.10 / 0.50 ceiling (endpoints read again that day), when `python -m rag_evals.agreement` runs with the production
key (the owner's go-ahead is this plan's approval), then the task's `judge-agreement.md` records the command, date,
spend, endpoints, result per judgment and language, the providers that served it (all in the filtered set) and each
check before it; every picked judged metric and the overall are at or above `JUDGE_AGREEMENT_MIN`, the hold-out items
included (Decisions, "Hold-out items").

### AC2

**Mark:** document.

**Scenario:** Given AC1 passed, when the reviewer reads `config/evals.yaml`, then the judge holds the filter, the
ceiling and AC1's measured `agreement`, its comment names the check's record, and the existing config tests pass
(`tests/evals/test_config.py` loads the real file).

### AC3

**Mark:** unit test.

**Scenario:** Given an item whose judge verdict misses one of its labels, when the agreement report lines are built,
then the item's line names the missed claim number(s) and the judge's and the label's value, never the text.

**Planned test:** unit, `tests/evals/test_agreement.py`, "a failed item's line names the missed claims and both
values".

## Contract

No route, stream event or table changes. What changes:

- **Agreement report stderr line of a failed item**: `<id> <lang> <judgment>: FAIL <reason>` becomes, for a
  verdict that missed, `<id> <lang> <judgment>: missed claim <i> (judge <value>, label <value>)[, …]`; the JSON summary
  on stdout doesn't change.
- **`config/evals.yaml` judge:** `params` gains `quantizations`, `price` becomes 0.10 / 0.50, `agreement` the
  measured value.
- **Eval set version:** changes with the prompt text (and the sample, which the version doesn't hash).

## Contract verification

- Failed item's line with missed claims and values: AC3.
- Judge config values: AC2; that they reach the call and the judge's name: F03-T09's tests, unchanged.

## Decisions

- **Diagnose before rewording.** The first paid call is one agreement check with the filtered judge and the current
  prompts, its report now naming each missed claim and both values (AC3). Each miss is then classed as (a) the prompt
  is ambiguous or silent, (b) the label contradicts the prompt's own rule, or (c) the judge is wrong against a clear
  rule; only (a) leads to rewording, (b) is the owner's call on the label, (c) is recorded and left.
- **Rules, not cases.** A reworded prompt states a general rule (a class of claim or question), never a phrase or fact
  of a sample item; the review checks that no item's wording or fact appears in a prompt.
- **A label changes only with the owner.** A miss classed (b) is shown to the owner with the item, the prompt's rule
  and the judge's value; he relabels, rewrites the item or keeps it; each change is recorded in `judge-agreement.md`
  with the reason.
- **Attempts:** after the diagnostic, at most three checks (about US$0.0022 each; all paid calls of the task under
  US$0.02). If the third fails, stop and take it to the owner; the config isn't adopted.
- **Correctness prompt:** reworded only if the diagnostic shows `correctness-*-3` is class (a) (e.g. what counts as
  "part of the expected answer": a fact, not a comment on it). If it's (b), it's a label decision.
- **Endpoints read again** (public `/api/v1/models/z-ai/glm-5.3-flash/endpoints`, no key) before the first and the
  adopting check; if the qualifying set changed (fewer than two providers of 8 bits or more under the ceiling, or
  none with structured outputs), stop and ask.
- **Only Wafer's judge loses.** The current 4-bit config isn't re-checked with the new prompts: it stops being the
  judge.
- **No library:** no infrastructure is built (prompt text, sample, config, one report line).
- **Hold-out items.** To keep the rewording from fitting the sample again, add 2 new
  conciseness items per language (3 claims each, same shape as today's), drafted before any rewording, covering the two
  rules in play (a derived figure the question asks for; a claim answering the earlier question), labeled by the owner
  before the judge ever sees them, and never used to tune. The adopting check passes only if they pass too.
  Discarded: no hold-out, recording again that conciseness is "measured on the tuned sample" (a fourth fit on the
  same items proves nothing). Cost: one labeling round for the owner (12 claims), before the diagnostic.
- **Missed claims in the report (AC3).** Discarded: a throwaway script that prints judge verdicts for the
  diagnostic only; with AC3 every future check says what missed (claim number and values, no text, as the
  report's rule). Small code: `ItemResult` keeps the per-label matches and values, `report_lines` prints them.

## Files and interfaces

- `domains/zorzo/src/domain_zorzo/evals/prompts/conciseness.md`: reworded (rules only).
- `domains/zorzo/src/domain_zorzo/evals/prompts/correctness.md`: only if class (a).
- `domains/zorzo/src/domain_zorzo/evals/judge_sample.yaml`: hold-out items; labels or items the owner
  changes.
- `config/evals.yaml`: judge `params.quantizations`, `price` 0.10 / 0.50, `agreement`, comment.
- `packages/core/src/rag_core/evals/agreement.py`: `ItemResult` gains the per-label misses (index, judge
  value, label value).
- `apps/evals/src/rag_evals/agreement.py`: `report_lines` prints them.
- `docs/features/03-evals/tasks/10-judge-prompts-on-full-precision/judge-agreement.md`: new, every check.

## Existing tests that change

- `tests/evals/test_zorzo_eval_set.py`: `JUDGED_ITEMS["conciseness"]` 4 → 6 per language (hold-out items).
- `tests/evals/test_agreement.py`: the failed-item line's text (AC3).

## Data change

None in the database. The eval set version changes (prompt text): the next activation needs a pre-release run on it.

## Documents updated

- `docs/lld.md`, section 6.12 "Eval judge": the judge holds `quantizations` of 8 bits or more under the 0.10 / 0.50
  ceiling from F03-T10, once its agreement check passed (F03-T10's `judge-agreement.md`); the "keeps its config until
  F03-T10" sentence and the 4-bit residual risk go.
- `docs/lld.md`, section 6.12 "Judge agreement": a failed item's line names its missed claims and both values ;
  conciseness's hold-out items count in its agreement and are never used to tune its prompt.
- F03-T09's `residual-risk.md` isn't edited (frozen task record); this task's `judge-agreement.md` says it ended the
  "4-bit build may still judge" risk.
