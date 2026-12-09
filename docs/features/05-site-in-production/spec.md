# Spec — F05 Site in production

2026-12-08 · André de Castro Zorzo · Status: draft

Builds the [F05 PRD](prd.md). Follows the [HLD](../../hld.md), the [LLD](../../lld.md) and ADRs 0018 to 0021
first; where a decision here changes what the LLD records, the task that delivers it updates the LLD.

## Problem

The site runs only on André's machine: the front is served by a local proxy, the backend by a local
compose, and nothing is reachable from the internet. The production path the documents describe (Pages, the
edge function, the Tunnel, R2, the delivery pipeline) has no code, no infrastructure and no test, and the
front still has no build step for the posts F04 adds.

## Solution

The front becomes an Astro site with one URL per language, built by Pages from `zorzo-site`. Cloudflare holds
the edge as code: the zone, DNS, the WAF, the Pages project and its edge function, Access and R2. The VPS runs
the production compose with `cloudflared` and opens no web port. Ingest publishes the data to R2, the nightly
backup goes to R2, and GitHub Actions delivers each merged change to the VPS with a smoke test and an
automatic rollback. The site launches when F01 to F04 are done.

## User stories

1. As an evaluator, I want `zorzo.dev.br` to open the site over HTTPS on any browser, so that a link just works.
2. As an evaluator, I want the static pages to stay up when the backend is down, with the offline state
   shown, so that I never see a broken page.
3. As an evaluator, I want a shared link to open in the language it was shared in, so that I read what the
   sender read.
4. As an evaluator, I want the language switch to take me to the same page in the other language without
   JavaScript, so that it works anywhere.
5. As a first-time visitor with a Portuguese browser, I want the root to open the Portuguese page, so that I
   don't have to find the switch.
6. As a visitor who chose English, I want to stay on English pages, so that my choice holds.
7. As an evaluator, I want a question sent from the published site to stream its steps and answer event by
   event, so that the demo is the real system.
8. As an evaluator, I want traces, dashboard pages and the blocked attempts page on the same address, so that
   links between them never leave the site.
9. As an evaluator, I want the brain to light the chunks of the corpus version the agent answers from, so that
   the picture matches the answer.
10. As the owner, I want a merged backend change delivered, smoke-tested and rolled back on failure without
    manual steps, so that the site stays current.
11. As the owner, I want a merged corpus change to become a new corpus version on the server, live only when
    its evals pass, and the pages that come from the corpus rebuilt, so that the site and the agent agree.
12. As the owner, I want a site change published on merge with a preview per pull request, so that I see a
    change before it is live.
13. As the owner, I want an email when the site is down, also when the server is down, so that I know first.
14. As the owner, I want a nightly backup and a monthly restore test, so that a lost server costs a rebuild,
    not the data.
15. As the owner, I want the server rebuildable from the repositories and the backups, so that recovery has
    no hidden steps.
16. As a technical evaluator, I want the server to expose no web port, so that it can't be reached around the
    edge.
17. As a technical evaluator, I want a request sent straight to the backend's tunnel hostname refused, so that
    the edge's rules can't be skipped.
18. As a technical evaluator, I want rate limits to count each visitor by their own address in production, so
    that one visitor can't exhaust another's quota.
19. As the owner, I want the admin reachable only over SSH, so that no public route leads to it.
20. As the owner, I want the monthly cost to stay under the budget with no paid plan, so that the site never
    bills more than the server.

## Implementation decisions

### The site (ADR 0021)

- **Astro, static output only,** in `zorzo-site`: no server adapter. The current page, the blog and the
  generated sections move to Astro pages and layouts; the brain, the answer panel and the other ES modules
  stay vanilla and are bundled as client scripts. Libraries and fonts stay vendored with their licenses;
  nothing loads from another origin but Turnstile (zorzo-site `AGENTS.md`).
- **Content.** Posts and rounds are content collections whose schema refuses what `build_posts.py` refuses
  (front matter `lang`, `reviewed_by_owner: true`). The blog's rules (raw HTML off, the token allowlist, the
  link host check, tables only from the results files) move into Markdown plugins with their tests, and
  `build_posts.py` and `build_sections.py` are retired with the committed HTML. The FAQ and the career
  narrative are read from zorzo-api's domain folder at build time.
- **Routes per language:** English at the root, Portuguese under `/pt/`, through Astro's i18n routing with
  `hreflang` alternates; a small script at `/` sends a visitor whose saved choice is Portuguese, or with no
  choice and a Portuguese browser, to `/pt/` (LLD "Interface language", planned change). The interface
  scripts read the page's `lang`.
- **zorzo-api at build:** the build clones zorzo-api (public) at `main`, reads only the domain folder and
  records the commit it used in the pages.
