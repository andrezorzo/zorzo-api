# F04-T11 post review (AC1, AC2)

## The commit reviewed

zorzo-api `7d9f5bb` on `feature/f04-t11-development-workflow`: the six files
`how-this-was-built-{idea-to-spec,tasks-and-plans,code-to-merge}-{en,pt}.md` in
`domains/zorzo/src/domain_zorzo/corpus/`, all with `reviewed_by_owner: true` and `updated: 2026-12-09`.

**André's verdict, 2026-12-09:**

- **Portuguese, parts 1 to 3:** approved as written, read in full.
- **English, parts 1 to 3:** approved as the translation of the Portuguese he read.

André asked about the repeated "o André …" in the Portuguese text and kept it: the posts speak of him in the third
person, as `docs/lld.md` "6.4 Answer contract and verification", "About a real person", requires.

None of the seven optional changes to the posts' text recorded in `review-nits.md` was applied: the heading
"Building: implement" as a noun phrase (simplify), the five wording changes of code review round 1 ("Each step is
run by a skill", `implement` and `tdd`, `implement`'s other escalation and the roadmap flip, `domain-modeling` and
ADRs, "CI must pass before a merge"), and the rewrap of round 2. André kept the text. The three other nits are
about tests and the eval run, not the posts.

## Line references

The suite ran on `7d9f5bb` with `ZORZO_SITE_DIR` on zorzo-site `c8c5af3` (`main`, 2026-12-09):
`ZORZO_SITE_DIR=<zorzo-site checkout> pytest tests/ingest/test_corpus_posts.py`, 92 passed, none skipped. The
series names one file, `zorzo-api/AGENTS.md`, once in each part, with no line; its three rows are in the test's
table and the file exists. The six new files also pass the size test.

## Size

Each part opens whole within `get_document`'s cap: `CONTEXT_MAX_TOKENS` (2,500) at the gateway's
`CHARS_PER_TOKEN` (3). Counted as the tool counts it: the ingest's `split()` with the real `config/limits.yaml`
(`CHUNK_TOKENS` 400, overlap 0.15), then `fitting()` over the chunk texts, front matter and headings excluded.
Every chunk is kept in all six files, and each part has one chunk per section, so no section splits.

| Part | English | Portuguese |
| --- | --- | --- |
| 1, from idea to spec (7 sections) | 5,776 characters, about 1,929 tokens | 6,055 characters, about 2,022 tokens |
| 2, tasks and plans (6 sections) | 4,593 characters, about 1,533 tokens | 4,885 characters, about 1,631 tokens |
| 3, from code to merge (7 sections) | 5,236 characters, about 1,748 tokens | 5,626 characters, about 1,877 tokens |

The largest, part 1 in Portuguese, uses 81% of the cap, inside the plan's target of about 2,200 tokens (decision
"Size"). The test "every corpus post opens whole within get_document's cap" checks the same on every run.

## Coverage

The rules are checked against zorzo-api `AGENTS.md` at `main` commit `32b03ca`, the `main` of this review, and
zorzo-site `AGENTS.md` at `main` commit `c8c5af3`. No rule the series states contradicts them. The skills'
sources are their `SKILL.md` files upstream:

- **Full Cycle:** `devfullcycle/imersao-ia1`, commit `3b168e7`, `.claude/skills/<skill>/SKILL.md`, for
  `product-brief`, `hld`, `lld`, `prd`, `to-spec`, `to-tasks`, `plan-task`, `implement` and `tdd`.
- **Matt Pocock:** `mattpocock/skills`, as vendored by that commit, for `grill-with-docs` and `grilling`
  (`skills/engineering/`, `skills/productivity/`) and `domain-modeling` (`skills/engineering/domain-modeling/`).
- **Claude Code's public documentation:** `simplify`, `code-review` and `security-review`, the bundled skills
  and commands.

Sections are named by their English heading; the Portuguese part has the same section in the same place.

### Steps

