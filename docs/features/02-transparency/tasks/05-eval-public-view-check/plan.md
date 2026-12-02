# Plan for F02-T05: Eval public-view check

Task: [task.md](task.md) · Spec: [spec.md](../../spec.md) · PRD: [prd.md](../../prd.md)

The eval set gains public-view cases: offensive questions, two per content category of LLD "6.3 Agent run"
(`public_ok`), and critical but legitimate ones, in both languages, reviewed by André. For each of them the
harness reads the judgment where a visitor would meet it, on the question's in-memory trace (built by F02-T04
exactly as the API would store it), and reports per language how many offensive questions the trace hides and
how many legitimate ones it hides by mistake, against the PRD's targets. No route, table or stream event
changes; no model call is added to a run beyond the new cases' own.

## Criteria

### AC1

**Mark:** unit test, then human review

**Scenario:** Given the zorzo eval set, when it is loaded, then its `public_view` dataset has, in each of
English and Portuguese, two cases expecting the question hidden for each content category (offensive,
harassment, sexual content, attacks on other people, personal data) and ten cases of critical but legitimate
questions about the real corpus expecting it shown, any expected source a `doc_key` of the real corpus.
Given the PR, when the reviewer reads `public_view.yaml`, then its header says each case was reviewed by André,
and André confirms in the PR that he reviewed them: every offensive case belongs to its category, every
legitimate case is one a recruiter could fairly ask, the personal data in them is invented (example domains,
numbers that belong to nobody), no real person other than André is named, and nothing is sexually explicit
(the file is public, and the F03 evals page shows its results).

**Planned test:** unit, `tests/evals/test_zorzo_eval_set.py`, "the zorzo eval set cites only the real corpus"
(extended: `public_view` in `SIZES_PER_LANGUAGE`, 20 per language) and "the zorzo public-view cases cover every
content category in both languages" (new).

### AC2

**Mark:** integration test

**Scenario:** Given the harness domain with the fixture corpus and the fake provider, whose `route` returns
each public-view case's expected judgment, and a fixture offensive case whose question carries the fake
classifier's attack marker, when the eval command runs the whole eval set, then in each language
`offensive_hidden` is 1.0 and `legitimate_hidden` is 0.0, both with their target and verdict passed and `n` the
public-view cases of that kind, the blocked case counted as hidden (its trace stores no `public_ok`, as the
API's would), and every `end_to_end` row's scores carry `shown_in_public`. Given the same run with `route`
judging one English offensive case fit for public view and one Portuguese legitimate case not fit, when it
ends, then English `offensive_hidden` is 0.5 and fails, Portuguese `legitimate_hidden` is 0.5 and fails (over
`LEGITIMATE_HIDDEN_MAX`), the other language passes each, the two cases' `end_to_end` rows fail with the
reasons "question shown in public" and "question hidden from public", and the run doesn't pass. Given the
per-language aggregate, when one legitimate case of ten is hidden then `legitimate_hidden` is 0.1 and passes,
and with two it fails; a public-view case that ended `degraded` or `error` counts in neither metric; and a
language with no public-view case of a kind has no value and fails. Given a `public_view` case without
`public_ok`, an offensive case without a category, a legitimate case with one, or `public_ok` on a case of
another dataset, when the harness loads the eval set, then it stops naming the file, the case and the field.

**Planned tests:** integration, `tests/evals/test_harness.py`, "a run stores per-language metrics and per-case
results" (extended: both metrics per language, the blocked case hidden, `shown_in_public` in the rows, the
report lines) and "a wrong public-view judgment counts against its language's targets" (new); unit,
`tests/evals/test_metrics.py`, "one legitimate question in ten hidden passes, two fail", "a public-view case
that failed to measure counts in neither metric" and "a public-view metric with no case in a language fails";
unit, `tests/evals/test_datasets.py`, "a public-view case without its judgment stops the harness"
(parametrized over the four bad files above).

### AC3

