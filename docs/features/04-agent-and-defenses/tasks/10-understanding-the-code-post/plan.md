# Plan for F04-T10: Understanding the code post

Task: [task.md](task.md) · Spec: [spec.md](../../spec.md) · PRD: [prd.md](../../prd.md)

"Understanding the code" is a series of three corpus posts (decision 1). Each one is an `en`/`pt` pair of kind
`post`, written the way F04-T09 set up, so the blog builds it from the corpus file. The series walks zorzo-api and
zorzo-site one section per module, app or package. Each section says what the part does, where it lives, its
decisions and its ADRs. A specific point gets a file and line reference in one fixed form (decision 2), and a test
checks the form and the line (decision 3). Every part fits `get_document`'s cap, so the tool opens each one whole.
The series takes over the facts of the `site-code-map` pair, and the pair is removed (decision 4). Each language
gets one golden case about a specific point of the code (decision 5).

zorzo-site's code doesn't change: the blog of F04-T09 already renders a series.

## Criteria

### AC1

**Mark:** unit test, plus human review

**Scenario:**

- **Form and lines (test):** Given the real corpus. Every code reference in any corpus document is written
  `` `<repo>/<path>:<line>` `` (decision 2), and each one has a row in the test's reference table: its post, the
  repo, the path, the line, and the anchor text expected on that line. Each row's reference appears in both
  languages of its post. Then:
  - Each zorzo-api row's file exists in the checkout, and its line holds its anchor.
  - Each folder or file reference without a line (`` `zorzo-api/apps/api/` ``) names a path that exists.
  - The zorzo-site rows get the same checks when `ZORZO_SITE_DIR` points at a zorzo-site checkout. Without it they
    are skipped, with the reason shown (decision 3). At review the suite runs with `ZORZO_SITE_DIR` on zorzo-site
    `main`, and `post-review.md` records that run.
- **Size (test):** every corpus document of kind `post`, split by the ingest's chunker with the real
  `limits.yaml`, fits `CONTEXT_MAX_TOKENS` at the gateway's `CHARS_PER_TOKEN`. That is, `fitting()` keeps all its
  chunks, so `get_document` opens it whole.
- **Coverage (human review):** `post-review.md` has a coverage list. On the zorzo-api side it holds each uv
  workspace member (`packages/core`, `apps/api`, `apps/dashboard`, `apps/ingest`, `apps/evals`, `domains/zorzo`)
  and `config/`, `contracts/`, `infra/`, `tests/`. On the zorzo-site side it holds each part of zorzo-site's LLD
  "2. Modules", plus `src/scripts/`, `functions/`, `edge/`, `tools/` and `tests/`. Each item names the series
  section that covers it with what it does, where it lives, its decisions and its ADRs.

**Planned test:** Unit, `tests/ingest/test_corpus_posts.py` (new):

- "every corpus post opens whole within get_document's cap";
- "every code reference in the corpus is in the reference table and in both languages of its post";
- "every zorzo-api reference points at its anchor line" (parametrized by row);
- "every zorzo-site reference points at its anchor line" (parametrized by row, skipped without
  `ZORZO_SITE_DIR`).

### AC2

**Mark:** human review

**Scenario:** In the PR, the reviewer opens `post-review.md` in the task folder and finds:

- **The commit reviewed:** the zorzo-api commit of the six files André reviewed, all with `reviewed_by_owner:
  true`, and André's verdict per part and language. Also the zorzo-site commit the line references were checked
  against.
- **The coverage table:** each section of the removed `site-code-map` pair against the series section that now
  carries its facts, or "dropped" with André's call (decision 4).
