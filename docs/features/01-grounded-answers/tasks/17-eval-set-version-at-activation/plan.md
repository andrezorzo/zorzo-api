# Plan for F01-T17: Eval set version at activation

Task: [task.md](task.md) · Spec: [spec.md](../../spec.md) · PRD: [prd.md](../../prd.md)

The task adds one condition to the production activation gate of F01-T11: the linked run's eval set version
(`eval_runs.dataset`) must equal the eval set version of the repository being deployed, which the ingest
computes at startup with the same loader the eval command uses. After zorzo-api #54 that version hashes the
six dataset files and the eval judge prompt, so a changed dataset or judge prompt forces a new eval run
before a version goes live. Local activation and visitors see no change.

## Criteria

### AC1

**Mark:** integration test

**Scenario:** Given a candidate with a linked passing run made with `APP_ENV=production` and the live models
config, when `python -m rag_ingest --activate-version N` runs in production and the run's `dataset` is an
eval set version other than the repository's (`zorzo@000000000000`), then the command exits 1, the
`activation_refused` log names the run, its eval set version and the repository's, and the version stays
`candidate`. Given the same run with the repository's eval set version, the version becomes `active`.

**Planned test:** integration, `tests/ingest/test_ingest.py`, "refuses a run of another eval set than the
repository's"; the existing "activates a candidate with its passing run" proves the equal case once
`seed_run` defaults to the repository's version (see "Existing tests that change").

### AC2

**Mark:** integration test

**Scenario:** Given a gated activation (production, `--activate` or `--activate-version`), when the command
starts, then it loads the domain's eval set with `load_eval_set(DOMAIN, languages)` before touching the
database, and the version it compares is that eval set's `version` (AC1 proves it matches what
`load_eval_set("zorzo", …)` returns in the test). Given a domain package with no `evals/` folder (the `sample`
test domain), a production `--activate-version` exits 1 with `refusing to start` naming the missing file
(`domain_sample/evals/golden.yaml`), and nothing in the database changes. That the version moves with the
datasets and the judge prompt is #54's test ("the eval set version changes with the judge prompt") and
F01-T11's hashing of the dataset files; this task doesn't prove it again.

**Planned test:** integration, `tests/ingest/test_ingest.py`, "a gated activation stops when the eval set
can't be loaded".

### AC3

**Mark:** integration test

**Scenario:** Given `APP_ENV=local`, when `--activate` or `--activate-version` runs, then the version is
activated with no eval run, and a domain without an `evals/` folder (the `sample` test domain) still ingests
and activates: the eval set is never loaded locally.

**Planned test:** integration, `tests/ingest/test_ingest.py`, the existing "activates without an eval run
only when local", and "a local activation doesn't load the eval set" (the `sample` domain, `--activate`,
exit 0, version `active`).

### AC4

**Mark:** document

**Scenario:** Given the plan commit, when the reviewer reads LLD "6.1 Corpus version", then the linked-run
bullet requires the run's eval set version (`eval_runs.dataset`, section 6.12) to equal the one the ingest
computes from the domain package's `evals/` folder, says why (a changed dataset or judge prompt needs a new
run), and that an eval set that can't be loaded stops a gated activation.

## Contract

The contract doesn't change. `eval_runs.dataset` already holds the eval set version, written by the eval
command since F01-T11; activation only reads it.

## Contract verification

None: no route, event or table changes.

## Decisions

- **Library before own code.** Not applicable: one more comparison in the existing gate, no infrastructure.
- **The check sits in the core rule, next to the models-config check.** `activation_refusal` compares
  `linked.eval_set_version` with `gate.eval_set_version` right after the `model_config_version` comparison
  and before the judge rule: both are "the run measured what will ship" conditions, and the judge rule is a
  comparison with the active version. The rule stays the core's (`rag_core.ingest.pipeline`); the corpus
  store only reads the column.
