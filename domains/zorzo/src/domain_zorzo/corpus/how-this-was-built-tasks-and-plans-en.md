---
doc_key: how-this-was-built-tasks-and-plans-en
title: "How this was built: tasks and plans"
kind: post
lang: en
authority: 2
source_url: https://zorzo.dev.br/blog/how-this-was-built-tasks-and-plans/
updated: 2026-12-10
reviewed_by_owner: true
series: How this was built
part: 2
---
# Tasks: to-tasks

This part goes from a feature's spec to an approved plan per task, with the rules as `zorzo-api/AGENTS.md` stated
them on the date above. `to-tasks`, which starts when André types it, breaks the spec into tasks.

Each is a tracer bullet: a narrow but complete slice through every layer, from the schema to the interface and the
tests, that can be shown or checked on its own and fits one fresh context window. A refactoring that makes the
change easy comes first.

Each task names the tasks that block it, and the blockers give the waves: the tasks that can start together.

Blockers don't say what can run at the same time, so the skill looks for shared decisions: two tasks with no
blocker between them that would each take the same decision, such as a field, a rule or a contract format. That
decision moves to an earlier task that blocks both, or the two are chained.

Criteria get stable ids, `AC1`, `AC2`, never renumbered or reused. A broad mechanical refactor goes
expand–contract: the new form beside the old, the callers in batches, then the old form removed.

# A wave in parallel

The tasks of a wave are planned at the same time, each in its own git worktree, so the sessions never share a
working copy. The task file keeps them apart: "Decisions owned" lists what the task decides, and "Decisions
consumed" names each decision it uses and the task that owns it.

Two tasks that only touch the same file can still run in parallel, since a text conflict is resolved at the merge;
two that would take the same decision cannot. zorzo-site has no planning of its own: a front task is planned and
tracked in zorzo-api, and its code lands in zorzo-site in a pull request that names the task.

# The plan: plan-task

`plan-task` plans one task when André types it, so that he approves, before any code exists, the contract the task
creates and how each criterion will be proved. It reads the task, the spec, the PRD, the glossary, the HLD and LLD
sections and ADRs the task touches, and the code it will change. It stops, saying why:

- when a blocking task isn't done,
- when the feature has no spec, since a plan carries out the spec's decisions instead of taking them,
- or when the task's plan is already committed.

When the task builds infrastructure, such as a client, a retry, a queue or a cache, it looks for a maintained
library first and records the verdict. Each criterion gets its mark (a kind of test, a human review or a document),
a Given/When/Then scenario and the planned test.

Each route, event and table the task creates, changes or removes is written down, with the criterion that proves
it. The decisions carry the alternatives rejected, an open one carries a recommendation, and the plan lists the
documents it updates.

# The plan commit

The skill stops without committing. It sets the task to "in progress", shows in the chat only the plan's path and
its open decisions, and waits. André reviews in the chat, citing a criterion or a section, and each change he asks
for is made in the plan before the open decisions are shown again.

Only when he approves, with no decision left open, does the skill make the plan commit: the plan, the task and the
documents it updates, alone in one commit. When the task changes what the HLD or the LLD records, that text enters
here, so the documents describe the rule before the code exists.

> From then on the plan is frozen as the record of what was approved. Only André unfreezes it, and a decision that
> proves wrong during the work is fixed in the spec, the LLD or a new task, never in the plan.

# The task folder

Each task has a folder inside its feature's: the task, the plan, and only records of that task. A record is a
manual test script, a measurement result, the screenshots of a visual check, the review nits or the accepted
residual risks, in Markdown or images. Code, test fixtures and configuration never go there.

Only the plan freezes in the plan commit; the records are written during the work and enter with the task's pull
request. A task's number never changes, since code comments and frozen plans cite it, and a task added later takes
the next free number.

# Status

A task goes from to do to in progress with its plan commit, and to done with the pull request that delivers it. A
task André drops becomes cancelled, with a `cancelled.md` in its folder giving the decision and why; its plan, if
committed, stays as the record, and it counts as closed for the tasks it blocked. A feature's status lives in the
roadmap:

1. planned,
2. PRD ready,
3. spec ready,
4. in progress from the first plan commit of one of its tasks,
5. and done with the pull request of its last task.

Part 3 follows a task from its plan commit to merged code.
