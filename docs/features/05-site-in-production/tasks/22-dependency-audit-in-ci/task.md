# 22: CI flags dependencies with known vulnerabilities

**Status:** in progress

**What to build:** Neither repository checks its dependencies for known vulnerabilities: zorzo-api's CI runs
gitleaks for secrets but no `pip-audit`, zorzo-site's runs no `npm audit`, and neither has Dependabot. A CVE in a
locked dependency (LiteLLM, Django, FastAPI, Astro, Playwright…) would ship unnoticed (OWASP Top 10 A06,
vulnerable and outdated components). Each CI gains a dependency audit over its lockfile, and the project gets a
way to hear about new advisories between pull requests. Raised by the owner (2026-12-18), from a talk on which
security classifications the review flow leaves out.

**Decisions owned:**
- The tools (`pip-audit` or `uv`'s own audit, `npm audit`, Dependabot or GitHub's security alerts, or a scheduled
  job), looked up as maintained libraries first, with the verdict in the plan.
- What fails the build: the severity threshold, dev-only dependencies, and how an advisory with no fix yet is
  accepted (an ignore list with the advisory id, its reason and a date to look again).
- Where new advisories reach the owner between pull requests.

**Decisions consumed from other tasks:** none.

**Blocked by:** none.

- [ ] **AC1** · Each repository's CI fails on a dependency with a known vulnerability at or above the plan's
  threshold, and passes on today's lockfiles (or with each accepted advisory recorded with its reason).
- [ ] **AC2** · A new advisory against a locked dependency reaches the owner without a pull request being opened.
