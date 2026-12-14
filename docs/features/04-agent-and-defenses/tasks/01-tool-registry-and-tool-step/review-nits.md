# Review nits — F04-T01

Nits from the task's reviews, left for a later cleanup task (AGENTS.md, "Review findings").

## simplify

- `packages/core/src/rag_core/tools.py`, `_run`: tenacity is used for one retry; a plain two-attempt loop with
  `asyncio.sleep(random.uniform(0, TOOL_RETRY_JITTER_S))` and the same time-left check would drop the
  dependency. The plan adopted tenacity; revisit if no second retry site appears.
  **Status (F02-T28):** kept: no second retry site has appeared; `tools.py` is still tenacity's only user.
- `tools.py`, `argument_model`: a `create_model` with `Literal[...]` validates one string; a `frozenset` of
  allowed values would do. LLD "6.5" says arguments are validated by Pydantic, so it stays.
  **Status (F02-T28):** kept: LLD "6.5 Tools" still says arguments are validated by Pydantic.
- `packages/core/src/rag_core/agent/graph.py` and `nodes.py`: the tool step's routing rides a tri-state
  `tools_ran` (absent, False, True) plus `tool_passages`, and `retrieve_step` knows which pass it is on. An
  explicit edge condition (a `tools_due` flag the step clears) would keep `retrieve_step` tool-agnostic.
  **Status (F02-T27):** fixed in zorzo-api #254: `route_step` sets `tools_due` (as `contact_due`), the tool step clears it, and the edges read it.
- `nodes.py`: the evidence rules (`_evidence`) are reached from three places (no-tools retrieve, unchanged set
  after tools, skipped after `reformulate` with tool passages); one evidence judgment on the merged set, run
  by whichever step goes on to `assess`, would remove the branching. `_after_retrieve` and `_after_tools`
  repeat the `skip_assess` choice.
  **Status (F02-T27):** sent to F02-T32: one judgment on the merged set would make the evidence rules read tool passages, which have no rank score.
  **Status (F02-T32):** dropped: a refactor whose behavior change the item itself calls a problem
- `services/tool_loop.py`: `merge_passages` (a token count) runs per turn and again per call to detect a new
  passage; an id-set check on `found` would be cheaper (it would count a passage already retrieved as new).
  **Status (F02-T27):** sent to F02-T32: an id-set check would count a passage already retrieved as new.
  **Status (F02-T32):** dropped: the fix would count a passage already retrieved as new
- `tool_loop.py`: a turn's tool calls run one after another; `asyncio.gather` would cut latency, at the cost of
  reworking the early exits (`no_new_passage`, `refused`) and the call numbering.
  **Status (F02-T27):** sent to F02-T32: running them at once would change call order, numbering and early exits.
  **Status (F02-T32):** accepted risk (residual-risk.md)
- `tools.py`, `menu()` / `warm()`: tools are read sequentially and two cold misses read the same values twice;
  a per-key in-flight future and `asyncio.gather` across tools would avoid it. One tool today.
  **Status (F02-T28):** fixed in zorzo-api #208 (a per-tool lock and `asyncio.gather` across tools).
- `adapters/pgvector_store.py`, `document_chunks`: fetches the whole document, then `fit_passages` trims in
  Python; a token-aware limit would read less. Documents are small.
  **Status (F02-T27):** kept: its condition holds: documents are still small.
- `tests/fakes/openrouter.py`: the default reply hardcodes the `ToolCalls` schema title; `tests/conftest.py`,
  `build_app` repeats `create_app`'s `build_registry` wiring. A shared wiring helper taking the limits, and a
  per-title default registered by the fixture, would keep the tool step out of shared test infrastructure.
  **Status (F02-T21):** fixed: `wire_tools` (`rag_api/wiring.py`) builds the registry for `create_app` and `build_app`; the `ToolCalls` default moved to the fixture, in zorzo-api #<n>.
- `evals/trace_checks.py` and `tests/contract/sse.py`: each adds a `tool` branch next to `retrieval`; one
  accessor for "events that carry chunk ids" would serve the next evidence-bearing event.
  **Status (F02-T25):** fixed: `returned_chunks(events)` beside `ok_calls`, used by `consistency` and the runner's `_turns`. `tests/contract/sse.py` has no chunk-id branch (its `tool` branch is `check_tool_calls`), so it doesn't change.
- `domain.py`, `load_tools` / `build_registry` / `check_tools`: two layers of try/except re-wrap errors into
  `DomainError`; raise `DomainError` at the source and merge `check_tools` into `build_registry`.
  **Status (F02-T28):** fixed in zorzo-api #208 (`build_registry` raises `DomainError` itself and holds `check_tools`).
