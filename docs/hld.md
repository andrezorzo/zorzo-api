# HLD — zorzo.dev.br

2026-12-26 · André de Castro Zorzo · Status: draft · LLD: [lld.md](lld.md) · Brief: [product-brief.md](product-brief.md)

## 1. Context and goals

zorzo.dev.br is the professional site of André de Castro Zorzo. It has three parts: a static front
(animated brain and a query box), an API where an AI agent answers questions from a curated corpus with
citations, and public dashboards that show traces, evals, blocked attacks and cost. It serves recruiters,
engineering managers and the engineers who run technical evaluations at US and European companies, plus
freelance clients. Because the source code is public, the system is also a reference implementation: a
way to learn the full path (RAG, agent, evals, guardrails, observability, cost control) and a base that
can be adapted to other domains, such as a law firm searching its case files or an engineering firm
searching its projects, by swapping the corpus, prompts, tools and evals rather than the core. Phase:
MVP, launching on 2026-12-04.

Features that weigh most on the design:

- **Streamed answers with live steps:** a long-lived stream through the CDN, with each pipeline step sent
  as it happens.
- **Agent over external models:** retrieval, guard, verification, and a fallback chain across free and
  paid providers that have quotas and outages.
- **Versioned corpus:** a new corpus version is activated all at once, and the front's brain data follows
  it without a front deploy.
- **Public traces and dashboards:** fed from LangSmith and from Postgres.
- **Cost and abuse controls:** cost counted per request, a daily cap, and degraded mode when the cap or the
  providers fail.
- **Conversation context within a visit:** state kept per anonymous session, with a TTL.

**Architecture goals**

1. The site keeps answering when a model provider fails or runs out of quota: it degrades, it never goes
   blank.
2. No path can spend beyond the budget; when money runs out, the site degrades instead of spending.
3. No change to models, prompts or corpus reaches production without a measured comparison against the
   current version.
4. Domain-specific parts (corpus, prompts, intents, tools, evals, public layer) can be swapped without
   touching the core.
5. Anyone can run the whole system locally, without the owner's accounts.
6. Security never depends on the code being secret.

**Non-goals**

1. **A multi-tenant platform or framework:** no plugins, no configuration UI. Adapting to another domain
   means forking and swapping parts.
2. **High availability with redundancy:** one VPS, no failover or second region. A machine failure means
   downtime until it is restored.
3. **Microservices or a container orchestrator:** two Python apps in docker compose, no Kubernetes.
4. **Local answer models in production on this server:** answers in production come from external
   providers, because the server has no GPU. Any OpenAI-compatible endpoint (Ollama, vLLM, llama.cpp) can
   replace them by configuration, which is how the local profile runs without accounts.
5. **Tools with side effects:** every tool is read-only.
6. **Visitor accounts or authentication:** visitors are anonymous; only the owner has privileged access,
   and never through the public edge.
7. **Zero-downtime deploys:** a deploy may cause a short restart, with automatic rollback if it fails.

### Stakeholders

| Role | What they need from the architecture | Where they find it |
| --- | --- | --- |
| André (owner, maintainer) | The reasons behind each decision, to explain them in interviews | The ADRs, this HLD |
| AI coding agents (skills workflow) | Boundaries between parts, contracts, what not to change | This HLD, the LLD, `AGENTS.md` |
| Engineers evaluating André | A fast picture of the system and proof that it works | Sections 1 and 5 of this HLD, public dashboards and traces |
| Developers and teams adapting it | Which parts are core and which are domain, and how to run it locally | Section 5 (core and domain), section 9, README |

## 2. Constraints

| Type | Constraint | Origin |
| --- | --- | --- |
| Technology | LangChain/LangGraph (agent), LangSmith (tracing), FastAPI (API), Django (dashboard) | Product brief: the site exists to show these tools in production |
| Budget | Recurring cost under US$10/month; a one-time US$10 model credit; no other spending | Product brief |
| Deadline | One MVP launch on 2026-12-04, only after everything works locally | Product brief |
| Team | André alone; code produced through the AI skills workflow, and he must be able to explain each part | Product brief |
| Openness | All code public on GitHub, written in English | Product brief |
| Provider terms | No extra accounts to multiply free quotas; capacity comes from other providers' own free tiers or from paid usage; a free tier serves visitors only where the provider's terms allow production use (ADR 0017) | André's rule (decisions log, 2026-11-19); owner's decision, 2026-12-02 |
| Legal | LGPD and GDPR apply to any visitor data (owner in Brazil, visitors in the US and Europe) | Spec, "What is stored" |

## 3. Quality requirements