- **The sources:** each section names the code, the LLD and HLD sections and the ADRs it was drafted from. Every
  rule value the series states has a row in `test_corpus_values.py` (F01-T18's rule).
- **A check:** no interview questions or prepared answers in any part (the reviewer reads the six files).

### AC3

**Mark:** document

**Scenario:** The reviewer opens `golden.yaml` and finds `en-code-graph` and `pt-code-graph`. Each asks about a
specific point of the code and expects `understanding-the-code-request-<lang>` among its sources. André approved
their text (decision 5). The existing `test_the_zorzo_eval_set_cites_only_the_real_corpus` holds every expected
source to the real corpus.

Then the reviewer opens `eval-run.md`. For the real corpus, ingested locally as a candidate with the real embedder,
it records:

1. a `--dataset golden --layer retrieval` run (no provider call), with each case's recall at `RERANK_TOP_N`;
2. a `--dataset golden` run with the real models, conditional on the owner's separate authorization (decision 5),
   with the command, the corpus and eval set versions, the time and cost, and the two cases passing by LLD "6.12
   Eval run", "Pass";
3. for "the claims cite the passage holding the file and line text": the eval report never prints an answer, so
   each case's question is asked once through a local `POST /api/v1/ask` on the locally activated candidate, also
   conditional on that authorization. The record shows the claim with the reference, its cited chunk id, and that
   chunk's text holding `` `zorzo-api/…/graph.py:<line>` ``, read from the `claim` events and the local
   `/dash/t/<id>`.

### AC4

**Mark:** human review

**Scenario:** `manual-check.md` records the real site, built with `npm run build` in zorzo-site with
`ZORZO_API_DIR` on the reviewed zorzo-api commit. Screenshots at 1536, 820 and 390 px, plus Portuguese at 390 px,
and André's verdict, show:

- `/blog/` and `/pt/blog/` list the series by its name with its three parts in order;
- each part's page shows "part n of 3" and its previous and next links in its own language;
- inline code references wrap, so nothing scrolls sideways at 360 px.

The mechanism itself is already covered by F04-T09's build tests ("a series shows its name and links its parts in
order in each language").

### AC5

**Mark:** document

**Scenario:** The reviewer opens zorzo-api `docs/lld.md` and finds what "Updated documents" lists, with "planned"
dropped by the implementation PR:

- "Where each fact lives", the row "Where each piece of code lives, and why", points to the series;
- in "6.5 Tools", the `search_corpus` row and the paragraph under the table point to the series;
- "Corpus posts on the blog" has the reference form.

## Contract

No API route, stream event or table changes. The posts follow F04-T09's corpus post contract (front matter
`series` and `part`, the pair, `source_url`, `updated`). The one new interface is a convention of the corpus text,
which T11 to T13 also use:

### Code reference in a corpus document · new (zorzo, read by `tests/ingest/test_corpus_posts.py`)

| Item | Rule |
| --- | --- |
| Line reference | An inline code span `` `<repo>/<path>:<line>` ``. `<repo>` is `zorzo-api` or `zorzo-site`, `<path>` is relative to that repo's root, and `<line>` is one line number from 1, the line where the thing starts (a `def`, a `class`, a constant). No ranges. |
| Folder or file reference | `` `<repo>/<path>/` `` for a folder, `` `<repo>/<path>` `` for a file, with no line. |
| Where | Only when a specific point is explained (spec). A section names its folder once, and its line references are few. |
| Anchor | Each line reference has a row in the test's table: post base, reference, anchor text. The line must contain the anchor (`def build_graph`). |
| Pair | A post's two languages carry the same references. |
| Not a link | Plain text. No GitHub URL, so a reference costs no link and nothing in the answer's link check. |
| ADRs | Written "ADR 0006", as the LLD does, with no path. |

## Contract verification

- Line references have the right form, are listed, and appear in both languages: AC1 (test 2).
- A zorzo-api line holds its anchor, and a folder or file exists: AC1 (test 3).
- A zorzo-site line holds its anchor: AC1 (test 4, run at review with `ZORZO_SITE_DIR` and recorded in
  `post-review.md`; skipped in CI, decision 3).
- Each post fits the cap: AC1 (test 1).
- The front matter and the blog rules of F04-T09: the site build (AC4) and F04-T09's existing tests.

## Decisions

