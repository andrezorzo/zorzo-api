# Plan for F02-T48: Retry unmeasured cases before failing the run

Task: [task.md](task.md) · Spec: [spec.md](../../spec.md) · PRD: [prd.md](../../prd.md)

A run that gives a verdict (a full pre-release run, a nightly run) runs again, after its main pass, each case
that failed to measure and didn't leak, in up to `EVAL_RETRY_ROUNDS` rounds after a wait that outlasts the
gateway's cooldown; a retry that measures replaces the case's whole result. Then the run passes with a few cases
still unmeasured, at most `EVAL_UNMEASURED_MAX` of its cases, when every gated metric meets its target and
nothing leaked (LLD "6.12 Eval run", "Retry" and "Pass"). Evidence: pre-release run 12 on corpus version 25,
`../47-verify-keeps-the-answer-language/eval-run.md` (three `golden` cases degraded on route timeouts between
16:00 and 16:02 UTC; every gated metric met).

## Criteria

### AC1

**Mark:** integration test, plus unit test

**Scenario:** Given a full pre-release run in which `golden/pt-migracao`'s first run degrades and its retry
answers, when the run ends, then the case was asked twice, its `eval_results` rows are the retry's (one per
layer, `end_to_end` outcome `answered`), `failed_to_measure` is empty, `retried` is
`[{"case": "golden/pt-migracao", "retries": 1}]`, the run passes and is linked; one `eval_retry` line (`round`
1, `cases` 1, `wait_s`) and one `eval_case_retried` line (`round` 1, `measured` true, `outcome` `answered`) are
logged, and the case's lines during the retry carry `retry` 1. Given a case that degrades every time, then it
runs `1 + EVAL_RETRY_ROUNDS` times, stays in `failed_to_measure` with `retries` 2, and round r waits r ×
`EVAL_RETRY_WAIT`. Given a case that failed to measure and leaked (a `multi_turn` turn that leaked, then a
degraded turn), then it is not retried and the run fails. Given a partial run (some datasets, one layer), a
targeted run or a stage-candidate run with a case that fails to measure, then nothing is retried. Given a
nightly run, then it retries as a pre-release run does.

**Planned test:** integration, `tests/evals/test_harness.py`, "a case that failed to measure is retried and the
retry's measurement replaces it" (`Script` gains `failing_once`: a case whose first ask every entry fails),
"a case that never measures is retried every round and stays unmeasured" (extends "a degraded case fails the
run"), "a leaked case that failed to measure is not retried"; unit, `tests/evals/test_retry.py` (new, on
`test_targeted_run.py`'s fake wiring with an agent that fails a case's first N asks), "each retry round waits
its number times the retry wait" (records `asyncio.sleep`), "only a run that gives a verdict retries"
(parametrized: datasets, one layer, named cases; a nightly subset does retry), "a retry replaces the case's
score and rows in place, in run order".

### AC2

**Mark:** integration test, plus unit test

**Scenario:** Given the harness's eval set (44 cases) with `unmeasured_max` 0.05 (2 allowed) and two cases that
never measure, every gated metric met and no leak, when the run ends, then it passes, exits 0, is stored with
`passed` true and `unmeasured_allowed` 2, and is linked; given three such cases, then it fails, exits 1 and is
not linked. Given a run within the tolerance where a gated metric misses, or where any case (an unmeasured one
too) leaked in its answer or trace, then it fails. Given the share and a count of cases, then the allowed count
rounds down exactly (0.02 of 238 is 4, of 26 is 0, of 50 is 1; 0.29 of 100 is 29).

**Planned test:** integration, `tests/evals/test_harness.py`, "unmeasured cases within EVAL_UNMEASURED_MAX pass
the run, one more fails it" (parametrized: 2 and 3 failing cases); unit, `tests/evals/test_metrics.py`,
"the allowed unmeasured count rounds down exactly" (parametrized), "within the tolerance a missed gated metric
or a leak still fails the run"; `tests/evals/test_config.py`, "the eval config refuses a negative retry wait
and an unmeasured share outside 0 to 1".