| Priority | Attribute | Criterion |
| --- | --- | --- |
| 1 | Groundedness | Faithfulness ≥ 0.90 on the public eval set; every answer cites its sources; questions outside the corpus get "not in my sources" (abstention rate ≥ 0.90 on the unanswerable set, PRD F01) |
| 2 | Cost control | Recurring cost < US$10/month; daily model spend never exceeds the daily cap (when the cap is reached, the next request is already served in degraded mode) |
| 3 | Security | Zero canary or system-prompt leaks on the adversarial eval set; scripted traffic can't push spend past the cap |
| 4 | Resilience | With the main provider failing (429, timeout), the visitor still gets an answer from another provider, or search results with a notice |
| 5 | Performance | First words of an answer within 3 s at p95 for US visitors; no request runs longer than 20 s |
| 6 | Availability | Always on, no cold start; monthly uptime ≥ 99%, measured by UptimeRobot (owner's decision, 2026-12-08) |
| 7 | Adaptability | A new domain runs by changing corpus, prompts, intents, tools and evals, with no change to core modules; a fresh clone runs locally without any account |

Sizing hypotheses, without real data: up to about 200 questions/day (free quota), up to 20 concurrent
sessions (load test), a few thousand chunks. The design is revisited if production misses the quota or
the latency targets.

## 4. System context

**System context**

```mermaid
flowchart LR
    visitor([Visitor<br/>recruiter, engineer, client])
    owner([André<br/>owner])
    site[zorzo.dev.br]
    turnstile[Cloudflare Turnstile]
    providers[Model providers<br/>Groq, Google AI Studio, OpenRouter]
    langsmith[LangSmith]
    github[GitHub<br/>repos, Actions, GHCR, API]
    uptime[UptimeRobot]
    telegram[Telegram Bot API]
    email[Email]

    visitor -- "questions, page and dashboard views (HTTPS)" --> site
    site -- "streamed answers, traces, dashboards (HTTPS)" --> visitor
    visitor -- "bot challenge, gets a token" --> turnstile
    owner -- "code and corpus changes (git push)" --> github
    owner -- "admin and corpus review (SSH tunnel)" --> site
    github -- "deploys and ingest runs (Actions over SSH)" --> site
    site -- "token check (HTTPS API)" --> turnstile
    site -- "prompts, rerank requests (HTTPS, OpenAI-compatible)" --> providers
    site -- "traces (HTTPS SDK); stats pull every 15 min (REST)" --> langsmith
    site -- "allowlisted repo READMEs and docs at ingest (REST)" --> github
    uptime -- "health checks (HTTPS)" --> site
    site -- "uptime figure pull (REST)" --> uptime
    site -- "alerts: budget exhausted, providers down, nightly eval regression (HTTPS)" --> telegram
    uptime -- "alert: site down (email)" --> email
```

Rounded boxes are people; rectangles are systems; zorzo.dev.br is the system described here.

| External system | What for | How | Who initiates |
| --- | --- | --- | --- |
| Model providers | Answers, routing, verification, rerank | HTTPS, OpenAI-compatible | zorzo.dev.br |
| LangSmith | Traces in; project stats out | HTTPS SDK + REST pull | zorzo.dev.br |
| Cloudflare Turnstile | Bot check | Browser widget + server-side verify | Visitor (widget), zorzo.dev.br (verify) |
| GitHub | Code, CI/CD, image registry, ingest trigger, repo content | Actions over SSH, REST API | GitHub (deploy, ingest), zorzo.dev.br (repo fetch) |
| UptimeRobot | External availability check; uptime figure for `/status` | HTTPS probe; REST pull | UptimeRobot (probe), zorzo.dev.br (pull) |
| Telegram Bot API | Alerts to the owner from the API and the nightly eval job | HTTPS | zorzo.dev.br |
| Email | Site-down alert to the owner, straight from UptimeRobot (its free plan has no Telegram), so it arrives even when the VPS is down | SMTP (UptimeRobot) | UptimeRobot |

Cloudflare (Pages, WAF, R2, Tunnel, DNS) and the VPS are where the system runs, not external systems: see
sections 5 and 9.

## 5. Architecture

A static front built by Astro and served from a CDN, and one always-on VPS that runs the backend in docker
compose: FastAPI for the streaming API and the agent, Django for the public dashboards, both on one
Postgres. The browser sees a single origin, the site's Pages domain, whose edge function reaches the
backend only through a Cloudflare Tunnel, so the VPS listens on no web port (ADR 0018, 0019); the backend is a generic RAG and agent core whose domain parts
(corpus, prompts, intents, tools, evals) are content and configuration.

**Containers**

```mermaid
flowchart TB
    browser([Browser])
    providers[Model providers]
    turnstile[Cloudflare Turnstile]
    langsmith[LangSmith]

    subgraph cf[Cloudflare]
        edge[Edge<br/>Pages + WAF: static site]
        fn[Edge function<br/>Pages Function]
        bucket[(Data bucket<br/>R2: /data)]
        backups[(Backup bucket<br/>R2: nightly dumps)]
    end

    subgraph vps[VPS · docker compose]
        tunnel[Tunnel connector<br/>cloudflared]
        api[API<br/>FastAPI + LangGraph]
        dash[Dashboard<br/>Django]
        db[(Database<br/>Postgres 17 + pgvector)]
        ollama[Local models<br/>Ollama]
        ingest[Ingest job<br/>Python, one-shot]
        evaljob[Eval job<br/>Python, one-shot]
        backupjob[Backup job<br/>Python, one-shot]
    end

    browser -- "pages, questions, dashboards (HTTPS)" --> edge
    edge -- "/api/*, /dash/*, /data/* (Function invocation)" --> fn
    fn -- "/data/* (R2 binding)" --> bucket
    fn -- "/api/*, /dash/* (HTTPS + Access service token, over the Tunnel the VPS dials out)" --> tunnel
    tunnel -- "/api/* (HTTP, SSE unbuffered)" --> api
    tunnel -- "/dash/* (HTTP)" --> dash
    api -- "search, limits, budget, traces, checkpoints (SQL)" --> db
    api -- "query embeddings (HTTP)" --> ollama
    api -- "prompts, rerank (HTTPS)" --> providers
    api -- "token check (HTTPS)" --> turnstile
    api -- "traces (HTTPS)" --> langsmith
    dash -- "page reads, migrations (SQL)" --> db
    dash -- "stats pull every 15 min (REST)" --> langsmith
    ingest -- "document embeddings (HTTP)" --> ollama
    ingest -- "chunks, vectors, new corpus version (SQL)" --> db
    ingest -- "brain and corpus data, manifest (S3-compatible API, token scoped to the bucket)" --> bucket
    evaljob -- "question embeddings (HTTP)" --> ollama
    evaljob -- "prompts, eval judge (HTTPS)" --> providers
    evaljob -- "eval runs and results, the nightly alert state (SQL)" --> db
    backupjob -- "nightly dump, monthly restore into a scratch database, its log rows and alert states (SQL)" --> db
    backupjob -- "dumps (S3-compatible API, token scoped to the bucket)" --> backups
```

Rectangles are containers that run; cylinders store data; external systems sit outside the subgraphs.

| Container | Responsibility | Technology |
| --- | --- | --- |
| Edge | Serves the static site (HTML, JS, the Three.js brain), built by Astro from `zorzo-site` with one URL per language (ADR 0021); filters abuse; sends `/api/*`, `/dash/*`, `/data/*` to the edge function | Cloudflare Pages + WAF |
| Edge function | Forwards `/api/*`, `/dash/*` to the Tunnel with the visitor's address and the Access token, passing streams through unbuffered; serves `/data/*` from the data bucket | Pages Function |
| Data bucket | `/data/` (brain and corpus data, manifest) | R2, private, read through the edge function |
| Backup bucket | The nightly Postgres dumps, deleted after the retention period by the bucket's lifecycle | R2, private |
| Tunnel connector | Holds the outbound tunnel and routes by path to API or dashboard, never buffering streams; nothing on the VPS listens on the web | cloudflared |
| API | Gate, guard, agent, retrieval, rerank, verification, SSE | FastAPI + LangGraph |
| Dashboard | Public pages, the owner's admin (SSH tunnel only), schema migrations, scheduled pull of LangSmith and UptimeRobot figures | Django |
| Database | Chunks, vectors, full-text, limits, budget, traces, conversation state; nightly dump to a separate R2 bucket | Postgres 17 + pgvector |
| Local models | Embeddings; in the local profile, also answers | Ollama |
| Ingest job | Corpus → database; brain data → R2 | Python, one-shot |
| Backup job | Dumps the database to the backup bucket every night, and once a month restores the latest dump into a scratch database and checks it, alerting the owner when either fails (details in the LLD, section "7. Background processes") | Python, one-shot |
| Eval job | Eval set → metrics and verdict in the database: before a corpus version goes live, a run sized to the change (the cases a few changed documents or eval cases can move, or the whole set when the models, prompts or eval judge changed); on the live version, a fixed subset every night and the whole set once a week, which alert the owner on a regression (details in the LLD, section "6.12 Eval run") | Python, one-shot |

The local reranker (ONNX) runs inside the API as a module, not as a container.

**API style.** The public API is small and versioned in the path (`/api/v1/…`). Its main call takes a
question and returns an SSE stream of pipeline events; a health endpoint serves the front, the deploy
smoke test and the uptime monitor. It is anonymous: requests carry a Turnstile token and an anonymous session id, never user
credentials. Its only consumer is the static front, which tests against a JSON Schema contract published
by the backend; a breaking change means `/v2`. The route-by-route contract is in the LLD.

**Core and domain.** The split that makes the system adaptable (goal 4, ADR 0011).

| Core module (generic) | Responsibility |
| --- | --- |
| Gate | Bot token, rate limit, budget check |
| Guard | Injection and abuse classification |
| Agent graph | route → retrieve → tools (for the intents that declare them) → assess → answer → verify → emit, with bounded retries and abstention (ADR 0006) |
| Retrieval | Hybrid search, fusion, rerank chain |
| Verification | Claim-level grounding check, output guard |
| Model gateway | Provider chain with fallback, cost accounting per call |
| Telemetry | SSE events, traces, public redacted trace |
| Ingest pipeline | Scan, extract, chunk, embed, version, activate |
| Eval harness | Datasets in, metrics and gate out |

| Domain part (content and configuration) | What it holds |
| --- | --- |
| Corpus | Documents and their authority and metadata rules |
| Persona and prompts | Answer contract, voice (third person) |
| Intents | What `route` classifies (`career_fact`, `about_system`…) |
| Tools | Read-only tools specific to the domain |
| Eval datasets and metrics | Golden, unanswerable, adversarial…; the optional metrics the domain's runs measure, and which ones gate (LLD "6.12 Eval run") |
| Public layer | Dashboards and public traces, which can be switched off for a private deployment |

Phase 2's career graph enters as a new answer path that `route` can pick, fed by domain data (certified
facts), without changing the existing steps.

