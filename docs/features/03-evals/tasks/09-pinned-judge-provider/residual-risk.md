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

## The judge's name changes with no config change (accepted 2026-12-21)

- **What:** the judge's name (`eval_runs.judge_model`) now holds the price ceiling (`max_price=<in>/<out>`) of a
  judge that sorts, as the plan fixes, so the first run after the merge records a judge name other than the active
  version's run, with `config/evals.yaml` unchanged.
- **Effect:** at activation that run counts as a change of judge (`activation_refusal` in
  `packages/core/src/rag_core/ingest/pipeline.py`). With only the corpus changed it passes on the stored agreement;
  if the same release also changes `config/models.yaml`, it is refused as "judge and models config both changed".
- **Why accepted:** the ceiling in the name is what makes a change of ceiling count as a change of judge; F03-T10
  changes the name again when it adopts the filter (owner's option 1, 2026-12-21).
- **How to live with it:** the first release after the merge doesn't change `config/models.yaml`, or splits into two
  releases (the judge's first, then the models config).
- **What ends it:** the first version activated with a run under the new name; F03-T10 brings the same one-off step.
