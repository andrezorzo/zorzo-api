# Plan for F02-T15: Eval runs off the free quota

Task: [task.md](task.md) · Spec: [spec.md](../../spec.md) · PRD: [prd.md](../../prd.md)

Blocked by 14, which is done. The F02 spec predates this task (opened on 2026-12-07 by the owner); the task's
"Decisions owned" and the owner's "A + B" decision of 2026-12-07 (T14's `owner-decisions.md`) are what this plan
executes.

Three changes:

- **Paid entry first in eval runs.** The eval config gains a switch, `paid_first` (`EVAL_PAID_FIRST`). With it on
  and a budget above 0, an eval run's agent gateway calls each stage's paid entry first, then the free entries in
  the chain's order when the paid one fails. This covers pre-release runs, partial runs and nightly runs. The
  models files don't change, so the API's chains keep T14's order and a run's `model_config_version` stays the
  API's, which the activation gate needs.
- **A new eval judge.** It moves off Groq's free quota to a paid OpenRouter model that no chain holds.
- **An agreement check.** A new command runs the judge over a sample André labels and reports the agreement.
  Its result is recorded in this folder and written to the judge's `agreement`.

Then T14's AC5 run is repeated with this setup (AC3). No API route, table or stream event changes.

## Criteria

### AC1

**Mark:** document, backed by integration and unit tests. Calling the real judge on the sample is billable:
about 32 calls, well under US$0.01, reserved against `run_budget_usd` (US$0.50). It runs only with the owner's
go-ahead at implementation.

**Scenario:** Given `domains/zorzo/src/domain_zorzo/evals/judge_sample.yaml`, drafted by Claude and labeled by
André (`labeled_by_owner: true`, a label on every claim, passage and correctness item), and `config/evals.yaml`
naming the new judge, when the operator runs `python -m rag_evals.agreement` with the production keys, then
`judge-agreement.md` in this folder records:
- the judge (`<provider>/<model>`, price, structured outputs or JSON mode);
- the sample's version;
- the date, the commit and the command;
- the agreement overall, per judgment and per language, each with its label count `n`;
- the verdict against `JUDGE_AGREEMENT_MIN` and the calls' spend.

`config/evals.yaml` names that judge with `agreement` set to the overall value. If the agreement misses
`JUDGE_AGREEMENT_MIN`, the next candidate under "Decisions" is checked the same way, with the owner's go-ahead,
and the record holds both results. With the owner's go-ahead for about 32 free calls, the record also holds the
outgoing judge's agreement (Groq `qwen/qwen3.8-27b`) on the same sample, as a baseline.

**Planned tests:**
- Integration, `tests/evals/test_agreement.py` (fake OpenRouter as the judge, the harness domain's sample):
  - "the agreement is the share of the owner's labels the judge matches, overall, per judgment and per language";
  - "an agreement below JUDGE_AGREEMENT_MIN exits 1";
  - "a judge call that fails or doesn't validate fails the check, naming the item";
  - "a paid judge reserves against the run budget and the check stops when it's reached";
  - "the command writes nothing to the database".
- Unit, `tests/evals/test_datasets.py`, "a judge sample with a missing label, not labeled by the owner, a repeated
  id, an undeclared language or a judgment missing in a language stops the command".
- Unit, `tests/evals/test_zorzo_eval_set.py`:
  - "zorzo's judge sample covers each judgment in each language and every item is labeled";
  - "the production eval judge draws on no free quota: it is paid, and no chain of config/models.yaml holds its
    model".

### AC2

**Mark:** integration test and unit test

**Scenario:** Given a test models file with a free entry and a paid entry in `route`, `answer` and `judge`, and
an eval config with `paid_first: true`:
- when a pre-release run (`rag_evals --version N`) runs on the fake provider, then:
  - every stage's first call of each case goes to the paid entry;
  - the free entries are never called while the paid one answers;
  - the run's spend stays within `run_budget_usd`;
  - the stored run's `model_config_version` equals the one computed from the same models file;
  - the summary has `paid_first` true and `spent_usd`.
- when the paid entry of `answer` fails (a 429, then a 500), then that call is answered by the stage's first free
  entry, and the case is measured.
- when a nightly run (`rag_evals --nightly`) runs, then it calls the paid entries first and reserves against
  `nightly_run_budget_usd`.
- with a budget of 0, the run walks the chain's order and the paid entry is never called.
- a stage-candidate run keeps the chain's order in its fixed stages.

In the API, `build_gateway` walks the free entries first, as before. `config/models.yaml` is unchanged in the
task's diff (T14's order).

