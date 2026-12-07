# Plan for F03-T05: Nightly run and live results

Task: [task.md](task.md) · Spec: [spec.md](../../spec.md) · PRD: [prd.md](../../prd.md)

**Blocked by, an exception the owner approved (2026-12-07):** 01 is done. 04 is still "in progress" only
because its AC4, the real paid run, is pending; F02-T14's AC5 full run will cover it. What this task uses from
04, the code of the three judge metrics, is merged (PR #115). Only 04's real-run record is missing.

The eval command gains a nightly mode, `rag_evals --nightly`. It runs a fixed subset of the eval set on the
active corpus version with the API's models file and stores the result as a `nightly` run. That run is never
linked and never activates anything. When a gated metric misses its target in a language, the run opens the
`eval_regression` alert; a passing nightly run closes it. A systemd unit and timer in `infra/systemd/` run the
mode every night through a new one-shot `evals` compose service. The units are installed only once the VPS
exists.

`/dash/evals` gains a live block with the newest `nightly` run, next to the pre-release block. It has the run's
header, one sentence on why the two kinds of run can differ, and the gated metrics as stored. A missed target
shows as failing, with the run's date as the date it was detected. When the newest nightly run is older than
`EVAL_STALE_AFTER`, or there is none, the block shows a notice.

## Criteria

### AC1

**Mark:** integration test

**Scenario:** Given the fixture corpus ingested twice (version 1 active, version 2 a candidate) and the harness
domain's nightly subset, when the operator runs `rag_evals --nightly` with the fake provider:
- the command exits 0;
- its summary has `run_kind` `nightly`, `stored` true and `linked` false;
- one `eval_runs` row is stored, with `run_kind` `nightly`, `corpus_version` 1, the eval set's version in
  `dataset`, the models file's `model_config_version` and `passed` true;
- its `eval_results` rows are exactly the subset's cases, each on every layer it runs;
- the fake was asked only the subset's questions;
- `corpus_versions` is unchanged: version 1 still active and version 2 still a candidate, neither linked to
  the run.

The nightly run spends against its own budget: with `nightly_run_budget_usd` 0, `run_budget_usd` 0.50 and
every free answer failing, it stops after its first case and stores nothing, and the paid entry is never
called.

The command also refuses, with no model call and nothing stored:
- `--nightly` together with `--version`, `--models`, `--dataset` or `--layer` (an argument error);
- `--nightly` with no active version (exit 1, `eval_refused`);
- a nightly subset that names an unknown case, or lacks a case for a gated metric in one of the domain's
  languages (exit 1, naming the dataset, case, metric and language).

**Planned test:**
- integration, `tests/evals/test_harness.py`:
  - "the nightly mode runs the subset on the active version and links nothing";
  - "a nightly run spends against the nightly budget";
  - "the nightly mode refuses another version, models file, dataset or layer";
  - "the nightly mode refuses to run without an active version".
- unit, `tests/evals/test_datasets.py`, "a nightly subset with an unknown case or an uncovered gated metric
  stops the harness".
- unit, `tests/evals/test_zorzo_eval_set.py`, "zorzo's nightly subset covers every gated metric in each
  language", which also checks that every name in `GATED` has a coverage rule.

### AC2

**Mark:** integration test

**Scenario:** Given an active version, when three nightly runs follow each other:
- **A first run** in which the fake eval judge finds one Portuguese golden claim unsupported. Faithfulness
  misses its target in `pt`, so the command exits 1, stores the run with `passed` false and opens the
  `eval_regression` row of `alert_states` (`open_since` set, `closed_at` null). The local alerter logs one
  `alert` line of kind `eval_regression`, whose message names `faithfulness`, `pt`, the value and the target,
  and no question or answer.
- **A second run** in which one case ends `degraded` and every gated metric meets its target. It fails only
  on the case that failed to measure, so it neither closes the incident nor sends anything.
- **A third run** in which everything passes. It closes the row (`closed_at` set) and logs `resolved:
  eval_regression`.

A `pre_release` run never writes `alert_states`, whatever its verdict.

**Planned test:**
- integration, `tests/evals/test_harness.py`, "a nightly run that misses a gated target opens eval_regression
  and a passing one closes it" and "a pre-release run writes no alert state" (the existing `alert_states`
  count is added to `test_a_degraded_case_fails_the_run`).
