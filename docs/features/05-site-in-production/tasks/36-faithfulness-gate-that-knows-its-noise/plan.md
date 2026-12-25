# Plan for F05-T36: A faithfulness gate that knows its own noise

Task: [task.md](task.md) · Spec: [spec.md](../../spec.md) · PRD: [prd.md](../../prd.md)

What the code holds today: `EvalJudge.faithfulness` (`rag_core/evals/judge.py`) is one call per answered case,
all its published claims in one payload, and a call that fails (other than a 429 cooldown) raises `JudgeError`,
which leaves the case unscored ("failed to measure", retried by the run). `metrics._language` turns each
language's per-answer means into `_gated(mean, FAITHFULNESS_MIN, n)`, `passed = value >= target`, and the run
passes when every gated metric does (LLD section 6.12, "Pass"); activation needs a linked run with `passed`
true (section 6.1). F05-T34's numbers: the judge flips its verdict on a claim near its bar about one call in
four; a full run holds about 120 answered cases per language.

Size: not small (an LLD rule, the stored run's metrics, a config value). Risk: medium (eval code, config, tests,
LLD); no route, migration, `infra/` or workflow.

## Criteria

### AC1

**Mark:** unit test

**Scenario:** Given a fake eval judge that answers the same faithfulness payload three times, when a case is
judged, then each claim's verdict is the majority of the three: a claim answered backed, not backed, backed is
backed, and one answered not backed twice is not. Given a fake whose second call fails (no 429 cooldown), then the
judgment fails as one call's failure does today: the case is unscored ("Failed to measure"), and a retry judges
it again from scratch (Decision 1).

**Planned test:** unit, `tests/evals/test_judge.py`: "a claim's faithfulness is the majority of three calls", "a
failed call of the three fails the judgment"; and `tests/evals/test_harness.py`, "a run's faithfulness judge is
asked three times per answered case", counting the fake's faithfulness requests.

### AC2

**Mark:** unit test

**Scenario:** Given a language's per-answer faithfulness values, when the run aggregates them, then the metric
stores its value, `n` and its 95% interval (`low`, `high`, Decision 2), the report prints it beside the value, and
`passed` follows Decision 3's rule: at the interval's edges (the high end just under `FAITHFULNESS_MIN` fails;
equal to it passes; the value under the target with the high end over it passes) and with no case (no value,
fails, as today). The other gated rate metrics store their interval too, and their verdict doesn't change
(Decision 4).

**Planned test:** unit, `tests/evals/test_metrics.py`: "faithfulness stores its 95% interval", "faithfulness
fails only when its whole interval is under the target" (parametrized at the edges), "a gated rate stores its
interval and keeps its verdict"; `tests/evals/test_harness.py`, "the report prints each gated metric's
interval".

### AC3

**Mark:** document (two runs on the VPS)

**Scenario:** Given the same image and the same corpus version, when two full pre-release runs are made (after
the merge and the deploy), then both give the same verdict, and `noise-check.md` in this folder records, for each
run, each language's faithfulness with its interval and `n`, the verdict, the judge providers and the spend.

## Contract