- **Decision 1 (owner, 2026-12-09): three parts.**
  1. `understanding-the-code-request`, "Understanding the code, part 1: zorzo-api and the path of a question" /
     "Entendendo o código, parte 1: o zorzo-api e o caminho de uma pergunta".
  2. `understanding-the-code-backend`, "Understanding the code, part 2: zorzo-api's tools, ingest, evals and
     dashboard" / "Entendendo o código, parte 2: ferramentas, ingest, evals e dashboard do zorzo-api".
  3. `understanding-the-code-site`, "Understanding the code, part 3: zorzo-site, the front" / "Entendendo o
     código, parte 3: o zorzo-site, a frente".

  The series name is "Understanding the code" / "Entendendo o código", with the sections in "Sections of the
  series" below.
  - Why: each part comes out at about 5,900 to 6,200 characters of English body text, so each fits the cap with a
    margin for Portuguese. Each title names its repository, and the title is the only context a passage carries
    besides its own text (`passages_text` sends the document title, never the section heading). The request path,
    the most likely question, gets a part of its own.
  - Accepted cost: three pairs to review. A "the whole code" question opens one part, since a merged set is fitted
    to `CONTEXT_MAX_TOKENS` anyway, and retrieval brings in the rest.
  - Rejected:
    - (b) two parts, one per repository: the zorzo-api part would be about 12,000 characters, nearly twice the cap;
    - (c) four parts: a fourth pair to review, and zorzo-site already fits in one;
    - (d) one overview post: no room for decisions, ADRs and line references per module, so AC1 wouldn't hold.
- **Decision 2 (owner, 2026-12-09): a reference is the repo, the path and the line in inline code, plain text:**
  `` `zorzo-api/packages/core/src/rag_core/agent/graph.py:96` `` (the contract above). F04-T11 to F04-T13 use the
  same form.
  - Why: self-contained in any passage, so a chunk read alone still says which repository it means. No path is
    ambiguous between the two repos (both have `tools/` and `tests/`). It is the `path:line` form editors and
    terminals open, one regex parses it, and an answer can quote it as written. About 45 to 60 characters each.
  - Accepted cost: line numbers drift as code changes (decision 3), and a reference isn't clickable on the blog.
  - Rejected:
    - (b) a repo-relative path with the repository named in the sentence: a cited chunk can lose which repository
      it means;
    - (c) a GitHub permalink pinned to a commit: about 140 characters each, and the page silently shows old code;
    - (d) a GitHub link to `main` with `#L<n>`: about 110 characters each, and it drifts like (a);
    - (e) a path and a symbol with no line: breaks the task's "file and line".
- **Decision 3 (owner, 2026-12-09): an anchor table in `tests/ingest/test_corpus_posts.py`.**
  - The test holds a hand-written table, as `test_corpus_values.py` does for rule values. zorzo-api references are
    a CI gate: a PR that moves a referenced line fails until the post's number and the row follow, in the same PR.
    zorzo-site rows are checked when `ZORZO_SITE_DIR` is set, at each post review.
  - An edit to a post that only changes a line number, with the anchor unchanged, is mechanical. It keeps
    `reviewed_by_owner: true`, and the PR names it.
  - Why: same-repo drift is caught in the PR that causes it. No zorzo-site change. The precedent of F01-T18.
  - Accepted cost: friction on PRs that move a referenced line, kept small by few references anchored on `def` and
    `class` lines. zorzo-site references can go stale between reviews (accepted risk).
  - Rejected:
    - (b) a shared table checked in each repo's CI: the two repos would block each other when a zorzo-site PR
      moves a line;
    - (c) pinned commits checked once: the numbers silently drift from `main`;
    - (d) a check at review only: nothing protects the references afterwards.
- **Decision 4 (owner, 2026-12-09): the `site-code-map` pair is removed, and the series carries its facts.**
  - The golden cases `en-brain-code` and `pt-brain-lights` move to `understanding-the-code-site-<lang>` (for
    `pt-brain-lights`, it replaces `site-code-map-pt` next to `how-the-site-works-pt`).
    `KIND_LABELS["site_doc"]` becomes "pages about this site's evals". `post-review.md` has the coverage table
    (AC2).
  - Why: one text per fact, as in F04-T09 decision 2. The map and the series can't drift apart, and they don't take
    two of the `RERANK_TOP_N` places with the same fact.
  - Consequences:
    - **The `site_doc` kind stays**, even if F04-T13 also removes `site-evals` and leaves the kind with no
      document. Removing it would mean changing the `documents.kind` check constraint
      (`apps/dashboard/data/migrations/0001_initial_schema.py`), a migration, which is out of scope.
    - **The brain's parietal region** (`site_doc`, zorzo-site LLD "3. Brain data") keeps only `site-evals`. It
      shows no points at all if F04-T13 removes that pair too. zorzo-site's `layout.js` still places any future
      `site_doc` there, so nothing breaks.
  - Rejected:
    - (b) keep it as a short map: two texts would state the same folders and drift apart;
    - (c) promote it to part 1: (a) with a different split, and a fourth part or a squeezed request path.
