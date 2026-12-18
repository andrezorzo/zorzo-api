# 23: A full security audit before the site goes public

**Status:** in progress

**What to build:** Every security review so far read one task's diff. A diff review doesn't find a weakness that
lies between parts built in different tasks: an authorization path one task added and another bypasses, corpus or
model text that one task stores and another renders, a limit one route keeps and a newer one skips. Before the site
opens to the public, both repositories get one full audit with the `security-audit` skill in full audit mode, using
OWASP ASVS level 1 and the OWASP LLM Top 10 as the coverage list, and MITRE ATLAS for the agent's threat model
(corpus poisoning, prompt extraction, tool abuse). Raised by the owner (2026-12-18), from a talk on which
security classifications the review flow leaves out.

**Decisions owned:**
- The audit's scope (both repositories, the deployed configuration in `infra/`) and its profile and budget, agreed
  with the owner before it runs, since it is a long run of many agents.
- How each confirmed finding is handled: fixed in a task of its own, or accepted as a residual risk with its
  reason.

**Decisions consumed from other tasks:** the deployed edge, tunnel and delivery setup of F05-T02 to F05-T05, which
the audit reads as they are when it runs.

**Blocked by:** F05-T02 Edge on Cloudflare with the static site; F05-T03 Backend live behind the Tunnel; F05-T04 Data
and backups on R2; F05-T05 Delivery pipeline; F05-T22 CI flags dependencies with known vulnerabilities (if T22 lags
behind T05, the audit runs without it: plan, decision "When it runs"). It should finish before the owner's launch
announcement, which is when the site opens to the public.

- [ ] **AC1** · The audit's report and coverage ledger are in this task's folder, with each ASVS level 1 area and
  each OWASP LLM Top 10 item marked covered, not applicable or out of scope, with the reason.
- [ ] **AC2** · Each confirmed finding is fixed or recorded as an accepted risk with its reason, before the site
  opens to the public.
