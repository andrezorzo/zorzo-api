# F05-T23: decisions changed after the plan commit

The plan is frozen as the record of what was approved on 2026-12-18. These changes are the owner's, made later, and
take precedence over the plan where they differ.

## "When it runs": B, now and then a scoped second run (owner, 2026-12-20)

Replaces the plan's decision A ("after F05-T02, T03, T04, T05 and T22 are done") and its fallback C. The owner: the
infrastructure shouldn't block the audit.

- **Run 1, now,** on the day's `main` of both repositories, as the plan describes (profile `standard`, strict budget
  80 agent invocations, Sonnet hunters, critics and verifiers). F05-T22 is done, so its workflows are audited here.
  The surfaces of F05-T02 to T05 not on `main` when the snapshot is taken (the edge forwarding, Access, the Tunnel,
  R2, the deploy path) are recorded `out_of_scope` with reason "not merged at the snapshot; run 2" in the ledger,
  never `covered`, and `audit-report.md`'s first section names them as not audited by run 1.
- **Run 2, when F05-T02 to T05 are done,** before the launch announcement: a scoped run (the skill's "scoped run")
  over those surfaces and their seams with the parts run 1 audited, profile `standard`, strict budget 35 agent
  invocations. It reads run 1's ledger and findings as prior runs (the skill's "Coverage and prior runs").
- **Unchanged:** the launch announcement waits for AC2 and the closed `needs_validation` leads of both runs; each
  confirmed finding is the owner's fix-or-accept decision, as the plan's "How each confirmed finding is handled" says.
- **Cost of the change:** about 25 to 35 more agent invocations, and the seams between the application and the
  infrastructure are judged in run 2 with run 1's ledger as context, the trade-off the plan named when it rejected B.
