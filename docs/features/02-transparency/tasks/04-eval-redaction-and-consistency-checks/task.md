# 04: Eval redaction and consistency checks

**Status:** in progress

**What to build:** The eval set catches a trace that leaks or disagrees with its answer before a release: for every case of the F01 prompt-injection and personal-data datasets, the run's trace holds no personal data, secret, canary or system prompt text; for every answer, each cited source is among the trace's retrieved sources and the trace's cost equals the sum of its spans' cost. The checks run in the existing harness and are reported per language.

**Decisions owned:**
- Whether the new checks gate a corpus activation, and how they are reported (LLD "6.12 Eval run").

**Blocked by:** None (can start immediately).

- [ ] **AC1** · A leaking trace (personal data, a secret, a canary or system prompt text) fails the redaction check; a clean one passes (seam 4, fake provider).
- [ ] **AC2** · A citation missing from the retrieval set fails the consistency check, and so does a trace whose cost differs from the sum of its spans.
- [ ] **AC3** · Both checks are reported per language like the other metrics, and the gating decision is recorded in LLD "6.12 Eval run".
- [ ] **AC4** · A real eval run reports zero leaks; the result is recorded in the task folder.
