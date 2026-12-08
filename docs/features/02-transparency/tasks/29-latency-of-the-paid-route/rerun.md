# F02-T29 rerun with the fix (AC2, AC3)

## The fix

`ANSWER_RESERVE` from 12 s to 9 s (`config/limits.yaml`, `docs/lld.md` values table), chosen with the owner
from `stage-time.md` (2026-12-08):

- The steps before `answer` reached p95 7.9 s against an 8 s window (`REQUEST_DEADLINE` 20 s minus 12 s).
- `answer` and `verify` on answered cases take at most 4.5 s together (the `facts` run in `stage-time.md`);
  with one `repair` and a second verification, about 9 s at the p95 of each step.
- 9 s keeps that path and widens the window before `answer` to 11 s. A verification that still runs out of
  time ends in an abstention with sources, never in unverified claims (LLD "6.3 Agent run").

## Run, 2026-12-08 (partial, not stored)

- **Command:** `APP_ENV=production DOMAIN=zorzo DATABASE_URL=<local database> python -m rag_evals --version 4
  --models config/models.yaml --dataset unanswerable --dataset faults --pause 10`, from
  `feature/f02-t29-paid-latency` at `97c6ec2`, against the local database, `paid_first` true.
- **Eval set:** `zorzo@d8b93f70c51c`, 56 cases (40 `unanswerable`, 16 `faults`), corpus version 4.
- **Cost (AC2):** `spent_usd` 0.0229; OpenRouter key usage 0.5089 → 0.5287 (US$0.020).

## Results

| Measure | Before (12 s, `stage-time.md`) | After (9 s) |
| --- | --- | --- |
| Cases `degraded {deadline}` | 7 | 1 |
| Abstention en / pt (target 0.9) | 0.7 / 0.6 | 1.0 / 0.9 |
| Decline en / pt (target 0.9) | not recorded | 1.0 / 1.0 |
| Recovered en / pt (target 1.0) | not recorded | 0.875 / 1.0 |
| Before `answer` p50 / p95 | 5408 / 7869 ms | 7377 / 10737 ms |

The time before `answer` grew because the runs that used to be cut at 8 s now go on to answer.

- **AC2:** abstention meets its target in both languages. One case still ended `degraded {deadline}`:
  `unanswerable/pt-questions-answered`. Its tool step ended by the deadline after a `search_corpus` call ran out
  its 3 s timeout (tool p95 3136 ms, 2 calls `unavailable` in the run). The owner accepted AC2 with this case as
  residual risk (2026-12-08); see `residual-risk.md`.
- **AC3:** `faults/en-timeout-resume` reaches its tool timeout and recovers, and so does
  `faults/pt-timeout-resume`.
- **Not latency:** `faults/en-model-answer` ("What is prosa, and what can it do?") was declined by the route,
  so its `answer` fault was never reached (en `recovered` 0.875). Task 17's rerun recorded the same decline
  (`17-gated-misses-of-the-paid-route/rerun.md`, "New misses"); task 15's full run decides.

## Answered cases at 9 s: run of `facts`, 2026-12-08 (partial, not stored)

The review of the fix asked for the answered path at the new reserve (owner's decision, 2026-12-08).

- **Command:** the same, with `--dataset facts`, from `5e8045d` (`ANSWER_RESERVE` 9 s), `paid_first` true.
- **Cost:** `spent_usd` 0.0121; OpenRouter key usage 0.5287 → 0.5440 (US$0.015, with the review's agents
  making no paid calls).
- **Result:** 16 cases answered, none `degraded`, no `repair`. Faithfulness, citation validity, language match
  and trace consistency 1.0 in both languages, as at 12 s.
- **Times:** `answer` p95 2257 ms, `verify` p95 1821 ms; before `answer` p50 3590 ms, p95 6050 ms, so `answer`
  started with at least 14 s left and the reserve never bound. First-token p95 8.3 s (en) and 6.2 s (pt).
