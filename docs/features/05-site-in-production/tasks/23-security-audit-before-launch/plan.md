# Plan for F05-T23: A full security audit before the site goes public

Task: [task.md](task.md) · Spec: [spec.md](../../spec.md) · PRD: [prd.md](../../prd.md)

**Size: a `plan.md`.** The task changes no code, but it runs both repositories through a long multi-agent run
whose scope, profile and budget are the owner's call, and its records and the tasks it spawns reach two public
repositories.

The audit tool is the `security-audit` skill (`~/.claude/skills/security-audit/`, vendored from
cloudflare/security-audit-skill at `c1c8a8c`) in **full audit mode**: six phases (reconnaissance, hunting waves with
coverage critics, candidate validation, `findings.json`, independent record verification, reports), a
coverage ledger validated by its own `validate-coverage-ledger.cjs`, and records validated by
`validate-findings.cjs` against `report-schema.json`. No other security skill takes part: never the jjstack ones
(`cso`, jjstack `security-review`).

What is known when this plan is written (2026-12-18):

- **zorzo-api** `main` at `845e83d2`. Source without tests: about 19,000 lines of Python in `packages/core`,
  `apps/api`, `apps/ingest`, `apps/evals`, `apps/dashboard/rag_dashboard` and `domains/zorzo`, plus about 7,600 lines of
  dashboard pages, templates and scripts, and `infra/` (Dockerfile, compose, systemd units, Terraform for the zone,
  WAF and Pages; about 700 lines). Two workflows: `ci.yml` and `site-rebuild.yml`.
- **zorzo-site** `main` at `0997ad9`. About 3,600 lines of client scripts and build libraries, the Astro pages and
  components, `functions/` with three one-line routes onto `edge/unwired.js` (still the `503` stub), and `ci.yml`.
- **F05-T03, T04 and T05 have plans and no merged code.** Their plans add the parts of the system that carry the most
  trust: the edge function's forwarding (`edge/backend.js`, `edge/data.js`), the Access application and the Tunnel
  (`access.tf`, `tunnel.tf`), the R2 buckets and tokens (`r2.tf`), the provisioning script, the production compose,
  the deploy and corpus-ingest workflows, the SSH forced command (`infra/ci-ssh.sh`) and the backup job. An audit on
  today's `main` would not see them (decision "When it runs").
- **Both repositories are public** (`gh repo view`: `PUBLIC`), so whatever this task commits is disclosed the day it is
  pushed (decision "What reaches the public repositories, and when").
- **No prior audit of these repositories exists.** `~/security-audit-skill/` holds one earlier full run, of another
  project, on this machine (standard profile, a strict budget of 70, 47 agents spent, 26 ledger units, 7 records);
  it is the calibration for the estimates below, and its parent-side tools are the template for this run's.

## Criteria

### AC1

**Mark:** human review, with a supporting validator run.

**Scenario:** Given this task folder after the run, when the reviewer reads it, then it holds:

- `audit-report.md` (the run's `REPORT.md`), whose first section states the profile, the scope (both repositories'
  paths and the commit audited in each), the budget and the agents spent per phase, the sandboxed
  source-and-local-only execution statement, that no prior run existed, every `deferred` and `out_of_scope` unit with
  its reason, and `run_status: complete`;
- the coverage ledger (decision "Output location and records") with every unit in a terminal state;
- `standards-coverage.md`, with one row for each of the 15 ASVS 5.0.0 chapters that have level 1 requirements (V1
  to V15), a line saying V16 and V17 have none at level 1, one row for each of the 10 OWASP LLM Top 10 (2025) items,
  and one row for each MITRE ATLAS technique of decision "Coverage list". Each row has its mark (`covered`, `not
  applicable` or `out of scope`), the reason, and the ledger `coverage_id`s it rests on; a `covered` row lists only
  units in state `covered` or `candidate` whose candidates all have a final record, and its notes name the
  `needs_validation` fingerprints that touch it.

**Planned check:** the parent's copy step (decision "Output location and records") runs
`node ~/.claude/skills/security-audit/validate-coverage-ledger.cjs` and `validate-findings.cjs` on the copied files and
a cross-check script that reads `standards-coverage.md` and the ledger: every cited `coverage_id` exists, every
`covered` row's units are in a state the rule above allows, and every row of the three lists is present exactly
once. All three exit `0`; the commands and their output are quoted at the end of `audit-report.md`.

### AC2

**Mark:** human review.

**Scenario:** Given `findings.json` and `finding-dispositions.md` in this folder, when the reviewer compares them,
then every `confirmed` fingerprint appears exactly once in the dispositions, either:

- **fixed:** the fix task (`F05-T<NN>`), its merged pull request, the regression test that enforces the finding's
  invariant, and the date the fix reached production; or
- **accepted:** a row in this folder's `residual-risk.md` (the project's format: risk, why it is accepted, what
  would show it), carrying the fingerprint, the severity and the owner's verdict with its date.

The dispositions file also gives the date the site opened to the public (decision "When it runs"), and every fix's
production date and every acceptance date precede it. A `critical` or `high` finding has no acceptance without the
owner's verdict naming that fingerprint.

## Contract

