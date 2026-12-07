# F02-T14 owner's decisions

## 2026-12-07

- **AC5 runs on a fresh candidate version.** Version 2 lacks the F04-T02 project documents, so AC5's run uses
  version 4, ingested from `main` the same day, instead of version 2.
- **AC5's failure causes go to F02-T15.** The run (`eval-run.md`, run 1) failed mainly because Groq's free quota
  ran out 15 minutes in. Groq's free plan allows each model 200K tokens and 1,000 requests a day, per organization,
  and route, answer and the eval judge all drew from it. No chain order fits a full run in that quota, so the order
  alone can't fix it. F02-T15 moves the eval judge off Groq, puts the paid entry first for eval runs (pre-release
  and nightly), so the free quota stays with visitors, and repeats AC5's run.
- **The four misjudged public-view cases stay out of F02-T15.** They are a `route` quality problem, not a quota
  problem, and wait for a later task.