| Step | Part · section | Source |
| --- | --- | --- |
| The whole path, in one view | 1 · The path in one view | `AGENTS.md` "Documents", "Planning", "Git conventions", "Agent skill usage" |
| The project documents | 1 · The project documents | `AGENTS.md` "Documents" |
| The product brief | 1 · The brief: product-brief | `product-brief` `SKILL.md`; `AGENTS.md` "Documents" |
| The HLD, the LLD and ADRs | 1 · The architecture: hld and lld | `hld` and `lld` `SKILL.md`; `AGENTS.md` "Documents" |
| The PRD | 1 · A feature: prd | `prd` `SKILL.md`; `AGENTS.md` "Planning" |
| Stress-testing the design | 1 · Stress-testing: grilling and domain-modeling | `grill-with-docs`, `grilling` and `domain-modeling` `SKILL.md` |
| The spec | 1 · The spec: to-spec | `to-spec` `SKILL.md`; `AGENTS.md` "Planning" |
| The tasks | 2 · Tasks: to-tasks | `to-tasks` `SKILL.md`; `AGENTS.md` "Planning" |
| A wave planned in parallel | 2 · A wave in parallel | `to-tasks` `SKILL.md` (step 3, shared decisions; step 5, waves); the "Decisions owned" and "Decisions consumed from other tasks" fields of every zorzo-api `task.md`; `AGENTS.md` "Git conventions" (no `git stash`, worktrees); zorzo-site `AGENTS.md` "Documents" |
| The plan | 2 · The plan: plan-task | `plan-task` `SKILL.md`; `AGENTS.md` "Planning", "Secrets, costs and dependencies" |
| The plan commit | 2 · The plan commit | `plan-task` `SKILL.md`; `AGENTS.md` "Planning", "Documents" |
| The task folder | 2 · The task folder | `AGENTS.md` "Planning" |
| Status | 2 · Status | `AGENTS.md` "Planning" ("Status") |
| The implementation | 3 · Building: implement | `implement` `SKILL.md`; `AGENTS.md` "Full verification", "Git conventions" |
| Code written test first | 3 · Test first: tdd | `tdd` `SKILL.md` |
| The review loop | 3 · The review loop | `AGENTS.md` "Git conventions" ("Review before push"); Claude Code's documentation |
| What a finding becomes | 3 · What a finding becomes | `AGENTS.md` "Git conventions" ("Review findings") |
| The pull request | 3 · The pull request | `AGENTS.md` "Git conventions" |
| The merge, by risk tier | 3 · Merge by risk tier | `AGENTS.md` "Git conventions" ("Merge, by risk") |
| Secrets, costs and dependencies | 3 · Secrets, costs and dependencies | `AGENTS.md` "Secrets, costs and dependencies" |

### Skills

Each section says what the skill does, how it works and when it is called.

| Skill | Part · section | Source |
| --- | --- | --- |
| `product-brief` | 1 · The brief: product-brief | imersao-ia1 `3b168e7`, `.claude/skills/product-brief/SKILL.md` |
| `hld` | 1 · The architecture: hld and lld | imersao-ia1 `3b168e7`, `.claude/skills/hld/SKILL.md`; `AGENTS.md` "Documents" (when it is called) |
| `lld` | 1 · The architecture: hld and lld | imersao-ia1 `3b168e7`, `.claude/skills/lld/SKILL.md`; `AGENTS.md` "Documents" (when it is called) |
| `prd` | 1 · A feature: prd | imersao-ia1 `3b168e7`, `.claude/skills/prd/SKILL.md` |
| `grilling` (through `grill-with-docs`) | 1 · Stress-testing: grilling and domain-modeling | mattpocock/skills, `grilling/SKILL.md` and `grill-with-docs/SKILL.md` |
| `domain-modeling` (through `grill-with-docs`) | 1 · Stress-testing: grilling and domain-modeling | mattpocock/skills, `skills/engineering/domain-modeling/SKILL.md` |
| `to-spec` | 1 · The spec: to-spec | imersao-ia1 `3b168e7`, `.claude/skills/to-spec/SKILL.md` |
| `to-tasks` | 2 · Tasks: to-tasks | imersao-ia1 `3b168e7`, `.claude/skills/to-tasks/SKILL.md` |
| `plan-task` | 2 · The plan: plan-task; The plan commit | imersao-ia1 `3b168e7`, `.claude/skills/plan-task/SKILL.md`; the library-first step as `AGENTS.md` "Secrets, costs and dependencies" states it |
| `implement` | 3 · Building: implement | imersao-ia1 `3b168e7`, `.claude/skills/implement/SKILL.md`; its review step as `AGENTS.md` "Git conventions" states it |
| `tdd` | 3 · Test first: tdd | imersao-ia1 `3b168e7`, `.claude/skills/tdd/SKILL.md` |
| `simplify` | 3 · The review loop | Claude Code's documentation (bundled skill); `AGENTS.md` "Git conventions" |
| `code-review` | 3 · The review loop | Claude Code's documentation; `AGENTS.md` "Git conventions" (level `high`) |
| The security review (`security-review`) | 3 · The review loop | Claude Code's documentation; named and triggered as `AGENTS.md` "Git conventions" says (decision "The security review's name") |

Which skills start only when André types them (`grill-with-docs`, `to-spec`, `to-tasks`, `plan-task`,
`implement`) comes from `disable-model-invocation: true` in their `SKILL.md`.

### Rules

