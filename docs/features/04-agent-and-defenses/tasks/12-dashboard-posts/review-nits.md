# F04-T12 review nits

Recorded for a later cleanup task; never fixed in this task (AGENTS.md, "Review findings").

## Simplify (2026-12-09)

| File | Problem | Suggested fix |
| --- | --- | --- |
| `tests/dashboard/test_post_values.py:20-34` | The `_Constants` lazy-import proxy exists only because the pages modules need Django bound first; to accept it, `Stated.owner` widens to `object`, which drops the type check on every row. | Make lazy resolution first-class in `Stated` (an owner thunk resolved in `assert_stated`), or move the dashboard constants to a Django-free module so the owner is a plain import. |
| `tests/dashboard/test_post_values.py:33-34` | It imports the private writers `_count` and `_word` from another test module. | Move `Stated`, the writers and `assert_stated` to a shared helper module (e.g. `tests/corpus_values.py`); both test files then declare only their rows. |
| `tests/dashboard/test_post_values.py:64-73` | The module fixture binds Django and a database only so two pages modules import; `_document` re-reads and re-normalizes the corpus file for every case. | With the Django-free constants above, drop the fixture; otherwise cache `_document`. |
| `tests/evals/test_zorzo_eval_set.py:41` | The golden size comment lists every task that added a case, so each post task edits it. | Drop the history, keep the "written out from the plan" note. |
| `corpus/dashboard-*-{en,pt}.md` | "Whole UTC days, today included" and the 7/30-day window are explained again in several parts, which adds near-duplicate chunks that can crowd the top results. | Define them once in part 1 and point to it, at the owner's text review. |

## Code review, high, round 1 (2026-12-09)

Four important findings, fixed (the trace page's sources of data, the fallback reasons, a dash versus 0, which
refusals write a defense event). The `reviewed_by_owner: false` finding is expected until André's review (AC2).

| File | Problem | Suggested fix |
| --- | --- | --- |
| `dashboard-overview-status-{en,pt}.md:46` | "The panel says the running chain is unknown" leaves out an unreadable models file, which shows "chain unavailable". | Add the unreadable-file case. |
| `dashboard-overview-status-{en,pt}.md:17` | `gateway_states` is said to be written "each time the gateway changed"; the API also rewrites it every `STATUS_REFRESH`. | Say it is rewritten regularly and at once when a cooldown changes. |
| `reading-the-dashboard-{en,pt}.md:56` | The Overview row of the data table omits `chunks` and `documents`, which part 2 says the page reads (the gap comes from the LLD "Reads" column). | Add them to the row; the LLD row is the owner's call. |
| `dashboard-trace-and-sources-{en,pt}.md:69` | The tool-passage paragraph covers only chunk passages; cited non-chunk tool sources show the tool's link with no excerpt. | Add one sentence on them. |
| `reading-the-dashboard-{en,pt}.md:42` | "Without JavaScript or WebGL each figure is still there, as a table": only the charts have a table; the rest is plain HTML. | Say every figure is in the HTML and the charts also have a table. |
