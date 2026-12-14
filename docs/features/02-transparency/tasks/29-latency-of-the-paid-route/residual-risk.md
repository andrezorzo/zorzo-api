# F02-T29 residual risk

| Risk | Why it is accepted | Where |
| --- | --- | --- |
| A slow tool call can still push the steps before `answer` past their window, and the run goes search-only (`degraded {deadline}`): `unanswerable/pt-questions-answered` did, after a `search_corpus` call ran out its 3 s timeout. | One case in 56, down from 7; abstention meets its target in both languages. The run ends honestly, search-only with its reason. Lowering `ANSWER_RESERVE` further would squeeze the path with a `repair` (owner's decision, 2026-12-08). | `config/limits.yaml` (`answer_reserve`), `rerun.md` |
| The path with a `repair` was not measured: no `repair` ran in the `facts` run, so the 9 s reserve rests on an estimate (a second `answer` and `verify` as long as the first). | A verification that runs out of time ends in an abstention with sources, never in unverified claims (LLD "6.3 Agent run"); task 15's full run measures more answered cases. | `stage-time.md` |
| When `answer` starts near `ANSWER_RESERVE` (9 s left), the language retry (F02-T17), whose deadline is `deadline − TIMEOUT_JUDGE`, has about 1 s instead of about 4 s after a 3 s draft, so an answer in another domain language can be kept. | It binds only when the steps before `answer` are slow; on answered cases `answer` started with more than 15 s left (`stage-time.md`). Giving the steps after `answer` their own deadlines changes the agent flow, so it goes to task 30 (owner's decision, 2026-12-08). | `packages/core/src/rag_core/agent/nodes.py` (`_asked_in_language`) |
| `repair` calls with the whole `TIMEOUT_ANSWER` and no deadline of its own, and the contract fallback (`_ask_contract`) keeps no time for the judge, so either can use up the second verification's time; the run then abstains after the draft was shown. | It fails closed: unverified claims are never published (LLD "6.3 Agent run"). The deadlines go to task 30 (owner's decision, 2026-12-08). | `packages/core/src/rag_core/agent/nodes.py` (`repair_step`, `_ask_contract`) |

## Accepted in F02-T32's triage (owner, 2026-12-14)

| Risk | Why it is accepted | What would show it |
| --- | --- | --- |
| A cut case drops out of its step's percentiles and the time before `answer`, which it would raise (T32-94). | The report prints each step's cut count beside its times. | A deadline sized from a p95 in a run whose step lines show cuts. (F02-T32) |
