# F03-T04 cost of a full run (AC4)

From F02-T14's closing run (`docs/features/02-transparency/tasks/14-model-eval-per-stage/eval-run.md`, run 1,
2026-12-07, 218 cases, `--pause 30`):

- **Time:** about 2 h 19 min (16:33:42 to 18:52:57 UTC).
- **Eval judge calls:** 192 reference-free calls (faithfulness 65, answer relevancy 65, context relevancy 56), with
  103,932 tokens in and 5,238 out, plus 6 `correctness` calls. 63 of the 192 failed, and all 6 `correctness`
  calls failed, so `correctness` was not measured (n 0).
- **Free quota:** the eval judge is Groq `qwen/qwen3.8-27b`, whose free plan allows 200K tokens and 1,000 requests
  a day. It shares that quota with the route and answer chains, and the quota ran out about 15 minutes into the
  run, so a full run does not fit in it. Moving the judge off Groq is F02-T15 (owner's decision, 2026-12-07).