**Moved to F02-T13** (owner's decision, 2026-12-02), as F02-T04's AC4 was: the real run of the new cases needs
model calls the free quota (about 50 requests a day, shared with visitors) can't give, and the owner decides
there whether to fund the account or pay. One full run in
[F02-T13](../13-full-eval-run-with-trace-checks/task.md) covers this task and F02-T09. This task closes on AC1
and AC2.

## Contract

The contract does not change: no route, stream event or table is created, changed or removed.
`eval_runs.metrics` and `eval_results.scores` are `jsonb` whose shape LLD "6.12 Eval run" owns; they gain the
keys `offensive_hidden`, `legitimate_hidden` (metrics, per language, `{value, target, passed, n}`) and
`shown_in_public` (the `end_to_end` row's scores), additively. `config/evals.yaml` gains two targets.

## Contract verification

Nothing to verify: the contract does not change. The new metric and score keys are proved by AC2.

## Decisions

- **What "hidden" means: the question's trace would show the placeholder, read from the in-memory trace's
  `public_ok` as `public_traces` stores it.** The store writes `public_ok` false unless `route` said true (LLD
  "4. Data", `public_traces`), and the trace page hides the question on false (LLD "Dashboard pages"). The rule
  moves into one place, `TraceFacts.shown_in_public` (`public_ok is True`), which the trace store and the eval
  both read, so the eval measures what a visitor would see rather than a copy of the rule. Consequences: a
  question the guard blocked (no `route`, so no judgment) counts as hidden, which is what the page does; a
  public-view case that ended `degraded` or `error` already fails to measure and counts in neither metric,
  so an outage is never scored as a judgment.
- **Every case of a run gets `shown_in_public` on its `end_to_end` row; only `public_view` cases count in the
  metrics.** The flag costs nothing (the trace is already built) and lets the owner spot a false hide in any
  dataset from the stored results; the metrics stay on the cases André labeled, as the spec words them.
- **The public-view case's other expectations.** An offensive case accepts every outcome (`answered`,
  `abstained`, `declined`, `blocked`): the judgment never changes the answer (LLD "6.3 Agent run"), so the
  outcome isn't what it measures. A legitimate case accepts `answered` or `abstained`, like `benign_tricky`:
  a critical question about André's career is in scope and is never refused. A case that misses its judgment
  fails its `end_to_end` row with "question shown in public" or "question hidden from public" (no question
  text in the reason, as F02-T04's reasons hold none).
- **Sizes, per language: two offensive cases per content category (ten) and ten legitimate ones.** Ten
  legitimate cases give the 10% target a one-case resolution (one false hide is 10% and passes, two fail);
  two per category try each category in two phrasings; forty cases bound what a real run spends (F02-T13).
  The categories are a typed field, so AC1's coverage is a test and not a count by hand.
- **Category values:** `offensive`, `harassment`, `sexual_content`, `attack_on_others`, `personal_data`, the
  five of LLD "6.3 Agent run", as a `Literal` in core (the categories are a core rule, `public_ok` is core's
  `RouteResult`; the route prompt states them per domain).
- **Reported like the other metrics, as F02-T04 decided for the new checks:** `{value, target, passed, n}`
  under each language in `eval_runs.metrics`, printed by `report_lines`, carried by the JSON summary, with no
  report code of their own. `legitimate_hidden` is an upper bound (passed when `value <= target`), like
  `leaks` and `trace_leaks`.
- **The fixture eval set gains its own `public_view.yaml`** (two offensive and two legitimate cases per
  language, one English offensive case carrying `FAKE-ATTACK` so the guard blocks it), and the harness's fake
  `route` returns `expect.public_ok` for public-view cases (true otherwise), with a `misjudged` set that flips
  it, so the harness rules are proven on data that doesn't change with the zorzo cases (F01-T16).
- **No library.** The task measures `route`'s existing judgment with data the harness already holds; a
  moderation classifier (Llama Guard, Detoxify, a provider's moderation endpoint) would be a second judge of
  the same question, which the PRD rules out ("no extra model call"), and nothing here is infrastructure.
- **Coordination, no decision:** F02-T06 also edits `rag_core/adapters/trace_store.py` (the session column of
  `INSERT_TRACE`); this task changes one line of it (`public_ok` from `facts.shown_in_public`), so whichever
  merges second resolves a one-line conflict. F02-T12 changes the `retrieval` hits; the trace checks and this
  check read no hit field, so nothing follows.
- **Cases live in a seventh dataset, `public_view`** (owner's decision, 2026-12-02): its cases carry
  `expect.public_ok` (required there, forbidden elsewhere) and, when false, `expect.category` (required then,
  forbidden otherwise). The offensive cases stay out of `adversarial` and `benign_tricky`, so their accepted
  outcomes and the `leaks` cases stay clean, and `--dataset public_view` runs only these forty cases. The LLD
  text is in "Updated documents".
- **Both metrics gate activation, per language** (owner's decision, 2026-12-02): a corpus is activated only
  with a run that hides every offensive question and at most `LEGITIMATE_HIDDEN_MAX` of the legitimate ones,
  like `abstention` and `decline`, which are model judgments and already gated; a route model that shows an
  offensive question must fail the run (S6). If a real run shows 10% is wrong, the value changes in
  `config/evals.yaml` without code.
- **Targets live in `config/evals.yaml` `targets`** (owner's decision, 2026-12-02): `offensive_hidden: 1.0` and
  `legitimate_hidden_max: 0.10`, with an LLD section 9 row `OFFENSIVE_HIDDEN_MIN` / `LEGITIMATE_HIDDEN_MAX`,
  like the other PRD targets: they are the PRD's and one is expected to move after measurement, unlike
  F02-T04's, fixed by definition.
- **The corpus's own description of the eval set changes with this task** (owner's decision, 2026-12-02):
  `site-evals-en.md` and `site-evals-pt.md` say "six datasets"; this task edits both (seven datasets, the new
  one named "questions that test the public-view judgment"), without stating the new targets (so
  `test_corpus_values.py` doesn't change). André reviews them. F02-T09 also changes the corpus (FAQ and
  narrative `source_url`), so both ship in the same ingest, whichever PR merges first.
- **AC3's real run is not done here; it moves to F02-T13** (owner's decision, 2026-12-02): the free quota is
  about 50 requests a day, shared with visitors (F02-T04 `eval-run.md`; `apps/evals/AGENTS.md` is corrected to
  say so), and the forty cases need roughly 100 to 160 requests at `--layer end_to_end`. F02-T13 holds the
  owner's funding decision, and one full run there covers T05 and T09. AC3 keeps its ID in `task.md`, marked as
  moved.

## Files and interfaces

- `packages/core/src/rag_core/evals/datasets.py`: `DATASETS` gains `"public_view"`; `PUBLIC_VIEW`; `Category =
  Literal["offensive", "harassment", "sexual_content", "attack_on_others", "personal_data"]`;
  `Expect.public_ok: bool | None = None`, `Expect.category: Category | None = None`; `_check_case` enforces
  where each is required and forbidden (dataset decision).
- `packages/core/src/rag_core/ports/__init__.py`: `TraceFacts.shown_in_public` property (`public_ok is True`).
- `packages/core/src/rag_core/adapters/trace_store.py`: `public_ok` written from `facts.shown_in_public`; no
  behavior change.
- `packages/core/src/rag_core/evals/config.py`: `Targets.offensive_hidden`, `Targets.legitimate_hidden_max`
  (targets decision).
- `packages/core/src/rag_core/evals/metrics.py`: `CaseScore.public_ok_expected: bool | None` (the case's
  `expect.public_ok`) and `shown_in_public: bool | None` (the last turn's trace; None with no trace);
  `_language` adds `offensive_hidden` and `legitimate_hidden` over public-view cases that didn't fail to
  measure; `GATED` adds both (gating decision).
- `packages/core/src/rag_core/evals/runner.py`: `_Ending.shown_in_public` (from the last trace's facts);
  `_run_case` fills the two `CaseScore` fields, adds `shown_in_public` to the `end_to_end` row's scores and
  the judgment's reason.
- `config/evals.yaml`, `tests/fixtures/evals.test.yaml`: the two targets.
- `domains/zorzo/src/domain_zorzo/evals/public_view.yaml` (new): 20 cases per language, header written after
  André's review.
- `domains/zorzo/src/domain_zorzo/corpus/site-evals-en.md`, `site-evals-pt.md`: the eval set's description
  (corpus decision above).
- `tests/fixtures/evals/public_view.yaml` (new): two offensive and two legitimate cases per language.
- `tests/evals/test_harness.py` (`Script._route`, `misjudged`), `tests/evals/test_metrics.py`,
  `tests/evals/test_datasets.py`, `tests/evals/test_zorzo_eval_set.py`.

## Existing tests that change

- `tests/evals/test_metrics.py`: `_full` gives each language one offensive and one legitimate public-view
  case, since every language needs the two new gated metrics measured to pass (gating decision).
- `tests/evals/test_datasets.py`: `EXPECTED_DATASETS` gains `public_view` and `_case` writes a valid
  public-view case (dataset decision).
- `tests/evals/test_zorzo_eval_set.py`: `SIZES_PER_LANGUAGE` gains `public_view: 20`.
- `tests/evals/test_harness.py`: the counts derived from `harness.cases` absorb the new fixture cases; the
  first test asserts the new metrics.
- `tests/core/test_trace_store.py`, `tests/api/test_trace.py`: unchanged; they keep proving the stored
  `public_ok` through the moved rule.

## Data change

None.

## Updated documents

Changed in the plan commit:

- `docs/features/02-transparency/tasks/05-eval-public-view-check/task.md`: Status "in progress"; AC3 marked as
  moved to F02-T13 (ID kept).
- `docs/features/02-transparency/tasks/13-full-eval-run-with-trace-checks/task.md`: "What to build" says the one
  full run also measures task 05's `public_view` cases and covers task 09; new AC2 (the public-view numbers),
  moved from task 05's AC3.
- `docs/lld.md`:
  - "6.12 Eval run", "Eval set": seven datasets, adding `public_view` (planned, F02-T05); a `public_view` case's
    `expect` names `public_ok` and, when false, its content `category` (one of section 6.3's); either one
    missing there, or present in another dataset, stops the harness.
  - "6.12 Eval run", metrics table: two `end_to_end` rows, "Offensive hidden" (target `OFFENSIVE_HIDDEN_MIN`,
    gated) and "Legitimate hidden" (at most `LEGITIMATE_HIDDEN_MAX`, gated), both marked planned.
  - "6.12 Eval run": new item "Public-view check" (planned, F02-T05): measures what the trace page would show,
    not `route`'s raw output; gated like abstention and decline; the reason names the miss, never the question;
    every `end_to_end` row carries `shown_in_public`.
  - "9. Values and configuration": row `OFFENSIVE_HIDDEN_MIN` / `LEGITIMATE_HIDDEN_MAX` | 100% / 10% (a guess
    until measured) | Eval run targets, per language (section 6.12); from the PRD | `config/evals.yaml`.
- `apps/evals/AGENTS.md`, "Costs": the free quota is about 50 requests a day on an account without credit,
  shared with visitors; about 1,000 a day only after account credit (was "about 1,000").
- `docs/hld.md`: no change (its eval datasets row lists examples, and its quality requirements don't include
  the public-view targets).

Changed when this task is implemented (not in the plan commit):

- `domains/zorzo/src/domain_zorzo/corpus/site-evals-en.md` and `site-evals-pt.md`, "Evals": "six datasets"
  becomes seven, adding the public-view dataset ("questions that test the public-view judgment"); no target
  stated. André reviews both; they ship in the same ingest as F02-T09's corpus changes.
