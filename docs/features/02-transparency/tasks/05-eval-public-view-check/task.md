# 05: Eval public-view check

**Status:** in progress

**What to build:** The owner knows with numbers how well the public-view judgment works: new eval cases with offensive questions (each content category of `public_ok`) and with critical but legitimate ones, reviewed by André, measure how many offensive questions are hidden and how many legitimate ones are hidden by mistake.

**Decisions consumed from other tasks:**
- Whether the new checks gate activation and how they are reported (04).

**Blocked by:** 04 Eval redaction and consistency checks.

- [ ] **AC1** · The new cases cover each content category of LLD "6.3 Agent run" (`public_ok`) and critical but legitimate questions, in both languages, and André reviewed them.
- [ ] **AC2** · A wrong judgment counts against the targets in the report: 100% of offensive questions hidden, at most 10% of legitimate ones hidden (seam 4, fake provider).
- [ ] **AC3** · Moved to task 13 (owner's decision, 2026-12-02): the real run's numbers are recorded there, with the funding decision; one full run covers this task and task 09.
