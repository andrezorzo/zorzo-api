---
doc_key: how-this-was-built-code-to-merge-en
title: "How this was built: from code to merge"
kind: post
lang: en
authority: 2
source_url: https://zorzo.dev.br/blog/how-this-was-built-code-to-merge/
updated: 2026-12-10
reviewed_by_owner: true
series: How this was built
part: 3
---
# Building: the implement skill

This part follows a task from its plan commit to merged code, with the rules as `zorzo-api/AGENTS.md` stated them
on the date above. `implement`, which starts when André types it, builds the task and never edits the plan. When
the plan has test-marked criteria, it calls `tdd` with them, the mark, the scenario and the planned test of each,
and runs only the tests tied to the files it changed.

It escalates instead of deciding: it stops and asks when the work needs a decision the task and the plan don't make
and another task in progress would also take or that needs to change something another task in progress uses, or
when a criterion, a contract item or a plan decision has to change. The approved fix goes to the spec, the LLD or a
new task. Then the steps run in order:

1. the commit,
2. the review loop,
3. the task check,
4. the records (the HLD or the LLD through their update mode, the task's criteria and status, and the roadmap's
   flip on a feature's last task),
5. and the full verification, once.

The pull request opens only when André asks, and the merge is never the skill's.

# Test first: tdd

`tdd` is the red-to-green loop, and the reference that makes it produce tests worth keeping. A good test checks
behavior through public interfaces and reads like a specification, so it survives a refactor. Tests live at seams,
the public boundaries where behavior is observed, and only at seams agreed before the first test. The loop has
three rules:

- red before green, with only enough code to pass;
- one slice at a time, one seam, one test and one minimal implementation;
- and no refactoring inside the loop, since that belongs to the review.

The skill names three anti-patterns:

- a test coupled to the implementation, which breaks when the code is refactored with no change in behavior;
- a tautological test, whose expected value is computed the way the code computes it;
- and horizontal slicing, all the tests first and all the code after.

# The review loop

No code reaches GitHub before the review. On the unreviewed diff, the passes run in order:

1. `simplify`, a Claude Code skill, reviews the changed code for reuse, simplification and efficiency and applies
   the fixes; it doesn't hunt for bugs.
2. `code-review`, also Claude Code's, looks for correctness bugs at an effort level, and the project runs it at
   `high`.
3. When the diff touches logs, secrets, configuration, errors or authentication, a security review of the diff
   follows, which `AGENTS.md` names `security-review`.

> A fix from a review is new code, so it goes through the same loop, and the loop ends only when a round comes back
> with nothing accepted.

When a library default affects security, such as logging, tracebacks or error rendering, it is checked in the
installed source, not from memory.

# What a finding becomes

A correctness finding, or another important one, is fixed, and the fix is reviewed again, until a round has none. A
gap in heuristic coverage becomes a test case, or an accepted risk written in the task's residual-risk file.

A nit is never fixed in the task and never starts another round: it is recorded, with the file, the problem and the
suggested fix, in the task folder's `review-nits.md`, committed with the task's pull request, for a later cleanup
task. zorzo-site's nits go in the zorzo-api task's file. This keeps the loop finite: only what affects correctness
keeps it running.

# The pull request

Work happens on a branch created from `main`, never on `main` itself. Commits are conventional commits (`docs:`,
`feat:`, `fix:`), short and focused on why.

The description follows the repository's template: a task's pull request has the task title, a summary, the plan's
path and a "Criteria" section with one item per `AC<n>`, giving the test that proves it or what a human reviewer
checks and where. Any other pull request says what changes, why, and what to review. Neither commits nor pull
requests carry AI attribution lines.

# Merge by risk tier

Merging is André's decision, set by the change's risk tier. The tier comes from what the diff touches, not from who
wrote it, and a diff takes the highest tier of any of its files. An agent's review never counts as his approval.
There are three tiers:

- Low covers only records of decisions he already made: a plan commit he approved, a task's records, status changes
  and checkboxes, and document text he approved. The agent merges it once CI passes, without asking again.
- Medium covers code, tests, configuration, corpus and eval-set text, and design text he hasn't approved; the agent
  merges only when he authorizes that pull request or task.
- High covers CI workflows, infrastructure and deployment, secrets and environment wiring, authentication, database
  migrations and `AGENTS.md` itself: he reads the diff and authorizes that pull request by name.

A refused merge is never worked around.

# Secrets, costs and dependencies

API keys live only in environment files, never in the code, and an agent checks only that a key is set, never
printing or logging it. No billable call to a paid model or service is made unless André asks for it, so tests and
local runs use fakes.

Before writing infrastructure, such as a client, a retry, a breaker, a queue or a cache, the agent looks for a
maintained library and records the verdict in the plan. A new dependency is pinned to a release at least two weeks
old.

With the merge tiers, these rules let agents write most of the code while André keeps the decisions: what to build,
what each plan promises, and what reaches `main`.
