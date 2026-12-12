# Plan for F02-T26: Evals app nits

Task: [task.md](task.md) · Spec: [spec.md](../../spec.md) · PRD: [prd.md](../../prd.md)

The owner added this cleanup after the breakdown (2026-12-08), so the spec has no section for it. The scope comes
from the task's area list, task 18's triage, and the owner's rules of 2026-12-10 for the cleanup plans, which
task 19 to task 24 and task 28 applied. The task closes the review nits recorded against the evals app
(`apps/evals/`), `config/evals.yaml` and the eval set. It also delivers task
18's named item, the writable check on `--results`. Nothing a visitor sees changes. No eval run's result
changes either: every item that would change one goes to F02-T32.

## Inventory

Counted on `main` at `1072c44` (2026-12-12), over every `review-nits.md` under `docs/features/`, rows and bullets
alike, including the files written after the 2026-12-08 count. The plan commit is the cutoff: nits recorded
after it go to a later cleanup.

An item is in scope when all of these hold:
- its own file (the table's "File" cell, or the path a bullet opens with) is one of these:
  - under `apps/evals/`;
  - `config/evals.yaml`;
  - the eval set (`domains/zorzo/src/domain_zorzo/evals/`).
- it is not marked fixed, done, obsolete, dropped, closed, kept, recorded, accepted risk or sent;
- task 18 didn't move it out.

An item that names files of two cleanups belongs to the task whose file holds the main fix. That task closes the
whole row and may edit the small part in the sibling's file (rule A). Rows are never split. Comment-only items in
these files stay here (rule B).

**In scope: 29 items** in 7 files:
- **13 fix**, task 18's named item included;
- **3 kept**;
- **5 obsolete**;
- **8 sent to F02-T32**.

The eval set and `config/evals.yaml` have no open item to fix: their rows are already closed by task 19 or task
32, or are obsolete. So no corpus or eval-set text changes, and the eval set version stays the same.

Items are named `<source task> L<n>`, where `n` is the item's first line in its `review-nits.md` at `1072c44`.
Line numbers shift as status lines are added. The implementation finds each item by its line and its text.

Verdict key:
- **fix:** as described; no change to what any command decides, stores or exits with, unless the line says
  otherwise;
- **kept:** no code change, closed as kept with the reason (the item's own condition is not met; AC1);
- **obsolete:** the code or case the item names no longer exists, or the item's chosen fix is already in
  place;
- **F02-T32:** not fixed, and listed under "Sent to F02-T32" below.

### `02-transparency/tasks/14-model-eval-per-stage` (16)

| ID | File, symbol | Verdict |
| --- | --- | --- |
| F02-T14 L27 | `probe.py` gate in stage mode | F02-T32 |
| F02-T14 L36 | `probe.py` `_main` swallows `ConfigError` | fix: `except ConfigError: raise` before the generic handler, as `__main__._main` does; `finish` prints `rag-evals probe: refusing to run: <reason>`. The exit code stays 1. Closes F03-T05 L79 too |
| F02-T14 L39 | `probe.py` `_line` lacks `answered=` | F02-T32 |
| F02-T14 L41 | `__main__.py` `_stage_run` budget check before the probe verdict | F02-T32 |
| F02-T14 L44 | `probe.py` source check covers whole datasets; the test name says "a probe case" | fix, by the item's second option: rename `test_a_source_a_probe_case_expects_missing_from_the_version_refuses_the_probe_before_any_model_call` (`tests/evals/test_probe.py`) to say a probe dataset's source. Filtering to `PROBE_CASES` would change what the probe refuses |
| F02-T14 L70 | `probe.py` `ask_all` re-forces a kind that failed in the cases | kept: the item records the decision ("Kept: the rule needs a valid answer per kind and language") |
| F02-T14 L76 | `probe.py` `probe_problems` re-asks dilute the share | kept: the item keeps it per LLD section 3 "Configuration" ("Every failed try counts toward the share"); its condition, "if the share should count first tries only", is not met |
| F02-T14 L79 | `probe.py` `_cooled_down` rebuilds the entry id | obsolete: `_cooled_down` is gone. F02-T15 moved the wait to `rag_core.services.gateway.wait_out_cooldown`, which matches each cooldown's own `entry` id |
| F02-T14 L86 | `probe.py` `ask_all` ends the tries silently on a long cooldown | fix: a `probe_tries_ended` warning names the entry, the language, the calls left unasked, the cooldown's end (read from `gateway.cooldowns()`) and `PROBE_COOLDOWN_WAIT_MAX_S`. The calls, the verdict and the exit code stay the same |
| F02-T14 L105 | `probe.py` `ask_all`: sources re-checked per case, one-case sets rebuilt per pass, `_valid` recomputed per call | fix: the caller checks the sources once and passes their languages down (`run_eval(..., langs=...)`); the one-case eval sets are built once, before the passes; the valid set is computed once per language and try |
| F02-T14 L106 | `__main__.py` `_stage_run` checks the stage's datasets twice | fix: `_stage_run` checks `checked_datasets(stage)` once and passes the languages to the probe and to `run_eval` (the same seam as L105) |
| F02-T14 L114 | `__main__.py` `_stage_run`: `--results` touched last (**task 18's named item**) | fix (approved behavior change): the stage-candidate run checks `--results` before `open_run` (decision "Results path"); an unwritable path refuses to start, naming the path |
| F02-T14 L118 | `config/models.yaml` / `config/evals.yaml`: the eval judge is in all three chains | obsolete: since F02-T15 and F02-T44 the eval judge is OpenRouter's GLM 5.3 Flash, a paid model no chain of `config/models.yaml` holds (`config/evals.yaml` header) |
| F02-T14 L120 | `__main__.py` stage runs pass every layer | F02-T32 |
| F02-T14 L121 | `probe.py` `PROBE_CASES` hard-codes zorzo's ids | F02-T32 |
| F02-T14 L122 | `wiring.py` `open_run` adds the gateways to `gateways` late | fix: append each gateway right after it is built, so a failed judge-gateway build still closes the agent's |

### `02-transparency/tasks/15-eval-runs-off-the-free-quota` (7)

| ID | File, symbol | Verdict |
| --- | --- | --- |
| F02-T15 L9 | `agreement.py` `_value`, `_shares`, `_percent` | fix: `Share.rounded(decimals)` and `Share.percent()` in `rag_core/evals/agreement.py` (rule A); the command keeps `VALUE_DECIMALS` and calls them. The output is unchanged |
| F02-T15 L10 | `agreement.py` imports `SPENT_DECIMALS` from the runner | fix: `SPENT_DECIMALS` moves from `rag_core/evals/runner.py` (where nothing uses it) to `rag_evals/wiring.py`, next to a `spent_usd(budget)` helper that the eval command and the agreement check both call |
| F02-T15 L12 | `agreement.py` `.1%` vs `.0%` in the failure line | F02-T32 |
| F02-T15 L14 | `wiring.py` `check_judge_budget` refuses a partial run with no judged call | obsolete: LLD 6.12 "Spend" already states the broader rule, as the item's second option asks: any run whose eval judge is paid refuses to start at a budget of 0 |
| F02-T15 L15 | `wiring.py` `check_judge_budget` refuses only a cap of exactly 0 | obsolete: LLD 6.12 "Spend" already says only a budget of 0 is refused (the item's second option) |
| F02-T15 L22 | `apps/evals/src/rag_evals/runner.py` judgments awaited one after another | F02-T32. The path never existed: the code is `rag_core/evals/runner.py` `_run_case` |
| F02-T15 L23 | `wiring.py` `start` reads `config.models.stage(stage).chain[0]` | fix: `pinned_entry(config, stage) -> Entry` next to `pinned_entry_id` in `rag_core/models_config.py` (rule A). `pinned_entry_id` becomes `entry_id(stage, pinned_entry(...))`, and `wiring.start` calls `pinned_entry` |

### `02-transparency/tasks/13-full-eval-run-with-trace-checks` (1)

| ID | File, symbol | Verdict |
| --- | --- | --- |
| F02-T13 L12 | `tests/evals/test_warm_up.py` `test_the_command_passes_its_pause_to_the_run` (13 stubs; the owner assigned it here, F02-T22's plan) | fix: a seam in `__main__`, `_run_options(args, config) -> RunOptions`, which builds `run_eval`'s keyword arguments (`datasets`, `layers`, `pause_s`, `subset`, `run_kind`). The test calls it with the parsed `--pause` and keeps its assertion `pause_s == PAUSE_S` |

### `02-transparency/tasks/17-gated-misses-of-the-paid-route` (1)

| ID | File, symbol | Verdict |
| --- | --- | --- |
| F02-T17 L21 | `probe.py` `probe_problems` counts an `answer_language` cut | F02-T32 |

### `02-transparency/tasks/30-deadlines-after-the-answer` (1)

| ID | File, symbol | Verdict |
| --- | --- | --- |
| F02-T30 L9 | `probe.py` contract fallback asked with the request's deadline | kept, by the item's first option ("Leave"): the probe measures the fallback alone, not a live run, and passing `after_answer` would change what it measures |

### `03-evals/tasks/05-nightly-run-and-live-results` (2)

| ID | File, symbol | Verdict |
| --- | --- | --- |
| F03-T05 L31 | `__main__.py` an alert-path exception skips the report and the summary | fix, by the item's first option: `_emit` runs after `save` and before `_nightly_alert`. The exit code, what is stored and the alert stay the same; a failure in the alert path no longer loses the report. Wrapping the alert in its own `try` (the second option) would turn that exit 1 into 0 |
| F03-T05 L79 | `probe.py` `_main` `ConfigError` | fix: with F02-T14 L36 |

### `04-agent-and-defenses/tasks/06-faults-eval` (1)

| ID | File, symbol | Verdict |
| --- | --- | --- |
| F04-T06 L12 | `__main__.py` one `FaultSwitch` shared by hand | obsolete: the wiring moved out of `__main__`. `wiring.py` `open_run` now builds the switch with the gateways and the wiring, and returns them together (`Run.wiring.faults`), which is the factory the item asks for |

### Sent to F02-T32

Each line gives the source, and the behavior or result the fix would change. Each item is marked
`**Status (F02-T26):** sent to F02-T32: <the behavior>` in its `review-nits.md`. It joins F02-T32's second round
("Items from tasks 25 to 27 join when those plans are committed").

- **F02-T14 L27** (`probe.py`, gate in stage mode): the probe would stop at the first failed call, and the stage
  run would skip the probe's cases. That changes the calls made, the results file's `probe` and `calls`, and the
  stage's metrics. **Changes an eval run's result.**
- **F02-T14 L39** (`probe.py` `_line`): each probe line would gain `answered=yes/no`. That changes the line
  format `apps/evals/AGENTS.md` documents ("Commands"), a high-tier edit.
- **F02-T14 L41** (`__main__.py` `_stage_run`): a probe the budget stopped would write a results file when the
  candidate's own calls failed. Today it writes none and prints the stopped summary.
- **F02-T14 L120** (`__main__.py`): a stage-candidate run would run only the stage's layers. That changes the
  judge calls, the spend, and the report and summary lines. **Changes an eval run's output.**
- **F02-T14 L121** (`probe.py` `PROBE_CASES`): marking the probe cases in the domain's datasets changes the eval
  set version (LLD 6.12), so the next activation needs a new pre-release run. **Changes the eval set.**
- **F02-T15 L12** (`agreement.py`): the failure line would print the minimum with one decimal (`< 90.0%`).
  `tests/evals/test_agreement.py` pins `"agreement: FAILED (73.3% < 90%)"`, so the fix changes a test's expected
  value.
- **F02-T15 L22** (`rag_core/evals/runner.py`, recorded as `apps/evals/.../runner.py`): a case's judgments
  would run concurrently. That changes the order of the judge calls, the cooldown waits and the budget
  reservations within a run. **Can change an eval run's result.**
- **F02-T17 L21** (`probe.py` `probe_problems`): an `answer_language` cut would leave the failure share. That
  changes the probe's verdict, and the LLD rule "Every failed try counts toward the share" (section 3
  "Configuration").

### Not in scope

- Rows whose file is F02-T25's (`rag_core/evals/` runner, metrics, judge, stage) or F02-T27's (gateway,
  `models_config.py`, the agent), even when they mention the probe or the evals app:
  - F02-T13 L9 (`runner.py` `--pause`) and L13;
  - F02-T14 L25 (`agent/graph.py` `run_steps`, F02-T27's; for its planner: the probe now runs its own `_run_steps`
    and `_answer_contract_step` in `probe.py`, so the core no longer holds probe-only entry points);
  - F02-T14 L26, L28, L35, L37, L38, L40, L43, L45, L104, L115, L117, L119;
  - F02-T15 L11, L24 to L27, L29, L31, L35 to L37, L39 to L42;
  - F04-T06 L13, L20 to L22; F02-T17 L7 to L12, L14, L17 to L20, L24, L25, L27 to L30.
- Rows on `rag_core/evals/trace_checks.py` and `faults.py`, which F02-T25 takes (owner's decision, 2026-12-12:
  F02-T25 owns that folder): F02-T04 L9 and L10, F04-T01 L34, F04-T06 L14, L23 and L27. None of this task's
  fixes depends on them: F04-T06 L12 (obsolete here) needs no change to `faults.py`. If F02-T25's F04-T06 L14
  drops `FaultSwitch.router()` and `tool()`, it also edits their callers in `wiring.py`, and this task rebases
  onto it (the order below).
- Closed already, so not counted:
  - every eval-set row: F02-T05 L19 (closed); F02-T17 L13 (kept by F02-T19); F04-T11 L26 (obsolete by F02-T19);
  - the `config/evals.yaml` rows other than L118: F02-T15 L38 (accepted risk, F02-T18); F04-T13 L11 (accepted
    risk, F02-T32);
  - F02-T15 L7 (dropped, F02-T18); F02-T13 L21 (recorded);
  - the F01-T11 evals-app bullets (fixed or dropped in the F01 cleanup);
  - the `apps/evals/AGENTS.md` rows (F02-T19, F02-T18, or fixed in their task).
- Test-only nits recorded after F02-T22's plan (`tests/evals/`, F02-T20 L13, F02-T22's own file): tests are
  another cleanup's area, and none is a row of this task's files.

## Criteria

### AC1

**Mark:** document

**Scenario:** Given the inventory above, when the reviewer opens each source `review-nits.md`, then every
in-scope item has a status with `F02-T26`. The status is one of:
- fixed;
- kept, with the reason the plan gives;
- obsolete, with its reason;
- sent to F02-T32, with the behavior.

The count matches: `grep -rc "(F02-T26)" docs/features --include=review-nits.md` sums to 29. The per-file counts
are 16, 7, 1, 1, 1, 2 and 1, as in the inventory headings. The status goes where the file keeps it:
- in a table with a Status column, the cell becomes `fixed (F02-T26)`, `kept (F02-T26): <reason>`,
  `obsolete (F02-T26): <reason>` or `sent to F02-T32 (F02-T26): <the behavior>`;
- in a table without one, ` **Status (F02-T26):** fixed.` (or `kept: <reason>.`, `obsolete: <reason>.`,
  `sent to F02-T32: <the behavior>.`) is appended to the row's last cell;
- under a bullet, an indented line `**Status (F02-T26):** …` goes below it, as task 18 did;
- F02-T14 L114 keeps task 18's text and adds ` **Status (F02-T26):** fixed.`

The implementation checks each item against the code again. One whose symbol or case is gone by then is marked
obsolete with that reason.

### AC2

**Mark:** human review, backed by the full verification

**Scenario:** Given the task's branch, when the reviewer runs the full verification, then it passes. The command
is in `apps/api/AGENTS.md`, "Full verification": `uv run ruff check . && uv run ruff format --check . && uv run
mypy . && uv run pytest -q && uv run pytest -m network -q`. When the reviewer reads `git diff main...HEAD`, then:
- only these files changed: `apps/evals/src/rag_evals/`; the rule A parts in `rag_core/evals/agreement.py` and
  `runner.py` and in `rag_core/models_config.py`; `docs/lld.md` (the plan's sentence);
  `tests/evals/`; the `review-nits.md` files; this task's folder;
- no existing test's expected value changed. The tests that change are refactors with the same assertions:
  - F02-T13 L12's pause test, now on the seam;
  - F02-T14 L44's renamed test.
- the one behavior change is task 18's named item (F02-T14 L114), which the task approves. A new integration test
  proves it: `tests/evals/test_stage_candidate.py`, "an unwritable results path refuses the run before the
  database or any model call". The test passes `--results` under a path whose parent is a regular file, so the
  check fails even when run as root. It also passes a corpus version that doesn't exist, so a refusal naming the
  results path, not the version, proves the check runs before `open_run`. It asserts exit 1, the path in the
  output and `fake.requests == []`.
- the remaining fixes change only output or code shape, never what a command decides, stores or exits with:
  - F02-T14 L36 and F03-T05 L79: a `ConfigError` is printed as a refusal instead of logged as `probe_failed`;
  - F02-T14 L86: one more warning line;
  - F03-T05 L31: the report and summary print before the alert step's log lines.

## Contract

The contract does not change: no route, SSE event or table is created, changed or removed. The command-line
options of `rag_evals` and `rag_evals.probe` keep their names and exit codes.

## Contract verification

Nothing to verify: the contract does not change.

## Decisions

- **Trace checks and faults are F02-T25's (owner, 2026-12-12).** `rag_core/evals/trace_checks.py` and
  `faults.py` sit in F02-T25's folder, and F02-T25 owns that folder. Every row on them goes there, including
  F04-T01 L34, which F02-T21's plan had given to this task. `task.md` says so.
- **Overlap with the sibling cleanups, and the order (owner, 2026-12-12).** The tasks are implemented in this
  order: F02-T25, then F02-T26, then F02-T27. So this task starts on F02-T25's merged code and rebases onto it, and
  F02-T27 rebases onto this one. The implementation checks each item again on that code. The rule A edits in
  sibling files close rows this task owns:
  - F02-T25's files:
    - `runner.py`: the `langs` keyword on `run_eval` (F02-T14 L105, L106), and `SPENT_DECIMALS` moving out
      (F02-T15 L10);
    - `agreement.py`: `Share.rounded` and `Share.percent` (F02-T15 L9).
  - F02-T27's file: `models_config.py`, `pinned_entry` (F02-T15 L23). F02-T27's F02-T15 L27 ("raise when the
    chain has more than one entry") lands on the same function and can go in `pinned_entry`.
- **Sent items go to F02-T32 (owner, 2026-12-12).** `task.md` now says so. F02-T32's task takes tasks 25 to 27's
  items once their plans are committed.
- **Behavior rule.** This plan applies the rule task 28's plan uses. A fix is not a cleanup when it changes any
  of these:
  - what a command decides, refuses, stores or exits with;
  - the calls a run makes, or an eval run's result;
  - the eval set version;
  - text a test pins;
  - a format `AGENTS.md` documents.

  A new log line, or a refusal printed rather than logged with the same exit code, is a cleanup. A fix the
  implementation finds crosses the line is not made: it moves to "Sent to F02-T32" with the reason, and the PR's
  Notes name it.
- **Results path (task 18's named item).**
  - `__main__.main()` checks `--results` after `start` and before `finish`, so before the database, the embedder
    and any model call.
  - The check does what `write_results` will need: it creates the parent folder (as `write_results` would), then
    creates and deletes a temporary file in it with `tempfile.mkstemp`.
  - It refuses an existing directory at the path, since `os.replace` can't overwrite one.
  - An `OSError` refuses through `refuse(PROG, "start", ...)` with the message `results file <path>: <reason>`.
    It exits 1, which `apps/evals/AGENTS.md` already covers ("anything else failed"), so `AGENTS.md` doesn't
    change.
  - The helper lives in `__main__.py`, not next to `write_results` in `stage.py`, which is F02-T25's file.
- **One sources check per command.**
  - `run_eval` gains `langs: Mapping[str, str] | None = None`: the expected sources' languages, when its caller
    already ran `check_sources` over these datasets or more. With None, it checks them itself, as today.
  - `probe_candidate` no longer checks; each command checks once:
    - the probe's `_main`, over `PROBE_DATASETS`;
    - `_stage_run`, over `checked_datasets(stage)`.
    The command passes the languages down to `run_probe` and `run_eval`.
  - The refusals, their order (before any model call) and their messages stay the same. The tests that cover
    them (`test_probe.py`, `test_stage_candidate.py`) keep their assertions.
- **No paid call.** Every test runs on the fakes. Nothing here calls a provider.
- **Library before own code.** The task builds no infrastructure. The writable check uses the standard library
  (`tempfile`), the same calls `write_results` makes.
- **Commits.** All work goes on one branch, `bugfix/f02-t26-evals-app-nits`, with one PR. It is medium tier:
  code, tests and LLD text. Each commit fixes its items and writes their status in the source `review-nits.md`
  files, so a commit's record and its code agree.
  - After each commit, run `uv run ruff check . && uv run ruff format --check . && uv run pytest tests/evals -q`.
  - Commit 2 also runs `uv run pytest tests/core -q`, since it touches `models_config.py`.

  The commits, in order:
  1. `refactor(evals): share the spend rounding and the agreement formatters`: F02-T15 L9, L10.
  2. `refactor(evals): one lookup of a stage's pinned entry`: F02-T15 L23.
  3. `fix(evals): close every built gateway, and print the nightly report before its alert`: F02-T14 L122,
     F03-T05 L31.
  4. `fix(evals): the probe refuses a config error as the eval command does`: F02-T14 L36, F03-T05 L79.
  5. `refactor(evals): check the expected sources once per command`: F02-T14 L44, L105, L106.
  6. `fix(evals): say why the probe's forced tries ended`: F02-T14 L86.
  7. `fix(evals): refuse an unwritable results path before the run`: F02-T14 L114, with its new test.
  8. `refactor(evals): a seam for the eval run's arguments`: F02-T13 L12.
  9. `docs: close F02-T26`. It writes:
      - the kept, obsolete and F02-T32 marks (F02-T14 L70, L76, L79, L118; F02-T30 L9; F02-T15 L14, L15;
        F04-T06 L12; the eight F02-T32 items);
      - the AC boxes, and Status "done".

      The full verification runs here.
- **AC1 amended (owner, 2026-12-12).** As for the seven earlier cleanups (rule D), an item can also be kept, with
  the reason, or sent to F02-T32, with the behavior its fix would change.

## Files and interfaces

- `apps/evals/src/rag_evals/__main__.py`:
  - `_run_options(args, config) -> RunOptions`: a frozen dataclass of `run_eval`'s keyword arguments;
  - `_check_results_path(path: Path) -> None`, raising `OSError`, called from `main()` for a stage-candidate
    run;
  - `_stage_run` checks the sources once;
  - `_emit` comes before `_nightly_alert`;
  - `spent_usd` replaces the inline rounding.
- `apps/evals/src/rag_evals/probe.py`:
  - `_main` re-raises `ConfigError` and checks the sources;
  - `probe_candidate(config, run, version, stage, langs, *, repeat, pause_s)`: no check of its own;
  - `run_probe(..., langs=...)`: builds the one-case sets once and computes the valid set once per language and
    try;
  - the `probe_tries_ended` warning.
- `apps/evals/src/rag_evals/wiring.py`:
  - `SPENT_DECIMALS` and `spent_usd(budget: RunBudget) -> float`;
  - `start` uses `pinned_entry`;
  - `open_run` appends each gateway as it is built.
- `apps/evals/src/rag_evals/agreement.py`:
  - `_value`, `_shares` and `_percent` go, replaced by the `Share` methods;
  - `summary` takes the rounded spend from `spent_usd`.
- `packages/core/src/rag_core/evals/agreement.py`: `Share.rounded(decimals: int) -> float | None` and
  `Share.percent() -> str`.
- `packages/core/src/rag_core/evals/runner.py`: `run_eval(..., langs: Mapping[str, str] | None = None)`;
  `SPENT_DECIMALS` removed.
- `packages/core/src/rag_core/models_config.py`: `pinned_entry(config: ModelsConfig, stage: StageName) -> Entry`;
  `pinned_entry_id` built on it.
- `tests/evals/`: the files named under "Existing tests that change".
- `docs/features/**/review-nits.md` (the 7 source files): the status marks.

## Existing tests that change

Every changed test keeps its assertions:
- `tests/evals/test_warm_up.py`: `test_the_command_passes_its_pause_to_the_run` tests `_run_options` instead of
  stubbing the command; `_stub_command` stays for the judge refusal test;
- `tests/evals/test_probe.py`: one test renamed (F02-T14 L44); callers of `probe_candidate` or `run_probe`, if any,
  pass the languages.

One new test: `tests/evals/test_stage_candidate.py`, the unwritable results path (task 18's named item).

## Data change

None.

## Updated documents

- `docs/lld.md`, section 6.12 "Eval run", "Stage-candidate run": one sentence. A results path the command can't
  write refuses the run before the database or any model call, naming the path (task 18's named item). The
  header date is 2026-12-12. Owner-approved as written (2026-12-12).
- `task.md`: Status "in progress"; AC1 amended (kept, sent to F02-T32); behavior changes go to task 32; the trace
  checks and the faults are task 25's (owner's decisions, 2026-12-12).
