# Plan for F04-T11: Development workflow post

Task: [task.md](task.md) · Spec: [spec.md](../../spec.md) · PRD: [prd.md](../../prd.md)

"How this was built" is a series of three corpus posts, each an `en`/`pt` pair of kind `post` with `series` and
`part` set, as F04-T09 defined (LLD "5. Interfaces", "Published data", "Corpus posts on the blog"). Part 1 goes
from the idea to the spec, part 2 from the spec to an approved plan, part 3 from the plan to merged code. The
ingest takes the posts like any document, the agent searches and opens them like any document, and zorzo-site's
build writes their blog pages from the files, with no zorzo-site change. Each part fits whole in what
`get_document` returns. One golden case per language asks how the site was built and expects part 1.

The task drafts the posts from `AGENTS.md` (root, apps and infra), zorzo-site's `AGENTS.md`, "Planning", and the
skills' `SKILL.md` files. This plan proposes the sections. The text is written at implementation and needs André's
review (AC2).

## Criteria

### AC1

**Mark:** human review

**Scenario:** In the zorzo-api PR, the reviewer opens `post-review.md` in the task folder and finds a coverage
table, in the order of the path:

- **Steps:** each step against the part and section that tells it, with its source:
  - the product brief, the PRD, the spec and the tasks;
  - the plan and its plan commit, the implementation and the review loop;
  - the pull request and the merge tiers.
- **Skills:** each skill the series names against the section that says what it does, how it works and when it is
  called. The source is its `SKILL.md` at the upstream commit, or Claude Code's public description for `simplify`,
  `code-review` and `security-review` (decision "Which skills").
- **Rules:** each rule the series states against the `AGENTS.md` section it comes from. The source is named by
  file and section title at the zorzo-api `main` commit of the review, which the file records.

No row says "not covered", and no rule the series states contradicts `AGENTS.md` on that commit.

### AC2

**Mark:** human review

**Scenario:** The reviewer opens `post-review.md` and finds:

- **The commit reviewed:** the zorzo-api commit of the six files André reviewed. Each has `reviewed_by_owner: true`,
  and his verdict is written per part and language.
- **The size section:** each part's chunk text in tokens per language, counted as `get_document` counts it, under
  `CONTEXT_MAX_TOKENS` (decision "Size").
- **A public-sources check:**
  - every source in the AC1 table is in a public repository (zorzo-api, zorzo-site, the two upstream skill
    repositories) or in Claude Code's public documentation;
  - the series holds no interview question or prepared answer and no private detail (decision "What stays out").

### AC3

**Mark:** integration test, then document

**Scenario:**

- **Ingest:** given the real corpus with the six new files, the existing
  `test_the_zorzo_eval_set_cites_only_the_real_corpus` ingests it into a fresh database. The candidate holds
  `how-this-was-built-idea-to-spec-en` and `-pt`, and no expected source of any case is missing. Its
  `SIZES_PER_LANGUAGE["golden"]` becomes 22.
- **Cases:** the reviewer opens `golden.yaml` and finds `en-how-this-was-built` and `pt-how-this-was-built`. Each
  asks how the site was built and expects `how-this-was-built-idea-to-spec-<lang>` among its sources. Their question
  text is approved by André (decision "Names, titles and golden questions").
- **Run:** the reviewer opens `eval-run.md` in the task folder. It records a `--dataset golden --layer retrieval`
  run, with no provider call, on the real corpus ingested locally as a candidate with the real embedder. For each
  language it shows recall at `RERANK_TOP_N` and MRR, and that the two new cases find their expected source.
- **Cap test:** F04-T10's unit test, which holds each corpus post to `get_document`'s cap, passes on the six new
  files (decision "The cap test is F04-T10's").

**Planned test:**

- Integration, `tests/evals/test_zorzo_eval_set.py`, `test_the_zorzo_eval_set_cites_only_the_real_corpus`
  (existing, the size constant changed).
