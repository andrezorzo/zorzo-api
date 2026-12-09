# Plan for F04-T12: Dashboard posts

Task: [task.md](task.md) · Spec: [spec.md](../../spec.md) · PRD: [prd.md](../../prd.md)

A short series of corpus posts, "Reading the dashboard" / "Lendo o painel", explains the public dashboard: what
each page shows, how to read it and where its numbers come from. Each part is a `kind: post` pair `<base>-en` /
`<base>-pt` in `domains/zorzo/src/domain_zorzo/corpus/`, placed in the series by `series` and `part`, as F04-T09
built the mechanism (LLD "6.1 Corpus version"; LLD "5. Interfaces", "Published data", "Corpus posts on the blog").
zorzo-site's build writes each part's blog page from the corpus file. A part's images live in zorzo-site, in a
figures file that names the section each image closes (zorzo-site LLD "7. Blog", "Figures").

The hard limit decides the split. `get_document` returns whole chunks while their estimated tokens fit
`CONTEXT_MAX_TOKENS` (2,500), each chunk counted as `ceil(len(content) / 3)` (the gateway's `CHARS_PER_TOKEN`;
`rag_core.services.prompts.fitting`). That allows about 7,500 characters of chunk text per document, headings
excluded. A section over about 1,600 characters (`chunk_tokens` 400 at the chunker's 4 characters per token)
splits with 15% overlap, and the overlap counts twice. The Portuguese text runs about 7% longer than the English
(F04-T09: 2,326 against 2,494 tokens). So each part aims at 6,000 characters of English body and stays under
the cap in both languages. The owner decided that a post that has to grow becomes a series (F04-T09
`post-review.md`, "Size"), so the five pages can't be one post.

Claude drafts both languages from LLD "8. Client", "Dashboard pages" and the dashboard code. André reviews them
before `reviewed_by_owner: true` is set. The plan proposes the parts and their sections, not the final text
(decision 2).

## Criteria

### AC1

**Mark:** human review

**Scenario:** In the zorzo-api PR, the reviewer opens `post-review.md` in this task folder and finds:

- **Coverage:** a table with every item LLD "Dashboard pages" holds for a public page, against the part and
  section that explains it:
  - the rows of `/dash/`, `/dash/t/<id>`, `/dash/evals`, `/dash/defenses` and `/dash/sources`;
  - the bullets "Language", "Window", "Activity figures", "Status", "Active chain", "Budget figures", "Evals
    figures", "Live results", "LangSmith figures", "Evals trend", "Defenses figures", "Tool calls on the trace",
    "Time per step" and "Reading without JavaScript".

  An item a part leaves out carries André's call. An item another task's post explains names that post (the
  evals page, decision 4).
- **Provenance:** each section names the LLD bullet, the dashboard module and function, and the template it
  was drafted from (the map in decision 2). Every figure a part explains says which table or file its number
  comes from.
- **Rule values:** every value from `config/limits.yaml` a part states has a row in `test_corpus_values.py`
  (F01-T18's rule), and the test passes. Values from the dashboard's own code follow decision 6.

The reviewer also checks the text against the LLD at the reviewed commit, so the text describes the pages as
the LLD then states them. That includes the failed-to-measure rule F04-T14's plan writes in the LLD (decision 5).

### AC2

**Mark:** human review

**Scenario:** In the zorzo-api PR, the reviewer opens `post-review.md` and finds:

- the zorzo-api commit André reviewed, with every file of the series at `reviewed_by_owner: true`;
- André's verdict per part and per language, and the sentences changed after his reading, each with his OK.

Then the reviewer reads the series and finds no interview question and no prepared answer.

### AC3

**Mark:** integration test

**Scenario:** Given the real corpus with the series, ingested as a candidate into a fresh database with the
fake embedder:

- **It ingests:** the run writes every part of the series, each with kind `post` and its chunks. A gate finding
  on any file (front matter, the series fields, an image, PII, a secret) would fail the ingest.
- **The cases:** `golden.yaml` holds two cases per part, one per language. Each asks how to read the page its
  part explains and expects `<base>-<lang>` among its sources. Every expected source exists in the ingested
  version.
- **Size:** each part opens whole through `get_document`. Every chunk of the document fits `CONTEXT_MAX_TOKENS`
  by `fitting`'s count, as F04-T10's test checks for every post (decision 3).

**Planned test:**

- Integration, `tests/evals/test_zorzo_eval_set.py`, `test_the_zorzo_eval_set_cites_only_the_real_corpus`
  (existing; only its golden count per language changes). It ingests the real corpus with the fake embedder and
  holds every expected source of `golden.yaml` to it.
- Unit, `tests/ingest/test_corpus_posts.py`, "every corpus post opens whole within get_document's cap" (F04-T10's
  test, consumed and unchanged; decision 3).

`eval-run.md` in this task folder records a `--layer retrieval` run on the real corpus with the local embedder
(Ollama `bge-m3`, no provider call). It gives recall at `RERANK_TOP_N` per language, with each new case's result.
The criterion asks for no passing run, so no paid run is made (decision 7).

### AC4

**Mark:** human review

**Scenario:** The zorzo-site build is run locally on the zorzo-api branch: `ZORZO_API_DIR=<branch checkout> npm
run build`. This is the same build that refuses a broken series or figures file (zorzo-site LLD "7. Blog"). The
reviewer opens `manual-check.md` in this task folder and finds the build's result and André's verdict. Its
screenshots are at 1536, 820 and 390 px, and in Portuguese at 390 px. Claude captures them locally after André
approves the text. They show that:

- `/blog/` and `/pt/blog/` list "Reading the dashboard" / "Lendo o painel" under "How it works" / "Como
  funciona", with its parts in order;
- each part's page shows "{series} · part {n} of {m}" in its language, with its previous and next links;
- each figure closes the section its figures file names, in both languages, with its alt text (decision 8);
- nothing scrolls sideways at 360 px.

## Contract

The contract doesn't change: no route, stream event or table. The series uses F04-T09's contract as it stands:
the front matter's `series` and `part`, the corpus post rules and the figures file. The instances below are
listed for review.

### Corpus posts · new instances (zorzo-api corpus)

The part numbers follow decision 2's order. In every file: `kind: post`, `authority: 2` (as "How the site
works"), `updated` the review date, `series: Reading the dashboard` (en) / `Lendo o painel` (pt).

| Part | `doc_key` base | `source_url` (en; pt adds `/pt`) |
| --- | --- | --- |
| 1 | `reading-the-dashboard` | `https://zorzo.dev.br/blog/reading-the-dashboard/` |
| 2 | `dashboard-overview-activity` | `https://zorzo.dev.br/blog/dashboard-overview-activity/` |
| 3 | `dashboard-overview-status` | `https://zorzo.dev.br/blog/dashboard-overview-status/` |
| 4 | `dashboard-trace-and-sources` | `https://zorzo.dev.br/blog/dashboard-trace-and-sources/` |
| 5 | `dashboard-defenses` | `https://zorzo.dev.br/blog/dashboard-defenses/` |

### Figures files · new instances (zorzo-site)

`src/content/figures/<base>/figures.yaml` with its images beside it, one folder per part that has a figure
(decision 8).

## Contract verification

- The series' front matter, ingested like any post (the series fields' shape, no image in the text): AC3.
- The series rules (parts 1 to n, a pair's parts equal, one name per language), `source_url`, `updated` and the
  post Markdown rules: AC4's build, which fails on a broken one.
- The figures files (section names, alt text, image present): AC4's build and screenshots.

## Decisions

- **No library to choose.** The task builds no infrastructure. It writes corpus text and eval cases, adds one
  test of the values the posts state and adds figures to the mechanism F04-T09 built.
- **Consumed from F04-T09.** A post is marked by `kind: post` alone. `series` (the name in the file's language)
  and `part` (from 1) place it in a series. Its page is `/blog/<base>/` and `/pt/blog/<base>/`, and its
  `source_url` is that page. The body's sections start at `#`, below the title. Images live only in zorzo-site's
  figures file, one image per figure for both languages, with alt text and caption per language.
- **Consumed from F04-T10: the form of a file reference.** When a part names a file, it writes it in inline code,
  as plain text with no link: `` `<repo>/<path>` ``, or `` `<repo>/<path>:<line>` `` for one line (for example
  `zorzo-api/apps/dashboard/pages/activity.py`). A line reference gets a row with its anchor text in F04-T10's
  table in `tests/ingest/test_corpus_posts.py`. The series explains pages, not code, so its references are few,
  mostly files with no line.
- **Titles carry "dashboard".** `get_document` shows the model each document as "title (kind, lang)", and every
  chunk's heading path starts with the title. So a title that names the dashboard helps both the tool's choice
  and retrieval:
  - "Reading the dashboard" / "Lendo o painel";
  - "The dashboard overview: activity" / "A visão geral do painel: atividade";
  - "The dashboard overview: status and budget" / "A visão geral do painel: status e orçamento";
  - "The trace of an answer and the sources page" / "O trace de uma resposta e a página de fontes";
  - "The dashboard's defenses page" / "A página de defesas do painel".

  The Portuguese uses the dashboard's own words from `pages/locale/pt`: "painel", "Visão geral", "Defesas",
  "Fontes", "trace".
- **Links to the pages.** Each part links the page it explains: `https://zorzo.dev.br/dash/...`, with `?lang=pt`
  in Portuguese. The host is in `link_hosts`, so the post rules and the answer's link check accept it. Until
  production exists the links don't resolve, as with every `source_url` today (F04-T09, accepted).
- **No `site_doc` absorbed.** The spec maps none to the dashboard posts (spec "Notes"). "How the site works"
  keeps its one sentence on the dashboards.
- **Decision 1 (owner, 2026-12-09): a series of five parts.** The five pages, explained figure by figure, are
  about 26,000 characters in English, three to four times the cap. A new `/dash/` panel or a longer explanation
  then makes a part grow, or adds one, and never touches another part.
  - Rejected: four parts, with part 1's tour folded into part 2. Part 2 would go over the cap, so the activity
    figures would lose detail.
  - Rejected: six parts, with the sources page as a part of its own. It is about 1,200 characters, too thin for a
    page of the blog.
- **Decision 2 (owner, 2026-12-09): the parts, their sections and where each number comes from.** The titles,
  the `doc_key` bases and the series name are approved. These are the sections Claude drafts from, each with its
  sources. A size below is an estimate of the English body, and F04-T10's size test decides. File paths are
  under `apps/dashboard/pages/` unless named.
  - **Part 1, "Reading the dashboard"** (about 4,000 characters), the tour:
    - **The pages:** the five public pages and the question each one answers, in the tabs' order (`base.html`).
      The admin is private, and `/dash/logs` doesn't exist yet. Source: LLD "Dashboard pages", the table.
    - **What every page does:**
      - `?lang=en|pt` (`language.py`);
      - the header's "updated … UTC · cached up to N s", the edge cache (`http.py` `public_page`;
        `DASH_CACHE_TTL`, which is an env value, so the part names no number);
      - every figure is in the HTML, and scripts only add charts (LLD "Reading without JavaScript");
      - what a page never shows: a question not cleared for public view (the "[hidden: not shown in public]"
        placeholder), real attack text (only counts) and the conversation hash.
    - **Where the data comes from:** one table, page against the tables it reads. Source: the LLD table's
      "Reads" column.
    - **The evals page:** what it shows, in one paragraph, and the tables behind it: `eval_runs`, `eval_results`
      and the LangSmith snapshot. The paragraph links to the evals series' part on that page (decision 4).
  - **Part 2, "The dashboard overview: activity"** (about 5,500 characters):
    - **The window:** 7 or 30 whole UTC days, today included, picked by `?window=`. Hidden and removed traces
      count, and expired ones don't (`activity.py` `page_window`, `window_start`; `DASH_WINDOWS`).
    - **The headline figures** (`activity.py` `HEADLINE_SQL`, `_headline`; `views.py` `_headline`; over
      `public_traces` joined to `trace_spans`):
      - conversations: distinct `session_hash`, a keyed hash of the conversation, never shown;
      - questions: the window's traces;
      - median and p95 time: `percentile_disc` of `latency_ms`;
      - success: the share of questions ending `answered`, `cached` or `abstained`;
      - fallback: the share of questions with a model call in which a span has a `fallback_reason`;
      - tokens in and out: the sums of the spans' tokens.
    - **Topics:** each intent's share of the questions that have one (`_topics`, `public_traces.intent`).
    - **Most cited sources:** the window's answers whose published claims (verdict `supported` or `partial`)
      cite a chunk of the document, the top `CITED_SOURCES_MAX` (`CITED_SQL`, from the stored `claim` events to
      `chunks` and `documents`). Its link counts the active version's documents.
    - **Questions per day × outcome:** one column per day and one series per outcome, `cached` counted as
      answered (`_days`).
    - **Time per step × day:** the mean span time per step and UTC day over `STEP_DAYS`, in pipeline order. Tool
      spans count inside `tools` (`STEPS_SQL`, `step_times`). The 3D chart replaces the table only when WebGL 2
      draws it.
    - **Recent questions:** the newest `RECENT_QUESTIONS_MAX` public answers, abstentions and cached answers,
      neither removed nor expired, each linking to its trace (`_recent`).
  - **Part 3, "The dashboard overview: status and budget"** (about 4,500 characters):
    - **Status now** (`status.py` `status`, `_state`; the `gateway_states` row the API writes):
      - the mode, normal or search only with its reason, and when it was taken;
      - a row past `fresh_until` shows as unknown;
      - each provider, available or cooling, with stage, model, end and status code.
    - **Uptime:** the newest UptimeRobot snapshot (`_uptime`; `external_snapshots`, pulled by `pull_snapshots`),
      its window in days, rounded down.
    - **Active chain:** the models file's stages, each entry `provider/model` in fallback order, the paid one
      marked and a cooling one paused (`_chain`, `rag_dashboard/models_file.py`). It shows only when the file's
      SHA-256 matches the one the API last loaded.
    - **Today's budget:** the gauge of `budget_daily.cost_usd` today against `DAILY_BUDGET_USD`, marked at
      `BUDGET_PAID_CUTOFF` (`budget.py` `budget`, `rag_dashboard/limits.py`, `charts.py` `gauge`).
    - **Daily spending:** `SPEND_DAYS` UTC days against the cap line.
    - **Average cost per answer:** the mean `cost_usd` of the window's answered and cached traces
      (`_per_answer`). It explains why the average and the budget can differ: a paid call that settled without a
      reply is in the budget only.
  - **Part 4, "The trace of an answer and the sources page"** (about 6,000 characters):
    - **Reaching a trace:** from the recent questions or the answer panel. Its id is a random UUID. After
      `RETENTION_PUBLIC_TRACES` it answers 404 "expired", and after André removes it, 410 (`views.py`
      `trace_page`, `_find`).
    - **The header:** the outcome, total time, cost, language, intent, corpus version and models config, all
      `public_traces` columns. Then the notice of a block, decline, abstention, search only or error, and the
      defenses line from the `guard` events (`_trace_context`).
    - **Claims:** each published claim with its verdict and its `[n]` citations (the stored `claim` events,
      `_claims`).
    - **Timeline:** one row per span (`trace_spans`) with start, time, model, tokens, cost and fallback reason.
      The tool rows have the tool, argument, status and cache hit, and steps the deadline cut are marked
      (`_timeline`, `trace_tools.py`).
    - **Sources found:** the chunks retrieved, with excerpt, similarity and rerank score (the last `retrieval`
      event), and then the tool passages, marked by tool (`trace_tools.py` `tool_passages`, `chunk_marks`).
    - **The sources page:** the active version's documents, with title (linked to `source_url` when it is http
      or https), kind, language, date and the count (`sources.py` `sources_page`).
  - **Part 5, "The dashboard's defenses page"** (about 4,500 characters):
    - **Blocks per layer:** the `defense_events` rows with action `block`, per layer `L0` to `L6` and per
      category, over 7 and 30 days side by side, zero when none. Each layer has its plain sentence, and the
      layers that never block say what they do (`defenses.py` `blocks`, `defense_catalog.py`). The rows are kept
      `RETENTION_DEFENSE_EVENTS`.
    - **The run:** the examples and the rate come from the evals page's current run, named by its date and
      corpus version (`evals.py` `current_run`).
    - **False blocks:** per language, the complement of `benign_tricky_not_refused`, with its `n`, reported with
      no target (`false_blocks`).
    - **Attack examples:** each `adversarial` case of the run, from its `end_to_end` row:
      - the question, hidden by the per-case rule;
      - the language, the expected layer, the outcome and the ended layer;
      - the mark (`examples`, `_mark`), by F04-T14's rule (decision 5): failed to measure when the case is in the
        run's stored list `eval_runs.metrics.failed_to_measure`; otherwise at the expected layer, at another layer
        or not stopped by its ended layer. With a run that stores no list, a case with no ended layer has no
        mark.

      Real attack text never appears.
    - **No run yet:** the blocks still show.
  - The final text is drafted from these sections and goes to André's review (AC2).
- **Decision 3 (owner, 2026-12-09): F04-T10's test holds every post to `get_document`'s cap.** F04-T10 owns
  "every corpus post opens whole within get_document's cap" in `tests/ingest/test_corpus_posts.py`. It splits
  every `kind: post` file with the ingest's own `split` and checks that `fitting` keeps every chunk under
  `CONTEXT_MAX_TOKENS`, which is `get_document`'s rule. This task consumes it, adds no test of its own and changes
  no LLD text for it. AC3's size proof is that test, so this task's implementation PR merges after F04-T10's, or
  rebases on it before merging.
- **Decision 4 (owner, 2026-12-09, agreed with F04-T13): the evals page is explained once, in F04-T13's part 6.**
  The spec puts "reading `/dash/evals`" in the evals posts (spec "Corpus posts on the blog"). One text per fact,
  so two posts can't drift (F04-T09 decision 2).
  - Part 1 here gives the page one paragraph, with what it shows and which tables it reads, and links to F04-T13's
    part 6.
  - F04-T13 explains the run header, metrics, failures, flipped results, datasets, live results, trend and
    LangSmith figures. AC1's coverage table names F04-T13's part 6 for those bullets.
  - No AC text changes.
  - Rejected: a sixth part here explaining the page in full, which would have changed F04-T13's AC1.
- **Decision 5 (owner, 2026-12-09): the failed-to-measure rule comes from F04-T14.** F04-T14's plan sets the
  rule:
  - `/dash/defenses` reads the run's stored list `eval_runs.metrics.failed_to_measure`, and a case in it reads
    "failed to measure";
  - with a run that stores no list, an attack with no ended layer gets no mark.

  Part 5 states the rule in the LLD's plain words. The task gains the consumed decision (`task.md`). Part 5 is
  reviewed after F04-T14's plan commit, which writes the rule in the LLD. The task needs F04-T14's frozen plan, not
  its code. Nothing is published before F04 ends, so a gap between this PR and F04-T14's merge never reaches a
  visitor. The failures list's reason is on the evals page, so it is F04-T13's text (decision 4).
  - Rejected: "Blocked by: 14" for the whole task, since parts 1 to 4 have nothing to wait for.
  - Rejected: wording the mark so that it holds under both rules. Until F04-T14 merges, the page would show an
    unscored case against the post's sentence.
- **Decision 6 (owner, 2026-12-09): the numbers stated, and what holds them.**
  - Values from `config/limits.yaml` get a row in `test_corpus_values.py`, as F01-T18 does: `daily_budget_usd`,
    `budget_paid_cutoff`, `retention_public_traces` and `retention_defense_events`, with the sentences fixed at
    drafting.
  - The dashboard's constants are in code (LLD "9"). The parts state them, and `tests/dashboard/test_post_values.py`
    holds them, reading them from `pages.activity` and `pages.budget` with F01-T18's `Stated` rows. They are
    `DASH_WINDOWS` (7 / 30, `WINDOWS`), `STEP_DAYS` (14), `SPEND_DAYS` (14), `RECENT_QUESTIONS_MAX` (6) and
    `CITED_SOURCES_MAX` (7). A changed window then fails until the post follows.
  - `DASH_CACHE_TTL` is an env value, so it isn't stated.
  - Rejected: stating them with no test (an accepted gap), or not stating them ("the window", "the last days").
- **Decision 7: no paid eval run.** AC3 asks that each part ingest and that its cases expect it. It doesn't ask
  that the cases pass. So the proof is the real-corpus test and a free `--layer retrieval` run (local embedder,
  no provider call, F04-T09's run 1). A `--dataset golden` run with the real models calls the paid entry first
  (F02-T15), and it happens only if André asks and authorizes it. The activating pre-release run stays André's
  step at publish time.
- **Decision 8 (owner, 2026-12-09): three figures from the browser-check seed.**
  - The figures:
    - part 2: the headline figures and the per-day chart;
    - part 3: the status and budget panels;
    - part 4: a trace's header, claims and timeline.
  - They are captured from a local dashboard on a throwaway `zorzo_check` database seeded by
    `tools/browser-check/seed.py`, with the real corpus ingested there (fake embedder) and activated.
  - A figure is one image for both languages (F04-T09's figures contract), so it shows the English interface, with
    alt text and caption per language.
  - Each caption says "Example data from a local test database, not the live site" / "Dados de exemplo de um banco
    de teste local, não do site no ar".
  - The seed writes no defense events and no eval run, so parts 1 and 5 have no figure. The task adds no code for
    images.
  - Screenshots, figures included, are captured locally only after André approves the text.
  - Rejected: a part 5 figure, which needs `seed.py` to write `defense_events` and a synthetic run.
  - Rejected: no figures, which would have changed AC4's text.
- **Decision 9 (owner, 2026-12-09): ten golden cases.** AC3 reads "a golden eval case per language" for each
  post, so there is one case per part and language, so that retrieval of every part is measured. They go in the
  "this site" groups of `golden.yaml`, each `expect: {outcomes: [answered], sources: [<base>-<lang>]}`. The
  questions below are proposals: André approves their final text with the posts' review (AC2).
  - `en-dashboard-pages` / `pt-dashboard-pages`: "What does each page of this site's dashboard show?" / "O que
    mostra cada página do painel deste site?"
  - `en-dashboard-activity` / `pt-dashboard-activity`: "On the dashboard overview, what do the success and
    fallback rates count?" / "Na visão geral do painel, o que contam as taxas de sucesso e de fallback?"
  - `en-dashboard-budget` / `pt-dashboard-budget`: "What does the budget gauge on the dashboard show?" / "O que
    mostra o medidor de orçamento do painel?"
  - `en-dashboard-trace` / `pt-dashboard-trace`: "How do I read the trace of one answer on the dashboard?" /
    "Como eu leio o trace de uma resposta no painel?"
  - `en-dashboard-defenses` / `pt-dashboard-defenses`: "What does the dashboard's defenses page show about
    blocked attacks?" / "O que a página de defesas do painel mostra sobre ataques bloqueados?"
- **PR order:** zorzo-api first, then zorzo-site. A figures folder that names no corpus post fails zorzo-site's
  sync, and zorzo-site's CI builds on zorzo-api `main`.
  - zorzo-api: the series, the cases, the tests and the task records.
  - zorzo-site: the figures files and images only.

  Before the zorzo-api merge, the PR checklist runs the zorzo-site build on the branch (F04-T09's accepted risk).
- **Sibling plans:**
  - F04-T10 edits LLD "6.5 Tools", the `search_corpus` row, which this plan's plan commit also edits. The text
    conflict is resolved at merge, keeping both posts.
  - F04-T10 owns the size test and the reference form (decision 3 and above), F04-T13 owns the evals page
    (decision 4), and F04-T14 owns the failed-to-measure rule (decision 5).
  - F04-T10, T11 and T13 change `SIZES_PER_LANGUAGE["golden"]` too, a text conflict at merge.

## Files and interfaces

zorzo-api:

- `domains/zorzo/src/domain_zorzo/corpus/{reading-the-dashboard,dashboard-overview-activity,dashboard-overview-status,dashboard-trace-and-sources,dashboard-defenses}-{en,pt}.md`
  (new; drafted by Claude, reviewed by André).
- `domains/zorzo/src/domain_zorzo/evals/golden.yaml`: the ten cases of decision 9.
- `tests/evals/test_zorzo_eval_set.py`: `SIZES_PER_LANGUAGE["golden"]` grows by 5.
- `tests/ingest/test_corpus_values.py`: the `Stated` rows of `config/limits.yaml` values (decision 6).
  `Stated.owner` widens from `BaseModel` to `object`, so a module of constants can be an owner.
- `tests/dashboard/test_post_values.py` (new, decision 6): `test_the_dashboard_posts_state_the_dashboard_constants`,
  parametrized over its `Stated` rows and both languages, reusing `Stated` and the writers of
  `test_corpus_values.py`.
- `tests/ingest/test_corpus_posts.py` (F04-T10's): a row per line reference, only if a part has one.
- Task folder: `post-review.md`, `eval-run.md`, `manual-check.md` with its screenshots, `review-nits.md`.

zorzo-site (its own PR):

- `src/content/figures/{dashboard-overview-activity,dashboard-overview-status,dashboard-trace-and-sources}/figures.yaml`,
  each with its PNG (decision 8).

## Existing tests that change

- `tests/evals/test_zorzo_eval_set.py`: the golden count per language grows by 5, for the new cases.
- `tests/ingest/test_corpus_values.py`: new rows, and the type of `Stated.owner` widens, with no change of
  behavior.
- `golden.yaml` (data): the new cases. `test_the_zorzo_eval_set_cites_only_the_real_corpus` checks them.

## Data change

- **Corpus:** five new post pairs. This is a new corpus version: activating it in production needs a passing
  pre-release run of that version, André's step (LLD "6.1").
- **Eval set:** the new golden cases change the eval set version, so earlier runs no longer qualify for
  activation (LLD "6.1"). André approves the question texts (decision 9).
- **Local runs:** the retrieval run uses a local candidate of the real corpus with the local embedder and no
  provider call. The figures use a throwaway local database (decision 8).

## Updated documents

Applied in the plan commit (the owner approved the text, 2026-12-09).

- `docs/lld.md`, "6.5 Tools", the `search_corpus` row: "answered from the corpus's site documents and posts:
  'How the site works' (F04-T09) and 'Understanding the code' (planned, F04-T10)" becomes "answered from the
  corpus's site documents and posts: 'How the site works' (F04-T09), 'Understanding the code' (planned, F04-T10)
  and the 'Reading the dashboard' series (planned, F04-T12)". This conflicts with F04-T10's edit of the same row,
  resolved at merge.
- `task.md`: Status "in progress", and under "Decisions consumed from other tasks":
  - the failed-to-measure rule of the attack examples (F04-T14, decision 5);
  - the size test and the form of a file reference (F04-T10, decision 3);
  - the evals page explained in F04-T13's part 6 (decision 4).
- `docs/hld.md`: no change.
- `GLOSSARY.md`: no change. "Trace", "Block", "Answer", "Abstention" and "Cached answer" are used as defined.
- For another repository, not edited here: nothing in zorzo-site's LLD changes, since the figures follow
  "7. Blog" as written.