No route, event or table changes. `eval_runs.metrics` (jsonb, no migration) gains, in each gated rate metric of a
language (`faithfulness`, `citation_validity`, `language_match`, `abstention`, `decline`, `offensive_hidden`,
`legitimate_hidden`, `recovered`), an `interval` `{"low": <float>, "high": <float>}`, null with no value; and
`judge_votes` (3) at the top level, beside `judge_providers`. The run summary line carries both. A run stored
before this task has neither; every reader treats a missing key as null (`/dash/evals` doesn't read them).

## Contract verification

- `interval` in each gated rate metric: AC2 ("faithfulness stores its 95% interval", "a gated rate stores its
  interval and keeps its verdict").
- `judge_votes`: AC1 (the harness test reads the stored run's metrics).

## Decisions

1. **Majority of three, faithfulness only.** The eval judge's faithfulness judgment of a case is three calls with
   the same payload, made one after another (a concurrent burst would hit the provider's rate limit with the
   run's own calls, and the run is not time-bound), and each claim's verdict is the majority (2 of 3). With a
   flip rate p near the bar, the majority's is 3p² − 2p³ (0.156 at p = 0.25). Only faithfulness: it is the only
   judged metric that is gated; answer relevancy, context relevancy, correctness and the optional judged
   metrics are reported and stay one call. **Failure:** any of the three calls failing fails the judgment, the
   rule each judgment has today, so a case is never scored by two votes or one; the run's retry asks the whole
   case again. **Spend:** each call reserves against the run's budget as today; about US$0.15 more per full run
   (task's estimate), so a full run costs about US$0.45 against `run_budget_usd` 0.50, which stays; a nightly
   run's subset adds about US$0.01 against 0.05. **Usage counts:** `judge.faithfulness` counts three calls per
   case in the summary's `judge` counts, and each reply's provider in `judge_providers`.
2. **The interval:** the Wilson score interval at 95% (z = 1.96) of the language's value with its `n`, computed
   in code (a few lines; `statsmodels` and `scipy` are large dependencies for one formula, rejected). Wilson
   because it stays inside [0, 1] and is not zero-width at 1.0 (a run where every answer scored 1 with n = 120
   gives about [0.969, 1.0]), unlike the normal approximation. Faithfulness is a mean of per-answer shares, not a
   count of successes; Wilson over `n` answers treats it as one, which is wider than a per-claim interval would
   be, so it errs toward calling a result noise (accepted). Deterministic: the same values give the same interval
   (no bootstrap seed).
3. **The activation rule** (owner's decision, 2026-12-24): faithfulness passes unless its whole interval is under
   `FAITHFULNESS_MIN` (fails when `high` < target): a run fails only when the data say the version is below the
   target, not when chance put a 0.92 version at 0.88. In numbers: with n = 120, a measured 0.87 passes (high
   about 0.92) and a measured 0.83 fails (high about 0.89). Discarded for now:
   - (B) A, plus a regression check at activation: refused when the candidate's run's `high` is under the active
     version's linked run's `low` in a language (clearly worse than what is live); a run stored before this task
     has no interval, so the check is skipped against it. More protection, a second rule in section 6.1 and the
     corpus store reading one more field.
   - (C) Pass only when `low` ≥ target: a version at a true 0.92 would fail almost every run (low about 0.86).
   B is a follow-up once runs carry intervals.
4. **The other gated metrics** (owner's decision, 2026-12-24): every gated rate metric stores and prints its interval, so the
   noise is visible, but only faithfulness changes its verdict in this task; citation validity and language match
   are deterministic given the answers, and abstention, decline, offensive/legitimate hidden and recovered have
   small `n` (about 10–20 cases), where an interval rule would pass almost anything, so their rule is a separate
   decision after a few runs. Discarded: the same rule for all of them now.
5. **The judge's name and its agreement** (owner's decision, 2026-12-24): the vote count is not part of the judge's name
   (`eval_runs.judge_model`) and is stored apart (`judge_votes`), so the majority is not a change of judge at
   activation (section 6.1): the model, its params and its prompts are the same ruler, read three times. Counting
   it as a change would refuse version 3's activation, whose `model_config_version` also changed (F05-T34's
   prompts), since both different refuses it. The judge agreement check (F03-T10) is not re-measured: it measures
   one call against the owner's labels, and a majority of the same calls agrees at least as well in expectation;
   its next run, for a judge change, uses the same three votes. Discarded: put `votes=3` in the name and
   re-measure agreement before activating anything (about US$0.05, and version 3 then waits for a model config
   run under the new judge first).
6. **Where the rule lives:** in `metrics._language` (the run's `passed`), so activation stays as it is (a linked
   run with `passed` true): the corpus store and section 6.1 don't change under A. The nightly run follows the
   same rule and alert (section 6.12, "Nightly run").
7. **F05-T35:** independent (verify, not the eval). If this task merges first, F05-T35's AC3 run is judged by
   this rule; if not, by today's.
8. **AC3's spend** (owner authorizes it with this plan): two full runs on the VPS, about US$0.45 each, after the
   merge and the deploy, on the version active then (or version 3's candidate if F05-T35 hasn't activated it);
   detached, one at a time, as F05-T34's plan, Decision 5. If the two verdicts differ, the implementer stops and
   brings the numbers.

## Files and interfaces

- `packages/core/src/rag_core/evals/judge.py`: `EvalJudge.faithfulness` asks three times (`FAITHFULNESS_VOTES`
  = 3, a named constant) and returns the per-claim majority.
- `packages/core/src/rag_core/evals/metrics.py`: `wilson_interval(value, n) -> tuple[float, float] | None`; the
  gated rate metrics carry `interval`; faithfulness's `passed` by Decision 3.
- `packages/core/src/rag_core/evals/runner.py`: `judge_votes` in the metrics and the summary; the report line
  prints `value [low–high]`.
- `tests/evals/test_judge.py`, `tests/evals/test_metrics.py`, `tests/evals/test_harness.py`.
- `docs/features/05-site-in-production/tasks/36-faithfulness-gate-that-knows-its-noise/noise-check.md` (AC3).

## Existing tests that change

`tests/evals/test_harness.py` and `tests/evals/test_metrics.py` cases that assert a gated metric's exact dict or
the fake judge's call count: they gain `interval` and the faithfulness calls triple. A harness case scripting the
faithfulness reply once per case (`Script._checks`) answers every call the same, so its verdicts stay.

## Data change

None. Stored runs keep their metrics; a missing `interval` reads as null.

## Documents updated

- `docs/lld.md`, section "6.12 Eval run": "Eval judge" (faithfulness by majority of three, the failure rule, the
  vote count outside the judge's name), "Layers and metrics" (the interval of each gated rate metric) and "Pass"
  (faithfulness fails only when its whole interval is under the target).
- `docs/lld.md`, section "9. Values and configuration": `FAITHFULNESS_VOTES` (3) and the interval's confidence
  (95%).
