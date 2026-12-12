# Plan for F02-T27: Gateway, config and agent nits

Task: [task.md](task.md) · Spec: [spec.md](../../spec.md) · PRD: [prd.md](../../prd.md)

The task closes the open review nits recorded against the model gateway, the models and limits config, the
adapters and the agent: `packages/core/src/rag_core/services/`, `adapters/`, `models_config.py`, `limits.py`,
`agent/` (nodes, graph, state, context), `config/models.yaml` and `config/limits.yaml`, plus the items the
finished cleanups handed to this task (F02-T21: F02-T14 L56; F02-T28: the agent-side tool items and the
model-facing tool text). Each item is fixed; kept, with the reason (its own condition is not met); or marked
obsolete, with the reason. An item whose fix would change behavior, or that a review left to the owner, is not
fixed: it is listed under "Sent to F02-T32" (owner's decision, 2026-12-10, applied to this task on 2026-12-12;
F02-T32's task takes the items of tasks 25 to 27 once their plans are committed). The five named items of task
18 are the only behavior changes, each with its own criterion (AC3 to AC7).

This task carries the most behavior risk of the cleanups, so the verdicts are strict: a fix that could move a
call's timing, the fallback order, a limit, a recorded call or latency, a log an operator reads, a prompt or
tool text a model reads, or the agent's answers is sent to F02-T32, even when the review called it small.

**How the inventory was made** (on `main` at `1072c44`, 2026-12-12): every table row and every bullet of the
66 `review-nits.md` files under `docs/features/` was read; an item is in scope when the file it names first (or
the path that opens a bullet) is one of the paths above, or a finished cleanup's records hand it to F02-T27.
Closed items (fixed, obsolete, dropped, done, recorded, accepted risk, deferred, or moved by task 18 to another
task) are left out. Each "fix" verdict was checked against the current code; line numbers are each item's first
line in its file on `1072c44` (they shift as statuses are added; match by text).

**Cutoff.** The plan commit. A nit recorded after it goes to a later cleanup.

## Inventory

72 items: 6 named records (5 findings), 31 fixed, 9 kept, 4 obsolete, 22 sent to F02-T32. Paths in the first
column are under `docs/features/`.

| Source `review-nits.md` | Item (line) | Verdict |
| --- | --- | --- |
| `01-grounded-answers/tasks/08-guard-decline-and-block` | `nodes._block` skips `defenses.record` when `sink.record` raises (148) | F02-T32 |
| `01-grounded-answers/tasks/18-visitor-facing-review-nits` | `search_only._searched_in` repeats `answer_language` (26) | Fix: `answer_language` moves to `services/language.py`; the agent and `run_degraded` call it |
| | `run_degraded` `languages=()` default (27) | Fix: a required keyword; the empty branch goes (its one caller, `rag_api.ask`, passes it) |
| `02-transparency/tasks/07-status` | `status.take` clears `cooldowns_changed` after `mode()`'s look (9) | Fix: the comment's claim (the item's second option); clearing earlier would move when the row is written |
| | `rag_dashboard/settings.py` blank `MODELS_FILE` (13) | Named, AC3 |
| | `gateway.mode`: `providers_down` never evaluated in search-only mode (14) | Named, AC4 |
| | `cooldowns_unreadable` logged on every failed read (15) | F02-T32 |
| | `status._run` clears the event after a failed write; the comment speaks only of a failed take (17) | Fix: the comment (the item's first option) |
| | `infra/.env.example`, `rag_core/settings.py` blank `MODELS_FILE=` (24) | Named, AC3 (same fix as 13) |
| `02-transparency/tasks/12-retrieval-scores-and-excerpt-in-the-trace` | `pgvector_store` similarity written three times, "if the SQL is touched again" (8) | Kept: this task doesn't touch the search SQL (F04-T02 L18 goes to F02-T32) |
| | `stream.excerpt` splits the whole chunk (9) | Fix: read words only until the cut is known; output equal to today's for every input (AC2) |
| | `excerpt` cuts inside a grapheme, "if the corpus ever needs it" (10) | Kept: no corpus text needs it (and the cut would change the shown excerpt) |
| `02-transparency/tasks/13-full-eval-run-with-trace-checks` | `ROUTE_STEP` only in the runner; `nodes.py` writes `"route"` (13) | Fix: step-name constants (see "Decisions", step names) |
| | Two NVIDIA key rules (22) | Named, AC5 |
| `02-transparency/tasks/14-model-eval-per-stage` | `graph.run_steps`, `nodes.answer_contract_step` probe-only entry points in core (25) | Obsolete: moved to `apps/evals` `probe.py` (`_run_steps`, `_answer_contract_step`) in `287c88b`; only `answer_prompt`, which `answer_step` uses, stays |
| | Call recording threaded through the gateway, not a decorator (26) | F02-T32 |
| | Recorded latency includes `_note_cooldowns`, the settle and the consumer's time (37) | F02-T32 |
| | `_relay`: a stream its consumer closes is not recorded (38) | F02-T32 |
| | `FailureKind`, `FAILURE_KINDS`, `Outcome` after `Why`; `Outcome` repeats `"ok"` (40) | Fix: move them under the constants; `OK` typed from `Outcome`'s literal |
| | `answer.md` language names, "when a second domain or language appears" (50) | Kept: zorzo still has one domain and two languages |
| | `test_prompts.py` and `answer.md` repeat the code-to-name map; fix is line 50's `name` (56) | Kept: line 50's condition |
| | `answer.md` superlatives rule vs a cross-lingual answer (64) | F02-T32 |
| | `for stage in STAGES for entry in …chain` repeated (104) | Fix: `ModelsConfig.entries()`; also `evals/stage.py`'s loop (rule A, see "Boundaries") |
| | `_relay` runs `valid(result.text)` though the API gateway never records (115) | Fix: called only when the gateway records calls (`valid` is pure: `_is_contract`) |
| | `EntryParams.reasoning_effort` takes any string (117) | F02-T32 |
| | The eval judge (Groq Qwen) in all three chains on one key (118) | Obsolete: the judge is OpenRouter's GLM, pinned, held by no chain (`config/evals.yaml`, F02-T44 `a944353`) |
| | `_skip`: calls skipped while cooling aren't recorded (119) | F02-T32 |
| `02-transparency/tasks/15-eval-runs-off-the-free-quota` | Paid-first and paid-last blocks around the free loop, "if a later change to the walk makes it worth" (11) | Kept: no change to the walk since (the named AC4 fix doesn't touch it) |
| | `wait_out_cooldown` reads a stale snapshot after a failed Router read (24) | F02-T32 |
| | `pinned_entry_id` returns `chain[0]` unchecked (27) | Fix: raise `ValueError` when the stage holds more than one entry (both callers pass one-entry stages) |
| | The judge and `wait_out_cooldown` read the cooldown twice (29) | Fix: `wait_out_cooldown` takes a status filter; the judge reads once (rule A, see "Boundaries") |
| | Each OpenRouter routing knob adds a field, a check and a branch (35) | Kept: `sort` is still the only knob |
| | `price` is both the estimate and `max_price`, "if the conservative estimate ever starves a budget" (36) | Kept: no budget starved |
| | "The entry sorts" checked twice (37) | Fix: `Entry.sorts` property, used by both validators |
| | A priced rerank entry may carry `sort` (39) | F02-T32 |
| | `EntryParams` docstring says "paid OpenRouter entry" (40) | Fix: the docstring says "an entry with a price" (LLD "Configuration" already does) |
| | `_params` price invariant is an `assert` (41) | Fix: an explicit `ValueError` |
| | `config/models.yaml` header and `_params` docstring repeat the LLD's reason for `sort` (42) | Fix: the header points to LLD "Configuration"; the docstring no longer states the reason |
| `02-transparency/tasks/17-gated-misses-of-the-paid-route` | `route()` returns unchecked `public_ok` and `language` (7) | Fix: `route()` takes the redactor and the detector and returns the checked result |
| | Agent and eval language rules can drift (8) | F02-T32 |
| | Cache skip reads `pii.personal_data` on the raw question (9) | F02-T32 |
| | Two personal-data scans of the same text in `route_step` (10) | Fix: one scan (`Redactor` reads the spans once for both answers) when the standalone question equals the question |
| | Claims joined by hand in `_in_another_language` and the runner (11) | Fix: `claims_text(claims)` in `services/verification.py` (rule A, see "Boundaries") |
| | `language.ranked` drops non-code readings (14) | F02-T32 |
| | `repair_step` not language-checked (15) | Named, AC7 |
| | No test cuts the language retry at its deadline (17) | Fix: the test (strengthened) |
| | A skipped or cut retry leaves no log (18) | Fix: `language_retry_skipped` at `info` (see "Decisions", logs) |
| | Language check runs on an abstained contract (19) | F02-T32 |
| | No test that the retry is recorded as `answer_language` (20) | Fix: the test, on a recording `ModelGateway` (strengthened) |
| `02-transparency/tasks/29-latency-of-the-paid-route` | `ANSWER_STEP` a fourth copy; `nodes.py` writes `"answer"` (5) | Fix: step-name constants |
| | `metrics.TOOL_STEP` a copy of `trace.TOOL_STEP` (11) | Fix: imported (with line 5) |
| | `limits` doesn't require `answer_reserve > timeout_judge` (16) | Obsolete: `Limits` refuses it since F02-T30 (`99b332d`) |
| `02-transparency/tasks/30-deadlines-after-the-answer` | Each call after the draft must pass `after_answer` by hand (5) | Fix: the item's second option, one test over every call after the draft (strengthened); a step-chosen default would change `ctx.call` |
| | `_no_answer` docstring (13) | Fix: the item's wording |
| `02-transparency/tasks/36-admin-cookies-and-tool-warm-up` | `active_corpus()` has no statement bound (10) | F02-T32 |
| `03-evals/tasks/05-nightly-run-and-live-results` | `newer_run` counts nightly rows, "before any re-activation path exists" (34) | Kept: a retired version can't be activated again, and nightly runs read the active version only |
| `04-agent-and-defenses/tasks/01-tool-registry-and-tool-step` | Tri-state `tools_ran` (14) | Fix: `route_step` sets `tools_due` (as `contact_due`); the tool step clears it; the edges read it (handed over by F02-T28) |
| | One evidence judgment on the merged set (17) | F02-T32 |
| | `merge_passages` per call vs an id-set check (21) | F02-T32 |
| | Tool calls one after another vs `gather` (23) | F02-T32 |
| | `document_chunks` reads the whole document; "documents are small" (28) | Kept: documents are still small |
| | `tool_calls_schema` builds a class per request (65) | Fix: cached by the menu's tool names and values (`functools.lru_cache`, bounded) |
| `04-agent-and-defenses/tasks/02-projects-search-and-contact-tools` | `search_corpus` with null repeats `retrieve` (11) | Named, AC6 |
| | Mirrored-pair rule in `list_projects` and the search SQL, different tie-breaks (18) | F02-T32 |
| | `retrieval.pipeline` repeats `retrieve`'s search-then-rerank (20) | Fix: one search-then-rerank helper; `retrieve` wraps each half in its stage |
| | `Menu` carries the scope only for `call` (40) | Fix: the scope binds to `ToolSession`; `ToolRegistry.menu` takes the corpus version (sent by F02-T28) |
| | `list_projects`'s description lists the statuses by hand (55) | Fix: built from `ProjectStatus`, the same text byte for byte (AC2) |
| | `tools_text`: "optional (or null)" vs the plan's wording (59) | F02-T32 |
| | `ToolSession.tool_passages()` vs `tools.tool_passages(...)`; `prompts.fitting` returns a count (70) | Fix: the module function becomes `records_as_passages`, `fitting` becomes `fitting_count` (handed over by F02-T28) |
| `04-agent-and-defenses/tasks/09-corpus-posts-on-the-blog` | `get_document`'s description says "a page about this site" (35) | F02-T32 |
| `04-agent-and-defenses/tasks/10-understanding-the-code-post` | `KIND_LABELS["site_doc"]` about the site's evals (19) | Obsolete: relabeled "other pages about this site" by F04-T13 (`1be8eed`) |
| `04-agent-and-defenses/tasks/12-dashboard-posts` | `trace._span` keeps the last call's `fallback_reason` (34) | F02-T32 |

By source file: F01-T08 1, F01-T18 2, F02-T07 6, F02-T12 3, F02-T13 2, F02-T14 13, F02-T15 11, F02-T17 11, F02-T29
3, F02-T30 2, F02-T36 1, F03-T05 1, F04-T01 6, F04-T02 7, F04-T09 1, F04-T10 1, F04-T12 1.

## Sent to F02-T32

Not fixed and not touched here; each gets `**Status (F02-T27):** sent to F02-T32: <the behavior it would
change>`.
- F01-T08 L148, `nodes._block` `try/finally`: a defense row would be stored when the `blocked` event failed.
- F02-T07 L15, rate-limit `cooldowns_unreadable`: an operator would see fewer warnings; or "accept it", an owner call.
- F02-T14 L26, a `RecordingModels` decorator, and L37, the recorded latency's end: the recorded latencies of an
  eval run (the stage results files) would change; the decorator measures the Router call alone, which is L37.
- F02-T14 L38, record a consumer-closed stream as `other`: eval call records would gain rows.
- F02-T14 L64, `answer.md` superlatives: the answer prompt's text would change, and with it the answers.
- F02-T14 L117, a `Literal` for `reasoning_effort`: a models file that loads today could stop the app, and the
  accepted values are a new config rule (LLD "Configuration").
- F02-T14 L119, record skipped calls: the eval stats would gain an outcome.
- F02-T15 L24, refresh the cooldowns in `wait_out_cooldown`: one more Router read per judge wait, and the judge
  would wait where it now fails at once.
- F02-T15 L39, refuse `sort` on a rerank entry: a new config rule against the LLD's current one.
- F02-T17 L8, one language function for the agent and the eval: the agent would read the ranked readings
  instead of `detect`, so a top reading with a malformed code no longer cancels the check, which changes when
  the retry fires.
- F02-T17 L9, the cache skip through `Redactor.personal_data`: a question hidden only after decoding would
  skip the cache.
- F02-T17 L14, rank over unfiltered readings: the eval's language match would change.
- F02-T17 L19, check only a non-abstained answer: fewer retries, different published answers.
- F02-T36 L10, a statement bound on `active_corpus()`: a slow read would fail a request sooner.
- F04-T01 L17, one evidence judgment on the merged set: the evidence rules would read tool passages, which
  have no rank score.
- F04-T01 L21, an id-set check for a new passage: a passage already retrieved would count as new.
- F04-T01 L23, the turn's tool calls at once: call order, numbering and early exits would change.
- F04-T02 L18, one mirrored-pair rule: `list_projects` and the search would share one tie-break, so another
  twin can be picked.
- F04-T02 L59, a per-tool label for null: the tool step's prompt text would change.
- F04-T09 L35, `get_document`'s description: model-facing tool text would change.
- F04-T12 L34, the first fallback reason of a step: the Fallback figure and the timeline would change.

## Criteria

AC1 and AC2 take the siblings' amended wording, and AC3 to AC7, one per named behavior change, are added
(owner's decision, 2026-12-12; the task carries the text).

### AC1

**Mark:** document

**Scenario:** Given the records commit, when the reviewer opens each source `review-nits.md` of the inventory,
then every item listed carries a status with `F02-T27`: `fixed in zorzo-api #<n>`, `kept: <reason>`,
`obsolete: <reason>` or `sent to F02-T32: <behavior>`, as the inventory says; a named item that already reads
"Fix in F02-T27 … (F02-T18)" gets ` Fixed in zorzo-api #<n>. (F02-T27)` appended. Placement as F02-T18 did: the
Status cell of a four-column table; appended to the last cell of a three-column one; a `**Status (F02-T27):**`
line under a bullet. `grep -rc "F02-T27)" docs/features --include=review-nits.md` adds up to 72, and no item
outside the inventory gets the mark.

### AC2

**Mark:** human review, backed by the full verification

**Scenario:** Given the branch, when `tools/verify.sh` runs (`apps/api/AGENTS.md`, "Full verification"), then it
passes. When the reviewer reads `git diff main -- tests/`, then every removed or changed assertion is a move
(re-added unchanged elsewhere), a call-site edit for a renamed or re-signed interface (`Menu`, `tools_due`,
`fitting_count`, `records_as_passages`, `route()`), or one of: the strengthened tests (F02-T17 L17 and L20,
F02-T30 L5), the equivalence tests below, or the changes AC3 to AC7 need ("Existing tests that change"). When
`config_version` is computed on `main` and on the branch for `config/models.yaml` and `config/models.local.yaml`,
each with `config/limits.yaml` and zorzo's prompts and intents, then the four values are equal (the record goes
in the PR's "Criteria"). The equivalence tests:
- `excerpt` (F02-T12 L9): a test compares the new function with today's, kept in the test as a reference, over
  fixed edge cases (empty, exactly `EXCERPT_CHARS`, one long word, whitespace runs, a space at the cut) and
  2,000 seeded random texts;
- `list_projects`'s description (F04-T02 L55) equals today's string, asserted literally.

**Planned test:** the full verification; `tests/core/test_retrieval.py` (where `excerpt`'s tests are),
"the bounded excerpt matches the full split"; `tests/core/test_zorzo_tools.py`, "the list_projects description
names the four statuses".

### AC3

**Mark:** unit test

**Scenario:** Given `MODELS_FILE` set to an empty or blank string, when an app's settings load
(`ModelsFileSettings`), then `models_path` is `config/models.yaml`, or `config/models.local.yaml` with
`APP_ENV=local`; a set path still wins.

**Planned test:** unit, `tests/api/test_settings.py`, "a blank MODELS_FILE is the APP_ENV default" (both
environments).

### AC4

**Mark:** unit test

**Scenario:** Given the day `degraded` (budget spent) and `providers_down` open, when the free `answer` entries'
cooldowns have ended and `mode()` runs, then the alert is cleared and `mode()` still returns
`budget_exhausted`; given every free `answer` entry cooling in that mode, it is raised.

**Planned test:** unit, `tests/core/test_gateway.py`, "search-only mode closes providers_down when an entry is
back".

### AC5

**Mark:** unit test

**Scenario:** Given providers keyed `NVIDIA_API_KEY`, `BUILD_NVIDIA_KEY`, `NGC_API_KEY` and `ngc_key`, or with a
host naming NVIDIA, when `is_nvidia` is read, then it is true; given Groq's, Google's and OpenRouter's, false;
the production-file test asserts through `is_nvidia` only.

**Planned test:** unit, `tests/core/test_models_config.py`, "any key naming NVIDIA or NGC is NVIDIA's", and the
existing "the production file has no NVIDIA provider" without its own key check.

### AC6

**Mark:** HTTP test

**Scenario:** Given a tool intent whose retrieval found hits, when the tool step calls `search_corpus` with null,
then the call ends `ok` with those hits, in their order, the store gets one search (the retrieval's) and the
embedder no second call; with a kind, the tool still searches.

**Planned test:** HTTP, `tests/api/test_tools.py`, "search_corpus with no kind returns the retrieval's hits
without searching again" (it replaces the expectation of "search_corpus with no kind searches what the intent
reads").

### AC7

**Mark:** HTTP test, plus unit test

**Scenario:** Given a first answer that fails verification and a repair whose claims read in the domain's other
language, when the run goes on, then the repair is asked once more with the repair's messages and the line
naming the answer language, and the second repair is the one verified, unless it doesn't come in time,
abstains or has no claim, when the first repair is. The retry's deadline is `after_answer` and its call record
is `answer_language` within the `repair` stage.

**Planned test:** HTTP, `tests/api/test_answer.py`, "a repair in another domain language is asked again once";
unit, `tests/core/test_answer_deadlines.py`, the post-draft deadline test (F02-T30 L5) covering the repair's
retry.

## Contract

The contract does not change: no route, SSE event or table is created, changed or removed. AC6 returns hits in
the `tool` event's existing shape.

## Contract verification

Nothing to verify: the contract does not change.

## Decisions

- **Scope rule.** An item is this task's when the file it names first (the "File" cell, or the path that opens
  a bullet) is under the task's paths, or a finished cleanup's records hand it over (F02-T21's plan: F02-T14
  L56; F02-T28's records: F04-T01 L14, F04-T02 L18, L40, L55, L70, F04-T09 L35, F04-T10 L19, F02-T14 L25). A
  two-area row belongs whole to the task whose file holds the main fix, which may edit the small part in the
  sibling's file (rule A, owner's decision, 2026-12-10); comment-only items and renames stay with the area.
- **Verdict rules.** Fixed: the code changes and nothing observable does. Kept: the item states a condition
  ("if", "when", "before") that hasn't happened. Obsolete: the symbol is gone or already reads as asked, with
  the commit. Sent to F02-T32: the fix changes timing, fallback order, a limit, a recorded call or latency, a
  config rule, model-facing text, a stored row or an answer. When an item offers options, the one that changes
  nothing is chosen (F02-T07 L9 and L17, F02-T15 L40, F02-T30 L5); when every option changes behavior, it goes
  to F02-T32. A fix that turns out to change behavior during the work is not made: `sent to F02-T32` and a line
  in the PR's "Notes".
- **Step names (F02-T13 L13, F02-T29 L5 and L11; one change, three records).** `ROUTE_STEP`, `TOOLS_STEP` and
  `ANSWER_STEP` join `TOOL_STEP` in `services/trace.py`, typed `StageName`; `nodes.py` uses them in its
  `stage(...)` and `ctx.call(...)` names, and `evals/metrics.py` and `evals/runner.py` import them instead of
  their copies (rule A; the import lines are the only edits there).
- **New log line (F02-T17 L18).** `language_retry_skipped` at `info`, with no text, when the retry returns
  nothing: it changes no answer, timing or limit, as F02-T28 fixed F04-T01 L70's `info` line.
- **Named items.**
  - AC3: `ModelsFileSettings` runs `blank_is_unset` on `models_file` (`mode="before"`), so every app that reads
    the models file (API, evals, ingest) gets it; the dashboard already does.
  - AC4: in `ModelGateway.mode`, the `providers_down` raise/clear block moves above the `degraded` early
    return; `mode()`'s return values don't change.
  - AC5: `is_nvidia` is `"nvidia" in base_url.lower()` or `NVIDIA`/`NGC` in `key_env.upper()`; the
    production-file test drops its own `startswith("NVIDIA")` line. The factory refuses an unknown key variable
    in any environment, so at runtime only `NVIDIA_API_KEY` reaches the rule today.
  - AC6: `ToolScope` gains `retrieved: tuple[SearchHit, ...] | None` (`compare=False`; None: nothing to reuse),
    which `nodes._scope` fills from `ctx.found` in the tool step (the contact step's scope leaves it None).
    `SearchCorpus.run` returns `ToolResult(scope.retrieved)` for a null argument when it is set. The tool step
    runs once, on the first retrieval, whose query is the standalone question, whose kinds are the intent's and
    whose language is the answer's: the same search null asked for. In production the rerank chain is empty, so
    those hits were ranked by the local levels, as the tool's pipeline ranks.
  - AC7: `repair_step` runs `_in_another_language` on the repaired contract and, when it reads another domain
    language, `_asked_in_language` with the repair's messages; the helper takes the step name so the retry's
    span is the `repair` stage's, with call name `answer_language` and deadline `after_answer`. `ANSWER_RESERVE`
    and `VERIFY_RESERVE` don't change: the retry runs only inside the time `after_answer` already leaves.
- **Validation tightenings go to F02-T32** (F02-T14 L117, F02-T15 L39): each adds a config rule the LLD doesn't
  hold. `pinned_entry_id`'s check (F02-T15 L27) is a fix: it guards a call contract both callers already keep,
  and no models file can trip it.
- **`config/models.yaml` comment (F02-T15 L42).** A comment edit keeps `model_config_version` (AC2) but changes
  the file's SHA-256 (`models_sha256`); the API and the dashboard read the same file after the deploy, so the
  chain still shows.
- **No library.** The task builds no infrastructure; the gateway already sits on LiteLLM's Router (F01-T13).
  The schema cache is the standard library's `functools.lru_cache`.
- **Review loop.** The diff touches configuration, logs and settings, so the loop of `AGENTS.md`, "Git
  conventions", includes the security review; nits it finds go to this task's `review-nits.md`.
- **Criteria.** AC1 and AC2 take the wording the owner gave the sibling cleanups on 2026-12-10 (kept; tests a
  named item needs), plus "sent to F02-T32" in AC1, and AC3 to AC7 are added, one per named behavior change
  (owner's decision, 2026-12-12).
- **Boundary with F02-T25** (owner's decision, 2026-12-12). This task owns F02-T13 L13, F02-T29 L5 and L11 (the
  step-name constants live in `services/trace.py`; F02-T25 drops them), F02-T15 L29 (`wait_out_cooldown`'s
  filter), F02-T17 L11 (`claims_text` in `services/verification.py`) and F02-T14 L104 (`ModelsConfig.entries()`),
  editing only import lines and one loop in `evals/metrics.py`, `runner.py`, `judge.py` and `stage.py`; and it
  sends F02-T17 L8 to F02-T32. F02-T25 marks none of these seven. Left to F02-T25 (its file holds the main fix):
  F02-T14 L28 (`atomic_write`, with `adapters/local_publisher.py`), F02-T15 L26 and F03-T04 L15 (judge tokens
  from the gateway's call records, which exist already), F04-T06 L20 (the sink's stage stack; if its fix picks
  `stage` recording an end in a `finally`, that changes the stream contract and is F02-T32's) and F04-T06 L23
  (marking `reached` from the gateway walk would add a gateway hook). F02-T26 shares no file: the new
  `wait_out_cooldown` filter is a keyword with a default, so `apps/evals/probe.py` doesn't change.
- **Implementation order: F02-T25, F02-T26, then F02-T27** (owner's decision, 2026-12-12). This task's branch
  starts from `main` after both have merged, so its edits in `evals/` land on their code and nothing rebases
  across the three.
- **LLD wording.** The four rule changes in `docs/lld.md` (see "Documents updated") are approved as written
  (owner's decision, 2026-12-12).
- **Risk tier: medium** (owner's decision, 2026-12-12): code and `config/models.yaml`; AC3 changes how core reads
  `MODELS_FILE`, with no variable, secret, env file or compose line changed. The PR merges on the owner's OK for
  this task.

## Outside this task

Recorded after F02-T28's plan in files no open cleanup covers, and not handed to this task; listed so they
aren't lost: F02-T28 rn L9 (`domain_zorzo/tools/documents.py`), L10 and L12 (`rag_core/tools.py`
`menu`/`warm` and the read lock; this task's F04-T02 L40 changes `menu`'s signature, not its reads), L11 and
F02-T36 rn L11 (`rag_api/main.py` warm-ups), L23 (`infra/systemd`); F02-T40 rn L5 and L8 (docs and
`pyproject.toml`); F02-T21 rn L7, L9 and L10 (tests).

## Commits

zorzo-api, branch `bugfix/f02-t27-gateway-config-agent-nits`; each code commit passes `uv run pytest tests/core
tests/api -q` on the files it touches:
1. `refactor: tidy the models config and its adapter`: F02-T14 L104; F02-T15 L27, L37, L40, L41, L42.
2. `refactor: tidy the gateway and the status reporter`: F02-T14 L40, L115; F02-T15 L29; F02-T07 L9, L17.
3. `refactor: share the step names and the claims' text`: F02-T13 L13; F02-T29 L5, L11; F02-T17 L11.
4. `refactor: tidy the agent and the search-only path`: F01-T18 L26, L27; F02-T17 L7, L10, L18; F02-T30 L13;
   F04-T01 L14.
5. `refactor: tidy the tool step, the tools and retrieval`: F02-T12 L9; F04-T01 L65; F04-T02 L20, L40, L55, L70.
6. `test: cover the calls after the draft`: F02-T17 L17, L20; F02-T30 L5.
7. `fix: a blank MODELS_FILE is unset and one NVIDIA key rule` (AC3, AC5).
8. `fix: search-only mode evaluates providers_down` (AC4).
9. `fix: search_corpus with no kind returns the retrieval's hits` (AC6).
10. `fix: language-check the repaired answer` (AC7).
11. `docs: record the F02-T27 nit statuses`: every inventory item's status, the task's checkboxes and Status
    "done", once the PR has its number.

## Files and interfaces

- `packages/core/src/rag_core/models_config.py`: `ModelsConfig.entries() -> Iterator[tuple[StageName, Entry]]`
  (stage, then chain order); `Entry.sorts: bool`; `Provider.is_nvidia` (AC5); `pinned_entry_id` raises
  `ValueError`; `EntryParams` docstring.
- `packages/core/src/rag_core/settings.py`: `ModelsFileSettings._blank_models_file_is_unset` (AC3).
- `packages/core/src/rag_core/adapters/litellm_models.py`: `entries()` in both loops; `_params` raises
  `ValueError` for a sort without a price.
- `packages/core/src/rag_core/adapters/factory.py`: `entries()` in `provider_keys`.
- `packages/core/src/rag_core/services/gateway.py`: constants moved; `cooldowns()` over `entries()`;
  `_relay` calls `valid` only when recording; `mode()` (AC4); `wait_out_cooldown(gateway, entry, max_wait_s, *,
  status: str | None = None)`.
- `packages/core/src/rag_core/services/status.py`: two comments.
- `packages/core/src/rag_core/services/trace.py`: `ROUTE_STEP`, `TOOLS_STEP`, `ANSWER_STEP` (`StageName`).
- `packages/core/src/rag_core/services/verification.py`: `claims_text(claims) -> str`.
- `packages/core/src/rag_core/services/language.py`: `answer_language(language, languages) -> str` (moved from
  `agent/context.py`).
- `packages/core/src/rag_core/services/search_only.py`: `run_degraded(..., languages: Sequence[str])` required.
- `packages/core/src/rag_core/services/route.py`: `route(...)` takes the redactor, the detector, the domain's
  languages and `LANGUAGE_DETECT_MIN`, and returns the checked `RouteResult` with the redacted standalone
  question (one scan when it equals the question).
- `packages/core/src/rag_core/services/redact.py`: `Redactor.scan(value) -> Scanned(text, personal_data)`, one
  canonical-spans pass for both.
- `packages/core/src/rag_core/services/stream.py`: `excerpt` bounded.
- `packages/core/src/rag_core/services/retrieval.py`: one search-then-rerank helper.
- `packages/core/src/rag_core/services/tool_loop.py`: cached `tool_calls_schema`.
- `packages/core/src/rag_core/services/prompts.py`: `fitting` → `fitting_count`.
- `packages/core/src/rag_core/tools.py`: `ToolRegistry.menu(names, corpus_version, deadline_at)`; `Menu` without
  `scope`; `ToolSession.bind(scope)` (a call before it raises); `ToolScope.retrieved` (AC6);
  `tool_passages` → `records_as_passages`.
- `packages/core/src/rag_core/agent/nodes.py`, `graph.py`, `state.py`, `context.py`: step-name constants,
  `tools_due`, the checked `route()`, the session bound in `route_step`, `_asked_in_language(..., step)`,
  `repair_step` (AC7), the log line, the docstring.
- `packages/core/src/rag_core/evals/metrics.py`, `runner.py`, `judge.py`, `stage.py`: import lines, `claims_text`,
  the status filter and the `entries()` loop only (rule A).
- `domains/zorzo/src/domain_zorzo/tools/search_corpus.py` (AC6), `list_projects.py` (description,
  `fitting_count`).
- `config/models.yaml`: header comment only.
- `docs/lld.md` (plan commit); the source `review-nits.md` files (records commit).

## Existing tests that change

- `tests/api/test_tools.py` "search_corpus with no kind searches what the intent reads": one search, not two
  (AC6).
- `tests/core/test_models_config.py` "the production file has no NVIDIA provider": its own key check goes; the
  rule is `is_nvidia` (AC5).
- Call sites of `ToolRegistry.menu` and `Menu(...)` (`tests/core/test_tools.py`, `tests/evals/test_runner.py`,
  `tests/evals/test_faults.py`), of `fitting`, `tool_passages`, `route()` and `answer_language`: signatures
  only, no expected value.
- New: the AC3 to AC7 cases, the strengthened tests of F02-T17 L17 and L20 and F02-T30 L5, and the two
  equivalence tests of AC2.

## Data change

None.

## Documents updated

- `docs/lld.md`, "3. Cross-cutting implementation concepts", "Configuration", production chains: the NVIDIA
  rule reads a key variable whose name holds `NVIDIA` or `NGC`, and the test applies the same rule (AC5).
- `docs/lld.md`, "6.4 Answer contract and verification", "Language check": a repair's answer gets the same check
  and single retry (AC7).
- `docs/lld.md`, "6.5 Tools", `search_corpus`: null returns the hits `retrieve` ranked, without searching again
  (AC6).
- `docs/lld.md`, "9. Values and configuration", `MODELS_FILE`: the default holds when the variable is set blank
  (AC3).
- `docs/lld.md` header date.
