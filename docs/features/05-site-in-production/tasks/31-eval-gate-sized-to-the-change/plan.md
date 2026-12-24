# Plan for F05-T31: An activation gate sized to the change

Task: [task.md](task.md) · Spec: [spec.md](../../spec.md) · PRD: [prd.md](../../prd.md)

Blocked by nothing. Size: not small (a migration, a new run kind, a new alert kind, a changed command contract, a
new timer, LLD and HLD rules), so this plan is a `plan.md`. The migration and the systemd units put the PR in the
high risk tier.

`rag_evals --version N` sizes its pre-release run to the change. It compares the candidate with the active version
and the active version's linked run. When nothing needs a full run, it runs a **short run**: the base set
(the nightly subset), the cases whose expected sources are in a changed or new document, and the eval cases that
changed. It adds a **retrieval sweep**: the retrieval layer alone, over every case with expected sources, on both
the active version and the candidate. The sweep blocks when a case loses an expected source it found on the active
version, or when a language's reciprocal rank drops by more than `SWEEP_MRR_DROP_MAX`. The run is stored as
`run_kind` `short` and linked when it passes. Otherwise it runs the full
run, as today, and names why. `--full` forces the full run.

Every stored run records the eval set's **fingerprints** (one per case, and one for the "ruler": the eval judge's
prompts, the metric picks and the targets). A later run can then tell which cases changed. `rag_ingest
--activate-version N` runs the same rule again against the version active at that moment. It accepts a linked
short run only when the change still allows one, the run asked every case the rule chooses, and its sweep
compared the version active then.

The nightly run keeps the 26-case subset, its US$0.05 cap and its 30 s pause. A new **weekly full run**
(`rag_evals --nightly --full`, its own timer) runs the whole eval set on the active version, against
`EVAL_RUN_BUDGET_USD`. It opens its own alert, `eval_regression_full`, and never blocks. Both units take the VPS
lock, so two eval processes never run beside the API at once.

**What this means for the wave (stated as the coordinator asked):** a short run needs an active version whose
linked run has fingerprints. On 2026-12-23 no version is active in production (F05-T33), and F05-T33 changes
`config/models.yaml` (a rerank entry), which changes `model_config_version`. Either fact alone forces a full run,
so the next production activation is a full run under this task's rules. The first short run in production is the
corpus change after that activation, as long as T31's code made that full run, so its linked run holds
fingerprints. The FAQ review's version goes live on that forced full run (owner's decision 3 below).

## Criteria

### AC1

**Mark:** integration test

**Scenario:** Given the harness domain, with corpus version 1 active and linked to a passing full run that stores
fingerprints, and candidate version 2 ingested from the fixture corpus with one document changed:

- **One document.** The operator runs `rag_evals --version 2` with the fake provider. The command:
  - prints `scope: short (...)`, naming the changed document;
  - stores one `eval_runs` row with `run_kind` `short` and `fingerprints` covering every case of the eval set;
  - stores `eval_results` rows for exactly these cases: the base set plus each case whose expected sources name
    the changed document;
  - links the row to version 2.

  `rag_ingest --activate-version 2` with `APP_ENV=production` then makes version 2 active.
- **One document and one eval case.** The candidate also changes one eval case (its question). The short run's
  cases add that case, and activation still succeeds.
- **A changed models config.** The same candidate, run with a models file other than the linked run's (or after
  a prompt change), runs the full run (`scope: full (models config changed ...)`, `run_kind` `pre_release`, every
  case).
- **A changed eval judge.** A changed judge also gives the full run.
- **The retrieval sweep.** The short run's summary carries the sweep: each language's reciprocal rank on both
  versions with its `n`, and its verdict. With the fake reranker ordering the candidate so that a case the short
  run didn't choose loses its expected source from the top `RERANK_TOP_N`, the short run fails, naming that case
  by id, and links nothing. With the fake lowering one language's reciprocal rank by more than
  `SWEEP_MRR_DROP_MAX` and losing no source, it also fails.
- **Activation refuses a short run that no longer fits.** Version 2 stays `candidate` in each case, and the
  refusal names the reason or each missing case:
  - the linked short run lacks one of the chosen cases;
  - the active run's `model_config_version` or `judge_model` differs from the short run's;
  - a document of the active version is missing from the candidate;
  - more than `SHORT_RUN_MAX_DOCUMENTS` documents changed;
  - the active version's linked run has no fingerprints;
  - the short run's sweep compared a version other than the one active now.

**Planned test:**

