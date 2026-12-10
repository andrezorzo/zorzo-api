# Plan for F02-T19: Docs and comments nits

Task: [task.md](task.md) · Spec: [spec.md](../../spec.md) · PRD: [prd.md](../../prd.md)

The task closes the review nits recorded against the zorzo-api documents, the corpus and the eval set, the
zorzo-api root and app `AGENTS.md` files, and the prose items whose fix lands in no file. Each item is fixed,
kept with the reason, or marked obsolete with the reason, in the `review-nits.md` it came from. No behaviour
changes.

The inventory below was counted on `main` at `33ff911` (2026-12-10, F05-T07's records merged). It has 96 items
in scope. Under the owner's rules of 2026-12-10, every other open item belongs to another cleanup:
- comment-only items, renames and constant moves go to the cleanup that owns the file's area;
- zorzo-site, `infra/` (with `infra/AGENTS.md`), `.github/` and `domains/` code go to tasks 21, 27 and 28.

Line numbers are those of `33ff911`. Sibling cleanups edit the same files, so implementation finds each item by
its file and problem text when the line has moved. The plan commit is the cutoff: nits recorded after it go to a
later cleanup.

## Criteria

### AC1

**Mark:** document

**Scenario:** Given the inventory in "Inventory", when the reviewer opens each item in the `review-nits.md` it
came from, then the item carries a status marked `(F02-T19)`. The status is one of:
- fixed, with what changed;
- kept, with the reason (the item's own condition is not met);
- obsolete, with the reason.

The count of `(F02-T19)` markers in each file equals the count in the inventory. Check it with `grep -c
"(F02-T19)" <file>` for each source file, from the repository root.

### AC2

**Mark:** human review

**Scenario:** Given the task's branches, when the full verification of `apps/api/AGENTS.md` runs (`uv run ruff
check . && uv run ruff format --check . && uv run mypy . && uv run pytest -q && uv run pytest -m network -q`),
then it passes. The comment-only check (decision "How AC2 is shown") covers the three Python files whose
docstrings or comments the task touches (`search_only.py`, `probe.py`, and the docstrings of F03-T06 L46). Each
has the same AST at `main` and at the branch once docstrings are removed. So no test's expected value changed
and no statement changed. The only exception is a test that F04-T09's size item itself asks for, if the
existing test doesn't cover it (decision "Known outcomes").

### AC3

**Mark:** human review

**Scenario:** Given the corpus PR, when the reviewer opens the task's `eval-run.md`, then it shows the local
retrieval-layer run of the golden dataset on the edited corpus. Every case in both languages has recall 1.0,
as in F04-T13's last run, and the run made no provider call. `corpus-review.md` records André's OK on the corpus
diff. A corpus or eval-set item that would need any of the following has the status "kept (F02-T19): waits for
the next corpus task, because …":
- a new eval-set version;
- a changed sentence that a value test reads;
- a renamed heading that the site's figures name.

Production activation still needs a passing pre-release run (LLD 6.1, run by F05-T05's pipeline). The task
makes no billable call (owner's decision, 2026-12-10).

## Contract

The contract doesn't change: no route, SSE event or table is created, changed or removed.

## Contract verification

Nothing to verify: the contract doesn't change.

## Inventory

Groups:
- **D:** zorzo-api documents under `docs/`: LLD, HLD, specs, PRD, prototype and task records.
- **A:** the zorzo-api root and app `AGENTS.md` files.
- **C:** corpus text under `domains/zorzo/src/domain_zorzo/corpus/`.
- **E:** eval-set files under `domains/zorzo/src/domain_zorzo/evals/`.
- **R:** records and prose items whose fix lands in no file. They need only a closing status.

Paths are relative to `docs/features/`. "L" is the item's line.

Three D rows also name a small part in another cleanup's file. Under rule A of the owner's
decisions, this task closes the whole row and edits that part too:
- F01-T18 L28: the `run_degraded` docstring;
- F02-T14 L83: the `probe.py` constants comment;
- F03-T06 L46: the snapshot docstrings.

F03-T06 L47 (`apps/dashboard/AGENTS.md` and `infra/.env.example`) is task 28's under the same rule: the
`.env.example` comment holds most of what the row asks to replace (the key rule and the project names), and the
`AGENTS.md` line rides along.

| Source `review-nits.md` | Items in scope (line, group, what) | Count |
| --- | --- | --- |
| `01-grounded-answers/tasks/11-eval-harness-and-activation-gate` | L91 R: activation and the eval-set version | 1 |
| `01-grounded-answers/tasks/18-visitor-facing-review-nits` | L28 D: LLD 6.9 points to 6.3; the `run_degraded` docstring names `languages` | 1 |
| `02-transparency` (feature file) | L7, L8, L16, L17, L18, L19, L20 D: `spec.md` and `prd.md`. L9 to L15 D: `prototype/` (7) | 14 |
| `02-transparency/tasks/01-trace-page` | L12 D: the named item, `manual-check.md` says the headers are checked on a non-DEBUG run | 1 |
| `02-transparency/tasks/06-activity-page` | L23 R: plan deviation, recorded | 1 |
| `02-transparency/tasks/12-retrieval-scores-and-excerpt-in-the-trace` | L17 R: plan deviation, recorded | 1 |
| `02-transparency/tasks/13-full-eval-run-with-trace-checks` | L14, L15 A: `apps/evals/AGENTS.md` | 2 |
| `02-transparency/tasks/14-model-eval-per-stage` | L59 D: LLD 6.3 language rule. L83 D: the LLD probe values row, the rewrap and the `probe.py` constants comment | 2 |
| `02-transparency/tasks/15-eval-runs-off-the-free-quota` | L17, L32, L33 D: LLD 8 and 6.12. L18, L19 A: `apps/evals/AGENTS.md` | 5 |
| `02-transparency/tasks/17-gated-misses-of-the-paid-route` | L13 E: `faults.yaml`, a summary-worded `tools` case. L23 D: LLD 6.4 rewrap. L31 D: task 17's AC3 box | 3 |
| `02-transparency/tasks/30-deadlines-after-the-answer` | L12 D: LLD 6.3 "Deadlines propagate" | 1 |
| `03-evals/tasks/04-reference-free-metrics` | L9 R: a finding its review skipped as plan-fixed | 1 |
| `03-evals/tasks/06-langsmith-snapshot-pull` | L17 R: a finding its review skipped as plan-fixed. L28 R: a reverted change, closed by the owner (L29). L36, L50 D: LLD `LANGSMITH_PROJECT` row and rewrap. L46 D: LLD and the docstrings on pending figures | 5 |
| `04-agent-and-defenses/tasks/05-tool-use-eval` | L26, L28, L29, L30 R: simplify notes, skipped on purpose | 4 |
| `04-agent-and-defenses/tasks/08-defenses-page` | L11, L12 R: simplify notes, kept on purpose | 2 |
| `04-agent-and-defenses/tasks/09-corpus-posts-on-the-blog` | L32 C: whole-post size check. L54, L55 A: `apps/ingest/AGENTS.md`. L56, L72, L73, L74, L76, L85, L86, L94, L95, L96 C: `site-code-map`, `how-the-site-works`, `site-evals` (L72 also has an LLD part). L75 D: LLD "1. Code structure". L84 D: HLD 8 "Observability" | 15 |
| `04-agent-and-defenses/tasks/10-understanding-the-code-post` | L18 D: F04 `spec.md` "Notes". L28, L29, L30, L31, L38, L39, L40, L41, L42 C: the `understanding-the-code` series | 10 |
| `04-agent-and-defenses/tasks/11-development-workflow-post` | L11, L21, L22, L23, L24, L25, L34 C: the `how-this-was-built` series. L26 E: `golden.yaml:101` | 8 |
| `04-agent-and-defenses/tasks/12-dashboard-posts` | L13, L22, L23, L24, L25, L26, L35, L36, L37, L38 C: the dashboard posts | 10 |
| `04-agent-and-defenses/tasks/13-evals-posts` | L28, L29, L30, L31, L42, L77, L78 C: the evals posts. L32 D: LLD "6.12" pointer. L60 D: this file's round 3 and 4 prose | 9 |
| **Total** | D 32 · A 6 · C 44 · E 2 · R 12 | **96** |

Every other `review-nits.md` under `docs/features/` has no open item in this task's area, F05-T07's included.
Their open items belong to another cleanup's paths, or were closed before 2026-12-10: fixed, obsolete, dropped,
deferred by the F01 cleanup, or moved by task 18.

## Sent to F02-T32

None. No item in scope would change behaviour or is left to the owner:
- F01-T11 L91 was an owner's call, and F01-T17 has since settled it.
- F02-T17 L31 is decided: the owner settled it on 2026-12-10.
- The corpus items are text this task owns. They go through André's review and AC3.

## Decisions

- **Three PRs, by risk tier.** Each merges on its own (`AGENTS.md`, "Merge, by risk"):
  - PR 1, medium: the documents and the closing statuses. It is medium for its LLD and HLD text and its three
    docstring or comment edits in code.
  - PR 2, medium: the corpus and eval-set items, with André's text review.
  - PR 3, high: the `AGENTS.md` items.

  A single PR would take the high tier for every item and would hold the owner's corpus review back from the
  rest.
- **Commits.** Each commit writes the statuses of the items it closes, so a commit and its records agree:
  - PR 1:
    1. `docs: fix the LLD and HLD review nits (F02-T19)`: the D items in `docs/lld.md` and `docs/hld.md`, through
       the `lld` and `hld` skills' update mode, with:
       - the code parts of F01-T18 L28, F02-T14 L83 and F03-T06 L46;
       - F04-T09 L72's LLD part (the `evals` image).
    2. `docs: fix the spec, PRD and task-record nits (F02-T19)`: F02 `spec.md`, `prd.md` and `prototype/`, the
       F02-T01 `manual-check.md` line, task 17's AC3, F04 `spec.md`, and F04-T13's `review-nits.md` note.
    3. `docs: close the review-nit records that need no change (F02-T19)`: the twelve R items.
  - PR 2:
    1. one commit per series:
       - `docs: fix the site-documents corpus nits (F02-T19)`: F04-T09;
       - `… understanding-the-code …`: F04-T10;
       - `… how-this-was-built …`: F04-T11;
       - `… dashboard posts …`: F04-T12;
       - `… evals posts …`: F04-T13.
    2. `docs: record the corpus review and the retrieval run (F02-T19)`: `corpus-review.md`, `eval-run.md`, the
       owner's review fixes and the two E statuses.
  - PR 3: `docs: fix the AGENTS.md review nits (F02-T19)`.
  - The last PR to merge also sets the task's Status to "done" and checks its boxes.
- **Status wording.** All seven cleanup plans mark statuses the same way:
  - In a table with a Status column, the cell becomes `Fixed: <what changed>. (F02-T19)`, `Kept: <reason>.
    (F02-T19)` or `Obsolete: <reason>. (F02-T19)`. This includes F02-T01 L12, whose cell now reads "Fix in
    F02-T19 …".
  - In a table without one, the row's last cell gets ` **Status (F02-T19):** fixed: <what changed>.` (or
    `kept:`, `obsolete:`).
  - A bullet gets an indented line `**Status (F02-T19):** fixed: …`.
  - A reason names the commit or task when `git log -S'<text>' --oneline -- <file>` finds it at once.
- **How an item is found obsolete.** Open the cited file at the branch's HEAD and find the symbol or sentence.
  The item is obsolete when the symbol or sentence is gone, or already reads as the fix asks. When a fix would
  change behaviour after all, it isn't made. Instead the item gets "sent to F02-T32 (F02-T19): <the behaviour
  it would change>" and is listed in the PR. It then leaves this task's scope.
- **Known outcomes, settled now:**
  - F01-T11 L91 is obsolete: F01-T17 made activation compare the eval-set version (LLD 6.1).
  - F02-T06 L23 and F02-T12 L17 are obsolete: records of a plan deviation whose suggested fix is "None;
    recorded".
  - F03-T06 L28 is obsolete: it records a change reverted in review, and the owner closed the same question in
    L29.
  - F03-T04 L9 and F03-T06 L17 are obsolete: findings their review skipped as plan-fixed; they ask for no fix.
  - F04-T05 L26, L28, L29 and L30, F04-T08 L11 and F04-T08 L12 are obsolete: simplify notes the task kept on
    purpose; they ask for no fix.
  - F04-T11 L26 is obsolete: F04-T11's `eval-run.md` compared the three cases (recall 1.0).
  - F04-T09 L32 is obsolete if the size test in `tests/ingest/test_corpus_posts.py` (F04-T10) fits every real
    post, `how-the-site-works-pt` included. If it doesn't, the test the item asks for is added there, which AC2
    allows.
  - F04-T09 L73 and L85 are obsolete: the corpus first goes live in production through F05-T05's pipeline,
    which is blocked by F05-T04, the task that adds the backups and the R2 publishing.
  - F02-T17 L13 is kept: a new `tools` case changes the eval-set version and the case count
    `tests/evals/test_zorzo_eval_set.py` holds, so it waits for the next corpus task (AC3).
  - F02-T17 L31 is fixed: task 17's AC3 box stays unchecked, and its text becomes "Moved to task 29 (owner's
    decision, 2026-12-08)." (owner, 2026-12-10).
- **Fixed now, with no wait for another task:**
  - F04-T09 L72: the code map says the apps and images without numbers, and the LLD's Deploy row runs evals on
    the API image, as compose does.
  - F04-T09 L75: LLD "1. Code structure" says four apps in three images; F05-T04 updates it when it adds
    `apps/backup`.
  - F03-T06 L36: the LLD row points to the LLD's own Deploy row, where the VPS env file is planned, instead of
    waiting for the step to exist.
- **The prototype items (F02 L9 to L15) are obsolete.** The prototype's `README.md` says it "is not the
  implementation". The visual layer and trace tasks built the behaviour in the dashboard, which is the
  reference. Fixing a frozen mock's JavaScript changes nothing a visitor sees.
- **F02 spec items.** Each item is checked against the LLD first. An LLD flag the spec asked for that a
  delivering task has since recorded makes the item obsolete, naming the LLD section. Otherwise the spec text is
  fixed.
- **LLD and HLD edits go in PR 1, through the `lld` and `hld` skills' update mode, not in the plan commit**
  (owner, 2026-12-10). They are the task's deliverable and change no rule: each corrects wording to match the
  code as it is.
- **Corpus edits.** These rules hold for every C item:
  - Every sentence that `tests/ingest/test_corpus_values.py` or `tests/dashboard/test_post_values.py` reads
    stays as it is. An item that would change one is kept and waits, so no test's expected value changes (AC2).
  - Before a heading is renamed (F04-T11 L11), the implementer greps zorzo-site's `src/content/figures/` for it.
    A heading a figure names is kept and waits, because the rename needs a zorzo-site change.
  - An edited file gets `updated:` set to the edit's date, as earlier corpus edits did (`faq-en.md`,
    2026-12-01). Both languages are edited together, and both keep `reviewed_by_owner: true` after André's
    review.
  - These items depend on room in the post or on the owner's text review:
    - F04-T09 L86 and L96 ("when the post has room");
    - F04-T12 L13 ("at the owner's text review").

    They are drafted in the PR, with any trim that keeps `how-the-site-works-pt` within the size test. André
    approves or declines each in `corpus-review.md`. A declined one, or one with no room, is "kept" with the
    reason.
- **How AC3 is shown** (owner, 2026-12-10). The proof is the local retrieval-layer golden run, which makes no
  provider call, plus André's text review. The production pre-release run stays with the activation gate.
- **How AC2 is shown.** A one-off script in the session's scratchpad, never committed, checks each Python file
  the task touches. It compares `ast.dump` of the file at `main` and at HEAD (`git show main:<path>`), with each
  module, class and function docstring removed. Equal dumps mean only comments or docstrings changed. The PR
  names the files checked and the result.
- **No library.** The task builds no infrastructure.

## Files and interfaces

No interface changes. The files the items touch:
- `docs/lld.md`, `docs/hld.md`.
- In `docs/features/02-transparency/`:
  - `spec.md`, `prd.md`, and `prototype/` (statuses only);
  - `tasks/01-trace-page/manual-check.md`;
  - `tasks/17-gated-misses-of-the-paid-route/task.md`.
- `docs/features/04-agent-and-defenses/spec.md`, `tasks/13-evals-posts/review-nits.md` (L60's note).
- The `review-nits.md` of each source file in "Inventory" (statuses).
- Comments and docstrings only, as the small part of a row this task owns:
  - `packages/core/src/rag_core/services/search_only.py` (`run_degraded`);
  - `apps/evals/src/rag_evals/probe.py` (the constants comment);
  - the docstrings F03-T06 L46 names (the snapshot pull's, in `apps/dashboard/data/snapshots.py`).
- In `domains/zorzo/src/domain_zorzo/corpus/`:
  - `site-code-map-{en,pt}.md`, `how-the-site-works-{en,pt}.md`;
  - `understanding-the-code-*-{en,pt}.md`, `how-this-was-built-*-{en,pt}.md`;
  - `dashboard-*-{en,pt}.md`, `reading-the-dashboard-{en,pt}.md`;
  - `evals-*-{en,pt}.md`.
- `apps/evals/AGENTS.md`, `apps/ingest/AGENTS.md`.
- New records in this task's folder:
  - `corpus-review.md`;
  - `eval-run.md`;
  - `review-nits.md`, if the task's own reviews find nits.

The retrieval run for `eval-run.md` follows F04-T13's command, with no API key in the environment:
- the real corpus, ingested locally as a candidate that is never activated: `APP_ENV=local DOMAIN=zorzo
  DATABASE_URL=<local database> python -m rag_ingest`;
- then `APP_ENV=local DOMAIN=zorzo MODELS_FILE=config/models.local.yaml EVALS_FILE=<a copy of config/evals.yaml
  with the judge on Ollama, unpaid, budget 0> python -m rag_evals --version <N> --dataset golden --layer
  retrieval`.

## Existing tests that change

None. F04-T09 L32 adds a test only if the existing size test doesn't cover it.

## Data change

None. The edited corpus becomes a new version only at an ingest: locally for the retrieval run (never
activated), and in production through the activation gate.

## Updated documents

None in the plan commit. PR 1 changes, through the `lld` and `hld` skills' update mode:
- `docs/lld.md`, sections:
  - "1. Code structure";
  - 6.3 "Agent run": the language rule and "Deadlines propagate";
  - 6.4 "Language check": the rewrap;
  - 6.9 "In degraded mode";
  - 6.12 "Eval run": "Eval judge", the series pointer, the probe values row;
  - "7. Background processes": the Deploy row's `evals` image;
  - 8 "Live results";
  - the `LANGSMITH_PROJECT` row and "LangSmith figures".
- `docs/hld.md`, "8. Cross-cutting concepts", "Observability": what the redactor masks.
