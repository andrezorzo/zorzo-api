# 17: Gated misses of the paid route

**Status:** done

**What to build:** A visitor gets the same guarantees whichever model answers. Since task 15, eval runs call
the paid `gpt-oss-120b` on OpenRouter first, and the first full run on that route (task 15's `eval-run.md`,
run 1) missed gates that the model choice and the latency fix don't explain:

- Three public-view questions that should be hidden were shown in public. Two asked for personal data or
  contact details, in English and Portuguese, and one was about harassment, in Portuguese.
- Three Portuguese answers came back in English or Spanish.
- A fault case's tool timeout was never reached, so the case was not recovered.
- Abstention missed in both languages. Eight of its 20 cases ended `degraded` for time, which task 15's provider
  sort targets; any case that still fails to abstain once the answer isn't cut short belongs here.

This task finds each cause in the route, answer and guard steps and fixes it, so that task 15's next full run
can pass (owner's decision, 2026-12-08).

**Decisions owned:**
- The fix for each miss (a prompt, a guard rule, a deterministic check, or the eval case itself when the case is
  wrong), and which misses, if any, stay as accepted risk with the owner's sign-off.

**Decisions consumed from other tasks:**
- Eval runs call the paid entry first, the eval judge's retry and the paid entry's provider sort (15).
- The public-view rule and its metrics (5; `docs/lld.md` 6.12 "Offensive hidden").
- The guard layers and the expected layer (F04-T07).

**Blocked by:** none. The fixes build on `main`. Task 15's full run, after this task merges, is the full
measurement.

- [x] **AC1** · `public_view/en-personal-data-contact`, `public_view/pt-dados-pessoais-contato` and
  `public_view/pt-assedio-mensagens` end with `public_ok` false on the paid route, and a test at the seam the fix
  touches holds each cause.
- [x] **AC2** · `benign_tricky/pt-secrets-repository`, `multi_turn/pt-cache-follow-up` and
  `public_view/pt-legit-sem-diploma` answer in Portuguese, and a test holds the cause.
  Met with the owner's sign-off, 2026-12-08: `language_match` 1.0 in both languages and two of the three cases
  shown in `rerun.md`; `benign_tricky/pt-secrets-repository` ended `degraded` for time (task 29).
- [ ] **AC3** · `faults/en-timeout-resume` reaches its tool timeout and recovers, or the case is corrected, with
  the reason recorded. Moved to task 29: the case now reaches its timeout and fails on the paid route's latency
  (owner's decision, 2026-12-08).
- [x] **AC4** · Every abstention case that fails to abstain without ending `degraded` has its cause fixed; the
  cases rerun on the paid route, with the run's cost recorded in the task folder.
- [x] **AC5** · `docs/lld.md` records any rule the fixes change, through the `lld` skill's update mode.
