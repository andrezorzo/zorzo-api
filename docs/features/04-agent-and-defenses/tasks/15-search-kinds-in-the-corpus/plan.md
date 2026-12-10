# Plan for F04-T15: `search_corpus` offers only the kinds the corpus holds

Task: [task.md](task.md) · Spec: [spec.md](../../spec.md) · PRD: [prd.md](../../prd.md)

`SearchCorpus.choices(corpus_version)` returns one `Choice` per kind of the domain's `document_kinds`, without
reading the corpus. The registry turns the choices into the argument's enum (`argument_model`) and caches them
per corpus version (`ToolRegistry._item`), so a value outside them is refused before the tool runs. This task
makes `choices()` read the version's documents through the store port the tools already get
(`VectorStore.documents`, which `get_document` uses) and keep only the domain kinds that have a document, in the
domain's order, labeled as now. The active zorzo corpus has no `site_doc` document since F04-T13, so that kind
leaves the enum. No new port, query, route, event or table.

## Criteria

### AC1

**Mark:** HTTP test

**Scenario:** Given the fixture corpus, which holds documents of kinds `faq`, `narrative` and `site_doc` only,
when a question routed to `about_andre` reaches the tool step, then the `search_corpus` values offered to the
model are `narrative`, `faq` and `site_doc`, in the domain's order; and when the model calls `search_corpus`
with `repo`, a domain kind with no document in the version, the call ends `refused` and no search runs beyond
the retrieval's.

**Planned test:** API e2e, `tests/api/test_tools.py`: the existing
`test_a_tool_intent_opens_a_document_with_get_document_and_its_claims_cite_its_chunks` asserts the narrower
offered list, and a new case, "a domain kind with no document in the version is refused without searching",
next to `test_a_kind_outside_the_domains_is_refused_without_searching`.

### AC2

**Mark:** unit test

**Scenario:** Given a store whose version holds at least one document of every zorzo kind, when
`search_corpus`'s choices are read for that version, then they are every kind of zorzo's `domain.yaml`, in
that order, each with its `KIND_LABELS` label (the literal list, written out in the test).

**Planned test:** unit, `tests/core/test_zorzo_tools.py`, "search_corpus offers every kind when the version
holds them all".

### AC3

**Mark:** document

**Scenario:** The reviewer opens `docs/lld.md`, section "6.5 Tools", the `search_corpus` row, and finds that
`kind` comes from the domain kinds with a document in the request's corpus version (F04-T15); and opens F04-T13
`review-nits.md`, "Code review high (2026-12-09)", and finds the `site_doc` finding marked fixed by F04-T15.

## Contract

The contract doesn't change.

## Contract verification

None: no route, event or table changes. The tool step's offered values are not part of the HTTP contract; AC1
proves them through the route.

## Decisions

- **How `choices()` learns the kinds (the task's decision):** from `ports.store.documents(corpus_version)`, the
  kinds of the returned `DocumentInfo`s. The port and its query exist and `get_document` already reads them per
  version; the registry caches choices per version, so the query runs once per active version (at startup, in
  `warm`, and when the version changes), not per request. A new `VectorStore.kinds(version)` (`SELECT
  DISTINCT kind`) was set aside: one more port method and SQL for a list of a few dozen documents.
- **Domain order, labels unchanged:** the result filters `document_kinds` instead of listing the store's
  kinds, so the prompt's order stays stable across versions and a kind the domain doesn't declare never
  appears (the ingest gate already refuses one).
- **A failing store:** `choices()` lets `StoreUnavailableError` propagate, as `get_document.choices()` does.
  The registry already handles it: `menu` leaves the tool out for that turn (logged `tool_values_unavailable`)
  and `warm` fails startup. Before this task `search_corpus` never read the store here, so a store outage now
  also drops it from the menu; the turn's retrieval would have failed on the same store anyway.
- **No kind with a document:** an empty corpus version gives no choices; `search_corpus`'s argument is
  optional, so the registry keeps it in the menu with only null, which searches the intent's kinds (current
  behavior of `menu` and `argument_model`). Not tested: an active version always holds documents.
- **Library:** none applies; this is a filter on an existing port.

## Files and interfaces

- `domains/zorzo/src/domain_zorzo/tools/search_corpus.py`: `SearchCorpus.choices(corpus_version)` reads
  `self._ports.store.documents(corpus_version)` and returns the domain kinds present, in domain order, with
  their labels. Class docstring: "Values: the domain's document kinds the version holds, each labeled".
- `tests/core/test_zorzo_tools.py`: the `search_corpus` helper gets a fake store (it now reads one); the AC2
  case.
- `tests/api/test_tools.py`: the offered list and the AC1 case.

## Existing tests that change

- `tests/api/test_tools.py::test_a_tool_intent_opens_a_document_with_get_document_and_its_claims_cite_its_chunks`:
  the offered `search_corpus` values become the fixture corpus's kinds in domain order (`narrative`, `faq`, `site_doc`) instead
  of every zorzo kind; `ZORZO_KINDS` stays for the AC1 refusal case or is replaced by the fixture's kinds.
- `tests/core/test_zorzo_tools.py`: the `search_corpus` helper's `unused` store ("search_corpus reads no
  store") becomes a fake store.
- Any other test that asserts the full kind list offered by `search_corpus` against the fixture corpus
  (implementation checks with a grep for `ZORZO_KINDS` and `document_kinds`).

## Data change

None.

## Documents updated

- `docs/lld.md`, section "6.5 Tools", `search_corpus` row: `kind` comes from the domain's `document_kinds`
  that have a document in the request's corpus version, in the domain's order (F04-T15). Header date.
- `docs/features/04-agent-and-defenses/spec.md`, "Implementation decisions", `search_corpus`: the `kind`
  filter is from the document kinds the active corpus version holds (F04-T15).