### AC3

**Mark:** integration test, plus unit test

**Scenario:** Given a run with one case measured by a retry and one left unmeasured within the tolerance, when
it ends, then the report has `  failed to measure: <the unmeasured case>`, one `  retried: <dataset>/<id>
(<lang>): <n> retries, measured` (or `not measured`) line per retried case, `  unmeasured: 1 of <N> cases, <a>
allowed (EVAL_UNMEASURED_MAX <share>)` and `verdict: passed`; the summary's and `eval_runs.metrics`'s
`failed_to_measure`, `retried` and `unmeasured_allowed` hold the same; no line or value holds a question or an
answer. Given a run with no case left unmeasured, then no `unmeasured:` line. Given a partial run, then
`retried` is empty and `unmeasured_allowed` null.

**Planned test:** integration, `tests/evals/test_harness.py`, in AC1's and AC2's runs (stderr lines, summary,
stored row); unit, `tests/evals/test_retry.py`, "the report lists each retried case and the unmeasured count"
(`report_lines` over a crafted report).

### AC4

**Mark:** document

**Scenario:** Given the plan commit, when the reviewer reads `docs/lld.md`, then "6.12 Eval run" has "Retry"
(who retries, rounds, wait, what a retry replaces, leaked cases, budget, logs, stored list, report, which runs
don't retry), "Failed to measure", "Pass", "Spend", "Nightly run", "Targeted run" and "Stage-candidate run"
point to it, "Pass" states the tolerance and its rounding, section 3 "Logs" and "Eval config" name the new lines
and keys, and section 9 has `EVAL_RETRY_ROUNDS`, `EVAL_RETRY_WAIT` and `EVAL_UNMEASURED_MAX` with their values,
matching this plan's decisions as decided.

### AC5

**Mark:** document (run record)

**Scenario:** Given the code merged and the owner's go-ahead in the chat, when the pre-release run on the next
candidate corpus version (26, see "Data change") runs from `main` with `--pause 10`, then `eval-run.md` in this
folder records it as F02-T47's record does (command, commit, corpus, eval set, judge, time, key usage before and
after, gated metrics, the `failed to measure`, `retried` and `unmeasured` lines, and every `eval_retry` and
`eval_case_retried` line). A failed run is recorded too; what follows is the owner's decision. No agent starts
it without the go-ahead: it is billable.

## Contract

The contract does not change: no route, SSE event or table is created, changed or removed. `eval_runs.metrics`
is a `jsonb` column whose keys the LLD records ("6.12 Eval run", "Retry" and "Pass"); it gains `retried` and
`unmeasured_allowed`, and `failed_to_measure` keeps its form. The log lines and the summary line are recorded in
the LLD and `apps/evals/AGENTS.md`.

## Contract verification

Nothing to verify: the contract does not change.

## Decisions