## 6. Main flows

### 6.1 Ask a question

The visitor types a question. The browser gets a Turnstile token and sends the question, the token and
an anonymous session id to `/api/v1/ask`, through the edge (WAF rate limit), the edge function and the
Tunnel. The API first runs
the gate (token, rate limit, budget; it fails closed), whose refusals are plain HTTP errors. Then it opens
an SSE stream and runs the agent graph: guard (injection and abuse), route (intent, and a follow-up
rewritten into a standalone question using the session's checkpoint), a semantic cache lookup that serves
a near-duplicate question already answered and verified (ADR 0014), retrieve (query embedding from Ollama, hybrid search in Postgres, rerank), assess, answer
(streamed from the model gateway), verify (grounding; repair once, or abstain), emit. Each step sends an
SSE event, and the front lights the matching brain points; a heartbeat keeps quiet steps alive. State
that changes: rate-limit and cost counters, the session checkpoint and the public redacted trace
(Postgres); the full trace goes to LangSmith asynchronously.

Main failure: a request blocked at the WAF or the gate gets an HTTP error (403, 429), and one blocked by
the guard gets a `blocked` event; either way a defense event is counted before any model call, so it costs
nothing.

**Ask a question**

```mermaid
sequenceDiagram
    actor V as Visitor
    participant B as Browser
    participant T as Turnstile
    participant A as API (via Edge and Tunnel)
    participant D as Database
    participant P as Model provider
    participant O as Local models
    participant R as Rerank (provider or local)
    participant L as LangSmith

    V->>B: question
    B->>T: challenge
    T-->>B: token
    B->>A: POST question, token, session id (HTTPS)
    A->>T: verify token
    A->>D: rate limit, budget, load checkpoint (SQL)
    A->>P: route: intent, standalone question
    A->>O: query embedding
    A->>D: hybrid search (SQL)
    A->>R: reorder candidates
    A->>P: answer (streamed)
    A->>P: verify claims
    A-->>B: SSE step events, tokens, final answer with citations
    A->>D: cost, checkpoint, public trace (SQL)
    A-)L: full trace (async)
```

Solid arrows are calls; dashed arrows are responses and the stream; the open arrow is asynchronous.

### 6.2 Degradation

The model gateway calls each stage's chain in order: free entries of the providers whose terms allow
production use, in the order measured per stage, then OpenRouter paid within the daily budget (ADR 0017). A
provider that fails or answers 429 is skipped, and a circuit breaker keeps it out for a while, so the next
requests don't wait on it. The rerank
step calls a paid reranker on OpenRouter within the same daily budget, then falls back to the local model, and
then to no rerank (ADR 0022). When no answer
model is available, or the daily budget is used up, the API switches to search-only mode: it streams the
matching sources with a notice instead of an answer. Every fallback emits an event, shows up on `/status`
(active chain, breaker state, budget used) and is recorded in the trace.

Main failure: the backend is unreachable, because the API or the database is down or a deploy is
restarting them. The edge still serves the static site. The front checks a health endpoint, shows that
the backend is offline instead of failing silently, and retries until it is back.

### 6.3 Corpus ingestion and activation

The corpus is part of the image, so a merged change to `corpus/` is delivered with its commit (flow 6.4): once
that deploy's smoke test passes, the same GitHub Actions run sees that the corpus changed since the commit
deployed before and runs the ingest job on the VPS over SSH, with the image just deployed, so documents are
embedded by the same Ollama model that embeds queries (ADR 0008). The job rejects documents
not reviewed by the owner and those where the scan finds secrets or personal data. It then extracts,
chunks, embeds and upserts by content hash into a new, inactive corpus version, and runs the evals
against it, sized to the change: a few changed documents are measured by the cases they can move, so a small
edit goes live in minutes rather than hours, a retrieval check over every case with expected sources blocks it if
another document's passages are pushed out, and a weekly run measures the whole set on the live version (LLD,
section "6.12 Eval run", "Short run"). If they pass, one transaction makes it the active version (ADR 0001). The job then rebuilds
the brain and corpus data from that version, writes it to R2 under a hashed path and updates the
manifest, so the front lights the same chunks the API serves, without a front deploy (ADR 0010).

