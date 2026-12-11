# Review nits: F04-T15

Nits from this task's reviews, for a later cleanup task. None blocks the task.

## Simplify (2026-12-10)

No fix accepted.

| File | Problem | Suggested fix |
| --- | --- | --- |
| `tests/api/test_tools.py` | `test_a_domain_kind_with_no_document_in_the_version_is_refused_without_searching` near-copies `test_a_kind_outside_the_domains_is_refused_without_searching` (another kind, plus a "not offered" check). | Parametrize one test over the out-of-domain kind and `EMPTY_KIND`, keeping the "not offered" check for the second. **Status (F02-T21):** fixed: one test parametrized over the out-of-domain kind and `EMPTY_KIND`, in zorzo-api #<n>. |
| `domains/zorzo/src/domain_zorzo/tools/search_corpus.py`, `choices()` | It and `get_document.choices()` each run the same `store.documents(version)` query once per corpus version (startup and version change; no per-request cost), and `list_projects.run()` runs it on every call. Accepted by the plan ("Decisions"). | If it shows in latency, a per-version memo of `documents()` in the store adapter or `ToolPorts`. **Status (F02-T28):** fixed in zorzo-api #TBD-code (`get_document` and `search_corpus` share one `documents()` read per version, `domain_zorzo/tools/documents.py`; `list_projects` still reads per call, sent to F02-T32 with F04-T02's item). |

## Code review high (2026-12-10)

No correctness finding. Its AC3 item (F04-T13's `site_doc` finding not yet marked fixed, Status not flipped) is
done by this task's records commit.

| File | Problem | Suggested fix |
| --- | --- | --- |
| `tests/core/test_zorzo_tools.py` | The unit case holds every kind, so only the DB-backed API test catches a regression that drops the `if kind in held` filter. | Add a unit case with a partial held set (e.g. `faq`, `post` and a kind the domain doesn't declare) asserting only `faq` and `post` come back, in domain order. **Status (F02-T21):** fixed: a case with a partial held set returns only the held kinds, in domain order, in zorzo-api #<n>. |
| `tests/api/test_tools.py`, `test_search_corpus_searches_one_document_kind` | The subset check (`set(FIXTURE_KINDS) <= set(values)`) stays green if empty kinds come back into the enum. | Assert the exact `search_corpus` slice, or add `EMPTY_KIND not in values`. **Status (F02-T21):** fixed: the offered values are asserted equal to the fixture's kinds, in zorzo-api #<n>. |
| `domains/zorzo/src/domain_zorzo/tools/search_corpus.py`, `choices()` | On a cold cache after a version change, `menu` runs the duplicate `documents()` query sequentially inside the request's deadline; a slow store can drop `search_corpus` from that turn while `get_document`'s read succeeded. Same mechanism as the simplify row above. | Same per-version memo, if it shows. **Status (F02-T28):** fixed in zorzo-api #TBD-code (the menu reads its tools together, and `get_document` and `search_corpus` share one read). |
| `domains/zorzo/src/domain_zorzo/tools/search_corpus.py`, `choices()` | A failing store now drops `search_corpus` from the menu (logged `tool_values_unavailable`) and fails `warm` at startup, as for `get_document`; accepted by the plan ("Decisions"), untested for this tool. | A registry test that `search_corpus` is left out, and logged, when `store.documents` raises. **Status (F02-T28):** kept: accepted by the plan ("Decisions"). |