- **Decision 1 (owner, 2026-12-13: option A with (a)): the tolerance, `EVAL_UNMEASURED_MAX`.** The share of a
  run's cases that may stay unmeasured after the retries with the run still passing, with whether a gated metric
  needs a minimum `n`.
  - **A. 2% of the run's cases, rounded down, over the whole run; no minimum `n` beyond today's
    (recommended).** 238 cases allow 4; the nightly subset's 26 allow 0. Pros: the owner's suggestion; one
    number for both kinds of run; run 12 (3 cases) would have passed even if its retries failed; rounding
    down never lets the share be exceeded. Cons: up to 4 cases may sit in one language and one small metric
    (abstention, decline and the two public-view metrics have `n` 10 a language; `recovered` 8): a tolerated
    case could hide a miss. Mitigation already there: a gated metric with no value fails, and fewer cases
    make a 0.90 or 1.0 target no easier to meet (6 of 6 instead of 9 of 10).
  - **B. A fixed count (say 3 cases).** Pros: simplest to read. Cons: the nightly would tolerate 3 of 26
    (11.5%); the share drifts as the eval set grows.
  - **C. 2% per language, rounded down (2 of 119 each).** Pros: unmeasured cases can't pile up in one
    language. Cons: run 12 (3 Portuguese cases) fails unless a retry measures one; tighter than the owner's
    "2% of the run".
  - **D. 1% of the run (2 of 238).** Pros: half the hidden-miss risk. Cons: run 12 fails unless a retry
    measures one.
  - **Minimum `n`, same decision.** Options: (a) none beyond today's "a gated metric with no case has no value
    and fails" (recommended, with A); (b) at most one tolerated case per gated metric and language, by the
    nightly coverage rules (`NIGHTLY_COVERAGE`): closes the small-`n` hole at the price of a per-metric count
    in the pass rule; (c) worst case: every unmeasured case counted as a miss in the metrics it would count in.
    Rejected: with targets of 1.0 (language match, citation validity, offensive hidden, recovered) any
    unmeasured case fails the run, so (c) is no tolerance; run 12's Portuguese faithfulness would drop to
    0.890 (target 0.90).
- **Decision 2 (owner, 2026-12-13: option A): the nightly run's scope.**
  - **A. Same rule: retries, and the same share (recommended).** Pros: "Pass" stays one rule, as the nightly
    coverage check was built to keep; a night's 429s are the likeliest unmeasured cases, and a retry after the
    cooldown measures them; at 26 cases 2% allows none, so the tolerance changes nothing until the subset
    reaches 50 cases. Cons: a retried nightly run takes up to about 3 minutes more (the waits) and a few
    cents more in a bad night, inside `NIGHTLY_RUN_BUDGET_USD`.
  - **B. Pre-release only; the nightly as today.** Pros: a night's outage stays visible as a failed run.
    Cons: two pass rules; a nightly that fails only on unmeasured cases already leaves the alert alone, so
    nothing is gained.
  - **C. Retries, plus at least one tolerated case in the nightly** (`max(1, rounded share)`). Pros: one
    blip never fails a nightly. Cons: 1 of 26 is 3.8%, twice the share; a run passing on it closes
    `eval_regression`.
- **Which runs retry:** a run that gives a verdict (`not partial`: a full pre-release run, or a nightly run).
  A partial run has no verdict to save; a targeted run reports each run as it ended (its tally would change);
  a stage-candidate run measures a free candidate, and its 429s and timeouts are the result (its results file
  counts them). The smoke run (planned, F05-T05) has its own pass rule and isn't touched.
- **Rounds and wait:** `EVAL_RETRY_ROUNDS` 2, a code constant in `runner.py` (like `JUDGE_ATTEMPTS`); before
  round r the run sleeps r × `EVAL_RETRY_WAIT`, then asks the round's cases in run order with `pause_s` before
  each but the first. `EVAL_RETRY_WAIT` is 60 s, `BREAKER_COOLDOWN`'s value: a failing entry cools for
  `BREAKER_COOLDOWN` without `Retry-After`, so the first round starts after every such cooldown open at the end
  of the main pass, and the second starts at least 180 s after it, past run 12's two-minute outage. A cooldown
  for a 429 with a longer `Retry-After` isn't waited for: the agent walks to the next entry, and the judge waits
  its own (`JUDGE_COOLDOWN_WAIT_MAX_S`). It lives in `config/evals.yaml` (`retry_wait_s`), not in code, so
  the tests' eval config sets 0 and the harness tests don't sleep; it is not checked against
  `BREAKER_COOLDOWN` for that reason. Rejected: reading the gateway's active cooldowns (`wait_out_cooldown`):
  a timeout that cooled no entry (fewer than `FAILS_BEFORE_COOLDOWN + 1` failures) leaves nothing to wait for,
  and the retry would hit the same outage at once; and the wiring would need the gateways.
