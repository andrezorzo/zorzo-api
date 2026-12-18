# AGENTS.md

## Documents

`docs/` holds the documents that define the product, the architecture and the implementation details:

1. `docs/product-brief.md`: what and for whom. MVP scope, what stays out, success metrics.
2. `docs/hld.md`: high-level design. Architecture decisions, main flows and the system overview.
3. `docs/lld.md`: low-level design. How each part works inside: rules, values, states, tables, routes.
4. `docs/adr/`: decision records, with the alternatives discarded; one numbering for HLD and LLD.
5. `docs/roadmap.md`: the features to build, the dependencies between them and the status of each.
6. `GLOSSARY.md`, at the root: the domain vocabulary. Use its terms in documents and planning.

Each app will have its own `AGENTS.md`, with its commands, stack details and code practices, once it
exists (`apps/api`, `apps/dashboard`, `apps/ingest`, `apps/evals`).

**Where each piece of information lives**

- **What the system does** lives in `docs/`: scope, architecture, schema, contract, business rules and
  configuration.
- **Never in two places.** A fact has one owner; the other file points to it by document and section
  title, without repeating it.
- **HLD and LLD change through their skill.** When a task changes something `docs/hld.md` or `docs/lld.md`
  records, load the `hld` or `lld` skill and use its update mode before editing the file.
- **What belongs in memory files** (`AGENTS.md`, rules) is not repeated in the architecture documents;
  they point to the memory file instead.

## Planning

Feature planning and documentation live in local Markdown files, which are the project's issue tracker.
Skills that publish to a tracker write to these files, at the paths below, without triage labels.

The hierarchy is feature → task, and each feature has two documents, the PRD and the spec:

- **Feature:** a demonstrable delivery in the product, described only by what the visitor can do, with no
  technical detail. Not a phase of the product brief. The feature number is global, sequential and never
  changes once assigned. In planning documents, "feature" always means this term.
- **PRD:** the product requirements of a feature (problem, stories, acceptance criteria, non-goals), made
  by the `prd` skill. It points to the product brief instead of repeating metrics and non-functional
  requirements.
- **Spec:** how the feature will be built (implementation and testing decisions). It follows the HLD, the
  LLD and the ADRs, pointing to them.
- **Task:** a deliverable part of a feature, from the spec. Before any code, each task gets a **plan**, made
  by the `plan-task` skill, approved and committed on its own in the **plan commit**, the first commit of the
  task's branch. After that the plan is frozen as the record of what was approved: only the owner unfreezes it,
  and a decision in it that proves wrong is fixed in the spec, the LLD or a new task. Outside the feature
  folder, a task is identified as `F<NN>-T<NN>`, like `F01-T02`.
- **Ceremony by size:** a **small task** changes one repository's code, creates or changes no contract (route,
  event, table, environment variable, configuration value, HLD or LLD rule), adds no dependency and touches
  nothing in the high risk tier. Its plan is a `## Plan` section in its `task.md` (each criterion's mark,
  scenario and planned test, and the decisions it takes), not a `plan.md`; the plan commit and the freeze are
  the same. Every other task has a `plan.md`. The agent proposes the size with the plan, and the owner's
  approval of the plan settles it.
- **What a plan decides:** besides the contract and the criteria, the internal behavior that can be decided
  before the code exists: the edge, failure, partial and multi-turn cases, and what state each one leaves. A
  case the plan can't decide is named in it as the implementer's decision, never left unsaid. Before the
  plan stops for approval, its rules are checked against its own contract and criteria, so the two never
  contradict each other. The serious review findings have come from a plan's silence or contradiction, the
  same whichever model implemented it.
- **From plan to pull request without a stop:** a plan goes to the owner only closed: no open decision, each
  criterion with its mark, scenario and planned test, each case it names decided or named as the implementer's.
  Its approval also starts the implementation, with no further ask: the agent builds, reviews, verifies and opens
  the pull requests. It stops only to escalate (a decision the plan lacks, a criterion or a plan decision that
  proves wrong) or for what only the owner does (a visual check, a merge by its risk tier).
