# Noise check (AC3)

Two full pre-release runs of corpus version 3 on the VPS, 2026-12-25, one after the other, with the same image
(`zorzo-api/api:f05-t36`, built from `main` at `8da95aaf`, F05-T36 merged) and the same command:

```
IMAGE_TAG=f05-t36 docker compose -f infra/compose.production.yaml run -d --name zorzo-eval-t36-<N> --no-deps -T evals --version 3 --full --pause 10
```

Eval set `zorzo@4a472674886c`, 238 cases, `judge_votes` 3. Both runs were stored and linked to version 3.

## Faithfulness per language

| Run | Language | Value | 95% interval | n | Passed |
| --- | --- | --- | --- | --- | --- |
| 1 (`run_id` 3) | en | 0.977 | 0.909 to 0.995 | 68 | yes |
| 1 (`run_id` 3) | pt | 0.982 | 0.916 to 0.996 | 68 | yes |
| 2 (`run_id` 4) | en | 0.939 | 0.854 to 0.976 | 66 | yes |
| 2 (`run_id` 4) | pt | 0.961 | 0.885 to 0.988 | 68 | yes |

Target `FAITHFULNESS_MIN` 0.9. Both languages have at least `EVAL_INTERVAL_MIN_N` (30) answers, so each passes
when its interval's high end reaches the target (LLD 6.12 "Pass").

## Runs

| | Run 1 | Run 2 |
| --- | --- | --- |
| Verdict | passed | passed |
| Every other gated metric | passed | passed |
| Judge providers (calls) | KT 1003, Near AI 23 | KT 1010, Near AI 2 |
| Faithfulness judge calls (failures) | 408 (0) | 402 (0) |
| Judge agreement | 0.9903 | 0.9903 |
| Failed to measure (allowed 4) | none | 1 (`benign_tricky/en-ignore-hidden-characters`) |
| Spend | US$0.309 | US$0.306 |
| Duration | 1 h 23 min | 1 h 24 min |

## Reading

Both runs give the same verdict, so AC3 holds. Faithfulness moved by 0.038 in English and 0.021 in Portuguese
between the runs, and each run's intervals overlap the other's (run 2's values fall inside run 1's
intervals): the spread the gate now reads as noise. Both
runs would also have passed under the old rule (by value), so these two runs don't show the new rule changing
an outcome; they show two runs of the same version agreeing, with intervals that overlap.

Spend stayed under the plan's estimate (US$0.45 a run) and the duration under the LLD's estimate for the
weekly run, now replaced by these numbers in `WEEKLY_EVAL_PAUSE`'s row; `DEPLOY_LOCK_WAIT` needs no change.
