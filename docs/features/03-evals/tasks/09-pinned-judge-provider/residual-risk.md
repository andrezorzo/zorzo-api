# F03-T09 residual risk

Risks accepted by the owner, with what ends them.

## A 4-bit build may still judge (accepted 2026-12-21)

- **What:** F03-T08's risk (`../08-judged-answer-quality-metrics/residual-risk.md`) is half ended. Each judge call's
  serving provider is now recorded (`judge_providers` in the run summary and `eval_runs.metrics`, `providers` in the
  agreement report), and the judge's config can filter providers; but the filter isn't adopted: the agreement check
  on a judge of 8 bits or more failed on conciseness (`judge-agreement.md`), so `config/evals.yaml` keeps F03-T08's
  judge, which Wafer's nvfp4 build may serve.
- **Effect:** a run may still be judged by a 4-bit build, now named in the run's record.
- **Why accepted:** adopting the filter needs the conciseness prompt reworded for the full-precision judge, a change
  of the eval set outside this task's frozen plan (owner's option 2, 2026-12-21).
- **What ends it:** F03-T10, which rewords the prompt and adopts the filter once its agreement check passes.