- **Order with F04:** this task comes before F04-T09, so the corpus posts are built by Astro from the start
  (owner's decision, 2026-12-08).
- **Documents:** zorzo-site's LLD ("Stack", "Blog", "Corpus sections") and `AGENTS.md` change with the code.

### The edge (ADRs 0019, 0020)

- **Terraform** with the Cloudflare provider, in `infra/terraform/`, owns the zone, DNS records, the WAF and
  its rate limiting rule, the Pages project and its custom domain, the Access application and service token,
  the Tunnel and the R2 buckets with their lifecycle. Its state and how it is applied: decided by the edge
  task's plan.
- **Domain:** Registro.br delegates `zorzo.dev.br`'s name servers to the Cloudflare zone.
- **Pages project** connected to `zorzo-site`: a push to `main` deploys, a pull request gets a preview. A
  zorzo-api workflow calls the project's deploy hook when a change to the domain folder merges to `main`;
  the hook URL is a GitHub Actions secret of zorzo-api.
- **The edge function** lives in `zorzo-site` with the pages. `_routes.json` sends only `/api/*`, `/dash/*`
  and `/data/*` to it. The edge task owns its structure and delivers it answering `503` on every route, so
  the front shows its offline state; the backend and data tasks fill in their routes.
- **WAF:** the Free Managed Ruleset on, and the one rate limiting rule on `/api/*` at `WAF_RATE_LIMIT`, whose
  per-10 s value the delivery task sets (LLD "Open questions").

### The backend behind the Tunnel (ADR 0018)

- **VPS:** Contabo Cloud VPS 4 in US East, bought by the owner at the start of this task. A provisioning
  script in `infra/` takes a fresh machine to a running stack: Docker, the firewall with only key-only SSH
  open, the systemd timers, the env file readable only by its owner.
- **Production compose:** the existing services plus `cloudflared`, with `restart: unless-stopped` and the start
  order the API needs (LLD "Open questions", production restart policy). `cloudflared` routes `/api/*` to the
  API and `/dash/*` to the dashboard's public process; the admin process is never routed (LLD "Security").
- **Access:** the Tunnel's hostname accepts only requests carrying the edge function's service token; the
  token is a secret of the Pages project.
- **The edge function, backend routes:** forwards `/api/*` and `/dash/*` to the Tunnel's hostname with the
  service token and the visitor's address in a header, passes the response body through as a stream, refuses
  a body over `MAX_BODY_BYTES`, and keeps the `/dash/*` edge cache with the Cache API, keyed by path, `lang`
  and `window` and honoring the page's `max-age` (LLD "Dashboard pages").
- **Client IP:** `client_ip.py` reads the edge function's header instead of CloudFront's; its name is decided
  in this task's plan (LLD "Security", planned change). Everything after the address (the `/64` reduction,
  the daily HMAC, the refusal without it in production) stays.
- **Front errors:** `524` and `530` take the `offline` state like `502` and `504` (LLD "Client", planned
  change).

### Data and backups on R2 (ADRs 0019, 0020)

- **DataPublisher:** an R2 adapter beside the S3-shaped port, through R2's S3-compatible API, writes
  `data/<hash>/` and then the manifest. The edge function serves `/data/*` from the data bucket's binding: the
  manifest with no cache, the hashed files as immutable (LLD "Components and dependencies", DataPublisher).
- **Backup:** the nightly `pg_dump` (LLD "Background processes") goes to the backup bucket with a token
  scoped to it; the bucket's lifecycle expires dumps after `BACKUP_RETENTION`. A monthly restore test loads
  the latest dump into a scratch database and runs the health check against it.

### Delivery (HLD flows 6.3 and 6.4)

- **Backend:** on merge to `main`, GitHub Actions builds the image, pushes it to GHCR, and the VPS pulls it over
  SSH; the migrations run before the new containers start; the smoke test (health, then one golden question
  answered and grounded) decides, and a failure restores the previous image.
- **Corpus:** a merged change to the corpus runs the ingest job on the VPS over SSH, which activates the new
  version only when its evals pass (F03) and then publishes the data (above).
- **Launch values settled here:** `WAF_RATE_LIMIT`'s per-10 s value, next to the app's own limits; the
  UptimeRobot monitors on the home page and the health endpoint with the email alert; Telegram alerts
  checked from production.

## Testing decisions

- **What a good test is:** it drives the system from the outside and asserts on what comes out: the built
  pages, the HTTP status and body an edge route answers, the stream's events, the rows other parts read, a
  command's exit code. It never asserts on a plugin's internals or the Terraform's structure.
- **Seam 1: the built site.** Playwright runs against the Astro build served as files, as it does now against
  the repository: pages in each language, the switch, the root redirect script, the answer panel against the
  recorded streams, the offline state. A content collection refusing a bad post is a failed build, tested
  with fixture rounds.
- **Seam 2: the edge function, served locally** (Pages' local runtime) in front of a fake upstream: which
  paths invoke it, the forwarded header and token, a streamed body passed through chunk by chunk, the body
  cap, the `/dash/*` cache key, `/data/*` from a local bucket with its cache headers, `503` while a route is
  unwired.
- **Seam 3: `POST /api/v1/ask` and the gate,** as in F01: the client IP read from the new header, refused in
  production without it.
- **Seam 4: the ingest command** with the R2 adapter against a local S3-compatible server: files and manifest
  written in order.
- **Production checks, recorded in each task's folder:** the Terraform plan reviewed by the owner; a request
  straight to the tunnel hostname refused; a port scan of the VPS showing only SSH; a slow fake stream with
  quiet gaps reaching the browser event by event through the production path; a deploy whose smoke test fails
  rolling back; a backup restored.
- **Prior art:** the site's Playwright suite and recorded streams (F01-T03), the gate tests (F01-T04), the
  ingest tests (F01-T02).

## Out of scope

- A staging environment, redundancy, failover and zero-downtime deploys (HLD non-goals).
- Subdomains for the API, the dashboard or the data (ADR 0019).
- Third-party analytics.
- Moving the dashboard's language to the URL: it keeps its `lang` parameter.
- The free-tier notice and privacy page update (LLD "Open questions"): its own task, before production.

## Notes

- **Task order:** the site first; then the edge with the static site; then the backend behind the Tunnel and
  data on R2 side by side; then delivery. The edge task owns the edge function's structure and the
  Terraform's layout, which the backend and data tasks consume.
- **Owner steps outside the repositories:** buying the VPS, the Cloudflare account, the name server
  delegation at Registro.br, and the GitHub Actions secrets. Each task's plan lists the ones it needs.
- The specs of F02 and F04 left their production infrastructure (the `/dash/*` cache behavior and the routing
  of `/dash/defenses`) to the publish step: it is this feature's edge function and Tunnel.
