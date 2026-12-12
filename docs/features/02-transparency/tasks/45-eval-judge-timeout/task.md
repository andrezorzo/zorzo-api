# 45: Eval judge timeout

**Status:** in progress

**What to build:** The eval judge gets its own per-call timeout in the eval config, apart from `timeout_judge`.
Today each eval judge call is cut at `timeout_judge` (5 s, `config/limits.yaml`), the `judge` stage's timeout in
production, where it is tied to `answer_reserve` and `verify_reserve` and sized for the verifier's short calls
(verify p95 1.8 s, F02-T29). That fit Mistral Small 24B, which answers fast, but F02-T44's judge, GLM 5.3 Flash
with `reasoning_effort: low`, took about 4.4 s a call in its agreement check (32 calls in 142 s, 2026-12-11), close
to the cut. A full run makes hundreds of judge calls (238 cases), and a call cut by the timeout is never
asked again (LLD 6.12 "Eval judge"), so it leaves a case unscored and fails the run. Raising `timeout_judge`
would change production verification. Found by F02-T44's code review (owner's decision, 2026-12-11).

**Decisions owned:**
- Where the eval judge's timeout lives, its value and what it is based on, and how it reaches the judge's
  calls without changing the production `judge` stage.

**Decisions consumed from other tasks:**
- The eval judge's rules: one pinned paid model, no fallback, only a 429 cooldown asked again (F02-T15, LLD 6.12
  "Eval judge").
- The judge's entry and params in the eval config (F02-T43).
- `timeout_judge` and its ties to `answer_reserve` and `verify_reserve` (F02-T29, LLD "Values and
  configuration").

**Blocked by:** none.

- [ ] **AC1** · An eval judge call is cut at the eval config's judge timeout, not at `timeout_judge`, and the
  production `judge` stage still uses `timeout_judge` (test).
- [ ] **AC2** · An eval config whose judge timeout is not a positive number of seconds is refused at load (test).
- [ ] **AC3** · `docs/lld.md` describes the eval judge's timeout (document).