Main failure: the scan or the evals fail. The new version stays inactive, the current one keeps serving,
and the Action fails with the report. A run that failed for a passing reason (a provider down during the
evals) is started again by hand from GitHub; the steps are in the LLD, section "7. Background processes".

### 6.4 Change delivery with the eval gate

A pull request on `zorzo-api` runs lint, type checks and the tests, against fakes, so it spends nothing. A pull
request on either repository also runs the dependency audit of its lockfiles against the public advisory
databases, which runs every day on `main` too, so a new advisory reaches the owner as a failed run's email with no
pull request open (LLD, section "7. Background processes"). Every image the builds and the stacks take from a
registry is pinned by digest, and Dependabot proposes their updates as pull requests after a cooldown (LLD,
section "1. Code structure", "Image pins"). The
eval gate runs where a version goes live, at corpus activation (flow 6.3), and every night on the live system
(F03); a change to prompts, model configuration or retrieval gets a full eval run by the owner before it
merges, since an eval run per pull request would spend the model credit on every push. When the CI of a
commit on main passes, GitHub Actions builds the images, tagged with the commit, pushes them to GHCR as
public packages, and reaches the VPS over SSH with a key that can only start a deploy or an ingest of a
commit on main; the VPS pulls the images, so it holds no registry credential. Django migrations run before
the new containers start, and they stay backward compatible with the previous image (add first, remove in a
later deploy). A smoke test decides: the health check through the edge, then one golden question asked
through the eval command on the new image, which must be answered with valid citations from its expected
sources; it writes nothing public and spends on a paid model only when every free entry fails. On failure
the previous image is restored automatically. The steps and values are in the LLD, section "7. Background
processes". The front
(`zorzo-site`) deploys on its own: Pages builds it on every push to its `main`, with a preview per pull
request, and a merged corpus change calls the Pages deploy hook from a `zorzo-api` workflow, so reviewed
posts and FAQ text reach the site without a site commit (ADR 0021).

