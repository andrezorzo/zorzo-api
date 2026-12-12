# 44: GLM eval judge

**Status:** in progress

**What to build:** The eval judge moves from OpenRouter's Mistral Small 24B to OpenRouter's GLM 5.3 Flash
(`z-ai/glm-5.3-flash`) with `reasoning_effort: low` (the judge's params, F02-T43). Measured on 2026-12-11 with
the owner's labeled sample, GLM agreed with his labels at 0.973 (n=110, en 0.982, pt 0.964, every item answered),
where the current judge's agreement is 0.936; Portuguese faithfulness, which failed F02-T15's second run by 0.005,
is where a better ruler matters most. At its cheapest providers GLM costs about what Mistral does (Relace fp4
US$0.0356/0.0784 per Mtok, Fireworks US$0.0375/0.125), and the check itself cost about US$0.0005. Added after
F02-T43 (owner's decision, 2026-12-11).

**Decisions owned:**
- The judge's price ceiling, `max_tokens` and provider sort, and so which providers may serve it (the cheapest
  ones run the model quantized, fp4).

**Decisions consumed from other tasks:**
- The eval judge's rules: one pinned paid model, no fallback, in no chain, adopted once its agreement reaches
  `JUDGE_AGREEMENT_MIN` (F02-T15, LLD 6.12 "Eval judge", "Judge agreement").
- The judge's params and its name with them (F02-T43).
- The activation rule for a change of judge (LLD 6.1 "Corpus version").

**Blocked by:** F02-T43, F02-T45.

- [ ] **AC1** · The agreement check of the new judge, with the config it ships with, is recorded in the task
  folder in the format of F02-T15's `judge-agreement.md`, with its cost, and reaches `JUDGE_AGREEMENT_MIN` with
  every item answered (document).
- [ ] **AC2** · `config/evals.yaml` holds the new judge with its params and measured `agreement`, and the
  production judge still draws on no free quota and is held by no chain (test).
- [ ] **AC3** · `docs/lld.md` names the new judge and the owner's decision in "Eval judge" (document).