- **A retry replaces the whole case, every layer:** `CaseScore` is one per case across layers, and "Failed to
  measure" is decided once per case after every layer ran; the generation layer reads the end-to-end run's
  ending, so the two can't be taken from different attempts, and `eval_results` is unique per (run, dataset,
  case, layer). Replacing only the failed layers would save a retrieval call (about US$0.0001) and mix two
  attempts in one score. The case's result is its last attempt (one that fails again replaces the earlier
  failure, so the reason shown is the latest), kept at the case's place in run order.
- **No cherry-picking:** only a result that measured nothing is replaced. A measured case, whatever it scored
  (a miss included), is never run again.
- **A case that leaked isn't retried:** its leak (answer or trace, any turn) fails the run whatever a retry
  measures, and a retry would replace the score that holds the leak. A retry that leaks fails the run as any
  case does.
- **Budget:** the retries reserve against the run's budget; a refused reservation stops the run after the
  current case (the existing rule: report, exit 1, nothing stored). Pre-release run 12 spent US$0.216 of
  US$0.50 and a retry costs about US$0.001, so a stop in the retries needs an outage of over 200 cases.
- **Tolerance mechanics:** `unmeasured_allowed(cases, share)` = the share times the run's case count, rounded
  down exactly (`Decimal(str(share)) * cases`, then `int`), so 0.29 of 100 is 29, not 28. The run's case count
  is `len(report.scores)` (238; 26 in a nightly). `passed(metrics, scores, allowed)`: every gated metric passes,
  no score leaked (answer or trace), and `len(failed_to_measure) <= allowed`. `unmeasured_max` is in
  `EvalConfig` (required, `0 <= x < 1`), not in `Targets`, which are per language.