- **Decision 5 (owner, 2026-12-09): the eval cases and the runs.**
  - **The two golden questions, approved as written:**
    - `en-code-graph`: "Where in the code is the agent's fixed graph of steps built? Give the file and line."
    - `pt-code-graph`: "Em que arquivo e linha do código é montado o grafo fixo de passos do agente?"

    Both expect `understanding-the-code-request-<lang>`. Mirrored, as in F04-T09.
  - **Retargeted:** `en-brain-code` to `[understanding-the-code-site-en]`, and `pt-brain-lights` to
    `[how-the-site-works-pt, understanding-the-code-site-pt]`.
  - **Runs:**
    1. the free `--layer retrieval` run, approved;
    2. **conditional:** a `--dataset golden` run with the real models, about 44 cases, roughly US$0.04 by F04-T09's
       run;
    3. **conditional:** two local asks for the passage check of AC3, a few cents.

    Run 2 and the asks happen only after the owner's separate authorization, and their cost is recorded. Until
    then, `eval-run.md` records run 1 and says the other two are waiting for it.
  - Rejected: (b) a full pre-release run now, which costs more and stays the publish step; (c) retrieval only,
    which can't show what the claims cite.
- **Decision 6 (owner, 2026-12-09): the LLD text** in "Updated documents" is approved and applied in the plan
  commit.
- **This task owns the post size test (owner, 2026-12-09).** "Every corpus post opens whole within get_document's
  cap" lives in `tests/ingest/test_corpus_posts.py` and covers every document of kind `post`. F04-T11, F04-T12 and
  F04-T13 consume it and add no size check of their own.
- **No library to choose.** The task builds no client, retry, queue or cache. The reference check is a regex and a
  hand-written table in a test. The size check reuses the ingest's `split()` and the prompt's `fitting()`, so it
  measures exactly what `get_document` does. A Markdown parser isn't needed: a reference is an inline code span,
  and the regex matches it the same inside a fence.
- **Size budget per part.** The cap is 2,500 tokens of chunk text at 3 characters a token, so about 7,470
  characters after rounding. Portuguese runs about 7% longer: "How the site works" has 6,970 characters in
  English and 7,476 in Portuguese, or 2,327 and 2,494 tokens. Each part is drafted at most 6,600 characters of
  English body text, front matter and headings excluded, since headings are not in a chunk's text. Each section
  stays under 1,600 characters (`chunk_tokens` 400 × 4), so no section is split into overlapping chunks. Test 1
  of AC1 is the gate for both languages, for every post, T11 to T13's included.
- **Front matter:** `doc_key` `<base>-<lang>`, kind `post`, `authority` 2 (as `site-code-map`), `source_url` the
  part's blog page, `updated` the review date, `series` "Understanding the code" / "Entendendo o código", `part`
  1 to 3, and `reviewed_by_owner` set only after André's review. As F04-T09 decided, the body starts at `#`
  sections, with no heading repeating the title.
- **Drafting.** Claude drafts both languages of each part from the code on `main`, LLD "1. Code structure", "2.
  Components and dependencies" and the sections each module names, HLD "5. Architecture", the ADRs, zorzo-site's
  LLD "2. Modules" and the `site-code-map` pair. André reviews. The Portuguese keeps service, node and module
  names in English, as André set for F04-T09. The series holds no interview questions or prepared answers.
- **Rule values.** The series avoids restating rule values ("How the site works" holds them). Each one it states
  gets a `test_corpus_values.py` row. The likely one is `MAX_TOOL_CALLS`, in part 2's tool section.