- **Waves:** tasks whose "Blocked by" are all done and that share no decision form a wave. Whenever a wave has
  more than one task, the agent plans them in parallel, one worktree each, the owner approves the plans together,
  and each approved plan is implemented in parallel, with one full verification at a time on the machine ("Full
  verification" below).

**Folder structure**

```
docs/features/<NN>-<title>/
  prd.md
  spec.md
  tasks/
    <NN>-<title>/       ← one folder per task
      task.md           ← the task
      plan.md           ← the task's plan
      …                 ← records of the task, if needed
```

Numbers have two digits and titles are kebab-case (`01-grounded-answers`). Tasks are numbered from `01`
within each feature, in dependency order. A task added after the breakdown takes the next free number, and its
dependents name it in "Blocked by": a task number never changes, since code comments and frozen plans cite it.

A task folder holds, besides the task and the plan, only records of that task, such as a manual test
script, a measurement result or the screenshots of a visual check, in Markdown or images with kebab-case
names. Code, test fixtures and configuration never go there. Only the plan freezes in the plan commit;
the other records are written during implementation and go in the task's PR.

**One pull request per task:** the plan commit, the code and the task's records reach `main` together, in one
pull request per repository the task changes (a zorzo-site task: its code there, its plan and records here). A
plan merges on its own only when the owner asks, for example so that tasks planned in parallel read its LLD
update.

**Status**

- The status of each feature (planned → PRD ready → spec ready → in progress → done) lives in
  `docs/roadmap.md`, which also owns the list of features.
- The status of a task (to do → in progress → done) is a Status field at the top of its `task.md`. It
  becomes "in progress" in the plan commit and "done" in the PR that delivers it. A feature becomes "in
  progress" with the first plan commit of one of its tasks, and "done" with the PR of its last task.
- A task the owner drops becomes "cancelled", with a `cancelled.md` in its folder giving the decision
  and why; its plan, if committed, stays as the record. A cancelled task counts as closed for "Blocked
  by" and for the feature's "done".

## Full verification

The command sequence that closes a task, run once before opening the PR. The commands of each app are in
the "Full verification" section of its `AGENTS.md`. A task that creates a command the verification must run
adds it there. Run one full verification, browser check or other heavy run at a time on a machine: parallel
sessions share the local Postgres and its memory, and an overloaded machine fails tests on timeouts.

## Git conventions

- **Main branch:** `main`. Never commit directly to it.
- **Work branches:** `feature/*`, `bugfix/*`, `hotfix/*` and `docs/*`, created from `main` and merged by
  pull request.
- **Commits:** conventional commits (`docs:`, `feat:`, `fix:` …), short and focused on why.
- **Push and pull request:** the agent pushes the branch and opens the pull request without asking, once the
  last review round is clean and the full verification passes (a branch of records or documents, once
  committed). Merging still follows the risk tiers below.
- **Review before push:** on the unreviewed diff, run `simplify`, then `code-review` at level `high`; no code reaches
  GitHub until the review comes back with nothing accepted, plus a `security-review` when the diff touches logs,
  secrets, configuration, errors or authentication, or where outside input reaches a sink: HTML built from data (corpus,
  model output, a visitor's text), a new route or a new input a visitor controls, text that enters a prompt or a tool
  call, and a network call to a URL that comes from outside the code. Fixes from a review are new code and go through
  the same loop. When a library default affects security (logging, tracebacks, error rendering), check it in the
  installed source, not from memory.
- **PEP 8:** ruff enforces what it can (`E`, `W`, `N`); the `code-review` pass also checks what it can't:
  module constants after the imports and named instead of bare numbers, names that say what a thing is.
- **Pull request description:** follows `.github/pull_request_template.md`. A task PR has the task title, a
  summary, the plan path, a "Criteria" section with one item per `AC<n>` (the test that proves it, or what
  a human reviewer checks and where) and optional "Notes". Any other PR has "What", "Why" (where it came
  from, e.g. a review) and "Review" (the files and sections to look at).
- **Review findings:** a correctness or important finding is fixed and the fix is reviewed again, until a
  round has none; a heuristic coverage gap is a test case or an accepted risk in the task's residual-risk file.
  A nit is never fixed in the task and never starts another round: it is recorded (file, problem, suggested
  fix) in the task folder's `review-nits.md`, committed with the task PR, for a later cleanup task. zorzo-site
  nits go in the zorzo-api task's file.
- **No `git stash`:** worktrees share one stash stack, so a stash can pop another session's work. Set work
  aside with a temporary commit.
- **No AI attribution:** no co-author trailers or "generated with" lines in commits or pull requests.
- **Merge, by risk:** merging is the owner's decision, set by the change's risk tier. The tier comes from
  what the diff touches, not from who wrote it, and a diff takes the highest tier any of its files has. An
  agent's review never counts as the owner's approval, and a refused `gh pr merge` is never worked around.
  - **Low:** only records of decisions the owner already made: a plan commit he approved in the chat, a task's
    records (`review-nits.md`, residual risk, manual checks with his verdict, run records), Status flips and
    checkboxes, and `docs/` text he approved. The agent merges once CI passes, without asking again.
  - **Medium:** code, tests, configuration (`config/`), corpus and eval-set text, and HLD, LLD or ADR text
    the owner hasn't approved in the chat. The agent merges only when the owner authorizes that PR or task.
  - **High:** CI workflows (`.github/`), infrastructure and deployment (`infra/`, Dockerfiles), secrets and
    environment wiring, authentication, database migrations, and `AGENTS.md` itself. The owner reads the
    diff and authorizes that PR by name; a general "merge when CI passes" doesn't cover it.

## Secrets, costs and dependencies

- **Secrets:** API keys live in `infra/.env` (load with `set -a; . infra/.env`), except Terraform's, which
  live in `infra/terraform/.env` on the owner's machine because `infra/.env` becomes the VPS's env file.
  Never print or log a key; check only that it is set.
- **Costs:** make no billable API call (a paid model, a paid service) unless the owner asks for it. Tests and
  local runs use the fakes.
- **Dependencies:** before writing infrastructure (a client, retry, breaker, queue, cache), look for a
  maintained library and record the verdict in the plan. Pin a new dependency to a release at least two weeks
  old.
- **Known vulnerabilities:** the `Dependency audit` workflow scans every lockfile, dev dependencies included, on
  each pull request and daily on `main` (`docs/lld.md`, section 7 "Background processes"), and every advisory
  fails it, whatever its severity. An advisory is fixed by a bump to a release at least two weeks old; until then,
  or when no release fixes it, it is accepted by an entry in `.github/osv-scanner.toml` with its `id` (aliases in
  a comment above), a `reason` (why, where the package runs and what reaches it, read in the installed code, and
  what ends it) and an `effectiveUntil` at most 30 days ahead; on that date the audit fails again and the entry is
  bumped or renewed with what was checked. For a high or critical advisory in code that runs in production, the
  owner may waive the two weeks and bump at once, per advisory, in the pull request. An entry that no longer
  matches is removed in the pull request that ends it. A change to the file is high risk tier.

## Rules that span tasks

A rule one task sets and later tasks must keep (for example, every claim a visitor sees passes the publish
checks of `docs/lld.md` "6.4 Answer contract and verification") lives in `docs/lld.md`, never only in code. Before changing a part, read the
LLD sections it touches, not only the task's plan.

## Library documentation

When you need a library's documentation, use context7 for current and accurate information.

## Agent skill usage

Always load the skills the task needs. When a skill disagrees with `AGENTS.md` or the rules, `AGENTS.md`
and the rules win. A delegated agent's final report names each skill it invoked, so a step done by hand in place of
its skill shows.