Main failure: the smoke test fails after a migration. Because migrations are backward compatible, the
previous image runs against the new schema.

### 6.5 Dashboard data

The Django pages are server-rendered from Postgres: public traces, defense events, eval runs, budget,
sources and status. A scheduled Django command pulls aggregates from LangSmith every 15 min (project
stats, never raw traces) and the uptime figure from the UptimeRobot API, and
stores them as snapshots, so the pages never call an external service while a visitor waits and LangSmith
stays within its free plan. The status (degraded mode and breaker state) is what the API itself holds: the
API keeps one row with its current state up to date, with the time it was taken, and the pages show a row
too old as unknown, since the dashboard never calls the API (ADR 0015) and the breaker lives in the API's
memory (details in the LLD, section "6.6 Circuit breaker"). The pages are cached briefly at the edge.

Main failure: a pull fails. The pages show the last snapshot with its timestamp, and the failure is
logged.

## 7. Data

Main entities and where they live:

- **Corpus** (Postgres): documents → chunks, each with text, vector and full-text index, grouped by corpus
  version. Exactly one version is active; switching is one transaction (ADR 0001), and a rejected
  candidate never serves.
- **Brain and corpus data** (R2): derived from the active version, under hashed paths plus a manifest. It
  can always be rebuilt, so it is never backed up.
- **Conversation state** (Postgres, LangGraph checkpointer schema): per anonymous session, deleted after
  30 min idle.
- **Limits and budget** (Postgres): rate-limit buckets keyed by a salted hash of the IP, never the raw IP
  (salts rotate daily); daily cost and request counters, and the moment degraded mode started.