- **Boundaries with the other posts** (one text per fact):
  - "How the site works" explains behavior. The series says where it lives in the code.
  - The dashboard posts (T12) teach reading the pages. Part 2 covers `apps/dashboard`'s code.
  - The evals posts (T13) cover the eval set, metrics and runs. Part 2 covers `rag_core/evals` and `apps/evals`.
  - The workflow post (T11) covers `docs/` and the skills. Part 2 only says where the design documents live.

  Each boundary is one sentence pointing to the other post by name.
- **No images.** The parts ship with no figure, so zorzo-site stays untouched. The LLD's dependency diagram is
  already public in the repository.
- **AC wording.** The task allows a series ("may be split into a short series"), so "the post" in AC1 to AC3 and
  AC5 reads as the series, and no criterion text changes.
- **PR:** one zorzo-api PR. It carries the six post files, the removal, the label, the eval cases, the test, the
  task records and the LLD's "planned" flips. zorzo-site has no PR. Before the merge, the PR checklist runs
  `ZORZO_API_DIR=<branch checkout> npm run build` in zorzo-site, as F04-T09 did.
- **Sibling plans (F04-T11 to F04-T13, planned now):**
  - They add golden cases too, so `SIZES_PER_LANGUAGE["golden"]` in `test_zorzo_eval_set.py` collides. Whoever
    merges second rebases the count.
  - `KIND_LABELS["site_doc"]` depends on T13's call on `site-evals`. If T13 removes it too, the kind stays with
    no document (decision 4), and T13 words the label.
  - The size test and the reference form are this plan's (decisions 2 and 3, and the size test above). T11 to
    T13 consume them.
  - The LLD's 6.5 `search_corpus` row and "Corpus posts on the blog" may be edited by T13's plan as well (a text
    collision, no shared decision).

### Sections of the series

Every section covers what the part does, where it lives, its decisions and its ADRs. The references listed are
candidates checked on `main` today. The draft picks the final ones, a few per section, and the size of each
section is an estimate in English characters.

**Part 1: zorzo-api and the path of a question** (about 6,200)

1. **Two repositories, one workspace** (1,000): both repositories and what parts 2 and 3 cover. The uv workspace:
   `packages/core` (`rag_core`), four apps in three images, `domains/zorzo`. Ports and adapters, and the dependency
   rules: the core never imports apps or domains, the dashboard never imports the core, only adapters open
   connections, and the import contract. `DOMAIN` chooses the domain. ADRs 0010, 0011, 0012. References:
   `zorzo-api/pyproject.toml:22` (the workspace members).
2. **The API app** (800): `zorzo-api/apps/api/`, FastAPI. `POST /api/v1/ask` at `rag_api/ask.py:127`, the gate
   before the stream, SSE through sse-starlette, the events of `rag_core/events.py` and their schema in
   `contracts/`, and the wiring at startup in `main.py`. ADR 0005.
3. **The agent graph** (1,000): `rag_core/agent/`. `build_graph` at `graph.py:96`, the fixed nodes in `nodes.py`,
   the state, and the conversation in Postgres through the checkpointer. Only `rag_core.agent` imports LangGraph.
   ADRs 0006, 0001.
4. **Retrieval** (900): `retrieve` at `services/retrieval.py:51`, hybrid search in one query in
   `adapters/pgvector_store.py`, the rerank chain with the local cross-encoder, embeddings in Ollama, and our own
   chunk tables. ADRs 0001, 0008, 0009, 0013.
5. **The model gateway** (1,000): `services/gateway.py`, chains per stage from `config/models.yaml`, the LiteLLM
   Router in `adapters/litellm_models.py`, the budget, cooldowns and the paid entry. ADRs 0016, 0017 (0007
   superseded).
6. **Verification and the answer cache** (800): `cite` at `services/verification.py:124`, the judge, the link and
   canary checks, and `services/answer_cache.py` with its adapter. ADR 0014.
7. **Gate and guard** (700): `services/gate.py` (bot check, rate limits, budget), `services/guard.py` (the layers,
   the classifier in `adapters/prompt_guard.py`) and the defense log.

**Part 2: zorzo-api's tools, ingest, evals and dashboard** (about 6,000)

1. **Tools** (1,000): `ToolRegistry` at `rag_core/tools.py:170`, `run_tool_step` at `services/tool_loop.py:101`,
   the domain's tools in `domain_zorzo/tools/`, each intent's tools in `intents.yaml`, and the tenacity retry. Why
   our own loop and not LangGraph's `ToolNode` (LLD "1. Code structure"). ADR 0006.
