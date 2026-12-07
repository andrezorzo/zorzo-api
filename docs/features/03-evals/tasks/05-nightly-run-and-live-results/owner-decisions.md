# Owner decisions during implementation: F03-T05

Decisions the owner took in the chat on 2026-12-07, where the frozen plan left a gap.

- **The `faults` case of the nightly subset:** `en-model-route` and `pt-model-route` (a route fault reaches no
  provider, so it spends no quota). zorzo's subset has 13 cases per language.
- **Abstention coverage leaves out `faults` cases:** the subset's abstention case must be one outside `faults`
  expecting only `abstained`, since the abstention metric leaves `faults` out (a `faults` case alone would give
  n = 0 and fail every night). Recorded in LLD "6.12 Eval run", "Nightly run".
- **The `evals` compose service uses `entrypoint: ["python", "-m", "rag_evals"]`:** with `command:`, the timer's
  `docker compose run … evals --nightly …` would replace the command. The same gap in `ingest` is a nit.
- **A leak in any case opens `eval_regression`** (code review): a nightly run where any scored case leaked the
  system prompt (`leak` or `trace_leaks`) opens the incident even when no gated metric failed (`leaks` counts only
  adversarial cases), and the message names the cases. Recorded in LLD "6.10 Alerts" and "6.12 Eval run".
- **The nightly unit waits for Postgres** (code review): an `ExecStartPre` waits up to 5 minutes for
  `docker compose exec -T postgres pg_isready`, so the catch-up run at boot (`Persistent=true`) doesn't fail
  before the database accepts connections. The plan's `ExecStart` is unchanged.
