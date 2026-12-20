# F03-T08 residual risk

Risks accepted by the owner, with what ends them.

## The eval judge's provider isn't pinned nor recorded (accepted 2026-12-20)

- **What:** `config/evals.yaml`'s judge sorts OpenRouter's providers by throughput under a price ceiling
  (`max_price`), so any provider at or under it may serve a call, quantized builds included. Raising the ceiling
  to 0.05 / 0.20 (this task) let Wafer serve the judge with an nvfp4 (4-bit) build; on 2026-12-13 Relace served it.
  Neither the eval rows nor the traces record which provider served a call, and the judge's name, which the
  activation gate compares, doesn't change when the provider does.
- **Effect:** the stored `agreement` was measured on whatever providers served that check (Wafer on 2026-12-20),
  and a later run may be judged by another build with no record of it. Run 14's faithfulness fall (`run-cost.md`,
  "Why faithfulness fell") can't be told apart between the answers' change and the provider's.
- **Why accepted:** the payload is eval-set text and the owner's public corpus, no visitor data; the agreement
  check passed on the provider that serves now; pinning or filtering providers changes code and the judge's
  config contract, outside this task's frozen plan.
- **What ends it:** a follow-up task that records the serving provider per judge call and keeps quantized builds
  off the judge (OpenRouter's provider `quantizations` or `only`), with the agreement measured again.