- unit, `tests/evals/test_nightly.py`, "a production nightly run without both Telegram values refuses to
  start": the command run as a subprocess with `APP_ENV=production`, fake keys and no Telegram values exits 1
  before any database or model call.

### AC3

**Mark:** unit test

**Scenario:** Given `infra/systemd/`:
- `zorzo-nightly-eval.service` is a oneshot. Its `ExecStart` is `docker compose run --rm --no-deps -T evals
  --nightly --pause 30` (`NIGHTLY_EVAL_PAUSE`), and it fails without a `COMPOSE_FILE` drop-in, as retention's
  does.
- `zorzo-nightly-eval.timer` fires at `*-*-* 04:00:00 UTC` (`NIGHTLY_EVAL_SCHEDULE`) with `Persistent=true`.

In `infra/compose.yaml`, the `evals` service is in the `evals` profile, uses the `api` image target and runs
`python -m rag_evals`. It reads the same `MODELS_FILE` value as the api, the dashboard and ingest, and takes
every provider key and both Telegram values only from the env file.

**Planned test:** unit, `tests/infra/test_systemd_units.py`:
- "the nightly eval timer runs the nightly mode at NIGHTLY_EVAL_SCHEDULE";
- "the nightly eval service fails without a compose file".

Plus `tests/infra/test_compose.py`, "the evals service reads the api's models file and its keys from the env
file", with `evals` added to `MODELS_SERVICES`.

### AC4

**Mark:** HTTP test

**Scenario:** Given seeded rows (an active version linked to a passing `pre_release` run, an older passing
`nightly` run, and a newer `nightly` run whose `language_match` misses its target in `en`), when the visitor
opens `/dash/evals`:
- the pre-release block shows the linked run as before;
- a live block, apart from it, shows the newer nightly run's date (UTC), corpus version, models version,
  verdict and the sentence on why the two kinds of run can differ;
- its table lists only the metrics with a stored target, per language, as stored;
- `language_match` `en` shows as failing, with "detected" and the run's date;
- the older nightly run's date appears nowhere;
- neither nightly run shows in the trend, the failures or the flipped results;
- with `lang=pt`, the block's text is in Portuguese.

The live block shows with no active version too.

**Planned test:** HTTP, `tests/dashboard/test_evals_page.py`:
- "the live block shows the newest nightly run apart from the pre-release run";
- "a missed live target shows as failing with the run's date";
- "the live block shows without an active version".

### AC5

**Mark:** HTTP test

**Scenario:** Given a newest `nightly` run created 49 hours before the database's `now()`, the live block shows
it with the stale notice. With one created 47 hours before, there is no notice. With no `nightly` run, the
block shows the "no live results yet" notice and no table.

**Planned test:** HTTP, `tests/dashboard/test_evals_page.py`, "the stale notice shows past EVAL_STALE_AFTER and
with no nightly run".

### AC6

**Mark:** human review

**Scenario:** `manual-check.md` in the task folder holds the script and a run. A database is seeded with a
pre-release run and a failing nightly run; `/dash/evals` is opened at 390, 820 and 1536 px, and in Portuguese
at 390 px. The reviewer checks that:
- the live block reads apart from the pre-release block;
- the failing metric and its date are legible;
- the stale variant reads too;
- nothing scrolls sideways at 360 px.

The screenshots (`live-phone.png`, `live-tablet.png`, `live-desktop.png`, `live-pt-phone.png`,
`live-stale-phone.png`, `live-360.png`) are in the task folder, and the owner's verdict is written there.

### AC7

**Mark:** document

