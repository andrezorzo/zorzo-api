# PRD — F05 Site in production

2026-12-08 · André de Castro Zorzo · Status: approved

Feature 5 of the MVP (see the [roadmap](../../roadmap.md)). Builds on [F01](../01-grounded-answers/prd.md),
[F02](../02-transparency/prd.md), [F03](../03-evals/prd.md) and [F04](../04-agent-and-defenses/prd.md): it puts
what they built in front of visitors. Product context: [product brief](../../product-brief.md), sections
"Goals and success metrics", "MVP scope" and "Risks, dependencies and assumptions". Launch date: as soon as
F01 to F04 are done (owner's decision, 2026-12-08); no fixed date.

## 1. Executive summary

- **Problem:** everything the site does runs only on André's machine. A recruiter, a manager or a client
  can't ask a question, open a trace or read the blog, so the site proves nothing yet.
- **Proposed solution:** publish the site at `zorzo.dev.br`, the pages in English and Portuguese with an
  address per language, and the backend reachable only through the edge, kept up by an automatic delivery
  that runs the evals and rolls back a failed release, with backups and alerts, within the monthly budget.
- **Success criteria** (product brief, "Goals and success metrics"): Monthly cost; Inbound opportunities.

## 2. User experience and behavior

### Personas

- **Evaluator:** recruiter or engineering manager who gets a link to the site and opens it, often on a phone.
- **Technical evaluator:** engineer who checks how the site is run, not only what it answers.
- **Client:** company or founder who finds the site by its address or a search.
- **Owner:** André, who publishes changes and corpus versions and must know when the site is down.

### User stories and acceptance criteria

**S1. Open the site at its address.** As an evaluator, I want `zorzo.dev.br` to open the site over HTTPS,
anywhere, so that a link in a message or a résumé just works.

- The home page, the blog and the public dashboard open from `zorzo.dev.br` over HTTPS, with a valid
  certificate, on desktop and mobile browsers.
- The static pages stay up when the backend is down: the visitor sees that answers are offline, never a
  broken page (F01, S9).

**S2. A link opens in its language.** As an evaluator who got a link from a Brazilian recruiter, I want it
to open in the language it was shared in, so that I read what they read.

- English pages live at the root and Portuguese pages under `/pt/`; each page shows one language.
- The language switch takes the visitor to the same page in the other language and works without JavaScript.
- A first visit to the root with a browser in Portuguese, or after choosing Portuguese before, opens the
  Portuguese page; choosing English keeps the visitor on the English one.
- Search engines can tell the two versions apart (each page names its language and its other version).

**S3. Ask and watch the answer live in production.** As an evaluator, I want to ask a question on the
published site and see the steps and the answer stream as they do locally, so that the demo is real.

- A question sent from `zorzo.dev.br` streams its steps and its answer event by event, including a long
  answer with quiet steps.
- Traces, the dashboard pages and the blocked attempts page open from the same address, with no extra
  domain.
- The brain lights the chunks of the corpus version the agent answers from.

**S4. A reviewed change reaches the site by itself.** As the owner, I want a merged change to reach
production without manual steps, so that the site stays current and I spend my time on the backend.

- A merged change to the backend is delivered, checked by a smoke test (health and one golden question)
  and rolled back automatically when the check fails.
- A merged corpus change becomes a new corpus version on the server, live only when its evals pass
  (F03), and the blog and FAQ pages that come from the corpus are rebuilt from it.
- A change to the site is published on merge, with a preview for each pull request.

**S5. Know when the site is down, and recover.** As the owner, I want an alert when the site or its
providers fail and a way to rebuild the server, so that an outage is short.

- Site down reaches André by email from the uptime monitor, also when the server is down; budget and
  provider alerts reach him on Telegram from the server (F01, F02).
- The database is backed up every night and a restore is tested every month.
- The server can be rebuilt from the repositories and the backups alone.
- Monthly availability, measured by the uptime monitor: ≥ 99%.

**S6. A server nobody can reach around the edge.** As a technical evaluator, I want the server to expose
nothing to the internet but the edge, so that the security claims hold in production.

- The server opens no web port; only the owner's key-only SSH reaches it.
- The backend answers only requests that came through the site's edge; a request sent around it is refused.
- The owner's admin is reachable only through SSH, never from the public address.
- Rate limits, the bot check and the daily budget work in production as they do locally, each visitor
  counted by their own address.

### Non-goals

- A staging environment: the eval gate, the smoke test and the automatic rollback take its place.
- Redundancy, failover or zero-downtime deploys (HLD non-goals); a release may cause a short restart.
- A second domain, subdomains for the API or the dashboard, or a separate address for the data.
- Third-party analytics or tracking scripts.
- A change of server provider or a paid edge plan.
- Visitor accounts.

## 3. AI system requirements

The agent itself doesn't change: it answers in production exactly as F01 to F04 define.

### Evaluation strategy

- **Before a corpus version goes live:** the full eval set gates its activation, as in F03.
- **Every night:** the subset eval run on the live version alerts André on a regression (F03).
- **On every release:** the smoke test asks one golden question and checks the answer is grounded; a
  failure rolls the release back.
- **Before launch:** a slow, quiet stream reaches the browser event by event through the production path.

## 4. Product risks

| Risk | Mitigation |
| --- | --- |
| A free plan's quota runs out and the backend becomes unreachable | The static site stays up; the site degrades instead of spending; quotas reviewed after 90 days |
| Streams are buffered or cut in production and the live steps disappear | Tested before launch with a slow stream; a heartbeat keeps quiet streams alive |
| One server is a single point of failure | Nightly backup with a monthly restore test; server rebuildable from the repositories; uptime alert by email |
| A published page shows a post before the corpus version the agent answers from | The window between merge and activation is short; both come from the same reviewed text |
| The recurring cost passes US$10/month | Free plans with hard limits instead of billing; the server is the only recurring cost |
| A launch with broken links or an unreadable page loses the first visitors | Previews per pull request; browser tests against the built site; the smoke test on every release |