- Unit, `tests/ingest/test_corpus_posts.py` (F04-T10's), with no change: it reads every post of the real corpus.

### AC4

**Mark:** human review

**Scenario:** `manual-check.md` in the task folder records a real zorzo-site build, `ZORZO_API_DIR=<the reviewed
zorzo-api commit> npm run build`, which exits 0. It has screenshots at 1536, 820 and 390 px and in Portuguese at
390 px, and André's verdict. The screenshots show:

- `/blog/` and `/pt/blog/` list the series by its name with its three parts in order, in the page's language;
- each part's page shows the series line ("part n of 3" / "parte n de 3") and the previous and next links of
  F04-T09, part 1 with no previous link and part 3 with no next link;
- nothing scrolls sideways at 360 px.

The series mechanism is proven by F04-T09's build tests. This check proves the real files pass the build's series
and post rules.

## Contract

The contract doesn't change. No API route, stream event or table changes, and the six files follow F04-T09's
"Corpus post" contract with no new field:

| Part | `doc_key` base | `series` (en / pt) | `part` |
| --- | --- | --- | --- |
| 1 | `how-this-was-built-idea-to-spec` | How this was built / Como este site foi feito | 1 |
| 2 | `how-this-was-built-tasks-and-plans` | same | 2 |
| 3 | `how-this-was-built-code-to-merge` | same | 3 |

The other front matter fields of each file:

- `kind: post` and `authority: 2`, as "How the site works";
- `source_url`: its blog page, `https://zorzo.dev.br/blog/<base>/` or `https://zorzo.dev.br/pt/blog/<base>/`;
- `updated`: the review date;
- `reviewed_by_owner: true` only after André's review.

## Contract verification

- The six files ingest and the cases' sources exist in the candidate: AC3, the real-corpus test.
- The series rules, `source_url`, `updated`, the pair and the post Markdown rules hold for the real files: AC4, the
  real zorzo-site build.
- Each part fits `get_document`'s cap: AC2's size section, and F04-T10's cap test (AC3).

## Decisions

- **No library to choose.** The task builds no client, retry, breaker, queue or cache. It writes corpus files and
  eval cases, and reads the chunker and `fitting` that exist.
- **Three parts (owned decision).** One post can't fit, so the series is three posts.
  - **Size:** the series has to describe 14 skills and every step from the brief to the merge, which drafts at
    about 15,000 characters in English and 16,500 in Portuguese. `get_document` returns whole chunks up to
    `CONTEXT_MAX_TOKENS` (2,500), counted at the gateway's `CHARS_PER_TOKEN` (3). That is about 7,500 characters of
    chunk text per document.
  - **Portuguese sets the size:** it runs about 9% longer than English, and "How the site works" sits at 2,494
    tokens in Portuguese (F04-T09 `post-review.md`, "Size").
  - Rejected: (b) one post, which would open only its first third, or would have to drop skills and fail AC1.
    (c) Two parts, which would sit at about 100% of the cap in Portuguese, with no room for review edits.
- **Size (owned decision).** Each part aims at most 6,000 characters of body in English and 6,600 in Portuguese,
  about 2,200 tokens. That leaves about 12% of the cap for review edits.
  - Each section stays under 1,600 characters (`CHUNK_TOKENS` 400 at the chunker's 4 characters per token), so no
    section splits. The 15% chunk overlap then never counts twice against the cap.
  - Headings are not part of the chunk text, so they don't count.
  - The implementation measures each part as `get_document` counts it, `fitting` over the chunks of the real chunker,
    and records it in `post-review.md`.
- **The sections (owned decision; text for André's review).** The order follows the path, and each skill is told
  where the path uses it. Budgets are English characters.

  **Part 1, "How this was built: from idea to spec"** (about 5,100):
  1. **The path in one view** (800):
     - André works alone. He decides what to build, and AI coding agents (Claude Code) write most of the code.
     - The path: product brief → HLD, LLD and ADRs → per feature, PRD → spec → tasks → per task, a plan and its
       plan commit → code written test first → the review loop → pull request → merge by risk tier.
     - Everything is Markdown in the repository, which is the issue tracker.
     - A skill is a set of instructions an agent loads. Most come from public MIT sources and carry a few local
       changes. `AGENTS.md` holds the rules, and it wins when a skill disagrees.
     - Parts 2 and 3 are named.
  2. **The project documents** (900):
     - the product brief (what and for whom), the HLD (the parts, how they talk and why), the LLD (rules, values,
       states, tables, routes), ADRs (a decision with the alternatives discarded), the roadmap and the glossary;
     - one fact, one owner: the others point to it by document and section title.
  3. **The brief: `product-brief`** (600): an interview, one round per section of a template. Unknowns are written
     "to be defined" and listed as open questions, and no number is invented. It stays a draft until the owner says
     it is ready.
  4. **The architecture: `hld` and `lld`** (800):
     - three modes: create, by interview; review, only on request; update, a point change inside another task, with
       no interview;
     - the boundary: what changes in a refactor that keeps the design belongs to the LLD;
     - the status labels (existing, planned, to detail);
     - `AGENTS.md`'s rule that a task changing what they record loads the skill's update mode, in the plan commit.
  5. **A feature: `prd`** (700):
     - a feature is what a visitor can do, numbered once and for good;
     - at least two clarifying questions first;
     - a fixed schema: summary, stories, acceptance criteria, non-goals, the AI system's requirements and how they
       are evaluated, risks;
     - success points to the brief's metrics, never a new indicator, and the PRD holds no file paths.
  6. **Stress-testing: `grilling` and `domain-modeling`** (600): `grill-with-docs` loads both. Questions come in
     rounds over a design tree, each with a recommended answer. Glossary terms and ADRs are written as soon as they
     settle.
  7. **The spec: `to-spec`** (700):
     - no interview: it sums up the conversation and the code;
     - its sections: problem, solution, stories, implementation decisions, testing decisions, out of scope;
     - test seams: the highest point and as few as possible, confirmed with the owner.

  **Part 2, "How this was built: tasks and plans"** (about 4,100):
  1. **Tasks: `to-tasks`** (900):
     - tracer-bullet slices through every layer, each the size of one fresh context window, prefactoring first;
     - "Blocked by", and the waves the blockers give;
     - shared decisions moved to an earlier task or chained, so two parallel tasks never take the same decision;
     - criteria with stable `AC<n>` ids, and expand–contract for a broad refactor.
  2. **A wave in parallel** (500):
     - the tasks of one wave are planned at the same time, each in its own git worktree;
     - "Decisions owned" and "Decisions consumed" keep them apart;
     - zorzo-site's tasks are planned and tracked in zorzo-api.
  3. **The plan: `plan-task`** (1,100):
     - what it reads, and when it stops: a blocker not done, no spec, or a plan already committed;
     - a maintained library first;
     - each criterion's mark, Given/When/Then scenario and planned test;
     - the contract of each route, event and table, and which criterion proves each;
     - decisions, with the open ones and a recommendation;
     - the documents the plan updates.
  4. **The plan commit** (700):
     - the skill stops without committing, and the owner reviews in the chat, citing a criterion or a section;
     - the commit happens only with no open decision, and the HLD and LLD text enters it, so the documents describe
       the rule before the code exists;
     - the plan then freezes, and only the owner unfreezes it; a decision that proves wrong is fixed in the spec,
       the LLD or a new task.
  5. **The task folder** (500): the plan plus records only: a manual check, a measurement, screenshots, review
     nits, residual risk. Never code, fixtures or configuration.
  6. **Status** (400): a task goes to do → in progress (plan commit) → done (its PR), or cancelled with a
     `cancelled.md`. A feature's status lives in the roadmap.

  **Part 3, "How this was built: from code to merge"** (about 5,500):
  1. **Building: `implement`** (1,000):
     - it starts from the plan commit and never edits the plan, building with `tdd` from the planned criteria;
     - it escalates instead of deciding: a decision another task in progress would take, or a criterion or plan
       that has to change;
     - commit, review, the task check, the records, then the full verification once;
     - the PR only when the owner asks, and never the merge.
  2. **Test first: `tdd`** (800):
     - behavior through public interfaces, at seams agreed first;
     - red before green, one slice at a time;
     - the anti-patterns: implementation-coupled, tautological, horizontal slicing;
     - refactoring belongs to the review, not the loop.
  3. **The review loop** (1,000):
     - before any push, on the diff: `simplify`, then `code-review` at level `high`, plus a security review when the
       diff touches logs, secrets, configuration, errors or authentication (decision "The security review's name");
     - fixes are new code and go through the loop until a round has no accepted finding;
     - a library default that affects security is checked in the installed source.
  4. **What a finding becomes** (600): a correctness finding is fixed and reviewed again. A coverage gap becomes a
     test case or an accepted risk in the residual-risk file. A nit goes to `review-nits.md`, is never fixed in the
     task and never starts a round.
  5. **The pull request** (500): conventional commits, the PR template with one item per `AC<n>`, no AI
     attribution lines, and CI must pass.
  6. **Merge by risk tier** (1,000):
     - the owner decides, and an agent's review never counts as his approval;
     - the tier comes from what the diff touches, and the highest file wins;
     - low, medium and high, each with what it covers;
     - a refused merge is never worked around.
  7. **Secrets, costs and dependencies** (600): keys only in the environment, never printed. No billable call
     unless the owner asks, and tests use fakes. A maintained library before our own infrastructure, with the
     verdict in the plan. A new dependency pinned to a release at least two weeks old.
- **Which skills (owned decision).** The series describes 14 skills, each where the path uses it:
  - `product-brief`, `hld`, `lld`, `prd`, `grilling`, `domain-modeling` (through `grill-with-docs`), `to-spec`;
  - `to-tasks`, `plan-task`, `implement`, `tdd`;
  - `simplify`, `code-review` and the security review.

  For each skill it says what it does, how it works, and when it is called. Some only start when the owner types
  them (`to-spec`, `to-tasks`, `plan-task`, `implement`, `grill-with-docs`, all marked
  `disable-model-invocation`). An agent loads the others when the task fits, and `AGENTS.md` requires `hld` and
  `lld` when a task changes what they record.

  Left out:
  - `grill-me`, an unused variant of `grilling`;
  - the visual skills (`img2html`, `video2html`, `neo-stitch`, `openrouter-img`), which build the site's look, not
    the development path;
  - any skill outside the project's workflow.
- **Public sources only (owned decision).** The skill files are not in zorzo-api or zorzo-site: they are copied
  from two public MIT repositories, the Full Cycle course repository (`devfullcycle/imersao-ia1`, commit `3b168e7`)
  and Matt Pocock's `mattpocock/skills`. Checked: both are public, and the local `to-tasks`, `plan-task` and
  `implement` match commit `3b168e7` except for the local changes.
  - The series links both repositories once, in part 1. They are links to repositories, not file references.
  - It describes the local changes only where `AGENTS.md` already shows the rule: the review loop, and a library
    first.
  - Rejected: (b) copying the skills into zorzo-api. They are written in Portuguese, the repository is in English,
    and vendored skills are not edited. (c) Describing only the skills `AGENTS.md` names, which would leave out
    `to-spec`, `to-tasks`, `implement` and `tdd`, the core of the path.
- **What stays out (owned decision).**
  - No interview questions or prepared answers, as the spec says.
  - No private habit outside the public repositories: the off-repo study step that `implement`'s local copy adds,
    which models run which agent, and the owner's private notes.
  - No rule value of `config/limits.yaml` or `config/evals.yaml`, so `test_corpus_values.py` needs no row. If the
    review adds one, it adds the row (F01-T18's rule).
- **`AGENTS.md` owns the rules; the series explains them.** Each part states the rules as they are on `main` at
  the review, shows its `updated` date, and names `zorzo-api/AGENTS.md` as the current source.
  - Rejected: an `AGENTS.md` line requiring the series to change with every rule change. It is a high-tier edit,
    and the same coupling would then apply to every post.
- **The golden case expects part 1.** Part 1 opens with the whole path in one section, so "how was the site built"
  lands there. Recall is reported, not gated.
  - Rejected: expecting all three parts, which would hold one broad question to three sources in the top
    `RERANK_TOP_N` (6).
  - No `tools` case is added, since AC3 asks for golden cases only.
- **The eval run is free.** AC3 asks that the case expects the post, not that a models run passes it. So
  `eval-run.md` records a `--layer retrieval` run, with no provider call. A golden run with the real models happens
  only if André asks for it.
- **"How the site works" is not edited.** Its "How the code is written" section overlaps part 1's first section.
  Pointing it to the series would push its Portuguese text over the cap (2,494 of 2,500 tokens).
  `en-ai-written-code` keeps its source.
- **No image.** A diagram of the path would need an image made by hand in zorzo-site and a zorzo-site PR. A figure
  can be added later with no corpus change (F04-T09's figures file).
- **One PR, zorzo-api, medium tier** (corpus and eval-set text). zorzo-site needs no change, and its build on the
  branch is AC4's check, as F04-T09's accepted risk asks before a post merges.
- **Sibling plans.** F04-T10, T12 and T13 also add golden cases. They change the same `SIZES_PER_LANGUAGE["golden"]`
  constant and the end of `golden.yaml`: a text collision at merge, not a shared decision.
- **The security review's name (owner, 2026-12-09).** The series names the security pass as `AGENTS.md`, "Git
  conventions", names it on `main` at the review (`security-review` today), and describes it by what it does: a
  security review of the diff, when the diff touches logs, secrets, configuration, errors or authentication. AC1
  holds the series to `AGENTS.md`. Rejected: (b) renaming the skill in `AGENTS.md` first, a high-tier PR.
- **The cap test is F04-T10's (owner, 2026-12-09).** The unit test that holds every corpus post to
  `get_document`'s cap lives in `tests/ingest/test_corpus_posts.py`, owned by F04-T10, with its LLD text. This
  task consumes it, as its "Decisions consumed" now says, and adds no test or LLD text of its own. F04-T09 measured its post by hand, and a post that grows
  past the cap would be cut without warning when the agent opens it.
- **Names, titles and golden questions (owner, 2026-12-09; corpus and eval-set text).**
  - **Series:** "How this was built" / "Como este site foi feito".
  - **Titles:**
    - "How this was built: from idea to spec" / "Como este site foi feito: da ideia à spec";
    - "How this was built: tasks and plans" / "Como este site foi feito: tarefas e planos";
    - "How this was built: from code to merge" / "Como este site foi feito: do código ao merge".

    The series name stays in each title, so `get_document`'s label for each part is clear without the series line.
  - **Slugs:** the three `doc_key` bases of the contract.
  - **Golden questions:** "How was this site built, from the first idea to the merged code?" / "Como este site foi
    feito, da primeira ideia ao código integrado?"

  Service and step names stay in English in the Portuguese text, as André set for "How the site works".
- **File references, consumed from F04-T10 (owner, 2026-12-09).** The task's "Decisions consumed" gains "The form
  of a file reference in post text (10)". F04-T10 decided it: the repository, the path and, when a line is
  explained, the line, in inline code and plain text, like `zorzo-api/packages/core/src/rag_core/agent/graph.py:96`.
  The series names files that way (`zorzo-api/AGENTS.md`), with no line when it names a whole file, and links no
  file. "Blocked by" doesn't change: the form is fixed in F04-T10's plan.

## Files and interfaces

- `domains/zorzo/src/domain_zorzo/corpus/how-this-was-built-idea-to-spec-{en,pt}.md`,
  `how-this-was-built-tasks-and-plans-{en,pt}.md` and `how-this-was-built-code-to-merge-{en,pt}.md` (new). Drafted
  by Claude, reviewed by André.
- `domains/zorzo/src/domain_zorzo/evals/golden.yaml`: `en-how-this-was-built` and `pt-how-this-was-built`.
- `tests/evals/test_zorzo_eval_set.py`: `SIZES_PER_LANGUAGE["golden"]` 22.
- Task folder: `post-review.md`, `eval-run.md`, `manual-check.md` with its screenshots, `review-nits.md`.

## Existing tests that change

- `tests/evals/test_zorzo_eval_set.py`: `SIZES_PER_LANGUAGE["golden"]` goes from 21 to 22, for the new case per
  language. The real-corpus test otherwise reads as before, now over the six new files.

## Data change

- **Corpus:** three new post pairs. This is a new corpus version, and activating it in production needs a passing
  pre-release run of that version, the owner's step (LLD "6.1").
- **Eval set:** two golden cases. The eval set version changes, so earlier runs no longer qualify for activation
  (LLD "6.1").
- **Local run:** AC3's retrieval run uses a local candidate of the real corpus with the real embedder, never
  activated, and no provider call.

## Updated documents

- `task.md`: Status "in progress". "Decisions consumed" gains "The form of a file reference in post text (10)" and
  "The test that holds every corpus post to `get_document`'s cap, `tests/ingest/test_corpus_posts.py` (10)" (owner,
  2026-12-09).
- `docs/lld.md`: no change. The posts use F04-T09's mechanism, the cap rule's text comes with F04-T10's test, and
  "Commands and project practices" already names `AGENTS.md` as the owner of the rules the series explains.
- `docs/hld.md`: no change. "AI coding agents (skills workflow)" and the team constraint already point to
  `AGENTS.md`.
- `GLOSSARY.md`: no change.
- zorzo-site: no change.