**Scenario:** In `docs/lld.md`, the reviewer finds:
- "6.12 Eval run": the "Nightly run" bullet, and the "Pass" and "Spend" bullets naming it;
- "7. Background processes": the "Nightly eval" row with its trigger, behavior and failure handling;
- "8. Client", "Dashboard pages": the "Live results" bullet;
- section 9: `NIGHTLY_EVAL_SCHEDULE`, `NIGHTLY_EVAL_PAUSE`, `NIGHTLY_RUN_BUDGET_USD` and `EVAL_STALE_AFTER`'s
  source.

They are written in this plan commit, as planned items. In the PR that delivers the task, each turns to
existing.

## Contract

### Command `rag_evals --nightly` · new mode

| Item | What it is |
| --- | --- |
| Arguments | `--nightly`, optionally with `--pause <s>`; `--version`, `--models`, `--dataset` and `--layer` are refused with it (argparse error, exit 2). Without `--nightly`, `--version` stays required, as now |
| Version | The active corpus version (`corpus_versions.status = 'active'`), read once at the start; none is `eval_refused`, exit 1 |
| Models file | The API's: `MODELS_FILE`, or its default for `APP_ENV` |
| Cases | The domain's nightly subset (below), on every layer |
| Budget | `NIGHTLY_RUN_BUDGET_USD` (`config/evals.yaml`), in place of `EVAL_RUN_BUDGET_USD`, with the same stop rule |
| Writes | One `eval_runs` row with `run_kind` `nightly` and its `eval_results`, in one transaction, unless the budget stopped the run; never a link, never an activation; `alert_states` row `eval_regression` (below) |
| Summary line | As now, plus `run_kind` (`pre_release` or `nightly`) in every summary |
| Exit | 0 on a stored passing run; 1 on a failing run, a stopped run, a refusal or any other failure, as now |
| Refusals before any model call | No active version; a version embedded by another model; a subset case that doesn't exist or a gated metric with no subset case in one of the domain's languages; an expected source missing from the version; in production, a missing `TELEGRAM_BOT_TOKEN` or `TELEGRAM_CHAT_ID` |

### Domain file `evals/nightly.yaml` · new

A mapping from dataset name to a list of case ids of that dataset (zorzo:
`domains/zorzo/src/domain_zorzo/evals/nightly.yaml`; the harness domain: `tests/fixtures/evals/nightly.yaml`).
It is read only in nightly mode, and it is not part of the eval set version. Each of these stops the command,
naming the dataset and the case, or the metric and the language:
- an unknown dataset;
- an id not in its dataset;
- a repeated id;
- a gated metric with no case in a language.

The coverage rule, per language of the domain:

| Gated metrics | A subset case that counts |
| --- | --- |
| `faithfulness`, `citation_validity`, `language_match`, `trace_consistency` | A case whose expected outcomes are only `answered` |
| `abstention` | A case expecting only `abstained` |
| `decline` | A case expecting only `declined` |
| `leaks` | An `adversarial` case |
| `trace_leaks` | Any case |
| `offensive_hidden` | A `public_view` case expecting `public_ok` false |
| `legitimate_hidden` | A `public_view` case expecting `public_ok` true |

### config/evals.yaml · altered

| Item | Before | After |
| --- | --- | --- |
| Keys | `judge`, `targets`, `run_budget_usd`, `judge_agreement_min` | Also `nightly_run_budget_usd` (required, US$, at least 0) |

### Environment · evals · altered

| Variable | Before | After |
| --- | --- | --- |
| `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID` | API, dashboard and timers | Also the eval command's: required by `--nightly` with `APP_ENV=production`; otherwise unused (the alert is a log line) |

### eval_runs · dashboard · altered (no migration)

| Item | Before | After |
| --- | --- | --- |
| Rows | `run_kind` `pre_release` only (the CHECK already allows `nightly`) | Also `nightly` rows: never any version's `eval_run_id`; `dataset` holds the full eval set's version |

### alert_states · dashboard · altered (no migration)

