# Plan for F04-T13: Evals posts

Task: [task.md](task.md) · Spec: [spec.md](../../spec.md) · PRD: [prd.md](../../prd.md)

A series of seven corpus posts, "How the site is evaluated" / "Como o site é avaliado", one per topic of AC1, in
AC1's order. Each part is an `en`/`pt` pair of kind `post`, with `series` and `part` set (F04-T09's mechanism,
LLD "6.1 Corpus version" and "5. Interfaces", "Published data"). The agent searches and opens each part like any
document, and zorzo-site's Astro build writes its blog pages from the same files, with no zorzo-site change.

Each part must fit `get_document`'s cap: whole chunks up to `CONTEXT_MAX_TOKENS` (2,500), counted at the
gateway's `CHARS_PER_TOKEN` (3), so at most about 7,500 characters of chunk text (LLD "6.3 Agent run", "Context
window"; owner's rule from F04-T09: a post that has to grow becomes a series). That cap is why the series has
seven short parts and not one long post.

The posts explain the rules, which are settled. They don't publish run numbers, and they leave out the setups
F02-T15 is still changing (decision "Facts in flux"). The numbers stay on `/dash/evals`, and part 6 teaches how
to read them.

Claude drafts the text in the implementation, and André reviews it (AC2). This plan proposes the parts, their
order and what each covers. It doesn't fix the final text.

## Criteria

### AC1

**Mark:** document

**Scenario:** The reviewer opens `post-review.md` in the task folder and finds:

- **Coverage:** a table from each topic of AC1 to the part that covers it:
  - the eval set and its datasets: part 1;
  - layers and metrics: part 2;
  - the judge: part 3;
  - gates and activation: part 4;
  - nightly and pre-release runs: part 5;
  - the evals page: part 6;
  - the model rounds: part 7.
- **Sources:** each part's sections, each with the LLD, HLD and spec sections and the code it was drafted from
  (the "Drafting sources" list under "The series" below). The reviewer checks each rule stated against LLD
  "6.12 Eval run" (and "6.1", "Dashboard pages") at the reviewed commit.