- **The repository's version comes from `load_eval_set`, the eval command's loader.** One function computes
  the version for both writing (`rag_evals`) and checking (`rag_ingest`), so they can't drift. In
  production the domain package is the one installed in the deployed image, so the version is that of the
  repository being deployed.
- **Loaded only for a gated activation, in `_gate`, before the database.** Like the models file and
  `EVALS_FILE` today: a local ingest or a production ingest without activation never needs the eval set, and
  a broken eval set in production stops the command with "refusing to start" before any write (fails
  closed). The domain's languages, already loaded, validate the cases as in the eval command.
- **The refusal names both versions.** The message reads "the linked eval run {id} measured eval set
  {linked} and the repository holds {repository}": eval set versions are public hashes, not secrets, and
  the owner needs both to tell a stale run from a wrong checkout.
- **No column rename.** `eval_runs.dataset` keeps its name (a contract change for a naming nit);
  `LinkedRun` exposes it as `eval_set_version`.
- **Runs stored before #54** recorded a dataset-only hash, so after #54 none of them matches the repository's
  version and each needs a new run before activation. No production run exists yet, so nothing is lost.
- **Model calls and cost:** none. Tests seed `eval_runs` rows directly and use the fake embedder; no eval run
  with real models is needed.
- **Order with #54.** The worktree branches from main `1a4fce8`, before #54. The LLD edit touches only the
  6.1 linked-run bullet, which #54 doesn't change; #54 rewrites the 6.12 "Eval set" sentence that 6.1 now
  points to. The branch is rebased on main after #54 merges, before the plan commit.
- **A judge prompt change is not a judge change** (owner's decision, 2026-11-28). It only forces a new run,
  measured against the absolute targets; the judge rule keeps comparing `judge_model` alone. The judge prompt
  hash stays inside the eval set version and nothing is split out. Why: the agreement measurement doesn't
  exist yet, so treating a prompt edit as a judge change would refuse every prompt edit until it does, and
  it would need a new field or column. Whether a prompt change should need agreement is a new item in LLD "12.
  Open questions", to settle at the first judge prompt change.

## Files and interfaces

- `packages/core/src/rag_core/ports/__init__.py`: `LinkedRun.eval_set_version: str` (from
  `eval_runs.dataset`).
- `packages/core/src/rag_core/adapters/pgvector_store.py`: `_RUN_COLUMNS` selects `r.dataset`;
  `_linked_run` fills `eval_set_version`.
- `packages/core/src/rag_core/ingest/pipeline.py`: `ActivationGate.eval_set_version: str` (the repository's);
  `activation_refusal` refuses a linked run of another eval set version; docstring updated.
- `apps/ingest/src/rag_ingest/__main__.py`: `_gate` adds `load_eval_set(settings.domain,
  domain.languages).version` to the `ActivationGate`; `DomainError` from it is already caught as "refusing to
  start".
- `apps/ingest/AGENTS.md`, "Commands", the `--activate-version` row: production also needs the run's eval
  set to be the repository's.
- `tests/ingest/test_ingest.py`: the cases of AC1–AC3.

## Existing tests that change

- `tests/ingest/test_ingest.py`, `seed_run`: inserts `dataset` = the repository's eval set version
  (`load_eval_set("zorzo", …).version`, computed once like `LIVE_CONFIG`) instead of the literal
  `'zorzo@abc'`, and gains an `eval_set` parameter. Without it every gated test that expects activation
  (passing run, models change with the same judge, first gated activation, judge change with agreement)
  would be refused by the new rule.

## Data change

None.

## Updated documents

- `docs/lld.md`, "6.1 Corpus version": the linked-run bullet requires the run's eval set version to equal the
  repository's (owner's decision, 2026-11-28, F01-T17), and a gated activation stops when the eval set can't
  be loaded.
- `docs/lld.md`, "12. Open questions": new item, whether a change of the eval judge prompt should need the
  judge's agreement like a judge model change (to settle at the first judge prompt change).
