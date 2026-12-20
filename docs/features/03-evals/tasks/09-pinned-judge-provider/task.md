# 09: The eval judge's provider pinned and recorded

**Status:** to do

**What to build:** The eval judge's calls go through OpenRouter with `sort: throughput` under a price ceiling
(`max_price`), so any provider at or under it serves a call, quantized builds included, and nothing records which one
did. Relace served the judge on 2026-12-13 and Wafer, with an nvfp4 (4-bit) build, on 2026-12-20, after 08 raised the
ceiling; run 14's faithfulness fall can't be told apart between the answers' change and the provider's (08's
`run-cost.md`, "Why faithfulness fell", and `residual-risk.md`). Split from 08 by the owner (2026-12-20).

- Record the provider that served each eval judge call (OpenRouter returns it in the reply), with the run.
- Keep quantized builds off the judge, or pin its providers (OpenRouter's provider `quantizations`, `only` or
  `ignore`), so the judge's agreement holds for the build that serves the runs; a change of the serving set counts
  as a change of judge at activation.
- Measure the judge agreement again on the providers chosen.

**Blocked by:** 08 Judged answer quality metrics.

## Acceptance criteria

- [ ] **AC1** · Each eval judge call's serving provider is stored with the run and shown where the run's judge is.
- [ ] **AC2** · The judge's config can keep quantized builds off or name its providers, and the call sends it to
  OpenRouter.
- [ ] **AC3** · The agreement check is run on the chosen providers and its result recorded.