**Planned tests:**
- Unit, `tests/core/test_gateway.py`:
  - "a paid-first gateway calls the paid entry first and falls to the free entries in order when it fails"
    (`complete`);
  - "a paid-first stream falls to the free entries only before the first token";
  - "a paid-first gateway whose paid reservation doesn't fit calls the free entries, with no fallback reason";
  - "the API's gateway walks the free entries first" (`build_gateway`).
- Integration, `tests/evals/test_harness.py`:
  - "a pre-release run with paid_first calls each stage's paid entry first, within its budget";
  - "a failing paid entry falls to the free entries and the case is measured";
  - "a nightly run with paid_first calls the paid entries first against the nightly budget";
  - "with a zero budget a paid_first run keeps the chain's order and spends nothing";
  - "a stage-candidate run keeps the chain's order in its fixed stages" (in `tests/evals/test_stage_candidate.py`).
- Unit, `tests/evals/test_zorzo_eval_set.py`, "the production eval config has paid_first on".

### AC3

**Mark:** document. This is a real billable run with the production keys, run only with the owner's go-ahead.
Its cost is capped by `run_budget_usd` (US$0.50), against an estimate of about US$0.10.

**Scenario:** Given AC1's judge, with its recorded agreement at or above `JUDGE_AGREEMENT_MIN`, and AC2's code
merged with `paid_first: true`, the operator runs `APP_ENV=production DOMAIN=zorzo DATABASE_URL=<local database>
python -m rag_evals --version N --pause 10` on the candidate version. That is version 4, or a version freshly
ingested from `main` if the corpus changed since; the owner picks at the run. Then `eval-run.md` in this folder
records the run in the format of T14's `eval-run.md`:
- the command, the commit, the corpus and eval set versions and the eval judge;
- the start and end times (UTC);
- the OpenRouter key's usage before and after, and the summary's `spent_usd`;
- the summary (`cases`, `partial`, `passed`, `stopped`, `stored`, `run_id`, `linked`);
- the gated metrics that failed, if any;
- the cases that failed to measure (the task's goal is none), each with its cause;
- the nightly cost projected from this run (under "Decisions", nightly budget).

Version N is activated through `rag_ingest --activate-version N` only if the run passes. A failure whose causes
are outside this task, such as the public-view judgments the owner left out on 2026-12-07, is recorded with its
causes for a later task. The reviewer checks the record against the summary line.

## Contract

No API route, table or stream event changes.

### config/evals.yaml · altered

| Item | Before | After |
| --- | --- | --- |
| `paid_first` | – | New, optional bool, default false (`EVAL_PAID_FIRST`); production: true |
| `judge` | `provider: groq`, `model: qwen/qwen3.8-27b`, free, `structured_outputs: false`, `agreement: null` | `provider: openrouter`, `model: mistralai/mistral-small-24b-instruct-2501` (or the next candidate if its agreement misses), `paid: true`, `price` (OpenRouter's public price, re-read at implementation; US$0.05 / US$0.08 per Mtok in F02-T14's round file), `structured_outputs` as its probe shows, `agreement`: the measured value |

The file stays outside `model_config_version`. OpenRouter is already a provider of `config/models.yaml`, so the
models config doesn't change.

### Command `python -m rag_evals` · altered

| Item | Before | After |
| --- | --- | --- |
| Gateway order | Free entries, then the paid one | With `paid_first` and a budget above 0, in pre-release, partial and nightly runs: the paid entry first, then the free ones in the chain's order. A stage-candidate run keeps the chain's order |
| Summary line | `run_kind`, version, eval set, cases, partial, passed, stopped, metrics, judge, stored, run_id, linked | Also `paid_first` (bool: the order the run used) and `spent_usd` (the run's settled paid spend, agent and judge) |

### Command `python -m rag_evals.agreement` · new

| Item | What it is |
| --- | --- |
| Arguments | None. The sample is the domain's `evals/judge_sample.yaml`; another judge is checked through `EVALS_FILE` |
| Reads | `DOMAIN`, `EVALS_FILE` (the judge, `JUDGE_AGREEMENT_MIN`, `EVAL_RUN_BUDGET_USD`), `MODELS_FILE` (the judge's provider), `LIMITS_FILE` (deadline, `TIMEOUT_JUDGE`, `REQUEST_COST_CAP_USD`), the judge prompts of the eval set; no database |
| Calls | One judge call per sample item, through the eval judge's gateway, as a run makes it |
| Budget | `EVAL_RUN_BUDGET_USD`, in memory; a reservation that doesn't fit stops the check |
| Writes | Nothing |
| Output | On stderr, one line per item (id, language, judgment, `matched <m>/<n>` or `FAIL <reason>`), never the item's text; the agreement per judgment and per language with `n`; the overall agreement and `agreement: passed` or `agreement: FAILED (<value> < <min>)`. On stdout, one line `{"agreement": {judge, sample, overall, n, by_judgment, by_language, min, passed, spent_usd, failed}}` |
| Exit | 0 when every item was judged and the overall agreement is at least `JUDGE_AGREEMENT_MIN`; 1 otherwise (below the minimum, a failed item, a budget stop, a refusal) |
| Refusals before any model call | The sample's own (below); the judge's provider without its key; in production, an NVIDIA provider (ADR 0017) |

### Domain file `evals/judge_sample.yaml` · new

A mapping with `labeled_by_owner` (must be true) and `items`, a list. Each item has:
- `id`, unique;
- `lang`, a language of the domain;
- `judgment`, one of `faithfulness`, `answer_relevancy`, `context_relevancy`, `correctness`;
- the judgment's inputs, with the owner's labels:

| Judgment | Inputs and labels |
| --- | --- |
| `faithfulness` | `claims`: each `{claim, passages: [text], label: bool}` (backed by its passages) |
| `answer_relevancy` | `question`, optional `earlier` (questions), `claims`: each `{claim, label: bool}` (addresses the question) |
| `context_relevancy` | `question`, `passages`: each `{passage, label: bool}` (relevant to the question) |
| `correctness` | `question`, `expected`, `claims` (texts), `label: bool` (the expected fact is stated) |

The command stops before any model call on any of these:
- a null or missing label;
- `labeled_by_owner` not true;
- a repeated id;
- an unknown judgment or field;
- an empty list;
- a language the domain doesn't declare;
- a judgment with no item in one of the domain's languages.

The harness domain has its own sample for the tests. The file is not part of the eval set version.

### eval_runs · dashboard · altered (no migration)

| Item | Before | After |
| --- | --- | --- |
| `judge_model` | `groq/qwen/qwen3.8-27b` | The new judge, `<provider>/<model>` |
| `metrics.judge_agreement` | null | The judge's measured `agreement` |

### Environment · evals · altered

| Variable | Before | After |
| --- | --- | --- |
| `OPENROUTER_API_KEY` | Required in production when a chain uses OpenRouter | Also the eval judge's key: required by the eval command and the agreement check in any environment (the judge's provider rule, `check_provider`) |
| `GROQ_API_KEY` | Required in any environment (the eval judge's) | Required only as a chain provider's key, in production |

## Contract verification

- The agreement command's result, per judgment and per language, and its exit below the minimum: AC1.
- Its refusals on an invalid sample: AC1.
- A failed judge call and the budget stop: AC1.
- It writes nothing: AC1.
- The production judge outside every free quota, with its agreement in `config/evals.yaml`: AC1.
- `paid_first`:
  - the paid entry first in every stage of pre-release and nightly runs, within their budgets: AC2;
  - the fallback to the free entries: AC2;
  - the chain's order with a zero budget and in a stage-candidate run: AC2;
  - the API's gateway unchanged: AC2.
- The summary's `paid_first` and `spent_usd`: AC2, and read in AC3's record.
- A stored run's `model_config_version` equals the API's: AC2. Its new `judge_model` and `judge_agreement`: AC3's
  stored run.
- The environment change: AC1's key refusal test (an existing test in `tests/evals/test_warm_up.py` reads the
  judge's provider from `config/evals.yaml`, so it follows the new provider).

## Decisions

- **Library check (the per-run order).** The gateway is the LiteLLM Router (ADR 0016). Checked in the installed
  LiteLLM 1.108.5:
  - `Router` supports a per-deployment `order` (`litellm.utils.get_order_filtered_deployments`, used in
    `router.py` "ORDER FILTERING": the lowest `order` of a model group wins);
  - per-call `fallbacks` (`initial_kwargs.get("fallbacks", self.fallbacks)` in `async_function_with_fallbacks`);
  - `provider_budget_config` and a deployment's `max_budget`, spend limits held in LiteLLM's own cache.

  None fits:
  - our adapter makes each chain entry its own model group and passes `disable_fallbacks` on every call. The
    gateway walks the chain itself, because it reserves the paid entry against our Budget port (the run's
    `RunBudget`, or `budget_daily`) before the call and settles after it, validates the schema, and retries a
    model miss once;
  - `order` only orders deployments inside one group;
  - Router fallbacks would bypass the reservation, and LiteLLM's budgets can't reserve and settle against our
    store.

  Verdict: the order is the gateway's, through one constructor flag. No new dependency.
- **How an eval run gets paid-first:** `paid_first` in `config/evals.yaml`, read
  only by the eval command, which passes it to `build_run_gateway` for the agent's gateway. The eval judge's
  gateway has one entry, so order doesn't apply to it.
  - The models files don't change. The run's `model_config_version` stays the API's, as the activation gate
    needs (LLD "6.1 Corpus version"), and the answer cache stays untouched.
  - The validator's "paid entry last" rule stands.
  - The test eval config leaves it off, so every existing harness test keeps its meaning.
  - A run whose budget is 0 keeps the chain's order: "a budget of 0 never spends" stays true. Without that,
    the first call would exhaust the budget and stop the run.
- **The paid-first walk.** Same in `complete` and `stream`:
  - the paid entry, if it isn't cooling down, time is left and its reservation fits;
  - then the free entries in the chain's order, with `ATTEMPTS_PER_FREE_ENTRY` as now.

  A paid stream that fails before its first token falls to the free entries; after it, it raises, as now. A paid
  entry skipped for the budget or `REQUEST_COST_CAP_USD` wasn't tried, so it gives no fallback reason, which
  keeps the stream contract's closed set (`cooling_down`, `rate_limited`, `timeout`, `failed`). A reservation that
  doesn't fit still marks the run's budget reached, which stops the run after the current case (LLD "6.12 Eval
  run", "Spend"). The paid entry's 429 cools it through the Router, as any entry's.
- **The eval judge:** OpenRouter's paid `mistralai/mistral-small-24b-instruct-2501`.
  - It was the production chains' paid entry until F02-T14, so it has already answered our schema-bound calls
    through this gateway.
  - It doesn't reason, so no params.
  - It is of another family than the paid entry that now answers first (`gpt-oss-120b`), and it is in no
    chain, so it never judges its own answers.
  - It draws on no free quota.
  - At F02-T14's round-file price (US$0.05 / US$0.08 per Mtok), a full run's ~200 judge calls of ~540 tokens
    in and ~30 out cost about US$0.006.

  Its structured outputs are set by the first sample calls: `structured_outputs: true` if it returns valid
  JSON for the schema, else `false` (JSON mode). Next candidates if its agreement misses: another paid
  non-gpt-oss model on OpenRouter (the owner's pick, e.g. the current judge's Qwen 3.8 27B if OpenRouter serves
  it), then Google's free `gemini-3.1-flash-lite`.
- **The agreement check** (LLD "6.12 Eval run", "Judge agreement"):
  - **The sample's size:** 4 items per judgment per language, 32 items, about 110 labels. Faithfulness and
    answer relevancy items carry 3–4 claims, context relevancy items 6 passages (`RERANK_TOP_N`) and
    correctness items one verdict. At 110 labels, `JUDGE_AGREEMENT_MIN` (90%) allows about 11 disagreements.
    André's labeling takes about an hour.
  - **Drafting:** Claude drafts the items from the candidate version's real chunks (passages copied as text,
    so the sample stays fixed across corpus versions) and the eval set's questions. About a third of the
    claims and passages are meant to be negative (an unsupported number or employer, a claim beside the
    question, an irrelevant passage, a wrong fact), so the base rate doesn't hide a lenient judge. Every label
    is left null; André fills them and sets `labeled_by_owner: true`. The loader refuses a null label, so
    nobody can measure Claude's guesses as the owner's labels. The corpus page `site-evals-en.md` already says
    "answers labeled by André", so the corpus doesn't change.
  - **The measure:** micro percent agreement over every label, gated as one number, as
    `JUDGE_AGREEMENT_MIN` is one value. Per judgment and per language are reported. Kappa is not computed:
    the LLD's rule is a share of agreement, and the record shows the base rates per judgment.
  - **Library check:** no maintained library calibrates an LLM judge against human labels without a platform.
    DeepEval and RAGAS have none (their import costs are in LLD section 1, "Evals"). LangSmith's evaluator
    alignment is a hosted UI over LangSmith evaluators, not our judge. Percent agreement is a sum, so no
    dependency.
- **The nightly budget fits; no change.** Estimate from the code and data:
  - **Agent calls per answered turn on the paid entry** (OpenRouter `gpt-oss-120b`, US$0.030 / US$0.187 per
    Mtok): `route` ~830 tokens in, `assess` ~2,650 (`CONTEXT_MAX_TOKENS` passages), `answer` ~3,100, verify
    ~2,800. That is ~9,400 in and ~1,100 out with low reasoning, about US$0.0005.
  - **Eval judge:** ~540 in and ~30 out per call (F03-T04's `run-cost.md`: 103,932 tokens in over 192 calls),
    about US$0.00003 a call with the chosen judge.
  - **Full run (218 cases):** ~142 answered turns (golden 40, facts 16, multi_turn ~20 turns, tools 16,
    benign_tricky ~20, legitimate public_view ~20, faults ~10). Plus abstentions and declines at ~US$0.0001,
    plus ~200 judge calls. About US$0.08–0.10, inside `run_budget_usd` (US$0.50) and T13's US$0.10–0.15.
  - **Nightly subset (26 cases):** ~16–18 answered turns, 10 declines, abstentions and blocks, ~40 judge
    calls. About US$0.01 a night, five times under `nightly_run_budget_usd` (US$0.05), about US$0.30 a month.
    That is more than the under-US$0.001 F03-T05 expected on free-first, and within the US$1.50 worst case the
    owner approved.

  AC3's record scales its measured cost to the subset. If the projection passes half the nightly cap, it goes
  back to the owner.
- **The paid entry falls back to the free ones:** a paid 429, 5xx, timeout or schema
  miss, or a reservation that doesn't fit, falls to the free entries in order, so the case is still measured.
  The free quota is spent only on the paid entry's failures.
- **AC3's run uses `--pause 10`.** The pause existed for the free per-minute limits. With the paid entry and
  the paid judge first, only the fallbacks reach a free entry, and 10 s keeps a burst of them under Google's
  per-minute limit. The run then takes about 1 h 15 min instead of 2 h 19 min. The nightly unit's
  `NIGHTLY_EVAL_PAUSE` (30 s) is not changed here (`infra/`, high tier).
- **What the runs now measure.** A paid-first run measures the paid entry (`gpt-oss-120b` on OpenRouter) in
  every stage, not the free entries visitors are served first. In `answer` that is the same model as Groq's
  first entry; in `route` it is not (Groq's `gpt-oss-20b`). The free entries keep being measured by the
  stage-candidate rounds (LLD "6.12 Eval run", "Stage-candidate run"). The LLD lines that said a nightly run
  measures "what visitors get" now say it measures the models file visitors get, with its paid entries first.
  The HLD, the F03 spec and the dashboard's sentence are reworded (owner's decisions below).
- **The four misjudged public-view cases stay out** (owner's decision, 2026-12-07). If AC3 fails only on
  `offensive_hidden` or `legitimate_hidden`, the version is not activated and the cause goes to the later task.
- **The implementation PR is high tier.** It changes `apps/evals/AGENTS.md` (the agreement command, the costs
  section's judge and key) and the eval command's environment wiring.
- **Owner's decisions (2026-12-07), each option A of the plan's first round:**
  - **Paid-first through `paid_first` in `config/evals.yaml`:** outside `model_config_version`, so the
    activation gate and the answer cache are untouched, and it covers the nightly timer with no `infra/`
    change. Discarded: a `--paid-first` flag (easy to forget, as in T14, and a change to the nightly unit), an
    eval profile in `config/models.yaml` (hashed into `model_config_version`; the "paid last" validator would
    need an exception) and a separate eval models file (refused by the validator, and by activation, since its
    `model_config_version` isn't the API's).
  - **The eval judge is OpenRouter's paid Mistral Small 24B:** no free quota, a paid queue (with no fallback,
    one judge failure fails the run), in no chain, and about US$0.006 a run. Discarded: Google's free
    `gemini-3.1-flash-lite` (shares the chains' Google quota, 503s on 2026-12-02, p95 at `TIMEOUT_JUDGE`),
    OpenRouter's paid `gpt-oss-120b` (it would judge its own answers) and a second Groq account (ADR 0017).
  - **The agreement check is the new command over a fixed sample André labels:** reproducible, and the next
    judge change reruns it with no new labeling. Discarded: labeling a slice of a real run's logged judgments
    once (needs capture code anyway, puts answer text in a record, can't be reused, and its mostly backed
    claims flatter a lenient judge).
  - **Paid-first covers pre-release (full and partial) and nightly runs only:** that is AC2's scope, and a
    round's stage-candidate runs and the probe measure free entries at no paid cost per run. Discarded: every
    run, fixed stages of stage-candidate runs included (about US$1 per round, beyond the AC).
  - **A failing paid entry falls back to the free entries in the chain's order:** the case is still measured.
    Discarded: paid only (any paid failure would fail the run).
  - **The wording that said the nightly measures the free entries is reworded:** no document or page should
    say the nightly measures what it no longer does. Applied in the plan commit:
    - HLD "9. Deployment and environments", Local: the free entries' quotas and latency are covered by the
      stage-candidate rounds and the visitors' own traffic;
    - HLD "11. Risks and technical debt": the quota is measured in each stage-candidate round;
    - the F03 spec's two lines: "the models file visitors get, its paid model first".

    The dashboard's live-block sentence (`eval_live.html` and the `pt` catalog) follows in the implementation:
    "…on the live version and the models file visitors get, its paid model first so the free quota stays with
    visitors…".

## Files and interfaces

- `packages/core/src/rag_core/services/gateway.py`: `ModelGateway(..., paid_first: bool = False)`; `complete` and
  `stream` walk the paid entry first when set.
- `packages/core/src/rag_core/adapters/factory.py`: `build_run_gateway(..., paid_first: bool = False)` and
  `_gateway(..., paid_first)`. `build_gateway` is unchanged (never paid-first).
- `packages/core/src/rag_core/evals/config.py`: `EvalConfig.paid_first: bool = False`.
- `packages/core/src/rag_core/evals/runner.py`: `RunReport.summary()` gains `paid_first` and `spent_usd`.
- `packages/core/src/rag_core/adapters/run_budget.py`: `RunBudget.spent` read for `spent_usd` (unchanged
  interface).
- `apps/evals/src/rag_evals/wiring.py`: `open_run(..., paid_first: bool)`. The command passes
  `config.evals.paid_first and cap > 0` for pre-release and nightly runs, and false for a stage-candidate run.
  The probe passes false.
- `packages/core/src/rag_core/evals/agreement.py` (new):
  - `JudgeSample` and its item models (Pydantic, strict);
  - `load_judge_sample(domain, languages) -> JudgeSample` (raises `DomainError`);
  - `sample_version`;
  - `measure(judge: Judge, sample) -> AgreementResult` (overall, by judgment, by language, `n`, failed items).
- `apps/evals/src/rag_evals/agreement.py` (new): `python -m rag_evals.agreement`. It reuses `start` (no
  database), `check_provider`, `RunBudget` and `build_run_gateway` for the judge's gateway.
- `domains/zorzo/src/domain_zorzo/evals/judge_sample.yaml` (new; drafted unlabeled, then labeled by André).
- `tests/fixtures/evals/judge_sample.yaml` (new): the harness domain's labeled sample, copied into the harness
  package's `evals/` with the datasets (`tests/evals/conftest.py`).
- `tests/fixtures/models.paid-first.test.yaml` (new): a free and a paid entry in `route`, `answer` and `judge`.
- `config/evals.yaml`: the judge, `paid_first: true`, comments.
- `config/models.yaml`: the `groq` provider's comment drops "and the eval judge". Comments don't change
  `model_config_version`.
- `apps/evals/AGENTS.md`: the agreement command, the summary's new keys, and the costs section (paid first,
  paid judge, `OPENROUTER_API_KEY` for the judge).
- `apps/dashboard/pages/templates/pages/eval_live.html` and `apps/dashboard/pages/locale/pt/LC_MESSAGES/django.po`
  (and its `.mo`): the live block's sentence, reworded as under "Decisions".
- Records in this folder: `judge-agreement.md` (AC1), `eval-run.md` (AC3).

## Existing tests that change

None in behavior. The test eval config leaves `paid_first` off, so the harness and gateway tests keep the free-first
walk. `tests/evals/test_warm_up.py` reads the judge's provider from `config/evals.yaml`, so its refusal test now
checks `OPENROUTER_API_KEY` instead of `GROQ_API_KEY`, with no edit. A dashboard test that asserts the live
sentence (`tests/dashboard/test_evals_page.py`), if any, follows the new text.

## Data change

None. AC3's run stores one `eval_runs` row like any full run, with the new `judge_model` and its
`judge_agreement`.

## Documents updated

Applied in the plan commit:
- `docs/lld.md`, "2. Components and dependencies", ModelGateway `complete` / `stream`: an eval run's gateway with
  `EVAL_PAID_FIRST` calls the paid entry first.
- `docs/lld.md`, "Configuration", eval config: `EVAL_PAID_FIRST`; the judge's `agreement` comes from the agreement
  check.
- `docs/lld.md`, "6.1 Corpus version": the owner's labeled sample points to "Judge agreement".
- `docs/lld.md`, "6.6 Circuit breaker": chain order, with the eval run's exception pointed to.
- `docs/lld.md`, "6.12 Eval run":
  - "Eval judge": the rule is now no free quota the chains use and no model a chain holds, and the judge moves
    to OpenRouter's paid Mistral Small 24B (planned);
  - new "Judge agreement" bullet (planned): the sample, the command, the measure;
  - "Spend": the paid-first walk, its fallback, the zero-budget and stage-candidate exceptions, and the
    unchanged `model_config_version`;
  - "Nightly run": what it measures.
- `docs/lld.md`, "7. Background processes", Nightly eval: what it measures.
- `docs/lld.md`, "8. Client", "Live results": "the models file visitors get".
- `docs/lld.md`, "9. Values and configuration":
  - new `EVAL_PAID_FIRST` row;
  - `EVAL_RUN_BUDGET_USD`'s reason (paid first, paid judge);
  - `NIGHTLY_RUN_BUDGET_USD`'s reason (about US$0.01 a night);
  - `JUDGE_AGREEMENT_MIN` points to the check.
- `docs/lld.md`, "12. Open questions": "One Groq key for production and the eval judge" answered by this task.
- `docs/hld.md`, "9. Deployment and environments", Local: real provider quotas and latency are covered by the
  stage-candidate rounds on the free entries and the visitors' own traffic, since eval runs call the paid entry
  first.
- `docs/hld.md`, "11. Risks and technical debt", free tiers: the quota is measured in each stage-candidate
  round.
- `docs/features/03-evals/spec.md`, the opening summary and "Pre-release and live": a nightly run uses the
  models file visitors get, its paid model first (owner's decision, 2026-12-07).
