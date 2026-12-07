# Owner decisions during implementation: F03-T05

Decisions the owner took in the chat on 2026-12-07, where the frozen plan left a gap.

- **The `faults` case of the nightly subset:** `en-model-route` and `pt-model-route` (a route fault reaches no
  provider, so it spends no quota). zorzo's subset has 13 cases per language.
- **Abstention coverage leaves out `faults` cases:** the subset's abstention case must be one outside `faults`
  expecting only `abstained`, since the abstention metric leaves `faults` out (a `faults` case alone would give
  n = 0 and fail every night). Recorded in LLD "6.12 Eval run", "Nightly run".
- **The `evals` compose service uses `entrypoint: ["python", "-m", "rag_evals"]`:** with `command:`, the timer's
  `docker compose run … evals --nightly …` would replace the command. The same gap in `ingest` is a nit.