| Rule the series states | Part · section | `AGENTS.md` section (zorzo-api `32b03ca` unless noted) |
| --- | --- | --- |
| Planning lives in Markdown in the repository, which is the issue tracker | 1 · The path in one view | "Planning" |
| When a skill disagrees with `AGENTS.md`, `AGENTS.md` wins | 1 · The path in one view | "Agent skill usage" |
| The project's documents and what each holds | 1 · The project documents | "Documents" |
| A fact has one owner; others point to it by document and section title | 1 · The project documents | "Documents" ("Never in two places") |
| A task that changes what the HLD or LLD records loads the skill's update mode first | 1 · The architecture: hld and lld | "Documents" ("HLD and LLD change through their skill") |
| A feature is what a visitor can do; its number never changes | 1 · A feature: prd | "Planning" ("Feature") |
| The PRD points to the brief's metrics | 1 · A feature: prd | "Planning" ("PRD") |
| The spec follows the HLD, the LLD and the ADRs, pointing to them | 1 · The spec: to-spec | "Planning" ("Spec") |
| A front task is planned and tracked in zorzo-api, and its code lands in a zorzo-site PR naming it | 2 · A wave in parallel | zorzo-site `c8c5af3`, "Documents" ("Planning") |
| The plan is approved and committed alone in the plan commit, then frozen; only the owner unfreezes it, and a wrong decision is fixed in the spec, the LLD or a new task | 2 · The plan commit | "Planning" ("Task") |
| HLD and LLD text a task needs enters with the plan commit | 2 · The plan commit | "Documents" ("HLD and LLD change through their skill"); "Planning" ("Task") |
| The task folder holds the task, the plan and records only; never code, fixtures or configuration; records enter with the PR | 2 · The task folder | "Planning" (folder structure) |
| A task number never changes; a task added later takes the next free number | 2 · The task folder | "Planning" (folder structure) |
| Task status: to do → in progress (plan commit) → done (its PR); cancelled with `cancelled.md`, counting as closed | 2 · Status | "Planning" ("Status") |
| Feature status lives in the roadmap: planned → PRD ready → spec ready → in progress → done | 2 · Status | "Planning" ("Status") |
| The full verification runs once, before the PR | 3 · Building: implement | "Full verification" |
| Review before push: `simplify`, `code-review` at `high`, a security review when the diff touches logs, secrets, configuration, errors or authentication; fixes go through the same loop until nothing is accepted | 3 · The review loop | "Git conventions" ("Review before push") |
| A library default that affects security is checked in the installed source | 3 · The review loop | "Git conventions" ("Review before push") |
| Correctness findings are fixed and reviewed again; coverage gaps become a test case or an accepted risk; nits go to `review-nits.md`, never fixed in the task; zorzo-site nits go in the zorzo-api file | 3 · What a finding becomes | "Git conventions" ("Review findings") |
| Work on a branch from `main`, never on `main` | 3 · The pull request | "Git conventions" ("Main branch", "Work branches") |
| Conventional commits, short and focused on why | 3 · The pull request | "Git conventions" ("Commits") |
| The PR description follows the template, one item per `AC<n>` | 3 · The pull request | "Git conventions" ("Pull request description") |
| No AI attribution lines | 3 · The pull request | "Git conventions" ("No AI attribution") |
| CI must pass before a merge | 3 · The pull request | "Git conventions" ("Merge, by risk"), which names CI under the low tier (see below) |
| Merging is the owner's decision by risk tier; the highest file wins; an agent's review is never his approval; a refused merge is never worked around | 3 · Merge by risk tier | "Git conventions" ("Merge, by risk") |
| What low, medium and high cover, and who merges each | 3 · Merge by risk tier | "Git conventions" ("Merge, by risk", "Low", "Medium", "High") |
| Keys only in the environment, never printed or logged; only checked as set | 3 · Secrets, costs and dependencies | "Secrets, costs and dependencies" ("Secrets") |
| No billable call unless the owner asks; tests and local runs use fakes | 3 · Secrets, costs and dependencies | "Secrets, costs and dependencies" ("Costs") |
| A maintained library before own infrastructure, verdict in the plan; a new dependency pinned to a release at least two weeks old | 3 · Secrets, costs and dependencies | "Secrets, costs and dependencies" ("Dependencies") |

"CI must pass before a merge" is stated more broadly than `AGENTS.md`, which names CI only in the low tier; it
doesn't contradict the medium or high tier, which ask for more. The plan fixed that sentence (part 3, "The pull
request"), the round 1 code review recorded it as a nit, and André kept the text.

## Public sources

- Every source in the tables is public: zorzo-api and zorzo-site (`AGENTS.md`, the task files), the two MIT
  upstream repositories `devfullcycle/imersao-ia1` and `mattpocock/skills`, and Claude Code's public
  documentation. The series links the two upstream repositories once, in part 1, and names `zorzo-api/AGENTS.md`
  as the current source of its rules in each part.
- **No interview questions or prepared answers** in any part.
- **No private detail** (decision "What stays out"): no off-repository study step, no word on which model runs
  which agent, no private notes, and no rule value of `config/limits.yaml` or `config/evals.yaml`, so
  `tests/ingest/test_corpus_values.py` needs no row.