- **Public traces, defense events, questions log** (Postgres): all redacted or scrubbed of personal data,
  and all with an expiry (public traces at most 30 days; values in the LLD).
- **Answer cache** (Postgres, pgvector): verified answers keyed by the embedding of the scrubbed question,
  valid only for the same corpus and model configuration versions, with an expiry (ADR 0014).
- **Eval runs and external snapshots** (Postgres): aggregates from LangSmith and UptimeRobot, kept for the
  trend charts.
- **API status** (Postgres): one row with the API's current degraded mode and breaker state, rewritten in
  place by the API while it runs; a row past its freshness limit shows as unknown.
- **Full traces** (LangSmith): masked, under the provider's 14-day retention.

Rules that shape the design: no visitor personal data is stored anywhere (LGPD/GDPR), within what
scrubbing can find (section "Security and privacy"); every model call's
cost is counted before the next one is allowed (budget cap); Django owns the schema, the API has no
migrations, and the checkpointer keeps its own schema; the nightly backup covers Postgres only, because
the corpus and the brain data can be rebuilt from git.

## 8. Cross-cutting concepts

### Security and privacy

- **Edge:** the WAF limits rates per IP and applies the free managed rule set. The VPS opens no web port:
  the backend is reached only through the Tunnel it dials out, and the Tunnel's hostname accepts only the
  edge function's Access service token, so nothing reaches the API around the edge. The VPS firewall opens
  only key-only SSH.
- **Abuse and cost:** each question needs a Turnstile token; the app adds rate limits per hashed IP and per
  session, plus the daily budget cap. The gate fails closed.
- **Prompt injection:** layered defenses: input normalization, a classifier, retrieved text always treated
  as data, read-only tools, the model never writes SQL, and an output guard with a canary. None of them
  depends on the code being secret (goal 6). Details in the LLD.
- **Privacy:** no visitor personal data stored; questions scrubbed and public traces redacted of contact
  identifiers (emails, phone numbers), document and card numbers, and secrets. A name the visitor writes
  in a question is not detected (that would take a language model of its own and would also strike the
  names the site is about): such a question is hidden from public pages and deleted with its retention
  (details in the LLD, section "Security"). The corpus holds only owner-reviewed documents, and ingest
  scans for secrets and personal data.
- **Privileged access:** the Django admin and the owner's tools are reachable only through an SSH tunnel,
  never through the edge.
- **Least privilege:** the R2 buckets are private; the data bucket is read only by the edge function. The
  VPS writes with tokens limited to the data bucket and, for the nightly dump, the backup bucket. The Pages
  deploy hook can start a build and nothing else.

### Observability

- **Traces:** every request runs under one trace id. LangSmith gets the full trace (each step, model,
  tokens, cost, latency), with pipeline events as tags and its contact identifiers, document and card numbers
  and secrets masked (not names). Postgres keeps the public redacted copy.
- **Logs:** edge and infrastructure events (fallbacks, breaker trips, rate limits, deploys, ingest runs) go
  to Postgres as structured events from a closed catalog, each carrying the trace id. A metric leads to a
  trace, and the trace leads to its logs.
- **Metrics:** `/status` shows p50/p95 latency, cost per answer, budget used, computed from traces and
  counters, and the active model chain and breaker state, from the models configuration and the API status
  row (section "6.5 Dashboard data"). Quality metrics come from eval runs.
- **Alerts:** the daily budget reaching its paid cutoff (and then running out) and all answer providers down go to André on Telegram through a bot,
  from the API, and a nightly eval run that misses a gated target goes the same way from the eval job; site down goes by email straight from UptimeRobot, never through the API, so it arrives
  even when the VPS is down. Each alert fires once per incident, not
  on every request. Failed ingest or deploy runs are already reported by GitHub.

### Errors, retries and idempotency

- **Model calls:** a short timeout per stage. One retry only for transient errors, then the next provider
  in the chain (flow 6.2); a circuit breaker stops calling a failing provider for a while. A provider's
  "context too long" error is a bug alert, never a retry.
- **Agent loop:** bounded by design: at most one query rewrite, one repair, a few tool calls and a
  wall-clock limit per request (ADR 0006). A step that times out ends in abstention with sources, not an
  error page.
- **Streams:** if the stream drops, the visitor asks again; answers are not resumed. Asking again is safe
  because questions have no side effects, but each one counts against rate limit and budget.
- **Ingest:** upserts by content hash, so re-running the same corpus changes nothing. Activation is one
  transaction, so a crash leaves the previous version active.
- **Deploys:** the image tag makes a deploy repeatable; rollback is redeploying the previous tag.