The contract doesn't change: no route, stream event, table, environment variable or configuration value is created,
changed or removed. The audit reads code; fixes happen in their own tasks (decision "How each confirmed finding is
handled"), each with its own plan.

## Contract verification

Nothing to verify: no contract item.

## Decisions

### Scope

- **In scope, as code:** zorzo-api `apps/api`, `apps/dashboard`, `apps/ingest`, `apps/evals`, `packages/core`,
  `domains/zorzo` (its code, prompts, eval sets and corpus as data that enters the system), `config/`, `infra/`
  (everything tracked: Dockerfile, compose files, systemd units, scripts, Terraform), `.github/` (workflows and
  scripts); zorzo-site `functions/`, `edge/`, `src/` (pages, components, client scripts, build libraries, Markdown
  plugins), `public/` (`_routes.json`, any `_headers`), `astro.config.mjs`, `wrangler.toml`, `tools/` that run in
  CI or in the Pages build, and `.github/`.
- **In scope, as reading context only:** `docs/` of both repositories (the LLD and HLD state the intended controls,
  which hunters compare with the code), `tests/` (what is tested, what is not), and the git history of both
  repositories, read with read-only `git` commands (the wildcard class looks for secrets committed then removed).
- **Out of scope:**
  - **Every live endpoint and control plane:** `zorzo.dev.br`, `backend.zorzo.dev.br`, every `*.pages.dev` host, the
    VPS, Cloudflare's API and dashboard, R2, GHCR, GitHub's settings, Registro.br, Contabo, OpenRouter, Turnstile,
    LangSmith and Telegram are never contacted (the skill's source-and-local-only rule). A decisive fact that only
    the deployment holds (a Cloudflare setting outside Terraform, a GitHub secret's scope, a branch protection rule)
    becomes a `needs_validation` record with an owner-observed check.
  - **Known CVEs in locked dependencies:** F05-T22 owns them (its CI audit over each lockfile). Hunters read the
    lockfiles for pinning and source, but run no advisory scan (they have no network). ASVS V15.2's dependency
    requirements are marked `out of scope` with that reason.
  - **The security of the providers themselves** (Cloudflare's platform, the model providers, Turnstile).
  - **`tools/browser-check/` and other local developer tooling** that takes no outside input: recon confirms it
    and records each such path as an `out_of_scope` unit with the reason, so a later run sees it.
- **One run, one target holding both repositories.** The skill audits one target root. Two runs would split the
  seams this task exists for (the stream the API sends and the site renders, the header the edge sets and the API
  trusts, the body cap both enforce). The target is a snapshot directory, `~/security-audit-skill/zorzo/target-run-1/`,
  holding `zorzo-api/` and `zorzo-site/` as detached `git worktree`s at the two commits audited; repository-relative
  paths in the ledger and the records start with `zorzo-api/` or `zorzo-site/`. A fresh checkout holds no gitignored
  file, so `infra/.env`, `infra/terraform/.env` and the Terraform state are not in the target at all. The run
  metadata records both commits as the source ref. The snapshot worktrees are removed after the records are copied.
- **The commits audited** are each repository's `main` at the start of the run, clean. A merge during the run doesn't
  change the snapshot; a finding already fixed by a later merge is said so in its disposition, proved by the fix's
  test.

### Profile and budget

The ledger estimate comes from the surfaces below (decision "Coverage list", planned unit groups U01–U31): 31 groups
which, split by subsystem and attack class at the standard granularity, give about 45 units; about 25 at the quick
profile's coarse granularity; about 80 at deep, which adds lifecycle modes (normal, retry, cancel, degraded,
migration). Candidates are estimated from the calibration run (8 candidates from 26 units): about 10 to 14 here.

| Option | Profile | Strict budget (agent invocations) | Expected spend | Rough wall clock | What the report can claim |
| --- | --- | --- | --- | --- | --- |
| A | `quick` | 35 | about 30: reconnaissance 4, one hunter wave of about 14 (coarse units grouped), one final critic, about 11 verifiers (Phase 3 and 5 merged) | 2 to 3 h, one session | A partial pass by the skill's own rule ("a `quick` run must present itself as partial coverage"); a critic's new units become `deferred` |
| B | `standard` | 80 | about 65: reconnaissance 4 + 2 focused (the zorzo-site edge and client; the deployment and CI path), wave 1 about 24 hunters, waves 2–3 about 9, three post-wave critics and one final-clean critic, about 12 Phase 3 verifiers, about 12 Phase 5 verifiers with re-verifications | 4 to 6 h, one long session or two split at a phase boundary | Full coverage once the final-clean critic finds nothing |
| C | `deep` | 140 | about 115: per-lifecycle units, critic waves to a clean pass, separate Phase 3 and Phase 5 agents, a second independent pass on prior-covered units | 8 to 12 h, two or three sessions | Full coverage with redundancy on every unit |

Wall clock assumes up to about 8 agents at a time; the sandboxed local checks run one at a time (decision
"Execution safety"), which is what stretches the hunting waves. Every option reserves, before any hunter, the
reconnaissance calls, the critic calls its profile requires and a validation reserve of 30% of the remaining balance,
as the skill's "Cost budget" requires; a budget that can't fund them launches nothing and comes back to the owner.

Delegated agents (hunters, critics, verifiers) run on `sonnet-worker` (Sonnet 5.5), as in the calibration run; the
parent, which owns the ledger and every shared file, runs in the session that starts the audit.

- **Decided: option B, profile `standard`, strict budget 80 agent invocations, hunters, critics and verifiers on
  Sonnet** (owner, 2026-12-18). Why: the target is mid-sized (about 30,000 lines across two repositories plus
  infrastructure), the stakes are a public launch with the owner's money (paid models, the daily budget) and the VPS
  behind it, but there are no visitor accounts and no multi-tenant data, so deep's redundancy buys little.
  - **Rejected: A, `quick`.** It can't meet the task's intent: the skill makes it a partial pass, which is the
    opposite of "one full audit".
  - **Rejected: C, `deep`.** About 115 agents and two or three sessions for redundancy that a target with no visitor
    accounts and no multi-tenant data doesn't need.
- **If the estimate after reconnaissance exceeds 80,** the parent stops before wave 1 and asks the owner for a larger
  budget or a narrower scope, instead of thinning the evidence (the skill's rule). No hunter launches until the owner
  answers.

### Coverage list

The skill's ledger is the coverage claim; the standards are a map onto it. Reconnaissance seeds the ledger from the
code (the skill's rule), and these planned groups are the parent's checklist for that seed: every group must end up
with at least one unit, or with an `out_of_scope` or `not_applicable` unit stating why. The canonical attack-class
references are the skill's exact block names.

| Group | Surface and boundary | Attack classes (block references) |
| --- | --- | --- |
| U01 | `POST /api/v1/ask`, the gate: Turnstile before anything else, rate limits, daily budget, fail-closed order | `ATTACK-CLASSES.md#Business logic`, `#Access control` |
| U02 | The question: body caps at the edge and in the API (chunked too), NFKC, `Cc`/`Cf` removal, `MAX_QUESTION_CHARS` | `ATTACK-CLASSES.md#Injection`, `AI-AND-LLM.md#Prompt role and provenance confusion` |
| U03 | The visitor's address end to end: `Visitor-IP` set by the edge, read by `client_ip.py`, `/64`, daily HMAC, refusal in production | `WEB-PROTOCOL-AND-AUTH.md#Host and forwarded-header trust` |
| U04 | Spend and availability: daily budget, free quota, rate-limit store, circuit breaker, timeouts, tool-call cap, `RowWriter` caps | `RESOURCE-EXHAUSTION-AND-AVAILABILITY.md#Quota-accounting scope and reset gaps`, `#Pre-authentication work imbalance`, `#Unbounded buffering and cardinality`, `#Retry storm and fail-open amplification` |
| U05 | Prompt assembly: untrusted text marking (`L3`), roles, retrieved chunks and tool passages in the prompt | `AI-AND-LLM.md#Indirect injection through retrieved or ingested content`, `#Prompt role and provenance confusion` |
| U06 | Tools (`L4`): registry, enum arguments, the intent's tool set, memoization, the tool loop | `AI-AND-LLM.md#Tool-argument injection into a downstream sink`, `#Excessive agency and confused-deputy authority`, `#Tool-schema and dispatcher disagreement`, `#Unbounded delegated action loops` |
| U07 | Output controls (`L5`, `L6`): canary, link host check, `verify` and `repair` failure paths, claims and tool sources | `AI-AND-LLM.md#Sensitive context extraction`, `ATTACK-CLASSES.md#Business logic` |
| U08 | Conversation state and the answer cache: what one visitor's question can make another visitor see | `AI-AND-LLM.md#Cross-session or cross-tenant context bleed`, `DATA-ISOLATION-AND-LIFECYCLE.md#Search, cache, and index ACL drift` |
| U09 | The stream rendered by the site (`ask.js`, `i18n.js`, `hubs.js`, `career.js`, `published.js`) | `CLIENT-SIDE.md#DOM-based XSS`, `AI-AND-LLM.md#Insecure output rendering` |
| U10 | The rest of the client: Turnstile widget, browser storage, navigation, response headers (`_headers`), framing | `CLIENT-SIDE.md#Browser-storage disclosure and stale authorization`, `#Clickjacking`, `#Client-side navigation confusion` |
| U11 | The blog and corpus build: Markdown plugins (raw HTML off, token allowlist, link host check), JSON-LD, the build's clone of zorzo-api `main` | `ATTACK-CLASSES.md#Injection`, `SUPPLY-CHAIN-AND-RELEASE.md#Mutable and unbound build inputs` |
| U12 | Public dashboard pages (`/dash/`, `/dash/t/<id>`, evals, defenses, sources; `lang`, `window`): templates, hidden and removed traces, trace-id enumeration | `ATTACK-CLASSES.md#Injection`, `#Feature abuse and data leakage`, `DATA-ISOLATION-AND-LIFECYCLE.md#Analytics, logs, traces, and diagnostics as alternate readers` |
| U13 | The `/dash/*` edge cache: key, `Vary`, cookies, the public process's error handlers | `WEB-PROTOCOL-AND-AUTH.md#Web cache poisoning through unkeyed input`, `#Cache deception and private-response caching` |
| U14 | The admin process: Django auth, sessions, CSRF, cookie names, the "remove from public view" action, the middleware split | `WEB-PROTOCOL-AND-AUTH.md#Ordinary CSRF`, `#Session fixation and invalidation`, `#Cookie scope and transport`, `ATTACK-CLASSES.md#Access control` |
| U15 | The edge function's forwarding (F05-T03): host rule, header allowlist, Access token, streamed body cap, error mapping | `WEB-PROTOCOL-AND-AUTH.md#Request framing and desynchronization`, `#Host and forwarded-header trust`, `CLOUD-AND-DEPLOYMENT.md#Edge/runtime boundary mismatch` |
| U16 | The edge function's `/data/*` (F05-T04): path to the bucket binding, cache headers | `ATTACK-CLASSES.md#Resource and file handling`, `CLOUD-AND-DEPLOYMENT.md#Object and signed-URL policy confusion` |
| U17 | Corpus ingest and activation: who can write the corpus, the PII and secret scan, the eval gate, the DataPublisher's order | `AI-AND-LLM.md#Persistent memory poisoning`, `#Indirect injection through retrieved or ingested content` |
| U18 | Trace redaction, retention, trace removal, snapshots, the LangSmith export | `DATA-ISOLATION-AND-LIFECYCLE.md#Retention and queued-work overrun`, `#Soft-delete and tombstone bypass`, `#Stale authorization and derived copy use`, `ATTACK-CLASSES.md#Cryptography and secrets` |
| U19 | Secrets and configuration: settings, production refusals, the canary, logs, error bodies, debug flags | `ATTACK-CLASSES.md#Cryptography and secrets`, `#Obvious things`, `CLOUD-AND-DEPLOYMENT.md#Security-control precedence drift` |
| U20 | Cryptography: IP HMAC and daily salt, canary generation, Django's password hashing | `ATTACK-CLASSES.md#Cryptography and secrets` |
| U21 | Models and model files: the LiteLLM gateway config, provider URLs, the ONNX files' hash check at startup | `SUPPLY-CHAIN-AND-RELEASE.md#Dependency source and namespace confusion`, `#Mutable and unbound build inputs` |
| U22 | Containers and host: Dockerfile, production compose, systemd units, `provision.sh`, firewall, env file permissions | `CLOUD-AND-DEPLOYMENT.md#Host or control-plane capability exposure`, `#Unexpected service or management-plane reachability`, `#Secret exposure across workload boundaries` |
| U23 | Terraform: WAF and its rate rule, zone TLS settings, Access application and service token, Tunnel ingress, R2 buckets, tokens and lifecycle, the Pages project | `CLOUD-AND-DEPLOYMENT.md#Workload identity overreach`, `#Unexpected service or management-plane reachability`, `#Security-control precedence drift` |
| U24 | zorzo-api CI and delivery: `ci.yml`, `site-rebuild.yml`, `deploy.yml`, `corpus-ingest.yml`, the SSH scripts, the forced command, `deploy.sh` and its rollback, the GHCR images | `SUPPLY-CHAIN-AND-RELEASE.md#Untrusted code in a privileged workflow`, `#Workflow command and expression confusion`, `#Automation identity overreach`, `#Build-to-promotion substitution` |
| U25 | zorzo-site CI and the Pages build: `ci.yml`, pull request previews, the deploy hook | `SUPPLY-CHAIN-AND-RELEASE.md#Untrusted code in a privileged workflow`, `#Cache, artifact, and workspace trust mixing` |
| U26 | Backup and restore (F05-T04): the nightly dump to R2, the monthly restore test | `DATA-ISOLATION-AND-LIFECYCLE.md#Export and backup scope expansion`, `#Backup and replication boundary drift` |
| U27 | Evals and nightly jobs: the nightly eval on the VPS, judge prompts that read stored text, the probe | `AI-AND-LLM.md#Indirect injection through retrieved or ingested content`, `RESOURCE-EXHAUSTION-AND-AVAILABILITY.md#Quota-accounting scope and reset gaps` |
| U28 | The seams between tasks: what each part guarantees and what the next assumes (API, edge function, site, published data) | `ATTACK-CLASSES.md#Chained vulnerabilities and trust boundaries` |
| U29, U30 | Wildcard, one per repository | `ATTACK-CLASSES.md#Wildcard` |
| U31 | Obvious things, both repositories and their history | `ATTACK-CLASSES.md#Obvious things` |

Companion files selected: `AI-AND-LLM.md`, `WEB-PROTOCOL-AND-AUTH.md`, `CLIENT-SIDE.md`, `CLOUD-AND-DEPLOYMENT.md`,
`SUPPLY-CHAIN-AND-RELEASE.md`, `RESOURCE-EXHAUSTION-AND-AVAILABILITY.md`, `DATA-ISOLATION-AND-LIFECYCLE.md`.
Excluded, with the source fact recorded in each unit's `excluded_blocks`: `MEMORY-SAFETY-AND-BINARY.md` (no native
code of the project's own), `DESKTOP-MOBILE-AND-LOCAL-IPC.md` (no app or local IPC; the admin's SSH tunnel is covered
in U14 and U22), `PROTOCOLS-RPC-AND-MESSAGING.md` (no RPC, broker or queue; SSE is HTTP, in U09 and U15). Recon
confirms each exclusion from the code.

**ASVS 5.0.0, level 1** (the chapters with at least one level 1 requirement, checked against the standard's CSV at
`v5.0.0`; V16 and V17 have none). ASVS is the coverage list, not a compliance verdict: a level 1 requirement the code
doesn't meet, with no boundary result the skill's bar accepts, is a hardening note in the report naming the
requirement id, not a finding.

| Chapter | Level 1 sections | Groups | Expected mark |
| --- | --- | --- | --- |
| V1 Encoding and Sanitization | 1.2 Injection Prevention, 1.3 Sanitization, 1.5 Safe Deserialization | U02, U09, U11, U12, U17 | covered |
| V2 Validation and Business Logic | 2.1, 2.2 Input Validation, 2.3 Business Logic Security | U01, U02, U04, U06, U07 | covered |
| V3 Web Frontend Security | 3.2, 3.3 Cookie Setup, 3.4 Security Headers, 3.5 Origin Separation | U09, U10, U13, U14 | covered; headers Pages sets outside the repository are `needs_validation` |
| V4 API and Web Service | 4.1 Generic Web Service Security, 4.4 WebSocket | U01, U15; 4.4 not applicable if recon confirms no WebSocket | covered |
| V5 File Handling | 5.2 File Upload, 5.3 File Storage | U16, U17; 5.2 not applicable (no upload) | covered |
| V6 Authentication | 6.1–6.4 | U14 (the admin, the only human login), U15, U23, U24 (service credentials) | covered |
| V7 Session Management | 7.2, 7.4 | U14 | covered |
| V8 Authorization | 8.1–8.3 | U12, U14, U15 | covered |
| V9 Self-contained Tokens | 9.1, 9.2 | U01 (Turnstile, verified by `siteverify`), U23 (Access's token, checked by `cloudflared`) | covered |
| V10 OAuth and OIDC | 10.4 Authorization Server | none | not applicable, if recon confirms neither repository implements OAuth or OIDC |
| V11 Cryptography | 11.3, 11.4 | U20 | covered |
| V12 Secure Communication | 12.1, 12.2 | U21, U23 | covered; zone TLS settings outside Terraform are `needs_validation` |
| V13 Configuration | 13.4 Unintended Information Leakage | U19, U31 | covered |
| V14 Data Protection | 14.2, 14.3 Client-side Data Protection | U10, U18 | covered |
| V15 Secure Coding and Architecture | 15.1, 15.2, 15.3 | U21, U29–U31; 15.2's known-CVE checks out of scope (F05-T22) | covered, except 15.2's CVE part |

**OWASP LLM Top 10 (2025).**

| Item | Groups | Expected mark |
| --- | --- | --- |
| LLM01 Prompt Injection | U02, U05, U17, U27 | covered: the units look for a code-level boundary that injected text reaches (a tool, a sink, the canary, another visitor), since the skill doesn't count injection alone |
| LLM02 Sensitive Information Disclosure | U07, U08, U18 | covered |
| LLM03 Supply Chain | U21, U24, U25 | covered; known CVEs out of scope (F05-T22) |
| LLM04 Data and Model Poisoning | U08, U17 | covered for corpus and answer-cache poisoning; model training and fine-tuning not applicable (none) |
| LLM05 Improper Output Handling | U07, U09, U12 | covered |
| LLM06 Excessive Agency | U06 | covered |
| LLM07 System Prompt Leakage | U07, U19 | covered: what the prompt holds besides the public domain text (the canary, any secret) |
| LLM08 Vector and Embedding Weaknesses | U05, U17 (corpus-version scope of retrieval) | covered |
| LLM09 Misinformation | U07 | covered for the deterministic controls (`verify`, abstention, the publish checks of LLD 6.4) failing open; answer quality itself is the evals' job (F03) |
| LLM10 Unbounded Consumption | U04, U27 | covered |

**MITRE ATLAS, the agent's threat model** (IDs and names from ATLAS's published data; the parent confirms them
against the current release at the start of the run and records the release in `standards-coverage.md`).

| Technique | Threat in this system | Groups |
| --- | --- | --- |
| AML.T0051.000 LLM Prompt Injection: Direct | a visitor's question | U02, U05 |
| AML.T0051.001 LLM Prompt Injection: Indirect | corpus text, tool passages, stored text read by the judge | U05, U17, U27 |
| AML.T0054 LLM Jailbreak | bypass of `L2` that reaches a boundary | U05, U07 |
| AML.T0056 Extract LLM System Prompt | prompt extraction; the canary (`L5`) | U07 |
| AML.T0057 LLM Data Leakage | secrets or another visitor's text in an answer or a trace | U07, U08, U18 |
| AML.T0068 LLM Prompt Obfuscation | hidden characters, encodings past normalization | U02 |
| AML.T0070 RAG Poisoning; AML.T0066 Retrieval Content Crafting; AML.T0071 False RAG Entry Injection | corpus poisoning, through a pull request or a cached answer | U08, U17, U24 |
| AML.T0053 AI Agent Tool Invocation | tool abuse: a call outside the intent's tools or enums | U06 |
| AML.T0067 LLM Trusted Output Components Manipulation; AML.T0077 LLM Response Rendering | citations, tool sources and links the front trusts | U07, U09 |
| AML.T0034 Cost Harvesting; AML.T0029 Denial of AI Service; AML.T0046 Spamming AI System with Chaff Data | spend, quota and `defense_events` floods | U04, U13 |
| AML.T0010 AI Supply Chain Compromise | model files and gateway config | U21 |
| AML.T0020 Poison Training Data | none: no training or fine-tuning | not applicable |

**How a row gets its mark,** in `standards-coverage.md`: `covered` when every unit it cites is `covered` or
`candidate` with every candidate finally decided; `not applicable` when recon records the source fact that removes
the surface; `out of scope` when the scope above excludes it or when a cited unit ended `deferred` or `blocked`,
naming those units and their reason. "Expected mark" above is a forecast; the run's ledger decides.

### When it runs

The task says the audit reads F05-T02 to T05 "as they are when it runs" and should finish before the site opens to
the public. Today T03–T05's code isn't merged, and F05-T22 will change both lockfiles and add CI jobs.

- **Decided: A, after F05-T02, T03, T04, T05 and T22 are done, before the launch announcement** (owner, 2026-12-18).
  One run sees the whole system as it will go public, including the edge forwarding, Access, the Tunnel, R2, the
  deploy path and T22's workflows. Why: the task exists for the seams between tasks, and the most trusted seams are in
  T03–T05. The task's "Blocked by" is F05-T02, F05-T03, F05-T04, F05-T05 and F05-T22 (changed in this plan commit).
- **Decided: C is the fallback when T22 lags.** When F05-T02 to T05 are done and F05-T22 isn't, the run starts on that
  day's `main` without waiting for T22, with no further ask (the owner approved the fallback); the agent tells the
  owner it took it. Then: `task.md`'s "Blocked by" drops F05-T22 in this task's pull request; T22's workflows and
  lockfile changes, not being on the audited commits, are named in `audit-report.md`'s first section as not audited,
  covered by T22's own review; U24 and U25 audit the CI as it is on the audited commits.
- **Decided: "the site opens to the public" means the owner's launch announcement.** The site already answers on
  `zorzo.dev.br` once T02's delegation is done; the owner holds the announcement until AC2 is met and the
  `needs_validation` leads are closed. AC2's "date the site opened to the public" is the announcement's date.
- **Rejected: B, now on today's `main`, then a scoped second run** after T03–T05 and T22. Earlier feedback on the
  application code, but a second run (about 25–35 more agents) and the seams split across two runs, which is what the
  task exists to avoid.
- **Rejected: C as the plan of record.** The audit's supply-chain units would not see T22's workflows; it stays only
  as the fallback above.

### Execution safety

The skill runs target code only inside an OS-enforced sandbox with every control; a missing control means no
execution, and the check becomes `needs_validation` with that blocker. What this machine can enforce, checked
while planning:

| Control the skill requires | How, on this machine | Checked |
| --- | --- | --- |
| No external network; loopback only | `bwrap --unshare-all` (bubblewrap 0.11.1; Ubuntu's `bwrap-userns-restrict` AppArmor profile lets it make user namespaces) | A test command inside saw only `lo`. `unshare -rn` is refused by AppArmor (`kernel.apparmor_restrict_unprivileged_userns = 1`), so it is not used |
| Empty environment, allowlisted | `bwrap --clearenv` plus `--setenv` of `PATH`, `HOME` and `TMPDIR` (scratch), `LANG`, and the dummy values a check needs | A test command inside saw only `PATH` and `PWD` |
| Target and toolchain read-only | `--ro-bind` of the snapshot, `/usr`, the uv Python under `~/.local/share/uv/python`, node under `~/.nvm/versions/node/v24.15.0`, and the main checkouts' `.venv` and `node_modules` | By construction; the self-test below writes to each and expects a failure |
| Writes only in the agent's scratch, with a disk bound | `--size <bytes> --tmpfs /scratch` (bwrap supports `--size`); on exit the wrapper copies `/scratch` to `agents/<id>/scratch/`, as the calibration run did | `bwrap --help` lists `--size` |
| CPU, memory, processes, wall clock | `systemd-run --user --scope -p MemoryMax -p CPUQuota -p TasksMax -p RuntimeMaxSec` (the user slice has the `cpu`, `memory` and `pids` controllers), plus `prlimit --fsize --nofile --core=0` and `timeout` | A test scope with those properties ran |

- **Library before code.** bubblewrap and systemd's user scopes are used as installed. Rejected: Docker (its socket
  is a shared, root-equivalent daemon, which the skill forbids exposing; the project's own containers are on it),
  firejail and nsjail (not installed; the run installs nothing). The promotion of scratch files to `artifacts/`
  (descriptor walk, no-follow, regular single-link files, size bounds) has no library: it is a short parent-side
  Python script on `os` with `dir_fd`, modelled on the calibration run's self-tested `promote.py`.
- **The sandbox's self-test runs before wave 1,** and its output goes in the run metadata: no route out (a connect to
  a public address fails), the environment holds only the allowlist, a write outside `/scratch` fails, the memory
  and time limits kill a test process, and reading `infra/.env` or `infra/terraform/.env` at their main-checkout
  paths fails (they aren't mounted). A self-test failure means no target code runs in the whole audit, and every
  execution-based check is `needs_validation` with the failed control as blocker.
- **The audited source is what runs.** The venv's editable installs point at the main checkout's paths
  (`/home/acz/zorzo.dev.br/zorzo-api/...`), so inside the sandbox the snapshot is mounted read-only at those paths, and
  of the main checkouts only `.venv` and `node_modules` are mounted, read-only. They are used only when the snapshot's
  `uv.lock` and `package-lock.json` are byte-equal to the ones they were installed from; otherwise a check that needs
  them is `needs_validation`, since the run installs nothing. The self-test also imports `rag_core` and prints its
  path, which must lie in the snapshot.
- **What may run:** pure unit tests and minimal harnesses of zorzo-api (no database), the zorzo-site edge tests'
  local runtime (`wrangler pages dev` against a fake upstream, from a disposable source copy in scratch, since it
  writes beside the source), node harnesses of the client and build libraries, Terraform-free reading of the
  Terraform (no `terraform init`, which fetches providers).
- **What never runs:** anything that needs the local Postgres or Docker (shared services: such a check is
  `needs_validation`, or a source-only conclusion); the evals, the API, the ingest or anything else that calls a
  model or a paid service, even with keys absent (`rag_evals` and the probe are read, never run; the fakes in
  `tests/fakes/` may run inside the sandbox); browsers and Playwright (a DOM claim is settled from source or a node
  harness, else `needs_validation`); `terraform`, `wrangler deploy`, `gh`, `curl` to any host.
- **Secrets.** No agent and no parent step opens `infra/.env`, `infra/terraform/.env` or any other env file; the
  snapshot doesn't hold them. A real secret found in source or history is reported by path, line and kind, never by
  value; the parent tells the owner at once to rotate it, without waiting for the report.
- **One heavy run at a time.** The sandbox wrapper takes the project's verification lock
  (`flock` on `/tmp/zorzo-api-verify-$(id -u).lock`, the one `tools/verify.sh` takes) for each execution, so a local
  check never runs beside a full verification, a browser check or another check; the audit doesn't start while
  another session runs a heavy job on the machine.

### Output location and records

- **The run's directory** is `~/security-audit-skill/zorzo/run-1/` (the skill's default, outside both repositories):
  the parent's shared files, `tools/` (the sandbox wrapper, the promotion script, the ledger and prompt helpers),
  and `agents/<id>/scratch|artifacts`. The snapshot lives beside it, in `target-run-1/`.
- **Copied into this folder only after both validators pass on the final files** (Phase 6 done, `run_status:
  complete`), under the project's kebab-case names: `REPORT.md` → `audit-report.md`, `FINDINGS-DETAIL.md` →
  `findings-detail.md`, `NEEDS-VALIDATION.md` → `needs-validation.md`, `architecture.md` → `audit-architecture.md`,
  plus the parent-written `standards-coverage.md`, and the ledger (below).
- **Never copied:** `agents/` (scratch and promoted artifacts are target-controlled output; the ledger cites them by
  path, and they stay in the run's directory), `tools/`, `run-metadata.json` (local paths; its facts are in the
  report's first section), the hunter and verifier prompts, any file with an environment dump.
- **Before the copy is committed,** `gitleaks detect --no-git --source <this folder>` runs on the copied files (the
  same tool as CI's ingest gate, installed at `~/.local/bin/gitleaks`), and the parent reads every copied file for
  secrets the rule set misses (a value from a dummy fixture is fine; a real key is not). A hit stops the copy.
- **Decided: (a), `coverage-ledger.json` and `findings.json` are copied into this folder as they are** (owner,
  2026-12-18), a one-off exception, for this task's records only, to AGENTS.md's rule that a task folder's records
  are "Markdown or images"; AGENTS.md doesn't change. Why: the validators read JSON and can be rerun on the committed
  files, and the next audit can read this one as its prior run from the repository instead of a local directory
  that may be lost.
  - **Rejected: (b), only a Markdown rendering, `coverage-ledger.md`,** with the JSON kept in the run's directory.
    The committed record could not be validated again, and the prior-run input would depend on a local directory.

### What reaches the public repositories, and when

Both repositories are public. A confirmed finding committed before its fix is a published exploit; a
`needs_validation` lead is a map of what to try on the live site.

- **Decided: (a), records after the fixes** (owner, 2026-12-18). The run's files stay in the run's directory until
  every `critical`, `high` and `medium` confirmed finding is fixed in production or accepted, and every
  `needs_validation` lead has the owner's observed result. Then the task's pull request carries all the records; an
  accepted finding's entry in `findings-detail.md`, `findings.json` and `residual-risk.md` keeps the root cause and
  the reason but not the payload or the reproduction steps. Fix tasks are registered with a `task.md` that names the
  invariant to enforce and its regression case, not the attack. `low` and `informational` findings wait for the same
  pull request, since their fix is cheap to wait for. Why: once fixed, the detail is a record worth keeping public
  (and material for the blog); before, it only helps an attacker.
  - **Rejected: (b), publish everything at the end of the run.** A window where a working exploit is public before
    its fix.
  - **Rejected: (c), detail never in the repository** (`findings-detail.md` and `needs-validation.md` local for
    good). Loses a fixed finding's record, which is worth keeping public.

### How each confirmed finding is handled

- **The parent proposes, the owner decides,** per fingerprint: fix or accept. A `critical` or `high` finding is
  proposed as a fix, always.
- **A fix** is a new task in this feature, the next free number (F05-T25 onward), with "Blocked by: none" (or the open
  task whose code holds the finding, when there is one), its AC1 being the regression test the finding's remediation names, at the
  highest test point that proves the invariant (an HTTP test of the route over unit tests of its parts). Related
  findings with one root cause share one task. Each fix task follows the normal flow (plan, review loop,
  `security-review` since a fix touches a security sink) and its own merge tier.
- **An acceptance** is a row in this folder's `residual-risk.md` (risk, why it is accepted, what would show it), with
  the fingerprint, the severity and the owner's verdict and date.
- **`finding-dispositions.md`** (this folder) lists every confirmed fingerprint with its title, severity, and either
  the fix task, its pull request, the regression test and the production date, or the link to its residual-risk row.
  It also lists the run's `needs_validation` leads with their outcome (below) and the launch date.
- **`needs_validation` leads** are not confirmed findings, but each names a deployed fact the owner can observe. The
  parent turns them into `needs-validation-checks.md`, a checklist of owner-observed checks (what to look at in the
  Cloudflare dashboard, GitHub settings or the VPS, never audit traffic against the live site). A check that
  confirms the lead makes it a finding, handled as above; one that refutes it closes the lead with the observation;
  one the owner leaves open goes to `residual-risk.md`. These are done before the launch, like AC2.
- **Hardening notes** (including unmet ASVS level 1 requirements with no boundary result) stay in `audit-report.md`.
  They become tasks only if the owner asks.
- **This task's status:** it stays "in progress" until the last fix is in production; the pull request that delivers
  the last disposition marks AC1, AC2 and the status "done".

### Edge cases

- **The run ends incomplete** (a strict budget exhausted, a critic not funded): the skill's incomplete rule applies
  (no unvalidated candidate in `findings.json`, gaps named). AC1 is not met; the parent stops and asks the owner for
  a top-up run with this run's ledger as prior input, or for the owner's acceptance of the named gaps.
- **Reconnaissance finds a surface no group lists:** it becomes a ledger unit like any other; the groups are a floor.
- **A finding sits in a dependency:** the fix task follows F05-T22's process (a bump, or an ignore entry with its
  reason and review date).
- **A finding sits in a Cloudflare or GitHub setting outside the repositories:** `needs_validation`, then the owner's
  check; if confirmed, the fix moves the setting into Terraform or the workflow where it can be.
- **A finding needs a contract or LLD change:** its fix task's plan owns it, not this task.
- **The snapshot's lockfiles differ from the installed environments:** execution-based checks needing them are
  `needs_validation` (above); the run doesn't reinstall.
- **The parent's session ends mid-run:** shared files and the ledger are on disk; the next session resumes from the
  last validated ledger, never mid-phase without rereading it (the skill's terminal-state rule).

### The implementer's decisions

- The exact unit split within each group, the hunter grouping and the agent ids.
- The sandbox's numeric limits within "low" (the calibration run used 60 s CPU, 2 GiB, 256 processes, 50 MiB per
  file, a 64 MiB scratch, 120 s wall clock; node and workerd may need more memory, set in the self-test).
- The wording of `standards-coverage.md`'s reasons, `finding-dispositions.md` and `needs-validation-checks.md`.

### Order of the work, and the pull requests

1. When decision "When it runs" allows: the snapshot, the run's directory, `run-metadata.json`, the sandbox and
   promotion tools and their self-test.
2. The six phases, as the skill orders them, within the approved budget.
3. `standards-coverage.md`, the validators and the cross-check (AC1), still in the run's directory.
4. The owner's verdict per finding; the fix tasks registered (a docs pull request per batch, low tier once the owner
   has decided) and implemented, each in its own pull request; the owner's checks of the `needs_validation` leads.
5. Under the disclosure decision, the copy, the secret scan and this task's pull request in zorzo-api (records only,
   low tier): the records, `finding-dispositions.md`, `residual-risk.md` and `needs-validation-checks.md` when they
   have rows, the Status flip and the checkboxes.
6. The snapshot worktrees removed (`git worktree remove`); the run's directory kept as the local record.

## Files and interfaces

In this folder:

- `plan.md`: this plan.
- `audit-report.md`, `findings-detail.md`, `needs-validation.md`, `audit-architecture.md`: copies of the run's
  reports.
- `coverage-ledger.json` and `findings.json`: the ledger and the records, as JSON (decision "Output location and
  records").
- `standards-coverage.md`: the ASVS, LLM Top 10 and ATLAS map (AC1).
- `finding-dispositions.md`: one entry per confirmed fingerprint and per `needs_validation` lead (AC2).
- `residual-risk.md`: accepted findings and leads, when there are any.
- `needs-validation-checks.md`: the owner's checklist and results, when there are leads.

Elsewhere in zorzo-api: one new task folder per fix (`tasks/<NN>-<title>/task.md`, F05-T25 onward), registered in
step 4. Outside the repositories: `~/security-audit-skill/zorzo/run-1/` and `~/security-audit-skill/zorzo/target-run-1/`.

## Existing tests that change

None.

## Data change

None.

## Documents updated

None. The audit changes no rule; a fix that does changes its documents in its own task.