- `tests/api/test_tools.py`, `chunks_of`: hand-written SQL near `tests/conftest.py`'s `doc_keys_by_chunk`
  (which doesn't filter by the active version).
  **Status (F02-T21):** fixed: one `document_chunk_ids` helper in `tests/conftest.py`, filtered by the active version, in zorzo-api #<n>.
- `tools.py`, `ToolSession.call`: the elapsed-ms idiom repeats `services/stream.py` and `rag_api/errors.py`;
  an `elapsed_ms(started)` helper would share it.
  **Status (F02-T28):** fixed in zorzo-api #208 (`rag_core.units.elapsed_ms`).

## code-review high, round 1

- `apps/api/src/rag_api/main.py`, `_warm_tools`: `active_corpus()` runs before the `TOOLS_WARM_UP_S` deadline,
  so a stalled database holds startup past the bound. Wrap the whole body in `asyncio.timeout`.
  **Status (F02-T28):** sent to F02-T32: a stalled database would stop holding API startup past `TOOLS_WARM_UP_S`, and the tools would start cold
  **Status (F02-T32):** fix in F02-T36
  **Status (F02-T36):** fixed: `_warm_tools` runs the corpus read and the tools' warm-up under one `asyncio.timeout_at`, so a stalled database ends at `TOOLS_WARM_UP_S` and the tools start cold
- `services/tool_loop.py`: document titles enter the system message's `$tools` slot unescaped, outside any
  `<passage>` tag, while `passages_text` escapes them. Titles are the owner's corpus (the system message
  already holds corpus passages, LLD "6.4"), so low risk; quote them as JSON values or say in `tools.md` that
  the labels are data.
  **Status (F02-T18):** accepted risk, see `residual-risk.md`.
- `ports/__init__.py`, `DocumentInfo`: no `source_url`, though the plan's LLD row for `VectorStore.documents`
  names it; the LLD row is corrected with the records (the link reaches the visitor through each chunk).
  **Status (F02-T28):** obsolete: F04-T02 (00975fc) added `source_url` to `DocumentInfo` (`ports/__init__.py`).
- `services/trace.py`: a tool call cut by the step's deadline (a `start` with no end) leaves no span and isn't
  listed in `cut`; emit leftover calls as cut entries in `build`.
  **Status (F02-T18):** fix in F02-T24: list the unended calls in `cut` as `tool`.
  **Status (F02-T24):** fixed.
- `services/tool_loop.py`, `tool_calls_schema`: a new Pydantic class per tool-step request; cache it per menu
  (corpus version and tool names) in the registry.
  **Status (F02-T27):** fixed in zorzo-api #254: cached by the menu's tool names and values (`functools.lru_cache`, bounded).

## code-review high, round 2

- `tools.py`, `argument_model`: the `Literal[None]` branch for empty choices is dead now that such a tool
  leaves the menu and `_valid` refuses a null argument; drop the branch so the rule lives in one place.
  **Status (F02-T28):** fixed in zorzo-api #208.
- `tests/core/test_tools.py`: the module and `FakeTool` docstrings don't mention the null-argument refusal or
  the configurable `values`; the null-argument test checks the status but not the `tool` events, as its
  sibling refusal test does.
  **Status (F02-T21):** fixed: both docstrings widened; the null-argument test asserts the `tool` events, in zorzo-api #<n>.

## code-review high, round 3

- `tests/core/test_tools.py`, `test_a_null_argument_to_a_tool_with_no_values_is_refused_without_running`: since
  the no-values tool leaves the menu, the call is refused as "not in the menu" before `_valid` runs, so the
  null check in `_valid` is unreachable through `menu()`. Build the `MenuItem` by hand to reach it, or drop the
  branch with the dead `Literal[None]` one and rename the test.
  **Status (F02-T21):** fixed: a test builds the `MenuItem` by hand to reach `_valid`'s null check, in zorzo-api #<n>.
- `tools.py`, `menu`: a tool left out for having no values leaves no log line (a values failure logs at
  `warning`); log it at `info` so a `no_tools` ending can be explained.
  **Status (F02-T28):** fixed in zorzo-api #208 (`tool_without_values`).
- `tests/core/test_tools.py`, the left-out-of-the-menu test keeps a second tool; also assert a menu whose only
  tool has no values is empty (no model call).
  **Status (F02-T21):** fixed: a menu whose only tool has no values is asserted empty, in zorzo-api #<n>.
