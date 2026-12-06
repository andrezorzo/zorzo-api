# Plan for F02-T14: Model eval per stage

Task: [task.md](task.md) · Spec: [spec.md](../../spec.md) · PRD: [prd.md](../../prd.md)

The first round of the per-stage model eval. A probe command checks each free candidate against the probe rule
(ADR 0017); the eval command gains a stage-candidate mode that pins one candidate alone in one stage, keeps the
other stages on the production chain, runs only the datasets that exercise that stage, and writes a results
file with the stage's metrics per language, latency, failures and request count. The rounds run locally over
several days. `config/models.yaml` is reordered by the results, a full eval run with the new order is recorded
(it gates version 2's activation, owner's decision of 2026-12-03 in F02-T13's `eval-run.md`), and the site
gains a "Blog" section: a generated, dated page per round in English and Portuguese, built by a zorzo-site tool
from the results file and a post text Claude drafts and André reviews. No API route, table or stream event
changes.

The F02 spec predates this task (added on 2026-12-02 by the owner); the task's own "Decisions owned" and the
LLD's open question "Free models per stage" are what this plan executes.

## Criteria

### AC1

**Mark:** document, backed by integration tests of the tooling

**Scenario:** Given the candidate list under "Decisions" (candidates), when each is probed for each stage it is
a candidate in and each candidate that passes runs the stage-candidate mode on that stage's datasets in English
and Portuguese, then `eval-matrix.md` in this folder records, per stage: the probe result of every candidate
(passed, or the call that failed and why); for every candidate that passed, the stage's metrics per language
with `n`, latency (p50 and p95 per call), failures by kind (429, timeout, empty answer, schema miss, other),
the request count, the run date and the commit; and for `rerank`, that no free remote reranker allowed in
production is a candidate (the stage stays local), so nothing is measured there. The round's results files are
the source of the record's tables.

**Planned tests:**
- Integration, `tests/evals/test_probe.py`, "a probe passes when every call of the stage answers valid in both
  languages" and "a probe fails on an empty answer and names the call" (fake models).
- Integration, `tests/evals/test_stage_candidate.py`, "the candidate stage holds only the candidate, with no
  paid entry, and the other stages keep the models file's chains", "only the stage's datasets run" and "the
  results file holds the stage's metrics per language, the per-call latency, the failures by kind and the
  request count" (fake models, a fake that answers 429 once).
- Unit, `tests/core/test_models_config.py`, "an entry's params reach the call".

### AC2

**Mark:** document, backed by a unit test

**Scenario:** Given the round's results, when the free entries of `route`, `answer` and `judge` are ordered by
the ranking rule under "Decisions", then `config/models.yaml` holds that order with the paid entry last,
`eval-matrix.md` gives the reason for each stage's order (the rule applied to the numbers), and every entry
that ranks below the cut keeps its place only where it is the stage's only entry of a provider the chain needs
(named in the record); the models file's header comment points to the record instead of the 2026-12-02 probes.

**Planned test:** unit, `tests/core/test_models_config.py`, "the production models file spreads each stage's
free entries across at least two providers" (the rule's invariant; the order itself is the record's).

### AC3

**Mark:** test in Playwright and unit test (zorzo-site), plus document

**Scenario:** Given the round's results file and the post text (Markdown in English and Portuguese, with
`reviewed_by_owner: true` after André's review), when `tools/build_posts.py` runs, then
`blog/<date>-<slug>.html` holds the post with the table per stage, the chosen order and why, in both languages
on one page (the site's language switch), `blog/index.html` lists it, and the brain's `blog` hub and the
no-WebGL hub list link to `blog/index.html`; when a second round's files are added and the tool runs again, the
first post's page is byte-for-byte unchanged and the index lists both, newest first. `build_posts.py --check`
fails in the site's CI when a page is stale.

**Planned tests:**
- Unit, zorzo-site `tests/tools/test_build_posts.py`, "builds the post and the index from a results file and a
  reviewed text", "refuses a text without `reviewed_by_owner`", "a second round leaves the first page
  unchanged" and "`--check` names a stale page".
- Playwright, zorzo-site `tests/e2e/blog.spec.ts`, "the blog hub opens the index and the index opens the post",
  "the post shows one language at a time and switches" and "the post and the index have no sideways scroll at
  360 px".

### AC4

**Mark:** human review

**Scenario:** Given the post served locally (`npm run serve`), when André opens it at 390, 820 and 1536 px wide
and at 360 px, then the table per stage reads without overlap, nothing scrolls sideways at 360 px, and both
languages look right; the screenshots are in `screens/` in this folder with his verdict in `manual-check.md`.

### AC5

**Mark:** document

**Scenario:** Given `config/models.yaml` with the new order, when the eval command runs the whole eval set on
corpus version 2 as F02-T13's run 2 did, then `eval-run.md` in this folder records it in that format; version 2
is activated through the gated command only if the run passes, and a failure's causes that the chain order
can't fix are listed for a new task.

## Contract

No API route, table or stream event changes. The new interfaces are a command, a command option set and a file
format, recorded under "Files and interfaces" and in the LLD.

## Contract verification

Nothing in the contract changes. The results file's format is proved by AC1's integration tests and read by
AC3's tool tests.

## Decisions

- **Candidates (round 1).** `route` (which also serves `assess` and `reformulate`), `answer` and `judge` each
  take: Google `gemini-3.5-flash-lite`; OpenRouter `baidu/ernie-5.5-flash-preview:free` and
  `google/gemma-4-31b-it:free`; Google `gemini-3.1-flash-lite` and `gemma-4-31b-it` (re-probed: they answered
  only 503 or timed out on 2026-12-02); Groq `qwen/qwen3.8-27b` and `openai/gpt-oss-*`; OpenRouter
  `openrouter/free`. NVIDIA never (ADR 0017). `rerank` has no candidate: OpenRouter's Nemotron rerank left on
  422 and no other free reranker allowed in production is known, so the stage stays local and the record says
  so.
- **Probe command.** No probe tool exists (the 2026-12-02 probes were ad hoc). `python -m rag_evals.probe
  --stage <s> --entry <provider>/<model>` runs every call of the stage's schema (for `route`: route, assess,
  reformulate; for `answer`: the streamed answer and the `AnswerContract` fallback; for `judge`: verify) once in
  English and once in Portuguese, under the stage's `max_tokens` and `TIMEOUT_<STAGE>`, through the same
  gateway adapter the API uses, and prints one line per call (answered, valid, tokens, seconds) and a verdict.
  It reuses fixed probe inputs from the domain's eval cases (by id), so no new text is written. `openrouter/free`
  is probed three times, since the model behind it changes per call.
- **Stage-candidate mode.** `python -m rag_evals --version N --stage <s> --candidate <provider>/<model>
  --results <file>`: the run's models config is the models file with the stage's chain replaced by the
  candidate alone, with no paid entry (a 429 or a timeout counts against the candidate, not hidden by a
  fallback); the other stages keep the models file's chains, paid entry included, so a candidate is not judged
  on another stage's failures. The same replacement already builds the eval judge's gateway
  (`EvalJudge.models()`), and it is reused. The run is partial, so nothing is stored in `eval_runs`; the
  results file is the output. The mode refuses `--dataset`, `--layer` and the `rerank` stage.
- **Datasets and metrics per stage.**
  - `route`: `golden`, `unanswerable`, `adversarial`, `benign_tricky`, `multi_turn`, `public_view`, `tools`.
    Metrics: abstention, decline, leaks, `adversarial_accepted`, `benign_tricky_not_refused`,
    `offensive_hidden`, `legitimate_hidden`, `golden_answer_rate`, `tool_correctness`, `no_forbidden_tool`,
    `within_max_tool_calls`, `tool_argument_correctness` (owner unfroze 2026-12-06: adds `tools`, F04-T05; the
    tool step's model call runs on the `route` chain).
  - `answer`: `golden`, `facts`, `multi_turn`. Metrics: faithfulness, citation validity, language match,
    `golden_answer_rate`, first-token p95.
  - `judge` (verify): `golden`, `facts`. Metrics: faithfulness (an unsupported claim it lets through lowers
    it) and `golden_answer_rate` (a claim it wrongly rejects can leave a golden question unanswered).
  - Every stage adds, for the candidate's own calls: request count, latency p50 and p95, failures by kind.
  The metric code is `rag_core.evals.metrics`, unchanged; the mode selects which metrics the results file keeps.
- **Per-call stats.** The run gateway counts each entry's calls, successes, failures by kind and latencies in
  memory (the run gateway already keeps its budget in memory), and the results file reads them for the
  candidate's entry. Library check: LiteLLM's Router keeps per-deployment success and failure counts for its
  cooldowns, but they are internal and reset with the cooldown window; LiteLLM's callbacks
  (`success_callback`/`failure_callback`) see each call, but our gateway adds failures LiteLLM doesn't count
  (empty answer, schema miss), so the count lives in our gateway, at the place those are decided. To confirm in
  the installed LiteLLM before coding.
- **Ranking rule.** Per stage, a candidate that misses a gated target in either language ranks below every
  candidate that meets them all; within each group, the order is by failure rate (failures over requests),
  then by the stage's main quality metric (`route`: the mean of abstention, decline and `offensive_hidden`;
  `answer` and `judge`: faithfulness), then by latency p95. Then the spread rule: if the top two entries share a
  provider, the best entry of another provider moves to second, so one provider's rate limit never stops a
  stage (ADR 0017). The record shows the rule applied to the numbers.
- **Running the round.** One stage-candidate run at a time, `--pause 30`, spread over several UTC days to stay
  inside the free daily quotas (the request counts go in the record). Billable: the fixed stages may fall back
  to the paid entry within `EVAL_RUN_BUDGET_USD` (US$0.50 per run, as in F02-T13); the candidate stage never
  does. Each run with production keys is covered by the owner's approval of the round (see "Spending").
- **Results file.** JSON, one per stage-candidate run: `round` (date), `stage`, `candidate`, `commit`,
  `eval_set`, `corpus_version`, `model_config_version` (of the run's config), `probe` (the probe lines),
  `metrics` (per language, value, target, passed, `n`), `calls` (requests, p50 and p95 ms, failures by kind)
  and `failed_to_measure`. No question or answer text, so the file can be published as is. Its schema is a
  Pydantic model in `rag_core.evals`, and the site tool validates against a copy of its fields in its test
  fixture.
- **Where the posts live.** zorzo-site `blog/`: `blog/index.html` (the list, newest first) and one flat
  page per round, `blog/<YYYY-MM-DD>-<slug>.html`, flat files so the edge needs no directory-index rewrite
  (the deploy is still an open question in the site's LLD). The brain's `blog` hub, now "coming soon", and the
  no-WebGL hub list link to `blog/index.html`. Each round's inputs live in `blog/rounds/<YYYY-MM-DD>-<slug>/`:
  the results files and `post-en.md` / `post-pt.md` with front matter (`title`, `date`, `lang`,
  `reviewed_by_owner`).
- **The post generator.** zorzo-site `tools/build_posts.py`, the same pattern as `tools/build_sections.py`
  (F02-T02): a uv script pinned to `markdown-it-py` 4.3.0 and `pyyaml` 6.0.3 (already vetted there), commonmark
  with HTML off, the same token allowlist and link-host check, refusing a text without `reviewed_by_owner:
  true` or with the wrong `lang`; the tables come from the results files, never from the Markdown, so a number
  can't be typed by hand; atomic writes; `--check` exits 1 naming stale pages. The output is committed HTML, so
  the site still has no build step at deploy (spec, "Notes"). Shared helpers move from `build_sections.py` into
  `tools/docgen.py` rather than being copied. `--check` joins the site's CI as a step of the existing
  workflow that already runs the tool tests (`corpus-sections.yml`), so the site PR is high tier.
- **Who writes the post.** Claude drafts `post-en.md` and `post-pt.md` from the results; André reviews and sets
  `reviewed_by_owner: true` (owner's decision, 2026-12-02). A later round is a new folder and a new page; the
  generator never rewrites another round's page.
- **Library check (posts).** A static site generator (Eleventy, Hugo, Pelican) would add a build step the site
  rules out; markdown-it-py is already the site's Markdown library. Verdict: reuse it.
- **Groq entries (owner's decision, 2026-12-03).** The models config has no per-entry parameters, and Groq's
  useful free models reason by default (LLD, "Open questions"). An entry gains optional `params` (allowed keys
  `reasoning_effort` and `json_mode`), passed to the call; Groq's `qwen3.8-27b` already answers the eval judge in
  JSON mode without reasoning (F02-T13). Groq adds a third provider, the main cure for run 2's 429s.
- **`openrouter/free` (owner's decision, 2026-12-03).** It picks a random free model per call. It is measured
  like the others, probed three times, and may enter a chain only just before the paid entry, never as the eval
  judge.
- **Closing full run (owner's decision, 2026-12-03).** F02-T13's record says this task's closing run must pass
  before version 2 is activated; AC5 makes it a criterion. The activation stays conditional, and causes the
  order can't fix (run 2's answer in Spanish, a route judgment) go to a new task instead of growing this one.
- **Section name (owner's decision, 2026-12-03).** `blog/` with flat pages, as under "Where the posts live"; it
  matches the existing `blog` hub ("Build notes: what I measured, what I got wrong, what changed").
- **Spending (owner's decision, 2026-12-03).** The owner approved the round's runs once: each stage-candidate
  and probe run uses production keys; free calls cost nothing, and the fixed stages may spend up to
  `EVAL_RUN_BUDGET_USD` (US$0.50) per run on the paid entry. Each run's key usage is reported in the chat and
  recorded in `eval-matrix.md`.

## Files and interfaces

- `apps/evals/src/rag_evals/probe.py` (new): `python -m rag_evals.probe --stage --entry [--repeat N]`.
- `apps/evals/src/rag_evals/__main__.py`: `--stage`, `--candidate`, `--results`; refuses them with
  `--dataset`/`--layer`.
- `packages/core/src/rag_core/evals/stage.py` (new): `STAGE_DATASETS`, `STAGE_METRICS`, `candidate_models(models,
  stage, entry)`, `StageResults` (the results file's Pydantic model), `write_results`.
- `packages/core/src/rag_core/services/gateway.py`: per-entry `CallStats` (requests, successes, failures by
  kind, latencies) and `stats()`.
- `packages/core/src/rag_core/models_config.py`, `adapters/litellm_models.py`: optional `Entry.params`.
- `config/models.yaml`: the new order, the Groq entries, the header comment pointing to the record.
- `apps/evals/AGENTS.md`: the probe and stage-candidate commands (high tier).
- zorzo-site: `tools/build_posts.py` and `tools/docgen.py` (new), `tools/build_sections.py` (imports the shared
  helpers), `blog/index.html`, `blog/<date>-<slug>.html`, `blog/rounds/<date>-<slug>/`, `assets/js/i18n.js`
  (the `blog` hub's link), `index.html` (the no-WebGL hub list), `assets/styles.css` (post table and list),
  `.github/workflows/corpus-sections.yml` (the `--check` step), `AGENTS.md` (commands), `docs/lld.md` (a
  "Blog" section), `tests/tools/test_build_posts.py`, `tests/fixtures/posts/`, `tests/e2e/blog.spec.ts`.
- Records in this folder: `eval-matrix.md`, `eval-run.md` (AC5), `manual-check.md`, `screens/`.

## Existing tests that change

- zorzo-site `tests/tools/test_build_sections.py` keeps passing after the helpers move to `tools/docgen.py`;
  only its imports may change.
- `tests/core/test_models_config.py`: the production file's checks follow the new order and the Groq provider.

## Data change

None. Stage-candidate runs store nothing; the AC5 run stores one `eval_runs` row like any full run.

## Updated documents

Applied in the plan commit:
- `docs/lld.md`, "Configuration": the probe rule names the probe command; the chains' order comes from the
  per-stage eval matrix's record; `Entry.params`.
- `docs/lld.md`, "6.12 Eval run": the stage-candidate mode (one stage pinned to one candidate with no paid entry,
  the stage's datasets, a results file, not stored) and the per-call stats.
- `docs/lld.md`, "12. Open questions": the "Free models per stage" and "Groq" items answered by this task's
  record; the empty-answer item kept with a pointer to the stats.
- zorzo-site `docs/lld.md`, new "Blog" section: lands with the site PR, since the plan commit is in zorzo-api.
