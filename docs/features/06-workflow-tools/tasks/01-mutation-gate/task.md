# 01: A mutation gate closes each task

**Status:** to do

**What to build:** A test can run a line without checking what it does, and line coverage can't tell the difference.
In F05-T27, code review found by hand, over five rounds, the cases the tests of its Dockerfile reader missed. Mutation
testing finds this kind of gap. It changes the code a little at a time (a `<` for a `<=`, a dropped `return`), and a
mutant no test fails on shows a behavior nothing checks. This task adds a mutation run, scoped to the functions a
task's branch changed (`main...HEAD`), to the end of every task. It runs in the background after the full
verification, one heavy run at a time. Proposed by the owner (2026-12-19).

**Decisions owned:**
- The tool, weighed as `AGENTS.md` asks before building our own (mutmut, cosmic-ray, others), with the installed
  behavior that matters: selecting functions or lines, running pytest, the Postgres the tests share.
- How the run finds what to mutate: the functions or lines the branch changed, and what is left out (templates, CSS,
  catalogs, docs, tests themselves).
- The gate: every surviving mutant on a changed line is either killed by a new test or recorded in the task's
  `residual-risk.md` with why it is equivalent or accepted. Also whether a score threshold applies on top.
- Where the run lives (`AGENTS.md` "Full verification", the `implement` skill's verification step, a script under
  `tools/`), its time limit, and what the pull request body reports (killed over total).

**Decisions consumed from other tasks:** none.

**Blocked by:** none. The feature has no PRD or spec yet: `/plan-task` needs the spec first.

- [ ] **AC1** · A task's mutation run mutates only the code its branch changed, runs its tests against each mutant
  and lists each survivor with its file, line and change, with no billable call.
- [ ] **AC2** · The full verification of a task fails while a surviving mutant on a changed line is neither killed
  nor recorded in its `residual-risk.md`.
- [ ] **AC3** · The pull request body reports the mutation score (killed over total) of the changed code.