- integration, `tests/evals/test_short_run.py` (new; the eval command as a subprocess against the fake provider
  server, as `test_harness.py`'s nightly tests run it):
  - "a candidate that changes one document runs the base set and that document's cases, and links the short run";
  - "a changed eval case joins the short run";
  - "a changed models config, prompt or eval judge runs the full run and names why";
  - "`--full` runs the full run whatever the change";
  - "`--full` is refused with a partial option";
  - "a case that loses an expected source in the sweep fails the short run and links nothing";
  - "a reciprocal rank drop above SWEEP_MRR_DROP_MAX fails the short run";
  - "the sweep calls no eval judge".
- integration, `tests/ingest/test_ingest.py` (seeded runs, as the gate's tests seed them today):
  - "activates a candidate with a short run that asked every chosen case";
  - "refuses a short run that misses a chosen case, naming it";
  - "refuses a short run when the change needs a full run, naming the reason" (parametrized: models config,
    judge, removed document, too many documents, baseline without fingerprints, ruler changed, sweep against
    another active version).
- unit, `tests/evals/test_scope.py` (new), over `choose_scope` and `fingerprints`:
  - "a case's fingerprint changes with any of its fields and not with the file's formatting";
  - "the ruler changes with a judge prompt, a metric pick or a target and not with the budget";
  - "a renamed document is a removed one";
  - "the sweep compares only cases whose sources are in both versions, and a case reranked at two levels is
    unmeasured".

### AC2

**Mark:** human review

**Scenario:** Given `activation-times.md` in this task folder, the reviewer reads one production record. In it, a
corpus change of one document (one file) is merged to `main`. The record gives, in UTC:
- the merge time;
- the deploy's end;
- the ingest's start and end, with its summary;
- the eval run's start and end, with its `scope: short (...)` line and case count;
- the activation's `corpus_activated_and_published` line.

The reviewer checks that the total from merge to activation is under 30 minutes.

The record can be made only after all of these: F05-T30's swap, F05-T33's fix, this task deployed, one full
activation whose linked run holds fingerprints, and F05-T05's corpus job live, which is what makes a merge start
the ingest. Until then the task stays "in progress", as F03-T05 did for a pending real-run record. The record goes
in a records PR (low risk tier).

### AC3

**Mark:** integration test

**Scenario:** Given the harness domain, with corpus version 1 active and a candidate version 2:

- **The weekly full run.** The operator runs `rag_evals --nightly --full` with the fake provider. The command:
  - stores one `eval_runs` row with `run_kind` `nightly`, `corpus_version` 1 and `eval_results` rows for every
    case of the eval set;
  - reserves against `EVAL_RUN_BUDGET_USD`, not `NIGHTLY_RUN_BUDGET_USD`: with `nightly_run_budget_usd` 0 and
    `run_budget_usd` 0.50 it runs to the end;
  - links nothing and activates nothing (version 1 active, version 2 still a candidate).
- **Its alert.** A weekly full run in which the fake eval judge finds a claim unsupported in one language opens
  the `eval_regression_full` row of `alert_states`. A following nightly subset run that passes leaves that row
  open (it closes only `eval_regression`). A following weekly full run that passes closes it.
- **The VPS lock.** `zorzo-weekly-eval.service` runs `flock -w 10800 /run/lock/zorzo-deploy.lock docker compose run
  --rm --no-deps -T evals --nightly --full --pause 10` with `TimeoutStartSec` 7 h, and `zorzo-weekly-eval.timer`
  fires at `Sun *-*-* 05:00:00 UTC` (`WEEKLY_EVAL_SCHEDULE`) with `Persistent=true`. The nightly unit runs under
  the same lock.

**Planned test:**

- integration, `tests/evals/test_harness.py`:
  - "the weekly full run runs the whole eval set on the active version against the pre-release budget";
  - "a weekly full run's regression opens eval_regression_full, which a passing subset run doesn't close".
- unit, `tests/infra/test_systemd_units.py`:
  - "the weekly eval timer runs the full mode at WEEKLY_EVAL_SCHEDULE under the VPS lock";
  - "the nightly eval unit runs under the VPS lock".

## Contract

No HTTP route or stream event changes.

### Command `rag_evals --version N` · altered

| Item | Before | After |
| --- | --- | --- |
| What it runs | The whole eval set, every layer (a full run) | A run sized to the change (LLD 6.12 "Short run"): the short run's cases when nothing needs a full run, otherwise the full run |
| `--full` | None | New flag: always the full run. It is refused (argparse error, exit 2) with `--dataset`, `--layer`, `--case`, `--repeat` and the stage options. With `--nightly` it is the weekly full run (below) |
| Retrieval sweep | None | In a short run only, after its cases: the retrieval layer alone (no eval judge) for every case with expected sources in both versions, on the active version and on the candidate. It fails the run on a lost expected source or a language's reciprocal rank drop above `SWEEP_MRR_DROP_MAX`. Stored in `eval_runs.metrics.sweep` (`active_version`, per language `mrr_active`, `mrr_candidate`, `n`, `lost` cases, `unmeasured` cases, `passed`); the report prints a line per language and per lost case |
| Partial options | `--dataset`, `--layer`, `--case`, stage options | Unchanged, with no scope |
| Report | Metrics, verdict | Also one line before the cases: `scope: short (<k> of <n> cases; documents changed: <keys or none>; new: <keys or none>; cases changed: <k>)` or `scope: full (<reasons>)` |
| Summary line | As today | Also `scope`: `{"kind": "short" \| "full", "reasons": [...], "documents": {"changed": [...], "new": [...]}, "cases_changed": [...]}`; null in a partial or nightly run. `run_kind` may be `short` |
| Writes | A passing full run is stored and linked | A short run is stored as `run_kind` `short` and linked when it passes (its cases' "Pass" rule and its sweep); every stored run writes `fingerprints` |
| Budget | `EVAL_RUN_BUDGET_USD` | Unchanged (a short run too) |
| Refusals before any model call | As today | Also, for a sized run: an invalid nightly subset (the base set), named as the nightly run names it today |
| Exit | 0 on a pass, 1 otherwise | Unchanged |

### Command `rag_evals --nightly` · altered

| Item | Before | After |
| --- | --- | --- |
| Cases | `evals/nightly.yaml`'s subset | Unchanged. With `--full`: the whole eval set (the weekly full run) |
| Budget | `NIGHTLY_RUN_BUDGET_USD` | Unchanged; with `--full`, `EVAL_RUN_BUDGET_USD` |
| Refused with it | `--version`, `--models`, `--dataset`, `--layer`, `--case`, `--repeat`, stage options | Unchanged; `--full` is accepted |
| Alert | `eval_regression` | Unchanged for the subset. With `--full`, `eval_regression_full`, opened and closed only by a full run (a passing subset run never closes it). Both messages add `short run <id>` when the active version's linked run is a `short` run |
| Stored | One `nightly` run | Unchanged (`run_kind` `nightly` with `--full` too), plus `fingerprints` |

### Command `rag_ingest --activate-version N` (gated) · altered

| Item | Before | After |
| --- | --- | --- |
| Linked run accepted | A `pre_release` run, by LLD 6.1's rules | Also a `short` run, when the scope rule (LLD 6.12 "Short run"), recomputed against the version active now, gives a short run, the run's `eval_results` hold every case it chooses, and its `metrics.sweep.active_version` is the version active now |
| New refusals (`activation_refused`, exit 1, version stays `candidate`) | None | `the linked short run <id> can't activate corpus version <N>: a full run is needed (<reasons>)`; `the linked short run <id> didn't ask <dataset>/<id>, ...`; `the linked short run <id> swept version <X>, and version <Y> is active` |
| Files read before the database | Models config, limits, prompts, intents, eval set, eval config | Also the nightly subset (the base set; a broken one stops a gated activation before any change) |

### Domain file `evals/nightly.yaml` · altered (role only)

Unchanged in shape, content and checks. It is now also the short run's base set (LLD 6.12 "Short run"), read by a
sized `rag_evals --version N` and by a gated activation.

### config/evals.yaml · altered

| Item | Before | After |
| --- | --- | --- |
| `short_run_max_documents` | None | Required, integer, at least 0 (`SHORT_RUN_MAX_DOCUMENTS`): 4 (owner's decision 1) |
| `sweep_mrr_drop_max` | None | Required, number from 0 to 1 (`SWEEP_MRR_DROP_MAX`): 0.05 (owner's decision 2) |
| `nightly_run_budget_usd` | 0.05 | Unchanged (owner's decision 2) |

### eval_runs · dashboard · altered (migration `0015`)

| Item | Before | After |
| --- | --- | --- |
| `eval_runs_run_kind_check` | `run_kind IN ('pre_release', 'nightly')` | `run_kind IN ('pre_release', 'nightly', 'short')` (Django `CheckConstraint`, removed and added in the migration) |
| `fingerprints` | None | `jsonb`, nullable, no default (older images still insert): `{"ruler": "<12 hex>", "cases": {"<dataset>/<case id>": "<12 hex>", ...}}`; null in rows stored before |

### alert_states · dashboard · altered (migration `0015`)

| Item | Before | After |
| --- | --- | --- |
| `alert_states_kind_check` | `budget_exhausted`, `providers_down`, `backup_failed`, `restore_failed`, `eval_regression` | Also `eval_regression_full` (`AlertKind` in the core gains it) |

The migration is backward compatible: the previous image never writes `short` or `eval_regression_full` and never
reads the new column.

### systemd `zorzo-nightly-eval.service` · altered

| Item | Before | After |
| --- | --- | --- |
| `ExecStart` | `docker compose run --rm --no-deps -T evals --nightly --pause 30` | `flock -w 10800 /run/lock/zorzo-deploy.lock docker compose run --rm --no-deps -T evals --nightly --pause 30` (`DEPLOY_LOCK_WAIT` 3 h; the lock of F05-T05's `deploy.sh` and `ingest.sh`) |
| `TimeoutStartSec` | 100 min | 4 h 40 min: the lock wait (3 h) plus today's 100 min |

### systemd `zorzo-weekly-eval.service` and `.timer` · new

| Item | What it is |
| --- | --- |
| Service | A oneshot like the nightly one (the same `COMPOSE_FILE` check, compose check and Postgres wait). `ExecStart`: `flock -w 10800 /run/lock/zorzo-deploy.lock docker compose run --rm --no-deps -T evals --nightly --full --pause 10` (`WEEKLY_EVAL_PAUSE`) |
| `TimeoutStartSec` | 7 h: the lock wait (3 h) + 1.5 × the run's estimate (238 cases × (25 s + 10 s) ≈ 2.3 h, so 3.5 h) + the 5-minute Postgres wait, rounded up to the hour |
| Timer | `OnCalendar=Sun *-*-* 05:00:00 UTC` (`WEEKLY_EVAL_SCHEDULE`), `Persistent=true` |
| Install | By `infra/provision.sh`, like every unit in `infra/systemd/` (LLD 7) |

### `/dash/evals` · altered (HTML)

| Item | Before | After |
| --- | --- | --- |
| Current run header | Date, version, models version, verdict, unmeasured | Also, for a `short` run, "Short run: <k> of <n> cases" (`<n>`: the keys of `fingerprints.cases`), EN and PT |
| Previous version's run | Newest earlier `pre_release` run that let a version go live | `pre_release` or `short` |
| Trend | Every `pre_release` run | Unchanged: a `short` run is never a point |
| Live block sentence | "...asks a fixed part of it every night..." | Says that the live runs ask a fixed part of the set every night and the whole set once a week, and that pre-release runs ask the whole set, or the cases a small change can move (EN and PT `.po`) |

## Contract verification

- `rag_evals --version N`, short run stored and linked: AC1 ("one document", "one eval case").
- `rag_evals --version N`, full run with its reasons: AC1 (models config, prompt, judge); `--full`: AC1.
- `--full` refused with partial options: AC1.
- The retrieval sweep (stored, lost source, reciprocal rank drop, no judge call): AC1.
- An invalid base set refuses before any model call: the existing nightly-subset tests
  (`tests/evals/test_datasets.py`), unchanged, since the base set is the same file.
- `rag_ingest --activate-version N` accepts a fitting short run: AC1. Each new refusal: AC1 (parametrized).
- `eval_runs_run_kind_check` accepts `short`: AC1, which stores one. A value outside the three is rejected: a
  case added to `tests/schema/test_migrations.py`, which already inserts into `eval_runs`. The new column is
  checked there too (nullable, no default), and so is `alert_states_kind_check` with `eval_regression_full`.
- `fingerprints` written by every stored run: AC1 (short run) and the nightly test's added assertion.
- The weekly full run (`--nightly --full`): its whole eval set, its budget, `eval_regression_full` and the
  `alert_states` CHECK's new value: AC3.
- systemd units (the weekly service and timer, the nightly unit's lock): AC3.
- Alert message with the short run's id: unit, `tests/evals/test_nightly.py`, "a regression on a version that went
  live on a short run names that run". A supporting test: no AC names the message.
- `/dash/evals` header, previous run and live sentence: HTTP, `tests/dashboard/test_evals_page.py`, "a short
  run's header says so with its case count" and "a short run is the previous version's run and never a trend
  point". These are supporting tests: the dashboard follows from storing short runs.

## Decisions

**Owner-listed decisions this plan takes, each with its basis:**

- **How the short run picks its cases (expected sources):** cases whose expected sources name a changed or new
  document. The documents a case retrieved in an earlier run are not used. Expected sources come from the
  repository and the database alone, so activation can recompute the same set exactly.
  - Last run's retrieval exists only for `golden` and `facts` cases, which are the cases that have expected sources.
  - The active version's linked run may itself be short, so it holds that row for only a few cases.
  - A changed or new document can push another document's chunks out of an unchosen case's top
    `RERANK_TOP_N`. The retrieval sweep (owner's decision 2) catches that before the version goes live.
  - What the sweep can't see is an accepted risk, recorded in this task's `residual-risk.md` in the
    implementation PR: an `unanswerable` case that a changed document now answers, and answer drift in a case the
    short run didn't ask. The base set's 4 unanswerable cases cover a little of it, and the weekly full run alerts
    on the rest within a week.
  - FAQ-sized measurement, 2026-12-23 eval set: the four documents of PR #346 (`faq-en/pt`, `narrative-en/pt`) are
    the expected sources of 33 cases, and 6 of those are in the base set. So that short run would have asked 53
    cases, about 18 to 22 minutes at 20 to 25 s a case.
- **The base set is the nightly subset (`evals/nightly.yaml`), unchanged:** it already covers every gated metric
  in each language. That coverage is required: a gated metric with no case in a language fails the run (LLD 6.12
  "Pass"). The nightly run keeps reading it, so the file keeps its name and the corpus posts that cite it stay
  right. "Smoke set" is not used as the name: it collides with the deploy's smoke run (`evals/smoke.yaml`,
  F05-T05), so AC1 now says "base set" (owner's decision 4).
- **A short run's verdict:** the full run's "Pass" rule, the same targets and `EVAL_UNMEASURED_MAX` of its own
  cases (53 cases allow 1), over the cases it asked. This is the rule the owner already accepted for the nightly
  subset, so there is one rule. Merging the baseline's results for unchosen cases was considered and rejected:
  they were measured on another corpus version, and the baseline may itself be short.
- **How a case counts as changed:** its fingerprint differs, where the fingerprint is the SHA-256 (12 hex) of the
  case's canonical JSON with every field (id, language, question or turns, fault, expectations). A missing
  fingerprint also counts (a new or renamed case). Every field changes what a case measures, so none is left out.
  The eval set version check of LLD 6.1 needs no change: the short run measures the repository's eval set, so its
  `eval_runs.dataset` equals the version activation computes. The new scope check makes sure the changed cases
  were asked.
- **On a regression of the active version:** an alert only: `eval_regression` from the nightly subset,
  `eval_regression_full` from the weekly full run. Each message also names the short run that let the active
  version go live, when there is one.
  - Changing mode was rejected: a quality miss on a few cases doesn't justify search-only for every visitor.
  - Proposing a rollback was rejected: a retired version can't be activated again (activation needs a
    `candidate`), so a fix is a new candidate, for example a revert commit.

**Plan decisions:**

- **What needs a full run:** any of the conditions in LLD 6.12 "Short run" ("Baseline"):
  - no active version, or no linked run, or a linked run without fingerprints;
  - another `model_config_version` (models file, limits, prompts, intents) or another eval judge;
  - another ruler (judge prompts, metric picks, `targets`, `foreign_language_min`, `unmeasured_max`);
  - another `embed_model_tag` (every vector is new);
  - a removed or renamed document;
  - more changed and new documents than `SHORT_RUN_MAX_DOCUMENTS`.

  Run budgets, the judge's timeout and `max_tokens`, and the retry values change no measurement, so they are not
  in the ruler.
- **A metric's code is not in the ruler:** a change to the harness's code ships by deploy, not by a corpus ingest.
  It already gets the owner's full run before it merges (HLD flow 6.4), and the weekly full run measures it
  within a week. Hashing the harness's source was considered and rejected: it would force a full run after any
  refactor, and it would not cover agent code either.
- **Sizing is the default of `rag_evals --version N`, with `--full` to force a full run:** F05-T05's frozen plan
  calls `evals --version N` in `infra/ingest.sh`, so the pipeline gets the sized run with no change. Fixture runs
  with no fingerprinted baseline keep running the full run.
- **A short run is its own `run_kind` (`short`), not a flag in `metrics`:** every query that means "full run"
  already filters `pre_release` (`/dash/evals` trend, previous run, current run fallback), so a short run can't
  slip into them by default. The cost is a migration (high risk tier).
- **Fingerprints in a new `jsonb` column, holding every case of the eval set:** the baseline must cover the whole
  set even when the active version's linked run was short. `eval_runs.metrics` was rejected for this:
  `/dash/evals` reads it as metrics, and the column is documented as metrics.
- **The shared rule lives in one pure core function** (`rag_core.evals.scope.choose_scope`): the eval command
  calls it to choose, and activation calls it to check. One rule, as LLD "Rules that span tasks" asks.
  Activation recomputes against the version active at activation time. If another version went live between the
  short run and the activation, the check against the new state refuses what no longer fits.
- **Edge cases decided here:**
  - **Candidate equal to the active version:** no document differs, so the short run is the base set plus the
    changed cases. Linking does nothing (not a candidate), as today.
  - **Short run stopped by its budget:** it stores and links nothing, as any stopped run.
  - **Expected sources:** a short run checks only its own cases' expected sources, as the nightly run checks its
    subset's. A source missing from an unchosen case means a removed document, which gives a full run anyway.
  - **A newer failing short run overrides an older passing full run:** LLD 6.1's "most recent stored run" rule
    holds across kinds.
  - **Nightly and weekly runs store fingerprints too:** this is harmless, and the rule is one.
  - **The sweep's two sides:** both run in the same process, through the run's own rerank chain (paid first after
    F05-T33). A case whose two sides answered at different levels (the paid reranker on one, the local one on the
    other) is unmeasured, not compared, and counts toward `EVAL_UNMEASURED_MAX`. The level comes from the
    retrieval's rerank span (F05-T33). Without T33's paid level, every case reranks locally, so the sides always
    match.
  - **Sweep cases:** a case is swept only when all its expected sources are in both versions. A case expecting a
    new document is chosen by the short run anyway. A removed document gives a full run.
  - **A sweep that fails** fails the short run (exit 1, stored with `passed` false, never linked), like a missed
    target.
  - **`APP_ENV=local` activation:** still ungated.
  - **A `--models` mirror:** another `model_config_version`, so a full run with that reason.
- **A separate alert kind for the weekly full run (`eval_regression_full`):** with one kind, the next night's
  passing subset run would close a regression only the whole set sees. The cost is a value added to the
  `alert_states` CHECK, in the same migration.
- **The weekly full run is `rag_evals --nightly --full`, stored as a `nightly` run:** it is the same kind of run
  (the active version, the API's models file, an alert and no block), so `/dash/evals`' live block shows it as the
  newest live run on its day, with no new run kind. It reserves against `EVAL_RUN_BUDGET_USD`, as the owner asked
  (no new cap).
- **Both units take the VPS lock:** an eval process takes about 3.3 GB beside the API's 2.2 GB and Ollama's 1.35 GB
  (F05-T30), so two evals at once would not fit even with the swap.
  - Each unit waits up to `DEPLOY_LOCK_WAIT`.
  - A deploy or ingest waiting behind the weekly full run (about 2.0 to 2.3 h at its 10 s pause) still gets the
    lock within its 3 h.
  - An ingest with a full run that waits behind the weekly run, while a deploy also waits, may not fit. That ingest
    fails and is started again by hand. This is an accepted risk, in `residual-risk.md`.
- **No new dependency. Libraries checked:**
  - LangSmith's `evaluate` (installed 0.14.17, `langsmith/evaluation/_runner.py`) runs a dataset or a list of
    examples the caller picks. It records dataset versions and splits, but has no rule that picks examples from a
    corpus diff.
  - Ragas, DeepEval and promptfoo (not installed; from their documentation) also evaluate the dataset they are
    given. promptfoo's cache reuses outputs keyed by prompt, provider and variables, which is not an activation
    rule.
  - `pytest-testmon` selects tests by code coverage, not by data.

  The selection is a set rule over our own stored data, so it stays our code.
- **No ADR:** the decision fails the "hard to reverse" test. `--full` or a threshold of 0 brings back today's
  behavior at no cost. The rule lives in LLD 6.1 and 6.12.
- **Corpus posts:** LLD 6.12 asks a task that changes a rule a corpus post states to update that post. These
  posts change:
  - `evals-pre-release-and-nightly-runs-en/pt`;
  - `evals-the-activation-gate-en/pt`;
  - `evals-reading-the-evals-page-en/pt`;
  - whichever of `how-the-site-works`, `reading-the-dashboard` and `understanding-the-code-backend` state the
    nightly subset or "every version gets a full run" (checked with grep at implementation).

  The owner reviews the text (`reviewed_by_owner`). This corpus change is more than a few documents, so it goes
  live on a full run.

**Owner's decisions (2026-12-23; 1, 3 and 4 as the plan recommended, 2 as option C):**

1. **`SHORT_RUN_MAX_DOCUMENTS` is 4** (two en/pt pairs, the size of the FAQ review). It has no measured basis yet,
   so it is revisited with AC2's recorded times. Four of the most-cited documents give about 60 cases, roughly 20 to
   25 minutes; a short run that close to AC2's 30 minutes shows in that record. Rejected: 2 (the FAQ review would
   be full), 6 (a short run near half the set), a cap on chosen cases (not the owner's framing, and no basis
   either).
2. **Option C for what follows a short run (2026-12-23).** The owner rejected a nightly full run as too costly. A
   full run after F05-T33's paid reranker is estimated at about US$0.28 to 0.38: the agent about US$0.15 (F03-T08's
   run 14, US$0.193 in all, less the judge), the eval judge up to about US$0.04 to 0.095, the reranker about US$0.09
   to 0.13 (not measured yet). Every night, that is about US$8 to 11 a month.
   - The nightly run keeps the subset, `NIGHTLY_RUN_BUDGET_USD` US$0.05 and `NIGHTLY_EVAL_PAUSE` 30 s (about
     US$0.03 to 0.04 a night).
   - Short runs add the retrieval sweep. `SWEEP_MRR_DROP_MAX` is 0.05, the rule of the project's local retrieval
     checks (F03-T08, F05-T14, F05-T21). Context relevancy is left out, so the sweep makes no judge call. It is
     about 2 × 76 rerank calls, about US$0.05 with T33's paid reranker, and a few minutes.
   - A weekly full run (`WEEKLY_EVAL_SCHEDULE` Sundays 05:00 UTC, after the nightly run and retention) reserves
     against `EVAL_RUN_BUDGET_USD`. `WEEKLY_EVAL_PAUSE` is 10 s, pre-release run 11's pause. At 20 to 25 s a case on
     the VPS, that keeps the run at about 2.0 to 2.3 h, inside the 3 h lock wait; 20 s would take about 3 h, and
     30 s about 3.3 to 3.6 h.
   - Cost: about US$2.5 to 3 a month for the nightly and weekly runs, plus each short run and its sweep.
   - Rejected: a nightly full run (about US$8 to 11 a month), and a full run after each short-run activation (the
     same cost as a full run per corpus change).
3. **The FAQ review's version goes live on the forced full run.** No version is active in production, F05-T33
   changes `model_config_version` and no stored run has fingerprints yet, so a short run is impossible for it.
   That full run is made with T31's code deployed, so its linked run stores fingerprints. The first short run in
   production is the next small corpus change, which AC2 measures. The FAQ activation leaves T31's "Blocks" line
   in `task.md` (F05-T33 blocks it). Rejected: activating a version from before PR #346 first, which costs an
   extra full run and an image built before #346.
4. **AC1 says "base set"** in place of "smoke set" (`task.md`), with no change of meaning: the smoke run is the
   deploy's one golden question (F05-T05, `evals/smoke.yaml`).

## Files and interfaces

- `packages/core/src/rag_core/evals/scope.py` (new):
  - `Fingerprints(ruler: str, cases: Mapping[str, str])`;
  - `fingerprints(eval_set, evals: EvalConfig) -> Fingerprints`;
  - `Baseline(version, embed_model_tag, documents: Mapping[str, str], run: LinkedRun)`;
  - `Scope(kind: Literal["short", "full"], reasons, changed_documents, new_documents, changed_cases, cases:
    CaseSubset | None)`;
  - `choose_scope(candidate_documents, candidate_tag, baseline: Baseline | None, eval_set, base_set, current:
    Fingerprints, model_config_version, judge_model, max_documents) -> Scope`;
  - `missing_cases(scope, asked: Collection[str]) -> list[str]`.
- `packages/core/src/rag_core/evals/sweep.py` (new): `sweep(eval_set, active, candidate, wiring, langs) ->
  SweepResult` (the retrieval layer's search and rerank, no judge, per case on each version) and
  `sweep_passed(result, mrr_drop_max) -> bool`.
- `packages/core/src/rag_core/evals/nightly.py`: `load_nightly` unchanged, also called for a sized run and a gated
  activation. `nightly_alert` takes the alert kind (`eval_regression` or `eval_regression_full`) and the active
  version's short run id.
- `packages/core/src/rag_core/evals/runner.py`:
  - `SHORT` run kind;
  - `RunReport.scope` and `RunReport.sweep` (the run fails when the sweep fails);
  - `save(...)` takes the fingerprints, stores them and links a passing `pre_release` or `short` run;
  - `report_lines` prints the scope line.
- `packages/core/src/rag_core/evals/config.py`: `EvalConfig.short_run_max_documents` and `sweep_mrr_drop_max`.
  `budget()` gives a short run and a weekly full run `EVAL_RUN_BUDGET_USD`.
- `packages/core/src/rag_core/ports/__init__.py`:
  - `RunKind` adds `"short"`, and `AlertKind` adds `"eval_regression_full"`;
  - `EvalRunRow.fingerprints`;
  - `LinkedRun.run_kind`, `LinkedRun.fingerprints` and `LinkedRun.swept_version` (`metrics.sweep.active_version`);
  - `CorpusStore.document_hashes(version) -> dict[str, str]`;
  - `CorpusStore.run_cases(run_id) -> frozenset[str]`.
- `packages/core/src/rag_core/adapters/pgvector_store.py` and `eval_store.py`: the reads, and the insert with
  `fingerprints`.
- `packages/core/src/rag_core/ingest/pipeline.py`: `ActivationGate` gains what the scope rule needs (eval set,
  base set, current fingerprints, `max_documents`). `activation_refusal` takes the candidate's and active's
  documents and tags and the short run's cases. `activate` reads them only when the linked run is `short`.
- `apps/ingest/src/rag_ingest/__main__.py`: `_gate` loads the base set and computes the fingerprints.
- `apps/evals/src/rag_evals/__main__.py` and `wiring.py`:
  - `--full`;
  - the scope chosen after `open_run`, before any model call;
  - `RunConfig.run_kind` becomes `short` for a short run;
  - `--nightly --full` runs every case against `EVAL_RUN_BUDGET_USD` and alerts as `eval_regression_full`.
- `apps/dashboard/data/models.py` and `apps/dashboard/data/migrations/0015_eval_run_short_and_fingerprints.py`.
- `apps/dashboard/pages/eval_runs.py` (`previous_run`'s kinds), `pages/evals.py` (header),
  `pages/templates/pages/eval_live.html`, the header template and `locale/pt/LC_MESSAGES/django.po`.
- `infra/systemd/zorzo-nightly-eval.service`, and the new `zorzo-weekly-eval.service` and `.timer`.
- `config/evals.yaml`: `short_run_max_documents: 4` and `sweep_mrr_drop_max: 0.05` (owner's decisions 1 and 2),
  with their reasons in the file's comments.
- The corpus posts named in "Decisions".
- `residual-risk.md` in this task folder (implementation PR): what the sweep misses, caught within a week by the
  weekly full run, and an ingest that may time out behind the weekly run.
- `apps/evals/AGENTS.md` ("Commands", "Costs") and `infra/AGENTS.md` if it names the nightly run's length.

## Existing tests that change

- `tests/evals/test_harness.py`: "the nightly mode refuses another version, models file, dataset or layer" now
  accepts `--full`. Existing `--version` tests keep the full run: their databases have no fingerprinted baseline.
  "a run stores per-language metrics" asserts `scope.kind == "full"` once, so a silent short run can't pass them.
- `tests/evals/test_nightly.py`: the alert message test adds the short run case.
- `tests/infra/test_systemd_units.py`: the nightly `ExecStart` with `flock`, and its `TimeoutStartSec`.
- `tests/ingest/test_ingest.py`: `seed_run` gains `run_kind`, `fingerprints` and seeded `eval_results`. The
  existing defaults keep today's tests as they are.
- `tests/dashboard/test_evals_page.py`: the live block's sentence.
- `tests/schema/test_migrations.py`: its `eval_runs` column list gains `fingerprints`, and cases check the new
  `run_kind` and alert kind values.

## Data change

The migration (above) has no backfill: runs stored before it keep `fingerprints` null, so the first sized run
after the deploy is a full run (decision 3). No domain file is renamed.

## Updated documents

- `docs/lld.md`:
  - Header: date 2026-12-23.
  - Section 4 "Data": the `eval_runs` row (`run_kind` `short`, the `fingerprints` column) and the `alert_states`
    row (`eval_regression_full`).
  - Section 6.1 "Corpus version":
    - "most recent stored run" now spans full and short runs;
    - new rule for a linked short run, recomputed at activation, with its sweep against the version active then.
  - Section 6.10 "Alerts": the kind `eval_regression_full`, from the weekly full run.
  - Section 6.12 "Eval run":
    - "Retry": short runs retry;
    - "Pass": short runs and the weekly full run are stored, and short runs are linked;
    - "Nightly run": `--full` accepted, the subset is also the short run's base set, new "Weekly full run",
      the alert names the short run, alert only, one eval process at a time under the VPS lock;
    - new item "Short run" (baseline, documents, fingerprints, cases, retrieval sweep, report).
  - Section 7 "Background processes": "Ingest" runs the sized pre-release run, "Nightly eval" runs under the VPS
    lock, and the new "Weekly full eval" row.
  - Section 8 "Dashboard pages":
    - "Evals figures": a short run's header, and the previous version's run may be short;
    - "Live results": the sentence;
    - "Evals trend": a short run is never a point.
  - Section 9 "Values and configuration":
    - new: `SHORT_RUN_MAX_DOCUMENTS` 4, `SWEEP_MRR_DROP_MAX` 0.05, `WEEKLY_EVAL_SCHEDULE` Sundays 05:00 UTC,
      `WEEKLY_EVAL_PAUSE` 10 s;
    - `NIGHTLY_RUN_BUDGET_USD`: the weekly full run reserves against `EVAL_RUN_BUDGET_USD` instead;
    - `DEPLOY_LOCK_WAIT`: the nightly and weekly units wait for it too.
- `docs/hld.md`:
  - Header: date 2026-12-23.
  - Section 5, "Eval job" row: the sized pre-release run, the subset every night and the whole set once a week.
  - Flow 6.3 "Corpus ingestion and activation": the evals sized to the change, the retrieval check and the weekly
    run, with a pointer to LLD 6.12 "Short run".
