# 02: The core names its layers, and the review checks the dependency direction

**Status:** to do

**What to build:** The code already follows the core rule of Clean Architecture: dependencies point inward. ADR
0012 sets up ports and adapters. `docs/lld.md` section 2 lists the dependency rules, and import-linter contracts
in `pyproject.toml` enforce them. Two of its recommendations are missing:

1. Inside `packages/core`, nothing names which code is the domain (entities and rules), which is a use case
   (orchestration through ports) and which is an adapter. Nothing stops a use case from depending on an adapter,
   or an entity from depending on a service.
2. No written rule asks the code review to check the direction of dependencies. The import-linter sees only
   imports. It can't see a design that leaks a detail inward, such as a SQL row or an HTTP shape in a port's
   signature, or a framework type in a domain rule.

Requested by the owner on 2026-12-19.

**Decisions owned:**
- The layers of `packages/core`: which existing packages (`domain.py`, `services/`, `agent/`, `evals/`,
  `ingest/`, `ports/`, `adapters/`) belong to which layer, and whether code moves or only the rules and
  contracts name the layers. A move costs churn across every app, so its size and order go in the plan.
- The rules between layers, written in `docs/lld.md` section 2 through the `lld` skill. Whether the choice is
  an ADR (it changes ADR 0012's structure) is also decided there.
- The import-linter contracts that enforce the layers (a `layers` contract, or forbidden contracts).
- Where the review rule lives. Options: a line in `AGENTS.md` "Review before push", which the code review reads
  as a project rule, or a checklist in the `implement` skill's review step. Either way, the rule points to LLD
  section 2 and doesn't copy it.

**Decisions consumed from other tasks:** ADR 0012 (ports and adapters), ADR 0015 (the dashboard never imports
`core`).

**Blocked by:** none. The feature has no PRD or spec yet, and `/plan-task` needs the spec first.

- [ ] **AC1** · `docs/lld.md` section 2 names the core's layers and the rule between them, and an import-linter
  contract fails the verification when a module imports against that rule.
- [ ] **AC2** · Each core module sits in its named layer, and the code moves the plan sets are done with every
  test passing.
- [ ] **AC3** · A written project rule asks every code review to check the dependency direction (LLD section 2),
  including details leaking into ports or the domain. A review of a seeded violation reports it.