### Configuration and secrets

- **Configuration is code:** the model chain, rerank chain, prompts, intents, tools and limits live in
  versioned files in the repo. Each answer records the corpus version and the model configuration
  version, so a change is reviewable, eval-gated (goal 3) and traceable to the answers it affected.
- **Secrets live only in the environment:** in production, an env file on the VPS readable only by its
  owner, loaded by docker compose. In CI, GitHub Actions secrets (the SSH deploy key with the VPS's host
  key and address, in an environment only `main` can use; the Pages deploy hook URL); images are pushed with
  the workflow's own token. Secrets are never in the repo, the images, the traces or the logs.
- **Local profile:** an example env file needs no keys. It points the model gateway at Ollama, and the gate
  skips Turnstile with a test key (goal 5). Adding provider keys turns on the real chain.

### Internationalization

- **The answer follows the question's language:** English or Portuguese, detected at `route`. A question in
  one language can use sources written in the other, so the embedding model must be multilingual (choice
  between candidates in the LLD, decided by recall).
- **Corpus:** every document exists in both languages, as two files with a language tag each (the résumé
  too: its Portuguese version is translated from the English PDF). A question can still be answered from
  a source in the other language.
- **Evals:** every gated metric is reported separately for PT and EN, since multilingual quality is the main
  unknown of the reranker and the free models.
- **Front and dashboards:** interface text in both languages; the front has one URL per language, English
  at the root and Portuguese under `/pt/` (ADR 0021); how the dashboards choose theirs is in the LLD.

## 9. Deployment and environments

| Environment | Purpose | Where it runs |
| --- | --- | --- |
| Local | Development, evals, and the reference profile for anyone who clones the repo | Docker compose on a laptop |
| Production | The public site | Cloudflare (Pages, R2, Tunnel) and one Contabo VPS in US East (ADR 0018) |

**Production.** One instance of each container on the VPS, kept up by compose restart policies and
systemd. Availability comes from simplicity: no redundancy (non-goal 2), UptimeRobot alerts by email,
a nightly backup with a monthly restore test, and a VPS rebuildable from the repo. There is no staging
environment: with a US$10 budget and a team of one, the eval gate, the smoke test and the automatic
rollback take its place. The Cloudflare side is one Terraform in `zorzo-api`'s `infra/terraform/`, its state
in a private R2 bucket, planned and applied from the owner's machine after he reads the plan: no CI job and no
server holds a token that can change the edge.

**Local.** The same compose services. Ollama replaces the providers, and a fake OpenRouter server stands
in for load and quota tests; Turnstile uses its test key; the proxy serves the front directly, without
Cloudflare; LangSmith is optional. What local doesn't reproduce:

- SSE through the edge function and the Tunnel: covered by an SSE test in production before launch.
- The WAF: its rules live in Terraform, applied only in production.
- Real provider quotas and latency: covered by the stage-candidate rounds on the free entries and by the
  visitors' own traffic; eval runs call the paid entry first, so they leave the free quotas to visitors (LLD
  "6.12 Eval run", "Spend").

**Delivery.** See flow 6.4.

## 10. Decisions

| ADR | Decision | Status |
| --- | --- | --- |
| [0001](adr/0001-single-postgres-with-pgvector.md) | One Postgres with pgvector for vectors, full-text, rate limits and state | Accepted |
| [0002](adr/0002-static-front-cdn-backend-one-vps.md) | Static front on S3 + CloudFront, backend on one always-on VPS | Superseded by 0018 |
| [0003](adr/0003-single-origin-through-cloudfront.md) | One CloudFront distribution as the single origin | Superseded by 0019 |
| [0004](adr/0004-cloudfront-free-flat-rate-plan.md) | CloudFront flat-rate Free plan for CDN, WAF and DNS | Superseded by 0020 |
| [0005](adr/0005-sse-for-streaming.md) | SSE for streaming pipeline events | Accepted |
| [0006](adr/0006-langgraph-bounded-state-machine.md) | The agent is a bounded LangGraph state machine, not a free ReAct loop | Accepted |
| [0007](adr/0007-model-chain-across-free-tiers.md) | A model chain across providers' free tiers with a paid fallback | Superseded by 0017 |
| [0008](adr/0008-embeddings-in-ollama-on-the-vps.md) | Embeddings in Ollama on the VPS, with ingest on the same machine | Accepted |
| [0009](adr/0009-rerank-chain.md) | Rerank chain: provider, then local, then none | Superseded by 0022 |
| [0010](adr/0010-two-repositories.md) | Two repositories, with brain data delivered through an S3 manifest | Accepted |
| [0011](adr/0011-generic-core-domain-as-configuration.md) | A generic core with domain parts as content and configuration | Accepted |
| [0017](adr/0017-production-providers-by-their-terms.md) | Production model providers by their terms, chain order by measurement | Accepted |
| [0018](adr/0018-front-on-pages-backend-behind-a-tunnel.md) | Static front on Cloudflare Pages, backend on one VPS reached only through a Cloudflare Tunnel | Accepted |
| [0019](adr/0019-single-origin-through-a-pages-function.md) | One Pages domain as the single origin, with a Pages Function in front of the backend | Accepted |
| [0020](adr/0020-cloudflare-free-plan-for-edge-dns-and-storage.md) | Cloudflare's Free plan for CDN, WAF, DNS and object storage | Accepted |
| [0021](adr/0021-astro-static-build-for-the-site.md) | The site is built by Astro into static files | Accepted |
| [0022](adr/0022-paid-rerank-within-the-daily-budget.md) | Rerank chain: a paid reranker within the daily budget, then local, then none | Accepted |