2. **Ingest** (1,000): `rag_core/ingest/` (front matter, gate, chunking, publish), `run_ingest` at
   `ingest/pipeline.py:56` and the activation gate, `apps/ingest/`, and the data publisher. ADRs 0013, 0010, 0020.
3. **Evals** (900): `rag_core/evals/` (datasets, runner, metrics, judge, faults, leaks) and `apps/evals/`. Why our
   own metrics (LLD "1. Code structure", "Evals"). Points to the evals posts.
4. **The dashboard** (900): `apps/dashboard/`. The `data` app owns the schema and its migrations, `pages/` holds
   the views and server-written SVG charts, plus the retention and snapshot commands and the admin. It reads
   Postgres directly. ADR 0015. Points to the dashboard posts.
5. **The domain package** (700): `domains/zorzo/src/domain_zorzo/` (corpus, prompts, intents, examples, eval
   datasets, `domain.yaml`). ADR 0011.
6. **Configuration, contracts and infrastructure** (900): `config/`, `contracts/sse-v1.schema.json` generated from
   the events, and `infra/` (Dockerfile, compose, systemd units, Terraform for the edge). ADRs 0018, 0019, 0020.
7. **Tests** (600): `tests/` and its fakes (OpenRouter, Turnstile, the alerter), and the seams: the ask route over
   the fake provider, the eval command as a subprocess, the dashboard through Django's test client, and the SSE
   contract.

**Part 3: zorzo-site, the front** (about 5,900)

1. **A static build** (1,000): Astro (`astro.config.mjs`), the pages per locale in `src/pages/`, `src/i18n/` and
   `src/layouts/Base.astro`. One URL per language. It reads zorzo-api at build through `src/lib/zorzo-api.mjs`.
   ADRs 0021, 0010.
2. **Content from the corpus, and the blog** (900): `corpusPosts` at `src/content.config.ts:312`, the Markdown
   rules in `src/markdown/`, `src/lib/blog.mjs`, the blog components and the rounds in `src/content/rounds/`.
3. **Boot and data** (900): `src/scripts/main.js`, the published data in `scripts/data/published.js`, and the API
   client with its own SSE reader, `read` at `scripts/data/api.js:83`. The brain follows a new corpus without a
   site build.
4. **The brain** (1,000): `src/scripts/scene/`. The region per document kind, `REGION` at `scene/layout.js:7`,
   then `placeChunks`, the scene and the shaders. Also `public/assets/data/brain.json` and `entities.json`,
   vendored three.js, the still image without WebGL, and the model's CC BY-SA credit.
5. **The interface** (800): `src/scripts/ui/` (the question box, steps and answer panel in `ask.js`, health, hubs,
   intro, Turnstile) and `scripts/i18n.js`.
6. **The edge** (700): `functions/api/`, `functions/dash/`, `functions/data/`, `public/_routes.json`,
   `edge/unwired.js` and `wrangler.toml`. ADRs 0019, 0018, 0020.
7. **Tools and tests** (600): `tools/` (the brain build, the poster, recorded streams, the local server, fetching
   zorzo-api), and the build, Playwright and edge tests.

Where `site-code-map`'s facts go (decision 4):

- its intro (the two repositories, the brain data without a site build, the pages from the site build) goes to
  part 1 §1 and part 3 §1 and §3;
- its zorzo-api table goes to parts 1 and 2;
- its zorzo-site table goes to part 3;
- the brain regions and the model's credit go to part 3 §4.

## Files and interfaces

zorzo-api:

- `domains/zorzo/src/domain_zorzo/corpus/understanding-the-code-{request,backend,site}-{en,pt}.md` (new; drafted
  by Claude, reviewed by André).
- `domains/zorzo/src/domain_zorzo/corpus/site-code-map-{en,pt}.md`: removed (decision 4).
- `domains/zorzo/src/domain_zorzo/tools/search_corpus.py`: `KIND_LABELS["site_doc"]` (decision 4).
- `domains/zorzo/src/domain_zorzo/evals/golden.yaml`: `en-code-graph` and `pt-code-graph`, and the two retargeted
  cases.