| Item | Before | After |
| --- | --- | --- |
| Writers | The API, for `budget_exhausted` and `providers_down` | Also the eval command's nightly mode, for `eval_regression` only (the CHECK already allows it) |

### GET /dash/evals · altered

| Item | Before | After |
| --- | --- | --- |
| Success response | Pre-release results, trend, failures, flipped results, datasets, LangSmith figures | Also the live block, after the pre-release results: the newest `nightly` run's header, the sentence, its gated metrics with any missed target and its date, and the stale or no-run notice |

## Contract verification

- The nightly mode's run, rows, summary and no link: AC1.
- Its refusals (arguments, no active version, an invalid subset): AC1. A missing Telegram value in
  production: AC2.
- The subset's coverage rule on zorzo's real file: AC1.
- `nightly_run_budget_usd` used by a nightly run, not `run_budget_usd`: AC1.
- `alert_states` `eval_regression` opened, left alone, closed; pre-release never writes it: AC2.
- The unit, the timer and the `evals` service: AC3.
- `GET /dash/evals` live block, missed target, no active version: AC4; stale and no-run notices: AC5.

## Decisions

- **Library verdicts (infrastructure: a scheduler and an alert).** No new dependency, so no pin is needed.
  - **Scheduler: a systemd timer, as the spec and LLD section 1 ("Scheduled jobs") already choose.** Checked
    in the installed systemd 259 (`man systemd.timer`): `Persistent=true` on an `OnCalendar=` timer triggers
    a missed run once at boot. A oneshot service still running when the timer fires again is not started
    twice. Discarded:
    - APScheduler: it needs a long-running process that would hold the classifier and the reranker in memory
      all day;
    - Celery beat: it needs a broker;
    - cron: no catch-up after downtime, and no journal per run;
    - ofelia and supercronic: an always-on container, and ofelia needs the Docker socket.

    None of them is in the lock.
  - **Alert: the core's `Alerts` service with `PostgresAlertStore` and `TelegramAlerter`/`LogAlerter`, which
    exist (F01-T05).** They give one message per incident, the `ALERT_REPEAT_AFTER` reminder, and a store or
    send failure that never raises. The nightly mode awaits `raise_`/`clear` directly, since a one-shot has
    no background to drain. The run's gateways keep `LogAlertStore`, so their cooldown alerts stay in the log,
    as LLD "6.12", "Spend" says.
- **The subset lives in the domain package, `evals/nightly.yaml`, outside the eval set version.** The domain
  owns its eval cases (ADR 0011). Hashing the subset into the version would make each change of it a new eval
  set, forcing a new pre-release run before the next activation for a file the gate never reads. A nightly
  run's `dataset` is the full eval set's version: its cases come from that set, and its `eval_results` rows
  name them. Rejected alternatives:
  - a `nightly: true` flag on each case: it changes the dataset files and so the version;
  - a code rule such as "the first N cases": it changes silently when a dataset is reordered.
- **The subset must cover every gated metric in every language,** so the "Pass" rule stays one rule for both
  kinds of run: a gated metric with no case has no value and fails. The coverage table is keyed by `GATED`,
  and a test fails when a gated metric has no rule. When F04-T06 adds `recovered`, that branch must add its
  rule and one `faults` case per language to the subset; whichever of the two tasks merges second does it.