## 11. Risks and technical debt

| Risk or debt | Impact | Mitigation or plan |
| --- | --- | --- |
| SSE may be buffered or cut by the edge function or the Tunnel | No live steps, or a long answer cut by Cloudflare's idle timeout | Test with a fake slow stream before launch, heartbeat every 10 s; fallback: the same event contract over WebSocket through the edge function; last resort: an API subdomain on the Tunnel, without the function |
| Free tiers change or are smaller than measured (Groq: per-model limits per organization, checked 2026-12-07) | More time in degraded mode | Multi-provider chain, quota measured in each stage-candidate round, paid fallback within budget |
| Cost margin of about US$1.50/month after the VPS | Paid fallback barely usable | Degrade rather than spend; review after 90 days |
| Shared-CPU VPS | p95 variance in embedding, the guard and the local rerank (3.5 s a call at p50 on the VPS, 2026-12-23); 3 s target at risk | The rerank runs on a paid API (ADR 0022), the local model only as its fallback; measure the guard step's share of the deadline; a dedicated core would break the budget |
| The VPS's 8 GB of RAM: the API, Ollama and an eval run, which loads the same agent in its own process, need more together (an eval run beside the API was killed by the kernel, 2026-12-23) | An eval run (nightly, pre-release, smoke) can't run beside the API: the kernel kills a process, the run or a service | A swap file with low swappiness, so a run overflows to disk and the API never stops for one (LLD "Values and configuration", `SWAP_SIZE`); if swapping slows answers or runs past their deadline, a bigger VPS |
| Single VPS is a single point of failure (accepted, non-goal 2) | Downtime until rebuilt | VPS rebuildable from the repo; nightly backup with a monthly restore test |
| LangSmith free plan: 5k traces/month | Traces missing beyond it | Sample if needed; the public trace in Postgres is always written |
| Cloudflare Free plan terms change | Edge function, WAF, R2 or the Tunnel start to cost or shrink | CloudFront's flat-rate Free plan as the fallback (ADR 0004) |
| Edge function's free daily quota (Workers Free) runs out | Backend and `/data/` unreachable until midnight UTC; the static site stays up | Static pages never invoke the function; degrade rather than spend; review the request count after 90 days |
| Debt: no eval run per pull request (flow 6.4) | A prompt, model or retrieval change could merge without a full eval run if the owner skips it | The owner runs the full eval set before such a merge; the nightly run on the live system alerts on a regression the next night; a CI eval job, with its noise band (LLD "Open questions"), once the model credit allows one per pull request |
| Debt: no career graph in the MVP | Counting and time questions answered by RAG | Explicit career numbers in the FAQ; graph in Phase 2 |
| Debt: the 15-day deadline may trigger the cut order | Defenses or evals pages missing at launch | Evals keep running in CI; pages follow after launch |
| Debt: the API depends on Turnstile and the edge's viewer header | A deployment of the generic core inside a company network (ADR 0011), with no public visitors, no Cloudflare and its own interface instead of `zorzo-site`, still needs a Turnstile token and refuses every question in production for lack of the viewer header | API settings read at startup that select the bot check (Turnstile or none) and where the client IP comes from (the edge function's header or the socket, or a header the company's proxy sets); planned in its own task (LLD "Security"). The interface is the deployment's own, so `zorzo-site` doesn't change |

## 12. Open questions

- [x] Uptime target: monthly uptime ≥ 99% (owner's decision, 2026-12-08; section 3).
- [ ] Does SSE pass through the edge function and the Tunnel event by event, and does a quiet stream
  outlive Cloudflare's idle timeout with the heartbeat? Test with a fake slow stream before launch.
- [ ] OpenRouter free limits: per model or per account? Measure before relying on several `:free` models in
  the chain.
