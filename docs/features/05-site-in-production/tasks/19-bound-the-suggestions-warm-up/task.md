# 19: A hung embed doesn't hold the API's startup

**Status:** in progress

**What to build:** The API's startup warms the suggestions (`_warm_suggestions` in `apps/api/src/rag_api/main.py`)
with no time limit, so a hung embed call holds startup; the tools' warm-up already has one (`_warm_tools`). The
suggestions' warm-up gets its own time limit, so a hung embed logs a failure and startup goes on. Moved here from
F05-T17 by the owner (2026-12-17); from the F02-T36 review nits.

**Decisions owned:**
- The time limit's value, as a named constant beside the tools' warm-up limit, and what the API serves for
  suggestions after a warm-up that timed out.

**Decisions consumed from other tasks:** none.

**Blocked by:** none.

- [ ] **AC1** · With an embed that never returns, startup ends within the limit and logs the failed warm-up
  (unit test with a fake embedder).
- [ ] **AC2** · With a working embed, startup and the suggestions are as before (the existing startup tests).

## Plan

**Size: small.** The code is zorzo-api's only (`apps/api/src/rag_api/main.py` and tests); no route, event, table,
environment variable or configuration file changes; no dependency is added; nothing is in the high tier. The new
limit is a code constant beside `TOOLS_WARM_UP_S`, which the LLD doesn't record either: F02-T36 bounded the tools'
warm-up and left the LLD unchanged for that reason (its plan, "Documents updated"). The LLD's one rule on this,
"6.3 Agent run", **Suggestion** ("the examples are embedded once at startup, and again on first use if that
failed"), stays true word for word: a warm-up cut by its limit is a failed one. `CHECKPOINT_SETUP` is in the LLD's
"9. Values and configuration" because its timeout stops the API, which the deploy sees; a warm-up's limit stops
nothing. So no LLD rule or value changes, and `docs/lld.md` isn't edited.

### AC1

**Mark:** integration test (the API's real startup against the test database, as every startup test, with a fake
embedder, as the criterion asks), plus one unit test for what the API serves afterwards.

**Scenario:**

- Given `SUGGESTIONS_WARM_UP_S` set short for the test and a suggestions embedder whose `embed` never returns (it
  sleeps far past the test), when the API starts, then `_warm_suggestions` ends within the limit (plus scheduling
  slack), the embed call is cancelled (no call is left running), `suggestions_warmup_failed` is logged at
  `warning` with `error: TimeoutError`, and the API serves (`/api/healthz` answers 200).
- Given suggestions whose warm-up was cut by a timeout, when a request asks for the closest example with a working
  embedder, then the examples are embedded then and the closest example's id comes back (decision 3).

**Planned tests:**

- Integration, `tests/api/test_startup.py`, "a hung embed ends the suggestions' warm-up at its bound and startup
  goes on" (`test_a_hung_embed_ends_the_suggestions_warm_up_at_its_bound_and_startup_goes_on`), built like its
  sibling `test_a_stalled_database_ends_the_tools_warm_up_at_its_bound_and_startup_goes_on`:
  - `monkeypatch` sets `main.SUGGESTIONS_WARM_UP_S` to the existing `SHORT_WARM_UP_S` (0.2 s) and wraps
    `main._warm_suggestions` to time it (`time.monotonic()` before and after, appended to a list).
  - After `create_app(api_settings(database_url))`, `app.state.suggestions.embedder` is replaced by a module-level
    `_HungEmbedder` (`tag = "hung"`; `embed` awaits `asyncio.sleep(SLOW_WARM_UP_S)`, and on `CancelledError` sets
    `self.cancelled = True` and re-raises). Only the suggestions' embedder changes: `app.state.embedder`, which
    retrieval uses, stays the fake `HashEmbedder`.
  - Inside `capture_logs()` and `TestClient(app) as client`: `client.get("/api/healthz").status_code == 200`.
  - After: `[elapsed] = took`, `elapsed <= SHORT_WARM_UP_S + STOP_SLACK_S`, `hung.cancelled is True`, and
    `{"event": "suggestions_warmup_failed", "log_level": "warning", "error": "TimeoutError"} in logs`.
  - On `origin/main` it fails: `monkeypatch.setattr` of a missing `SUGGESTIONS_WARM_UP_S` raises (and without the
    bound, startup would wait out the 60 s sleep).
- Integration, `tests/api/test_startup.py`, "the suggestions' warm-up limit ends a hung embed before the Ollama
  client's own timeout" (`test_the_suggestions_warm_up_ends_before_the_ollama_clients_timeout`): `assert
  main.TOOLS_WARM_UP_S <= main.SUGGESTIONS_WARM_UP_S < ollama.TIMEOUT_S` (`from rag_core.adapters import ollama`),
  pinning decision 1's bounds, as `test_the_trace_writes_get_part_of_the_shutdown_drain` pins its own.
- Unit, `tests/core/test_suggestion.py`, "a warm-up cut by a timeout is retried on first use"
  (`test_a_warm_up_cut_by_a_timeout_is_retried_on_first_use`): an embedder like the file's `Flaky`, whose `embed`
  sleeps far past the test while `hang` is true and otherwise delegates to `HashEmbedder`; `with
  pytest.raises(TimeoutError): async with asyncio.timeout(<0.05 s, a named constant>): await suggestions.warm()`;
  then `hang = False` and `await suggestions.closest("Which AWS services?", "en", far()) == "en-aws"`. It proves
  the lock was released and nothing was half-stored (decision 4).

### AC2

**Mark:** integration test

**Scenario:** Given the fake embedder, when the API starts, then the example questions are embedded once during
startup, in one call, no `suggestions_warmup_failed` is logged, and every existing startup, suggestion and
stream test passes unchanged (the abstention and decline streams still carry their `suggestion`).

**Planned tests:**

- Integration, `tests/api/test_startup.py`, "a working embed warms the suggestions at startup"
  (`test_a_working_embed_warms_the_suggestions_at_startup`): `app.state.suggestions.embedder` is a recording
  wrapper over `HashEmbedder` (appends `len(texts)` per call, then delegates); inside `capture_logs()` and
  `TestClient(app)`, nothing is asked; after, the batches are `[len(app.state.suggestions.examples)]` and no log
  entry has `event == "suggestions_warmup_failed"`. It catches a bound that would always trip (a unit mistake):
  the existing tests alone wouldn't, since `closest` embeds lazily on first use.
- Existing, unchanged: `tests/api/test_startup.py` (all, including "a failed classifier warm-up cancels the others
  before the database closes", which keeps proving that an outside cancel goes through the new bound, decision 5),
  the suggestion cases of `tests/api/test_guard.py` (declined and abstained streams with `suggestion` set), and
  `tests/core/test_suggestion.py`.

### Contract

The contract doesn't change.

### Contract verification

None.

### Decisions

1. **The limit: `SUGGESTIONS_WARM_UP_S = 15.0`**, a module constant in `main.py` right after `TOOLS_WARM_UP_S`.
   Where it comes from:
   - *What a normal cold warm-up costs, measured on the dev machine (CPU only), 2026-12-17.* Loading `bge-m3:567m`
     into the local Ollama took 1.3 to 2.3 s in each of its five cold loads in the `zorzo-ollama-1` container's
     log (2026-11-24 to 2026-12-13, from "starting llama-server" to "loaded runners"; 2.3 s the first, from a cold
     disk). Embedding zorzo's 10 example questions in one call with the model loaded took 0.39 to 0.42 s (three
     runs, the repository's `OllamaEmbedder`, no billable call). A cold warm-up is about 2.7 s at worst there.
   - *The VPS is slower and unmeasured:* a shared CPU (HLD "11. Risks and technical debt": p95 variance in embedding), and after a reboot
     the 1.2 GB model is read from a cold disk. About five times the dev figure, 15 s, keeps a slow but working
     cold start from tripping the limit. A normal deploy doesn't even pay the load: `OLLAMA_KEEP_ALIVE=-1` keeps
     the model loaded while only the API restarts.
   - *Ceilings:* under the Ollama client's own `TIMEOUT_S` (120 s, `adapters/ollama.py`), so the limit, not
     the client, ends a hung call; and `CHECKPOINT_SETUP` (60 s) plus this 15 s stays well inside the deploy's
     `SMOKE_HEALTH_TIMEOUT` (180 s).
   - *Against the tools' 5 s:* that warm-up reads Postgres with short statements; this one may load a model first,
     so it gets longer. Tripping costs little either way (decision 3), so the limit leans to never tripping a
     working cold start.
   The constant's comment says the above in two lines (the measured cold start and the 5× margin, under the
   client's 120 s), in the style of `TOOLS_WARM_UP_S`'s comment.
2. **Where the bound lives: in `_warm_suggestions`, around `app.state.suggestions.warm()`,** with
   `async with asyncio.timeout(SUGGESTIONS_WARM_UP_S):` inside the existing `try`. The constant is read at call
   time (a module global), so the test's `monkeypatch` takes effect. `Suggestions.warm` doesn't change: `closest`
   already runs it under the request's own deadline, and the tools' warm-up likewise keeps its bound in `main.py`.
3. **What the API serves after a timed-out warm-up: what it serves after any failed one,** as LLD "6.3"
   says: nothing is stored, so the first `closest` (an abstention or decline) embeds the examples within that
   request's deadline; if that embed fails or the deadline passes, that `done.suggestion` is null, and the next
   one tries again. No empty or partial suggestion state, no retry loop in the background. Discarded: a background
   retry after startup (a task to own and stop at shutdown, for a cost the first abstention already pays).
4. **The embed call after the timeout: cancelled, not left running.** In the installed versions (Python 3.13.15,
   langchain-ollama 1.2.0, ollama 0.6.3, httpx 0.28.1), `OllamaEmbedder.embed` awaits `OllamaEmbeddings
   .aembed_documents`, which awaits `ollama.AsyncClient.embed` over `httpx.AsyncClient`: native async, no thread or
   executor. `asyncio.timeout` cancels the awaiting task at the limit, the `CancelledError` lands in httpx's await
   and abandons the request, and the timeout's `__aexit__` turns it into `TimeoutError`. Checked on 2026-12-17
   against a local socket that accepts and never answers: `TimeoutError` at 0.30 s for a 0.3 s bound, no thread
   added. So nothing can "finish later": no result arrives after the timeout, and Ollama, which sees the client
   go, may still finish loading the model, which the next embed then finds loaded. In `Suggestions.warm`, the
   only awaits are the lock and the embed, and the assignment to `_by_language` comes after the embed with no
   await between, so a cancel leaves it `None` and the lock released (`async with` releases on the
   `CancelledError`); checked in the same run, and pinned by AC1's unit test. Had the embed run in a thread
   (`asyncio.to_thread`, `run_in_executor`), the timeout would return on time but the thread would run on with
   its result discarded; with `anyio.to_thread.run_sync` (default `abandon_on_cancel=False`) the timeout would
   wait for the thread and the bound wouldn't hold. Neither applies to the two embedders (`HashEmbedder`
   computes at once with no await), and the constant's comment says the bound relies on an async embedder.
5. **An outside cancel still goes through.** `asyncio.timeout` converts only its own cancel: when the
   `TaskGroup` cancels the warm-ups (the classifier failing), the `CancelledError` propagates, a `BaseException`
   that `except Exception` doesn't catch, so the classifier's error is still raised as itself before the database
   closes. Checked in the same run (an outside cancel during a 5 s bound propagated as `CancelledError`); the
   existing classifier test keeps proving it.
6. **An embed that raises before the limit: as today.** Its exception (`httpx.ConnectError` when Ollama isn't up
   yet, `ollama.ResponseError`, …) is caught by the same `except Exception` and logged with its type; the bound
   changes nothing for it.
7. **The log: the existing event, unchanged.** `log.warning("suggestions_warmup_failed",
   error=type(exc).__name__)`, so a timeout logs `error: TimeoutError`, as `tools_warmup_failed` does. Warning,
   not error: the API serves and the first use retries. No new event name and no `timeout_s` field (the tools'
   event has none either).
8. **Shutdown while the warm-up runs.** Uvicorn (0.54.0, `Server._serve`) waits for the lifespan's startup to end
   before it acts on SIGTERM, then runs the shutdown. Today a stop during a hung embed waits for Ollama's 120 s
   client timeout, so Docker's SIGKILL (after its 10 s) ends it; now it waits at most what is left of
   `SUGGESTIONS_WARM_UP_S`, then the normal shutdown runs. A stop that comes more than 10 s before the limit ends
   still meets the SIGKILL first, as today: accepted, since the API wasn't serving yet and has nothing to drain.
   Nothing else changes in shutdown.
9. **The docstring.** `_warm_suggestions`'s becomes: "Embed the example questions at startup, within
   `SUGGESTIONS_WARM_UP_S`; not fatal, `closest` embeds them on first use. The bound's `TimeoutError` is logged
   like any failure; a cancel from outside (the classifier failing) propagates." `_warm_up`'s doesn't change.
10. **No library to weigh:** the bound is the standard library's `asyncio.timeout`, as `_warm_tools` and
    `_set_up_checkpoints` already use.
11. **Left to the implementer:** the test helpers' exact names and the unit test's short-timeout constant's name
    and value (any value well under the sleep), within the shapes above.

### Files and interfaces

- `apps/api/src/rag_api/main.py`: `SUGGESTIONS_WARM_UP_S = 15.0` with its comment (decisions 1 and 4);
  `_warm_suggestions(app)` keeps its signature, its body bounded (decision 2), its docstring per decision 9.
- `tests/api/test_startup.py`: `_HungEmbedder`; the AC1 and AC2 tests; the bounds' pin.
- `tests/core/test_suggestion.py`: the AC1 unit test.
- `docs/features/02-transparency/tasks/36-admin-cookies-and-tool-warm-up/review-nits.md`: the `_warm_suggestions`
  row's status becomes "moved to F05-T19 (F05-T17); fixed (F05-T19)", in the task PR.

### Existing tests that change

`tests/api/test_startup.py`'s `SHORT_WARM_UP_S` comment: "the warm-ups' bounds in the test, against 5 s (tools)
and 15 s (suggestions) in production". Its value and every assertion stay.

### Data change

None.

### Documents updated

None: no LLD rule or value changes (see "Size"), and the HLD records nothing about warm-ups.