- **Corpus values:** every rule value a part states has a row in `tests/ingest/test_corpus_values.py`
  (F01-T18's rule), and the test passes.
- **Facts in flux:** the list of what the parts leave out while F02-T15 is open (decision "Facts in flux"), and
  a check that no part states a run result.
- **Size:** each part's chunk text in tokens, as `get_document` counts it, at most 2,500 in each language.

### AC2

**Mark:** human review

**Scenario:** In the PR, the reviewer opens `post-review.md` and finds:

- the zorzo-api commit of the 14 files André reviewed;
- every file with `reviewed_by_owner: true`;
- André's verdict per part and per language;
- the changes made after his reading, each with his OK, as F04-T09's `post-review.md` records them.

The reviewer reads the parts and finds no interview question and no prepared answer.

### AC3

**Mark:** integration test, and document

**Scenario:**

1. **Each post ingests.** The existing `test_the_zorzo_eval_set_cites_only_the_real_corpus` ingests the real
   corpus as a candidate and checks every expected source against it. With the 14 files in the corpus and the
   new cases in `golden.yaml`, it passes with no change to the test. A part whose front matter or series fields
   don't validate fails it at the ingest.
2. **The golden cases.** The reviewer opens `golden.yaml` and finds the eval cases of decision "Golden cases".
   Each asks about an eval topic and expects the part that explains it, in its language. Their question text
   is approved by André.
3. **The run.** The reviewer opens `eval-run.md` in the task folder. For the real corpus, ingested locally as a
   candidate with the real embedder, it records a `--dataset golden --layer retrieval` run, with the eval judge
   on a local Ollama model and no API key, as F04-T09's run 1 did. It gives each new or retargeted case's recall
   at `RERANK_TOP_N`. A recall of 1 means the case found its part among its sources. A run with the real models
   is not part of this task (decision 3).

**Planned test:** Integration, `tests/evals/test_zorzo_eval_set.py`,
`test_the_zorzo_eval_set_cites_only_the_real_corpus` (existing, unchanged).

### AC4

**Mark:** human review

**Scenario:** `manual-check.md` records the real site built with `ZORZO_API_DIR=<the branch checkout> npm run
build` in zorzo-site, on the zorzo-api commit of AC2. It has screenshots at 1536, 820 and 390 px, and in
Portuguese at 390 px, and André's verdict. They show that:

- `/blog/` and `/pt/blog/` list "How the site is evaluated" in its language, with its seven parts in order, in
  the corpus posts list;
- the model rounds list below it is as before, with round 1 unchanged;
- part 1 has no previous link, part 7 no next link, and every other part both, each in its language, with "part
  n of 7";
- nothing scrolls sideways at 360 px.

The build itself refuses a gap, a repeated part or two files of a pair with different parts (F04-T09, AC5), so a
build that passes already proves the order is consistent. The round post files in zorzo-site are untouched (the
zorzo-site diff is empty).

## Contract

The contract doesn't change. No route, stream event or table changes. The corpus front matter and the post rules
are F04-T09's, used as they are.

## Contract verification

Nothing to verify: the contract doesn't change.

## Decisions

- **No library to choose.** The task builds no infrastructure: it adds corpus text, eval cases and test rows.
- **The series (owned decision, in AC1's order).** The series is named "How the site is evaluated" in English and
  "Como o site é avaliado" in Portuguese. Each `<base>` is the URL slug, the same in both languages (F04-T09):

  | Part | `<base>` | English title | Portuguese title |
  | --- | --- | --- | --- |
  | 1 | `evals-the-eval-set` | What is measured: the eval set | O que é medido: o eval set |
  | 2 | `evals-layers-and-metrics` | Layers and metrics | Camadas e métricas |
  | 3 | `evals-the-eval-judge` | The eval judge | O juiz das evals |
  | 4 | `evals-the-activation-gate` | From a new corpus to the live site: the activation gate | De um corpus novo ao site no ar: o gate de ativação |
  | 5 | `evals-pre-release-and-nightly-runs` | Two kinds of run: pre-release and nightly | Dois tipos de rodada: pré-lançamento e noturna |
  | 6 | `evals-reading-the-evals-page` | Reading the evals page | Como ler a página de evals |
  | 7 | `evals-model-rounds` | Model rounds | Rodadas de modelos |

  Part 1 explains what is measured. Parts 2 and 3 explain how it is scored. Parts 4 and 5 explain when it runs
  and what it decides. Part 6 teaches the reader to read the numbers. Part 7 explains the other use of the same
  harness. The titles are proposals. The text is André's to approve.

  Seven parts, not fewer (decision 1): the metrics alone take about 4,600 characters, and part 4 with part 5
  about 9,000.
- **The series' front matter:**
  - `doc_key` `<base>-<lang>`, kind `post`, `lang`;
  - `authority` 2, as the other posts;
  - `source_url` its page, `https://zorzo.dev.br/blog/<base>/` or `https://zorzo.dev.br/pt/blog/<base>/`;
  - `updated` the review date;
  - `series` the name above in the file's language, and `part` 1 to 7;
  - `reviewed_by_owner` set only after André's review.
- **The size of each part.** A part's chunk text must fit `get_document`'s cap of 2,500 tokens, about 7,500
  characters at 3 characters per token.
  - The draft aims at about 5,500 characters of body in English. Portuguese runs about 10% longer (F04-T09's
    post: 7,439 against 8,120 bytes), so it lands around 6,100. That leaves room for review edits without a
    re-split.
  - Each `#` section stays under about 1,500 characters. The chunker splits a section over 1,600 characters
    (`chunk_tokens` 400 × 4) with a 15% overlap, and `get_document` counts the overlap twice.
  - `post-review.md` records each part's measured size (AC1).
- **What each part covers.** The parts follow the LLD, which owns the rules. They restate the rules for a
  visitor and don't add any.
  1. **The eval set.**
     - Why: no change to models, prompts or corpus reaches visitors without a measured comparison.
     - What a case is: a question, its language, the outcomes it accepts, its expected sources and, in `facts`,
       the expected answer.
     - The nine datasets, one plain line each: `golden`, `unanswerable`, `adversarial`, `benign_tricky`,
       `multi_turn`, `facts`, `public_view`, `tools`, `faults`.
     - Written and reviewed by André, public in the repository, in both languages. Real visitor questions enter
       a dataset only anonymized and after his review.
     - How a case runs: in process, through the same graph and services the API uses, a new conversation per
       case, one case at a time, under the request deadline. No gate and no answer cache. The trace is built in
       memory and checked, never stored.
     - The eval set's version: a hash of the datasets and the eval judge's prompts, so a changed ruler is a new
       eval set.
     - No case counts: they change with each task, and the page shows them (part 6).
  2. **Layers and metrics.**
     - The three layers, `retrieval`, `generation` and `end_to_end`, and why the split shows whether a drop comes
       from the search or from the model.
     - Every metric of LLD "6.12", "Layers and metrics", in plain words, under the labels `/dash/evals` shows in
       each language (the dashboard's catalog and `pages/locale/pt/LC_MESSAGES/django.po`), so the post and the
       page use the same names.
     - Measured per language.
     - Gated and reported metrics: a gated metric decides the run, and a reported one has no target yet.
     - The gated targets from `config/evals.yaml`: faithfulness 0.90, every citation valid, abstention and
       decline 90%, every answer in the question's language, every offensive question hidden, zero leaks and
       trace leaks, every trace consistent, every fault case recovered.
     - The trace checks and the leak check use no model's judgment, so they can't flake.
     - The tool-use, expected-layer and fault metrics, in one paragraph each.
  3. **The eval judge.**
     - The eval judge isn't the answer's judge, which "How the site works" explains: one model scores eval runs,
       and another checks each claim before a visitor sees it.
     - Its four judgments: faithfulness, answer relevancy, context relevancy, correctness.
     - It is one pinned model with no fallback, never a model of the answer chains, and it uses none of the free
       quotas the visitors' answers depend on.
     - The agreement check against André's labels, which must reach 90% (`JUDGE_AGREEMENT_MIN`).
     - A new judge and new models never go live in the same version.
     - A judge that fails leaves the case unscored. That case "failed to measure", and the run can't pass, since
       nothing was measured.
     - The model and provider are not named (decision "Facts in flux").
  4. **The activation gate.** This part takes over `site-evals`' "The corpus", "Activation" and "In the pull
     request" sections (decision "The site-evals pair").
     - The corpus documents and their review flag. The ingest refuses invalid front matter, a secret
       (gitleaks) or personal data, and checks the whole folder before writing anything.
     - Chunks of about 400 tokens.
     - A new version starts as a candidate. It is activated only with a passing pre-release run of that same
       version, made in production, of the models configuration and eval set that will be live, and the
       version's latest stored run. Activation is one transaction, so exactly one version is active, and a
       rejected candidate never serves.
     - After activation, the brain data is published to R2.
     - Each answer records the corpus and models versions.
     - A change to prompts, models or retrieval gets a full eval run by André before it merges. There is no
       eval run per pull request, because it would spend the model credit on every push (HLD "6.4").
       `site-evals` stated a per-PR eval gate that doesn't exist, and this part corrects it.
  5. **Pre-release and nightly runs.**
     - A pre-release run covers the whole eval set on a candidate. A run over some datasets prints a report,
       stores nothing and gives no verdict.
     - The "Pass" rule.
     - The nightly run: a fixed subset on the live version with the models file visitors get. The subset covers
       every gated metric in each language.
     - A missed target or a leak alerts André. A run that failed only on cases it couldn't measure neither
       raises nor clears the alert.
     - Why the two kinds of run can differ.
     - Spend: each run has its own budget, never the daily budget visitors use. Eval runs call the paid model
       first, so the free quotas stay with visitors. This is the principle only, with no amounts and no model
       (decision "Facts in flux").
  6. **Reading the evals page.** It follows LLD "Dashboard pages" (`/dash/evals`, "Evals figures", "Live
     results", "Evals trend", "LangSmith figures"):
     - The current run is the one that let the live version go live.
     - The header gives the date, the corpus version, the models version, the verdict and the cases that failed
       to measure.
     - The metrics by layer and language: value, target, verdict and `n`, exactly as stored.
     - The live results block and its stale notice.
     - The trend, with live and blocked runs.
     - Failures and flipped results, with the career-fact and hidden-question exceptions.
     - The datasets with their counts and links, and the LangSmith figures.
     - The "no results yet" state.
     - A case that failed to measure is read as F04-T14 settles it (decision 7).
  7. **Model rounds** (LLD "6.12", "Stage-candidate run", "Per-call stats"; ADR 0017):
     - Why the order of the free chains is measured, not guessed.
     - A round: each stage's free candidates pass a probe, then each runs alone in its stage with no paid model
       behind it, over that stage's datasets. A rate limit, a timeout, an empty answer or a malformed reply
       counts against it, and the other stages keep the production chain.
     - The rerank stage is not measured.
     - The results files are published as they are, with no question or answer text.
     - Each round is a new dated post on the blog, and older posts stay as history. The chain order follows a
       round by André's call.
     - The part points to the rounds on the blog and states no round result and no current chain order.
- **Drafting sources** (recorded per section in `post-review.md`, AC1):
  - part 1: LLD "6.12", "Eval set" and "How a case runs"; F03 spec, "Datasets"; the dataset files' header
    comments;
  - part 2: LLD "6.12", "Layers and metrics", "Expected layer", "Tool use", "Faults", "Trace checks" and
    "Public-view check"; `config/evals.yaml`; `rag_core.evals.metrics`; the dashboard's metric catalog;
  - part 3: LLD "6.12", "Eval judge" and "Judge agreement"; LLD "6.1" (the judge rule);
  - part 4: LLD "6.1"; HLD "6.3" and "6.4"; LLD "5. Interfaces", "Published data"; the `site-evals` pair;
  - part 5: LLD "6.12", "Pass", "Spend" and "Nightly run"; LLD "6.10 Alerts"; LLD "7. Background processes";
  - part 6: LLD "8. Client", "Dashboard pages"; F03 spec, "The page"; F04-T14's LLD text;
  - part 7: LLD "6.12", "Stage-candidate run"; ADR 0017; F02-T14's task and round 1's post in zorzo-site.
- **Words.** "Eval judge" always, never "the judge", which is the verification step in "How the site works"
  (GLOSSARY "Eval set", "Faithfulness"). In Portuguese, dataset, layer and run-kind names stay as in the code
  (`golden`, `retrieval`, `pre_release`). This follows André's rule for service and step names (F04-T09
  `post-review.md`). Metric names follow the page's Portuguese catalog.
- **Facts in flux (decision 4).** F02-T15 is still open. Its full run failed: the eval judge was
  throttled, 45 cases failed to measure, and 14 answers ended degraded (its `eval-run.md`, run 1). Until it
  closes, the parts don't state:
  - **No run result,** from any run: the values are on `/dash/evals`;
  - **No eval judge model or provider** (OpenRouter's Mistral Small today, adopted 2026-12-08), and no judge
    retry values (`JUDGE_ATTEMPTS`, the cooldown wait), added after that run and not yet proven by a full run;
  - **No paid model** of the paid-first rule and **no run budget** (`run_budget_usd`, `nightly_run_budget_usd`);
  - **No nightly subset size:** `nightly.yaml` says to revisit it;
  - **No `LEGITIMATE_HIDDEN_MAX` value:** `config/evals.yaml` calls it a guess until a real run measures it.
    The part says the share of legitimate questions hidden has a ceiling, without the number;
  - **No claim that a version has gone live** with a passing run;
  - **Nothing about the deploy's smoke run** (F05-T05, in progress), which belongs to the delivery, not to the
    evals.

  Settled and stated: the datasets, layers and metric definitions, the gated targets in `config/evals.yaml` (each
  held by a corpus-values row), the eval judge's rules, the activation rules, the "Pass" rule, the nightly alert
  rule and the page's reading. If F02-T15 merges a change to any of these before this task's PR, the affected
  parts are re-read before André's review (decision 4).
- **No images.** The parts ship with text only, so zorzo-site has no diff. Screenshots of the dashboard pages
  are F04-T12's (its task names images), and part 6 would repeat them. A figure can be added later through
  F04-T09's figures file, with no corpus change.
- **Golden cases (question text approved, decision 5).** Four new cases and one retargeted. They cover parts
  1, 3, 4, 5 and 6, with each case expecting one part in its language:
  - `en-how-the-site-is-evaluated`: "How is the quality of this site's answers measured before a change goes
    live?" → `evals-the-eval-set-en`.
  - `en-eval-judge`: "Who scores the eval runs, and how do you know that scorer can be trusted?" →
    `evals-the-eval-judge-en`.
  - `pt-evals-page`: "Como eu leio a página de evals do site?" → `evals-reading-the-evals-page-pt`.
  - `pt-nightly-run`: "O que o site mede toda noite, e o que acontece quando um número cai?" →
    `evals-pre-release-and-nightly-runs-pt`.
  - `pt-corpus-activation` (existing, "Como uma versão nova do corpus entra no ar?"): `site-evals-pt` becomes
    `evals-the-activation-gate-pt` (decision "The site-evals pair").

  They go under "English: this site" and "Portuguese: this site". Four cases add about 2% to a full run. A case
  per part per language (14) would add about 7%, and AC3 asks for one per language. The `tools` and nightly
  files don't change. Risk: `route` declined three golden questions in F04-T09's run, so an evals question may
  be declined before any search. The retrieval run (AC3) doesn't see that, and a run with the real models
  would.
- **Decision 1 (owner, 2026-12-09): seven parts,** one per AC1 topic, as in the table above.
  - One topic per part, so a question lands on one document and a golden case names one source. Each part has
    about 2,000 characters of room, so a later fact edit doesn't force a re-split.
  - Rejected: (b) six parts, with the model rounds in part 5, which would sit at about 5,400 characters in
    English and 6,000 in Portuguese, one paragraph from the cap; (c) five parts, which don't fit the cap.
- **Decision 2 (owner, 2026-12-09): the `site-evals` pair is absorbed and removed.** The series carries every
  fact of `site-evals` that is still true, and the pair is deleted.
  - One text per fact, so the posts and the old page can't drift (F04-T09's decision 2 for the same case). Two
    texts with the same fact can't take two of the `RERANK_TOP_N` passages, since the pair rule merges only
    `<base>-en` and `<base>-pt`. It also drops `site-evals`' wrong per-PR eval gate and its "seven datasets" (now
    nine).
  - What follows: `pt-corpus-activation` expects part 4; the four `site-evals` corpus-values rows move to their
    parts; `KIND_LABELS["site_doc"]` drops "and its evals".
  - **The `site_doc` kind stays,** though it may end up with no document once F04-T10 removes `site-code-map`.
    Removing the kind would need a migration, since `documents.kind` is checked by the database against the
    kind list (`apps/dashboard/data/migrations/0001_initial_schema.py`), and that is out of this task's scope. An
    empty kind is harmless: `search_corpus` with it finds nothing.
  - The coverage table in `post-review.md` maps each `site-evals` section to the part that carries it, or
    "dropped" by André's call: intro → part 1; "The corpus" → part 4; "Evals" → parts 1 to 3; "Activation" →
    parts 3 and 4; the R2 paragraph → part 4; "In the pull request" → part 4, corrected.
  - Rejected: (b) keep it beside the series, so two texts state the same targets and the stale paragraph stays;
    (c) cut it down to an overview naming the parts, a third place for the same facts, in a `site_doc` the blog
    never shows.
- **Decision 3 (owner, 2026-12-09): the AC3 run is the free retrieval run only.** It costs nothing and proves
  "expects the post among its sources". AC3 doesn't ask for a pass. Accepted gap: it can't see a `route` decline.
  Rejected: (b) a golden run with the real models after it (about US$0.04, as F04-T09's run 2).
- **Decision 4 (owner, 2026-12-09): settled facts only.** The parts are drafted and reviewed now with only the
  settled facts (decision "Facts in flux"). If F02-T15 merges a change to the eval judge, paid-first or the run
  budgets before this task's PR, parts 3 and 5 are re-read before André's review. Rejected: (b) wait for F02-T15
  to close, which blocks the series on an open task; (c) name today's setup with a "since" date, which puts in
  the corpus what is most likely to change, with no test to catch a stale model name.
- **Decision 5 (owner, 2026-12-09): the golden questions are approved as written** (decision "Golden cases").
- **Decision 6 (owner, 2026-12-09): the size test is consumed from F04-T10.** F04-T10 owns
  `tests/ingest/test_corpus_posts.py`, which checks that every corpus post of kind `post` fits `get_document`
  whole. This task adds no test of its own: its seven pairs fall under that test once both are merged, and
  `post-review.md` still records each part's measured size (AC1).
- **Decision 7 (owner, 2026-12-09): part 6 states F04-T14's rule, and this PR merges after F04-T14's.** The page
  the reader opens will follow F04-T14, so the post does too. The rule, consumed from F04-T14: the run decides
  once whether a case failed to measure; the evals page header gives the run's count of such cases
  (`eval_runs.metrics.failed_to_measure`), which `/dash/defenses` also reads; such a case gets no verdict about
  its answer; and on `/dash/defenses` a case on that list is marked "failed to measure", while an attack with no ended layer gets no mark only in a run that stores no list. Part 6 is drafted from
  F04-T14's merged LLD text. Rejected: (b) only what holds before and after; (c) F04-T14 in "Blocked by".
- **Decision 8 (owner, 2026-12-09): part 6 is the full reading of `/dash/evals`.** F04-T12's dashboard post gives
  that page one paragraph that names part 6. One text per fact. Rejected: (b) F04-T12 writes it and part 6 is
  dropped, against this task's AC1; (c) both write it in full, two texts that drift.
- **Decision 9 (owner, 2026-12-09): the LLD "6.12" pointer is applied** in the plan commit ("Documents
  updated").
- **File references.** A part that names a file follows F04-T10's form: the repository, the path and the line in
  inline code, as plain text, with no link.
- **Sibling plans.** Text collisions with no shared decision, besides F04-T10's size test (decision 6), F04-T12's
  paragraph (decision 8) and F04-T14's rule (decision 7):
  - F04-T10 to F04-T12 also add golden cases and corpus-values rows: the merges touch the same files.
  - F04-T10 removes the `site-code-map` pair, so the `site_doc` kind may end up empty (decision 2).
- **PR order:** after F04-T14's PR (decision 7). The task has only a zorzo-api PR.

## Files and interfaces

zorzo-api:

- `domains/zorzo/src/domain_zorzo/corpus/evals-{the-eval-set,layers-and-metrics,the-eval-judge,the-activation-gate,pre-release-and-nightly-runs,reading-the-evals-page,model-rounds}-{en,pt}.md`:
  new, 14 files. Drafted by Claude and reviewed by André.
- `domains/zorzo/src/domain_zorzo/corpus/site-evals-{en,pt}.md`: removed (decision 2).
- `domains/zorzo/src/domain_zorzo/evals/golden.yaml`: four new cases, and `pt-corpus-activation`'s source
  changes.
- `domains/zorzo/src/domain_zorzo/tools/search_corpus.py`: `KIND_LABELS["site_doc"]` becomes "pages mapping this
  site's code".
- `tests/ingest/test_corpus_values.py`:
  - the four `site-evals` rows name their parts: `chunk_tokens` → `evals-the-activation-gate`;
    `faithfulness`, `citation_validity` and `abstention` → `evals-layers-and-metrics`;
  - new rows for each other value a part states: `decline`, `language_match`, `offensive_hidden` and
    `judge_agreement_min` from `config/evals.yaml`, and `RECOVERED_MIN` from `rag_core.evals.metrics`;
  - the docstring names the series.
- Task folder: `post-review.md`, `eval-run.md`, `manual-check.md` with its screenshots, and `review-nits.md`.

zorzo-site: no change. The real build of AC4 runs on the zorzo-api branch.

## Existing tests that change

- `tests/ingest/test_corpus_values.py`: the four `site-evals` rows point to their parts, with the parts' English
  and Portuguese sentences. Same keys and owners. New rows are added for the other stated values.
- `golden.yaml`'s `pt-corpus-activation` (data, not a test file). The real-corpus test is unchanged and checks it.

## Data change

- **Corpus:** the seven post pairs are new, and `site-evals` is removed (decision 2). This is a new corpus
  version: activating it in production needs a passing pre-release run of that version, André's step (LLD
  "6.1").
- **Eval set:** four golden cases, and one case's source changes. The eval set version changes, so earlier runs
  no longer qualify for activation (LLD "6.1"). André approved the question text (decision 5).
- **Local runs:** the AC3 retrieval run uses a local candidate of the real corpus with the real embedder, and the
  eval judge on local Ollama, with no provider call. A run with the real models happens only with André's
  authorization, which this task doesn't ask for (decision 3).

## Documents updated

Applied in the plan commit (the owner approved the text, 2026-12-09; decision 9).

- `docs/lld.md`, "6.12 Eval run", after the "Status" line, a new sentence:

  > The corpus series "How the site is evaluated" (`evals-*` posts, planned, F04-T13) explains this section to visitors;
  > a task that changes a rule a part states updates that part, and the gated targets it states are held to
  > `config/evals.yaml` by `tests/ingest/test_corpus_values.py`.

  Why: the corpus-values test catches a changed number, not a changed rule, and LLD "6.12" changes often (F04-T14
  is changing it now). Rejected: no pointer, as F04-T09 has none for "How the site works". Then the drift shows
  only when someone reads the post.
- `docs/lld.md`, header date: stays 2026-12-09, the day the text is applied.
- `docs/hld.md`: no change. Flow 6.4 already states the rule part 4 restates.
- `GLOSSARY.md`: no change. "Eval judge" is used as LLD "6.12" uses it.
- `task.md`: Status "in progress". "Decisions consumed from other tasks" gains the size test (F04-T10, decision 6)
  and the failed-to-measure rule (F04-T14, decision 7). AC1 to AC4 already have their IDs, and their text doesn't
  change.