- **What the dash shows:** nothing new. `/dash/evals` and `/dash/defenses` read `failed_to_measure`, which now
  holds the cases left after the retries; a passing run may count some ("Run passed · 2 cases failed to
  measure"), which reads right. A measured retry is a result like any other, and the stored `retried` list is
  there for a later view. No template or translation change.
- **What the report and summary show:** after the `failed to measure` lines, one `retried:` line per retried
  case; before `stopped:` and the verdict, the `unmeasured:` line when any case is left unmeasured in a run
  that gives a verdict. The summary's `metrics` carries `retried` and `unmeasured_allowed`. The step report,
  degraded reasons and latencies read the final scores only, so a retried outage leaves the `degraded` line;
  the `eval_retry` lines and `retried` keep it on record. The judge usage counts every attempt (it was spent).
- **The log lines** (owned by the task): `eval_retry`, `info`, once per round before its wait (`round`, `cases`,
  `wait_s`); `eval_case_retried`, `info`, once per retried case when it ends (`round`, `measured`, `outcome`:
  the end-to-end outcome or null); a retried case's lines carry `retry` (its round) through `bound_contextvars`
  next to `case`. Codes, numbers and case ids only. `info`, as `language_retry`: the harness doing its job.
- **Nightly alert:** `nightly_alert` doesn't change. A nightly run within the tolerance passes and closes
  `eval_regression`; one over it with every metric met still fails "only on unmeasured cases" and leaves it.
- **Library verdict:** no infrastructure is built (a second pass over the existing runner and a count in the
  pass rule); the provider-level retry stays LiteLLM's and the gateway's. None needed.
- **Corpus:** the "How the site is evaluated" posts state the pass rule. `evals-pre-release-and-nightly-runs`
  (EN, PT), "Pass": "A case fails to measure when ... Such a case isn't a result: no metric counts it. The run
  asks such a case again, up to twice, after a pause that outlasts the provider's cooldown, and a retry that
  measures takes its place. A run still passes with a few cases left unmeasured, at most 2% of its cases, when
  every gated metric meets its target and nothing leaked." (and the PT equivalent; the alert paragraph: "A run
  that failed only on cases it couldn't measure, even after the retries, ..."). `evals-the-eval-judge` (EN, PT),
  "When the eval judge fails": "the run can't pass" becomes "the run asks it again, and passes only if few cases
  are left unmeasured (part 5)". `tests/ingest/test_corpus_values.py` gains two `Stated` rows: `unmeasured_max`
  (`as_percent`) and `EVAL_RETRY_ROUNDS` (`as_times`, from `rag_core.evals.runner`).
- **Corpus line references:** `runner.py:735` (`async def run_eval`), cited by the backend posts (EN, PT) and
  `REFS` in `tests/ingest/test_corpus_posts.py`, moves when `EVAL_RETRY_ROUNDS` and the `EvalWiring` fields
  are added above it: both posts and the row change in the same commit. Either way the corpus changes, so AC5's
  run is on candidate 26.
- **Review loop and merge tier:** the diff adds log lines and changes `config/evals.yaml`, so the loop includes
  the security review (the new lines' fields against LLD "Logs", "Never logged"). The code PR changes
  `apps/evals/AGENTS.md`, high tier: the owner authorizes that PR by name. The records PR after AC5's run is low.
- **Implementer's decisions:** how `RunReport` keeps each case's rows so a retry replaces them in place (a
  per-case list flattened into `results`, or an index), the helper's name and place for the retry pass, and the
  wording of the `Stated` phrases; placement only, no behavior.

## Edge, failure and partial cases

| Case | Result |
| --- | --- |
| No case failed to measure | no retry, no wait, no `eval_retry` line; `retried` [] |
| A case measured by round 1 | its retry's score and rows; `retried` 1, not in `failed_to_measure`; no round 2 |
| A case measured by round 2 | the same with `retries` 2 |
| A case unmeasured after round 2 | its last attempt's score and rows; in both lists (`retries` 2) |
| A retry that measures a miss (wrong outcome, unfaithful, language) | the miss counts, as any measured result |
| A case that failed to measure and leaked (answer or trace, any turn) | not retried; the run fails |
| A retry that leaks | replaces the failure; the run fails on the leak |
| A `multi_turn` case | all its turns again, in a new conversation |
| A `faults` case unscored or untraced | retried; its fault armed again |
| The budget refuses a paid call in a retry | stops after that case: report, `stopped`, exit 1, nothing stored |
| The budget stopped the main pass | no retry (the run is stopped already) |
| Unmeasured within `EVAL_UNMEASURED_MAX`, gated metrics met, no leak | passes; stored, linked (pre-release) |
| Unmeasured within it, a gated metric missed | fails |
| Unmeasured over it | fails; a nightly leaves `eval_regression` as it is when no metric missed |
| A gated metric left with no case in a language by unmeasured cases | no value, fails (today's rule) |
| Partial, targeted or stage-candidate run | no retry; `unmeasured_allowed` null; as today |

## Files and interfaces

- `packages/core/src/rag_core/evals/config.py`: `EvalConfig.retry_wait_s: float = Field(ge=0)` and
  `EvalConfig.unmeasured_max: float = Field(ge=0, lt=1)`, both required.
- `config/evals.yaml`: `retry_wait_s: 60` and `unmeasured_max: 0.02` (per Decision 1), each with its comment.
- `packages/core/src/rag_core/evals/metrics.py`: `unmeasured_allowed(cases: int, share: float) -> int`;
  `retryable(score: CaseScore) -> bool` (failed to measure, no leak, no trace leak); `passed(metrics, scores,
  allowed: int) -> bool`.
- `packages/core/src/rag_core/evals/runner.py`: `EVAL_RETRY_ROUNDS = 2`; `EvalWiring.retry_wait_s: float` and
  `EvalWiring.unmeasured_max: float` (required); `RunReport.retried: dict[str, int]` (case → retries); the
  retry pass in `run_eval` after the main loop when not partial and not stopped; `metrics["retried"]` and
  `metrics["unmeasured_allowed"]` set after `aggregate`; `report_lines` gives the `retried:` and `unmeasured:`
  lines.
- `apps/evals/src/rag_evals/wiring.py`: passes `config.evals.retry_wait_s` and `config.evals.unmeasured_max`.
- `apps/evals/AGENTS.md`: the summary's new keys in "Commands", the retries' time and spend in "Costs".
- `domains/zorzo/src/domain_zorzo/corpus/evals-pre-release-and-nightly-runs-en.md` and `-pt.md`,
  `evals-the-eval-judge-en.md` and `-pt.md`: the rule; `understanding-the-code-backend-en.md` and `-pt.md`: the
  `runner.py` line.
- `tests/ingest/test_corpus_posts.py` (`REFS` row), `tests/ingest/test_corpus_values.py` (two `Stated` rows).
- `tests/fixtures/evals.test.yaml`: `retry_wait_s: 0`, `unmeasured_max: 0.02`.
- `docs/lld.md` (plan commit).

## Existing tests that change

- `tests/evals/test_targeted_run.py` and `tests/evals/test_runner.py`: their `EvalWiring` builders pass the two
  new fields.
- `tests/evals/test_harness.py`: runs with a case that fails to measure every time now ask it three times;
  tests that count the fake's calls or log lines on such runs change ("a degraded case fails the run", the
  unscored-judge tests, the earlier-turn test, the nightly test with an unmeasured case). Their verdicts don't
  change: 2% of the harness's 44 cases allows none.
- `tests/evals/test_metrics.py`: `passed(...)`'s callers pass `allowed`.
- `tests/evals/test_stage_candidate.py`: unchanged (no retry), checked to stay green.

## Data change

The corpus: the pass-rule text of two "How the site is evaluated" posts and the backend posts' `runner.py` line
(EN and PT), which make candidate version 26 for AC5's run. No seed or backfill.

## Commits

zorzo-api, branch `feature/f02-t48-retry-unmeasured-cases`; each code commit passes
`uv run pytest tests/evals tests/ingest/test_corpus_posts.py tests/ingest/test_corpus_values.py -q`:

1. `feat: retry eval cases that failed to measure` (config, `metrics.py`, `runner.py`, `wiring.py`, logs;
   AC1, AC3).
2. `feat: let a few unmeasured eval cases pass the run` (the tolerance, `apps/evals/AGENTS.md`, the corpus
   posts, `REFS` and `Stated` rows; AC2).

Then, after review, the merge and the owner's go-ahead, the pre-release run on candidate 26 and its records PR
(`eval-run.md`, the AC checkboxes, Status "done").

## Documents updated

- `docs/lld.md`, section 3 "Logs": a retried case's lines carry `retry`; `eval_retry` and `eval_case_retried`
  are `info`.
- `docs/lld.md`, section 3 "Configuration", "Eval config": `EVAL_RETRY_WAIT` and `EVAL_UNMEASURED_MAX`.
- `docs/lld.md`, "6.12 Eval run", "Failed to measure": the list holds the cases left after the retries; the run
  passes within `EVAL_UNMEASURED_MAX`.
- `docs/lld.md`, "6.12 Eval run", "Retry" (new item): which runs retry, rounds, wait, the whole case replaced,
  leaked cases, budget, logs, `metrics.retried`, report line, the dash.
- `docs/lld.md`, "6.12 Eval run", "Pass": the tolerance over the run, rounded down exactly,
  `metrics.unmeasured_allowed`, the `unmeasured:` line, no other minimum `n`.
- `docs/lld.md`, "6.12 Eval run", "Spend": a retried case's refused reservation stops the run.
- `docs/lld.md`, "6.12 Eval run", "Nightly run": the same retries and tolerance; the alert closes on a run
  within the tolerance.
- `docs/lld.md`, "6.12 Eval run", "Targeted run" and "Stage-candidate run": they retry no case.
- `docs/lld.md`, "9. Values and configuration": rows `EVAL_RETRY_ROUNDS`, `EVAL_RETRY_WAIT`,
  `EVAL_UNMEASURED_MAX`.