- `tests/ingest/test_corpus_posts.py` (new):
  - `Ref(post: str, ref: str, anchor: str)` rows;
  - `REF = re.compile(r"`(zorzo-api|zorzo-site)/([^`\s:]+)(?::(\d+))?`")`;
  - `SITE_DIR` from `ZORZO_SITE_DIR`;
  - the four tests of AC1. The size test uses `rag_core.ingest.chunking.split`,
    `rag_core.services.prompts.fitting` and `load_limits(config/limits.yaml)`.
- `tests/evals/test_zorzo_eval_set.py`: `SIZES_PER_LANGUAGE["golden"]` 21 → 22.
- `tests/ingest/test_corpus_values.py`: a row per rule value the series states.
- `docs/lld.md`: the "planned" flips of AC5 in the implementation PR (the text itself is in the plan commit).
- Task folder: `post-review.md`, `eval-run.md`, `manual-check.md` with its screenshots, `review-nits.md`.

zorzo-site: none.

## Existing tests that change

- `tests/evals/test_zorzo_eval_set.py`: the golden count per language goes from 21 to 22. The real-corpus test is
  otherwise unchanged and checks the new and retargeted sources.
- `golden.yaml` (data): two cases added, two retargeted.

## Data change

- **Corpus:** three post pairs added, `site-code-map` removed. That makes a new corpus version, and activating it
  in production needs a passing pre-release run of that version, the owner's step (LLD "6.1").
- **Eval set:** two golden cases and two retargets change the eval set version, so earlier runs no longer qualify
  for activation. André approved the question texts (decision 5).
- **Local runs:** the retrieval run uses a local candidate of the real corpus with the real embedder and no
  provider call (approved). The models run and the two asks are conditional on the owner's separate
  authorization (decision 5).

## Updated documents

Applied in the plan commit through the lld skill (the owner approved the text, 2026-12-09; decision 6).

- `docs/lld.md`, header: the date stays 2026-12-09.
- `docs/lld.md`, "Where each fact lives", the row "Where each piece of code lives, and why": "The corpus post
  'Understanding the code' (planned, F04-T10)" becomes:

  > The corpus series "Understanding the code" (`understanding-the-code-request`, `-backend` and `-site`, each an
  > `en`/`pt` pair; planned, F04-T10)

- `docs/lld.md`, "6.5 Tools", the `search_corpus` row: "and 'Understanding the code' (planned, F04-T10)" becomes
  "and the 'Understanding the code' series (planned, F04-T10)".
- `docs/lld.md`, "6.5 Tools", the paragraph under the table: "the 'Understanding the code' post (planned, F04-T10),
  a corpus document pair that walks the code (what each part does, where it lives, with file and line references
  for specific points, its decisions and ADRs), is a corpus source instead" becomes:

  > the "Understanding the code" series (planned, F04-T10), three corpus document pairs that walk the code (what
  > each part does, where it lives, with file and line references for specific points, its decisions and ADRs), is
  > a corpus source instead

- `docs/lld.md`, "5. Interfaces", "Published data", "Corpus posts on the blog": a new bullet after the series
  bullet:

  > - A reference to code in a post is plain inline code, `` `<repo>/<path>:<line>` `` for a line (`<repo>` is
  >   `zorzo-api` or `zorzo-site`, the path from that repo's root, one line where the thing starts) or
  >   `` `<repo>/<path>` `` for a file or folder, never a link, and the same in both languages (planned, F04-T10).
  >   A test holds each line reference to an anchor text on that line. zorzo-api's lines are checked in CI, so a
  >   change that moves one updates the post in the same PR. zorzo-site's are checked at each post review, with a
  >   zorzo-site checkout. Every post fits `CONTEXT_MAX_TOKENS` (section 6.5, `get_document`), so the tool opens
  >   it whole: a post that has to grow becomes a series.

- The implementation PR drops "planned, F04-T10" from these four places (AC5).
- `docs/hld.md`: no change.
- `GLOSSARY.md`: no change.
- zorzo-site `docs/lld.md`: no change. "3. Brain data" keeps `site_doc` in the parietal region, and the series is
  kind `post`.
- `task.md`: Status "in progress". No criterion text changes.
