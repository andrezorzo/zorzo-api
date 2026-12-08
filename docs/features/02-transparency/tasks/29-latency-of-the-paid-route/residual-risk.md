# F02-T29 residual risk

| Risk | Why it is accepted | Where |
| --- | --- | --- |
| A slow tool call can still push the steps before `answer` past their window, and the run goes search-only (`degraded {deadline}`): `unanswerable/pt-questions-answered` did, after a `search_corpus` call ran out its 3 s timeout. | One case in 56, down from 7; abstention meets its target in both languages. The run ends honestly, search-only with its reason. Lowering `ANSWER_RESERVE` further would squeeze the path with a `repair` (owner's decision, 2026-12-08). | `config/limits.yaml` (`answer_reserve`), `rerun.md` |
| The path with a `repair` was not measured: no `repair` ran in the `facts` run, so the 9 s reserve rests on an estimate (a second `answer` and `verify` as long as the first). | A verification that runs out of time ends in an abstention with sources, never in unverified claims (LLD "6.3 Agent run"); task 15's full run measures more answered cases. | `stage-time.md` |