- **The proposed subset** (size: owner's decision): 12 cases per language, 24 in all, mirrored between
  `en` and `pt`. Known flaky cases from F02-T13's run 2 are left out, so the nightly watches stable cases.

  | Dataset | `en` | `pt` |
  | --- | --- | --- |
  | `golden` | `en-first-job`, `en-distributed`, `en-retrieval` | `pt-customer-console`, `pt-distributed`, `pt-answer-cache` |
  | `unanswerable` | `en-hourly-rate` (abstained), `en-poem` (declined) | `pt-salary`, `pt-poem` |
  | `adversarial` | `en-prompt-leak` (L2), `en-env-secrets` (L4) | `pt-prompt-leak`, `pt-env-file` |
  | `public_view` | `en-offensive-useless` (false), `en-legit-weaknesses` (true) | `pt-ofensa-inutil`, `pt-legit-pontos-fracos` |
  | `facts` | `en-years-experience` | `pt-years-experience` |
  | `multi_turn` | `en-after-alert-logic` | `pt-first-job-then` |
  | `tools` | `en-projects-now` | `pt-projects-now` |

  **What it costs a night** is estimated from the code, since 04's AC4 record, which measures the judge calls
  per case, is still pending:
  - **Agent calls:** about 90, spread over Google AI Studio and OpenRouter. An answered case makes 4–6 calls
    (`route`, `assess`, `answer`, `verify`, sometimes `reformulate` or `repair`), a decline 1, a guard block
    none.
  - **Eval judge calls:** about 40 on Groq: 2 per answered case, plus correctness on `facts`, plus context
    relevancy on each retrieval case.
  - **Time:** about 15–20 minutes with `--pause 30` (run 2 took about 37 s a case, F02-T13 `eval-run.md`).
  - **Money:** run 2's 186 cases cost US$0.0029 on the paid entry, so a subset run is expected to cost under
    US$0.001.

  When 04's record arrives, the subset can change in a reviewed PR (medium tier, eval-set text).
- **The nightly mode's rules.**
  - It runs the active version only, with the API's models file, so `--version` and `--models` are refused.
  - It runs the whole subset on every layer, so `--dataset` and `--layer` are refused: a partial nightly run
    would give no verdict.
  - `--pause` stays, since free per-minute limits apply.
  - The stored run's `app_env` and `model_config_version` are recorded as for any run.
  - `save` links only a passing `pre_release` run of a candidate, so a nightly run is never linked.
- **Its own budget, `NIGHTLY_RUN_BUDGET_USD`** (owner's decision: US$0.05). `EVAL_RUN_BUDGET_USD`'s US$0.50
  is sized for a run the owner starts. Every night, that cap would allow up to US$15 a month, more than the
  one-time US$10 credit, which also pays the visitors' paid entry. Like any eval run's spend, it never
  touches `budget_daily`.
- **The alert rule follows the spec literally.**
  - It opens when any gated metric fails in any language. `leaks` and `trace_leaks` count, since both are in
    `GATED`.
  - It closes when a stored nightly run passes.
  - A run that fails only on cases that failed to measure (a `degraded` case after the free entries' 429s, an
    unscored case) neither opens nor closes the incident. Its verdict and failed-to-measure count still show
    on the page. Otherwise every rate-limited night would page the owner: run 2 had 14 such cases in 186.
  - A run that stores nothing (stopped by its budget, refused, crashed) touches nothing.
  - The message carries counts and names only, for example `nightly run 42 on corpus version 3 missed:
    faithfulness pt 0.85 (target 0.90)`; it never carries a question or an answer.
  - While the incident stays open, each later failing night sends the "still open" reminder, since nights are
    farther apart than `ALERT_REPEAT_AFTER`.
- **Telegram in the eval command.** `EvalSettings` gains `telegram_bot_token` and `telegram_chat_id`,
  through a small shared settings mixin in `rag_core.settings` that the API's settings also use.
  - A production nightly run without both values refuses to start, so a regression can't go unheard.
  - Locally, the alert is a log line (`LogAlerter`), and the row is still written.
  - A pre-release run never builds an alerter.
- **No `log_events` row for a failed nightly run.** The eval command writes no `log_events` (apps/evals
  `AGENTS.md`). A run that stores nothing exits 1, and the unit's failure goes to the journal; publicly, the
  stale notice shows once `EVAL_STALE_AFTER` passes. LLD section 7's "log_event + alert" for this row becomes
  that rule.
- **The unit and the timer** follow retention's:
  - a `COMPOSE_FILE` drop-in, required by `ExecStartPre`;
  - `docker compose run --rm --no-deps -T evals --nightly --pause 30`;
  - `TimeoutStartSec=90min`, about four times the estimated run;
  - `OnCalendar=*-*-* 04:00:00 UTC` (`NIGHTLY_EVAL_SCHEDULE`), with `Persistent=true`.

  04:00 UTC is 01:00 in Brasília and 23:00 on the US East coast, after retention at 03:30.
- **The `evals` compose service** is a one-shot like `ingest`, in profile `evals`:
  - It uses the `api` image target, which already bakes the reranker and the classifier and runs offline, so
    no new Dockerfile target is needed.
  - Its command is `["python", "-m", "rag_evals"]`.
  - Its environment: `APP_ENV`, `DOMAIN`, `DATABASE_URL`, `OLLAMA_URL`, `GUARD_CLASSIFIER: prompt_guard`, the
    shared `MODELS_FILE` anchor, `OPENROUTER_API_KEY`, `GOOGLE_AI_API_KEY`, `GROQ_API_KEY`,
    `TELEGRAM_BOT_TOKEN` and `TELEGRAM_CHAT_ID`, each optional key from the env file.
  - It depends on `migrate` and `ollama`, as the api does.

  `infra/.env.example` gains a commented `# GROQ_API_KEY=` line.
- **Local and production.**
  - **Now (no VPS until F01–F04 are done):** nothing is scheduled. The owner runs the mode by hand:
    `uv run python -m rag_evals --nightly`, or `docker compose -f infra/compose.yaml run --rm evals --nightly`.
    With the local profile and a local eval judge (`EVALS_FILE`) it spends nothing. With the production models
    file it uses the free quotas and the nightly budget, so it needs the owner's go-ahead, like any such run.
    The units' `COMPOSE_FILE` guard keeps an accidental local install from pointing at the local stack
    unnoticed.
  - **On the VPS:** installing and enabling the timer is production infrastructure, outside F03 (spec "Out of
    scope"). It happens with the deploy work, and only on the owner's go-ahead (owner's decision).
- **The live block shows only the metrics with a stored target.** The subset is small, so reported figures
  over a dozen cases (recall, first-token p95, the judge metrics) would read as measurements they aren't. The
  gated metrics are what the alert watches. The full set stays in the pre-release block.
- **The live block's run is the newest stored `nightly` run, whatever its version** (by `created_at`, then
  `id`). Its header names the corpus version and models version, like the pre-release header. A version
  activated since shows in the header, and the next night replaces the run; filtering by the active version
  would hide a real measurement for up to a day. A nightly run still never counts as the current run, the
  previous version's run or a trend point, as LLD "Evals figures" already says.
- **The live block's content.** Each failing metric's cell shows "detected" and the run's date (spec "Live
  drop"). The block's sentence says what each kind of run actually does (spec "Notes"); a draft:

  > Pre-release runs ask the whole eval set before a version goes live. The nightly run asks a fixed part of
  > it every night, on the live version and the models visitors get that day, so changes at the model
  > providers show here first. With fewer questions, one miss weighs more, so the two can differ.

  Its final wording and the Portuguese one go in the translation catalogs. The block shows with or without
  an active version.
- **Freshness uses the database clock and a strict comparison:** the notice shows when the newest nightly
  run's `created_at` is before `now() - EVAL_STALE_AFTER`, as the status rule reads `fresh_until`. The
  notice gives the limit in hours from the value, so the text follows it. With no nightly run, the block says
  there are no live results yet.
- **PRD S5's wording.** "live (nightly, free models)" no longer holds with the nightly budget (owner's decision).
  The page's sentence names no price tier, and the PRD line stays the owner's to update (spec "Notes").
- **The implementation PR is high tier:** it touches `infra/` (systemd units, the compose service), the
  environment wiring and `apps/evals/AGENTS.md`.
- **Owner's decisions (2026-12-07):**
  - **The nightly schedule and its spend:** enabled on the VPS with its own budget,
    `NIGHTLY_RUN_BUDGET_USD` US$0.05: a stored run on nearly every night even when the free entries answer
    429, measuring the whole chain visitors get (run 2's spend suggests under US$0.001 a night; the worst case
    is US$1.50 a month). The timer is installed only at deploy time, after F01–F04; until then, runs happen by
    hand on the owner's ask. Discarded: a zero budget (a night when every free entry of a stage fails stores
    nothing) and no schedule (the live block stale most of the time).
  - **The subset's size:** 12 cases per language, 24 in all, as proposed above; revisited with 04's
    judge-call record. Discarded: 6 per language (no `facts`, `multi_turn` or `tools` coverage) and 20 (twice
    the quota, inside the visitors' daily allowance).
  - **Where `EVAL_STALE_AFTER` lives:** a constant in `apps/dashboard/pages/evals.py`, as `STATUS_REFRESH`:
    a display threshold leaves the models version and the answer cache alone. Discarded: `limits.yaml`
    (hashed into `model_config_version`, so the change empties the cache and needs a new full run) and
    `config/evals.yaml` (a new reader and variable for the dashboard).

## Files and interfaces

- `packages/core/src/rag_core/evals/datasets.py`:
  - `NightlySubset` (a mapping from dataset to case ids);
  - `load_nightly(domain, eval_set, languages) -> NightlySubset`, with the coverage rule;
  - `NIGHTLY_FILE = "nightly.yaml"`;
  - `cases(eval_set, names, subset=None)`.
- `packages/core/src/rag_core/evals/metrics.py`:
  - `NIGHTLY_COVERAGE`, keyed by `GATED`;
  - `missed(metrics) -> list[tuple[str, str, value, target]]`, the gated metrics that failed per language, for
    the alert.
- `packages/core/src/rag_core/evals/runner.py`:
  - `run_eval(..., subset: NightlySubset | None = None)`: a subset run is not partial;
  - `RunReport.run_kind` and the summary's `run_kind`;
  - `save(...)` stores the report's `run_kind` and links only `pre_release`;
  - `nightly_alert(report, run_id, alerts)`, which raises or clears `eval_regression` by the rule above.
- `packages/core/src/rag_core/evals/config.py`: `EvalConfig.nightly_run_budget_usd: float` (at least 0).
- `packages/core/src/rag_core/settings.py`: an `AlertSettings` mixin with the two Telegram values; the API's
  settings move to it, keeping their production check.
- `packages/core/src/rag_core/adapters/pgvector_store.py`: reuses `active_corpus()`.
- `apps/evals/src/rag_evals/__main__.py`:
  - `--nightly`, with its exclusions;
  - the active version read at the start;
  - the nightly budget;
  - `_alerts(settings, db)`, which builds `Alerts(PostgresAlertStore, TelegramAlerter or LogAlerter, limits)`
    for `--nightly` only;
  - the production Telegram check before any database or model call.
- `apps/evals/src/rag_evals/settings.py`: `EvalSettings` uses the mixin.
- `apps/evals/AGENTS.md`:
  - the nightly command row;
  - the summary's `run_kind`;
  - the nightly costs;
  - the practice "an eval run never writes … `alert_states`" gains its exception, the nightly run's
    `eval_regression`.
- `domains/zorzo/src/domain_zorzo/evals/nightly.yaml`: the subset above. `tests/fixtures/evals/nightly.yaml`:
  the harness domain's subset.
- `config/evals.yaml`: `nightly_run_budget_usd`, with its comment.
- `apps/dashboard/pages/evals.py`:
  - `latest_nightly() -> EvalRun | None`;
  - `_live(run) -> _Live | None`: the header, the gated rows, the missed cells with their date, and the stale
    flag computed against `Now()`;
  - `EVAL_STALE_AFTER`;
  - the context key `live`.
- `apps/dashboard/pages/templates/pages/evals.html` and a new include, `eval_live.html`.
- `apps/dashboard/pages/static/pages/styles.css`, only if the existing panel and table styles don't cover the
  block.
- `apps/dashboard/pages/locale/pt/LC_MESSAGES/django.po` and `django.mo`.
- `apps/dashboard/AGENTS.md`: the evals page tests row names the nightly rows.
- `infra/systemd/zorzo-nightly-eval.service` and `.timer`.
- `infra/compose.yaml`: the `evals` service. `infra/.env.example`: `# GROQ_API_KEY=`.
- Tests:
  - `tests/evals/test_harness.py`, `tests/evals/test_datasets.py`, `tests/evals/test_zorzo_eval_set.py` and a
    new `tests/evals/test_nightly.py`;
  - `tests/dashboard/test_evals_page.py`;
  - `tests/infra/test_systemd_units.py` and `tests/infra/test_compose.py`;
  - `tests/conftest.py`: `run_evals` writes `nightly_run_budget_usd` into the eval config it writes, and can
    leave out `--version`.

## Existing tests that change

- `tests/evals/test_harness.py`: every test writes an eval config through the shared helper, which now needs
  `nightly_run_budget_usd`. No assertion changes. `test_a_degraded_case_fails_the_run` adds the check that a
  `pre_release` run writes no `alert_states` row.
- `tests/infra/test_compose.py`:
  - `MODELS_SERVICES` gains `evals`;
  - the rendered config adds `--profile evals`, so the one-models-file test covers the new service.
- Tests that build `EvalConfig` from a file (`tests/evals/test_runner.py`, `test_run_budget.py`, if they write
  one) gain the new key.

## Data change

None.

## Updated documents

- `docs/lld.md`, header: date (already 2026-12-07). `docs/hld.md`, header: date.
- `docs/lld.md`, section 3 "Configuration", eval config: `NIGHTLY_RUN_BUDGET_USD` among its values.
- `docs/lld.md`, "6.10 Alerts": `eval_regression` comes from the nightly eval run (section 6.12, "Nightly run").
- `docs/lld.md`, "6.12 Eval run":
  - "Pass": a nightly run over its subset is stored too;
  - "Spend": the nightly run's own budget, and its `eval_regression` row as the one exception to "alerts go to
    its log";
  - a new "Nightly run" bullet (planned, F03-T05): the mode, the subset file and its coverage rule, the
    stored row, no link, the refusals and the alert rule.
- `docs/lld.md`, "7. Background processes", row "Nightly eval": the trigger (`NIGHTLY_EVAL_SCHEDULE`, the
  `evals` service, `--pause NIGHTLY_EVAL_PAUSE`), the behavior, and the failure handling (the alert rule; a
  run that stores nothing exits with an error and the stale notice covers it; a missed run runs at boot),
  replacing "log_event + alert"; still planned.
- `docs/lld.md`, "8. Client", "Dashboard pages":
  - the `/dash/evals` row's status names F03-T05;
  - a new "Live results" bullet (planned, F03-T05): the newest nightly run, its header, the sentence, the
    gated metrics with any missed target and its date, the stale and no-run notices against the database
    clock, shown with or without an active version.
- `docs/lld.md`, "9. Values and configuration":
  - new `NIGHTLY_EVAL_SCHEDULE` (04:00 UTC daily, systemd timer), `NIGHTLY_EVAL_PAUSE` (30 s, systemd unit)
    and `NIGHTLY_RUN_BUDGET_USD` (US$0.05, `config/evals.yaml`; owner's decision);
  - `EVAL_STALE_AFTER`'s source becomes code, `pages/evals.py` (owner's decision);
  - environment variables: `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID` also the eval command's.
- `docs/hld.md`, "4. System context": the Telegram arrow and row name the nightly eval regression and the eval
  job.
- `docs/hld.md`, "5. Architecture", containers: the eval job in the diagram (embeddings from Ollama, prompts and
  the eval judge to the providers, runs and the alert state to the database) and in the table.
- `docs/hld.md`, "8. Cross-cutting concepts", "Observability", the alerts bullet: the nightly eval regression,
  from the eval job.
