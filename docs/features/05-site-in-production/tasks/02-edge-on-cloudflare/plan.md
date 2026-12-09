# Plan for F05-T02: Edge on Cloudflare with the static site

Task: [task.md](task.md) · Spec: [spec.md](../../spec.md) · PRD: [prd.md](../../prd.md)

Blocked by F05-T01, which has an approved plan and no code yet. The owner waived the stop, so this plan builds
on T01's plan: the Astro build with `build.format: "directory"` and `trailingSlash: "always"`, output in
`dist/`, the fixture build in `dist-test/`, the Pages build command
`npm run fetch-api && ZORZO_API_DIR=.zorzo-api npm run build`, the `zorzo-api-commit` meta on every page, and
no `/data/` or `/demo-data/` in the build. The code goes to two places. The Terraform, the deploy-hook workflow
and the CI check go to zorzo-api. The edge function, `_routes.json`, `wrangler.toml`, the 404 pages and the
edge tests go to zorzo-site, in a PR merged after T01's. The production records go in this folder. ADRs 0018
to 0021 are what this task carries out.

## What is known

Checked on 2026-12-08, in the package code or the official docs as noted:

- **Releases at least two weeks old:** Cloudflare Terraform provider **5.29.0** (2026-11-11; 5.30.0 came out
  2026-12-05) and Terraform **1.17.2** (2026-11-11), both from their GitHub releases. **wrangler 4.167.0**
  (2026-11-23) from the npm registry. It pins workerd 1.20261123.1 and a miniflare build tagged `-beta`, as
  every 4.16x release does, and needs Node `>=22.12.0`.
- **The local Pages runtime, read in wrangler 4.167.0's package:**
  - `wrangler pages dev <dir>` reads `<dir>/_routes.json` (`wrangler-dist/cli.js`) and wraps the Functions
    in `templates/pages-dev-pipeline.ts`. A path matching `exclude` goes straight to `env.ASSETS`, then a
    path matching `include` goes to the Functions, and any other path goes to `env.ASSETS` without running
    any Function code.
  - `templates/pages-dev-util.ts` turns a rule `/api/*` into `^/api(/.*)?$`. It matches `/api`, `/api/` and
    everything below, and not `/apix`.
  - The Functions bundle follows imports to files outside `functions/` inside the project.
  - `wrangler pages dev` reads `wrangler.toml` (also in the Pages docs, "Wrangler configuration").
- **Pages docs:**
  - A path with no file is served the nearest `404.html` up the tree. With no top-level `404.html`, Pages
    serves `/index.html` for any unknown path ("Serving Pages"), so today `/nope` would answer the home page
    with `200`.
  - A Wrangler file with `pages_build_output_dir` becomes the source of truth for the fields it holds
    (compatibility date, bindings, `vars`), which the dashboard can then only show. The docs don't say how
    secrets behave next to it.
  - Build image v3 runs Node 22.23.4 by default and reads `.node-version` or `.nvmrc`.
  - `_routes.json` allows at most 100 rules, each up to 100 characters, and `exclude` wins over `include`.
- **Provider 5.29.0 docs** (`docs/resources/*.md` at the tag):
  - `cloudflare_pages_domain` doesn't create the DNS record.
  - `cloudflare_pages_project`'s `source` needs the GitHub account already connected to Cloudflare.
  - There is no deploy-hook resource.
  - Zone settings are `cloudflare_zone_setting` (`always_use_https`, `min_tls_version`).
  - `cloudflare_ruleset` covers the phases `http_request_firewall_managed`, `http_ratelimit` and
    `http_request_dynamic_redirect`.
- **R2 docs:** `PutObject` evaluates `If-None-Match` atomically, which Terraform's `use_lockfile` relies on.
  Bucket versioning is not implemented. Cloudflare's Terraform docs give the `s3` backend block for R2
  (`region = "auto"`, the five `skip_*` flags, `use_path_style`, the account's R2 endpoint).
- **Free plan rate limiting (WAF docs):**
  - One rule, which may match only on the path and verified bots.
  - It counts by IP over a 10 s period and acts for a 10 s mitigation period.
  - The Free Managed Ruleset exists on every plan. Its id ends in `dfb893ba` in the docs. The full id,
    `77454fe2d30c4220b5701f6fdfb893ba`, is from memory and is read from the zone's ruleset list at
    implementation.
- **The front today:** `health()` (`assets/js/data/api.js`) reads any non-2xx answer from `/api/healthz` as
  `offline`, and `ask` reads `503` as `offline`. A failed `/data/manifest.json` that isn't a local `404`
  leaves the page with an empty corpus, and the page still works (`published.js`). So a `503` on all three
  prefixes gives the offline state with no change to the front.
- **Not verified, checked at implementation:**
  - whether a new Free zone already has the managed-phase entrypoint, which would mean importing it instead
    of creating it;
  - whether a Free rate limiting expression may use the `wildcard` operator on the path;
  - whether `use_lockfile` works against R2;
  - whether production Pages, like the local runtime, sends bare `/api` to the Function (the docs are silent);
  - whether Astro writes `src/pages/pt/404.astro` to `dist/pt/404.html`;
  - the exact names of the API token's permission groups in the dashboard.

## Criteria

### AC1

**Mark:** human review.

**Scenario:** Given `delegation.md` in this folder, when the reviewer reads it, then it shows:

- the records found at Registro.br before the change, and which of them the Terraform recreates;
- the date the owner set the two Cloudflare name servers that Terraform outputs;
- `dig NS zorzo.dev.br` answering those servers;
- `curl -sSI` of `https://zorzo.dev.br/` and `https://zorzo.dev.br/pt/` answering `200`;
- `http://zorzo.dev.br/` answering a `301` to HTTPS, and `https://www.zorzo.dev.br/pt/` a `301` to
  `https://zorzo.dev.br/pt/`;
- the certificate's subject, issuer and expiry, from `openssl s_client`;
- both pages in their language, with the offline state shown.

### AC2

**Mark:** human review.

**Scenario:** Given `terraform-plans.md` in this folder, when the reviewer reads it, then it holds:

- the first `terraform plan` (resource list and counts) with the owner's verdict and date, before the first
  `apply`;
- the output of a later `terraform init && terraform plan -detailed-exitcode`, run on a fresh clone with only
  `infra/terraform/.env`, exiting `0` with "No changes";
- any `lifecycle.ignore_changes` the implementation needed, each with the attribute that drifted.

Supporting check, not the proof: the zorzo-api CI job runs `terraform fmt -check` and `terraform validate` on
every pull request.

### AC3

**Mark:** integration test and Playwright test.

**Scenario:** Given the fixture build (`dist-test/`) served by Pages' local runtime with this task's
`functions/`, `edge/` and `wrangler.toml`:

- when a client requests `/api/healthz`, `POST /api/v1/ask`, `/api`, `/dash/`, `/dash/t/<uuid>?lang=pt`,
  `/data/manifest.json` or `/data/<hash>/corpus.json`, then the edge function runs and answers `503` with
  `{"error": {"code": "unavailable", ...}}` and `Cache-Control: no-store`;
- when it requests `/`, `/pt/`, `/blog/`, `/pt/blog/<round>/`, a hashed `/_astro/` script,
  `/assets/data/brain.json` or `/apix`, then the answer is the static file, or the 404 page for `/apix`, and
  no Function code ran;
- an unknown path answers `404` with the site's English 404 page, and one under `/pt/` with the Portuguese
  one;
- `/blog` redirects to `/blog/`.

Given the same runtime, when a visitor opens `/` or `/pt/`, then the page shows the offline state with the
question box disabled.

**Planned test:**

- Integration, `zorzo-site/tests/edge/routes.test.mjs` (new, `node:test`, starts `wrangler pages dev` through
  `tests/edge/runtime.mjs`):
  - "the backend and data prefixes run the edge function and answer 503";
  - "every other path is a static file and runs no function code";
  - "an unknown path answers the 404 page of its language";
  - "a slashless page redirects to its slash URL".
- Playwright, `zorzo-site/tests/e2e/edge-offline.spec.ts` (new, the `edge` project, against the local Pages
  runtime): "the home page behind the edge function shows the offline state", once per language.

### AC4

**Mark:** human review.

**Scenario:** Given `pages-deploys.md` in this folder, when the reviewer reads it, then it shows three things:

- **Preview:** a zorzo-site pull request with the preview URL Pages commented, and that URL opening the
  built site.
- **Main:** the merge of that pull request, with the production deployment Pages made from that commit.
- **Hook:** a zorzo-api merge touching `domains/zorzo/src/domain_zorzo/`, the green `site-rebuild` run it
  started, the Pages deployment the hook triggered, and the `zorzo-api-commit` meta on
  `https://zorzo.dev.br/` equal to that merge's commit. A later commit, if one merged meanwhile, is named.

### AC5

**Mark:** human review.

**Scenario:** Given `infra/terraform/waf.tf` and `terraform-plans.md`, when the reviewer reads them, then:

- the zone's managed phase executes the Free Managed Ruleset;
- the one rate limiting rule matches `/api/*`, counts by IP over 10 s and blocks for 10 s, at
  `var.waf_rate_limit`, whose description and comment call it provisional until F05-T05 sets
  `WAF_RATE_LIMIT`;
- the record shows a burst of `waf_rate_limit + 5` requests to `https://zorzo.dev.br/api/healthz` within
  10 s, with the requests over the limit answered `429` by Cloudflare.

## Contract

The API contract doesn't change. The edge adds these responses in front of it:

### `ANY /api/*`, `/dash/*`, `/data/*` (each also bare) · edge function · new, until 03 and 04 wire them

| Item | What it is |
| --- | --- |
| Authentication | Public |
| Parameters, body, headers read | None: every method and path under the prefix gets the same answer |
| Response | `503`, `Content-Type: application/json`, body `{"error": {"code": "unavailable", "message": "The backend is not connected yet.", "trace_id": null}}`, the LLD section "Errors" body |
| Response headers | `Cache-Control: no-store` |

### Every other path · static, served by Pages · changed

| Before | After |
| --- | --- |
| Served only by `tools/serve.py` locally | Served by Pages from `dist/` with no Function code: a file, the slash redirect of a folder's `index.html`, or `404` with `404.html` (`/pt/404.html` under `/pt/`) instead of Pages' fallback to `/index.html` |
| — | `http://` gets a `301` to `https://`; `www.zorzo.dev.br` gets a `301` to the same path and query on `zorzo.dev.br` |

## Contract verification

- `503` on each prefix, bare included, with its body and `Cache-Control`: AC3.
- Static paths without Function code, the 404 pages and the slash redirect: AC3.
- HTTPS and the `www` redirect: AC1. The rate limiting rule's `429`: AC5.

## Decisions

**Libraries before our code**, one verdict per piece:

- **Routing in the edge function:** Pages' own file routing. One catch-all file per prefix covers the three
  prefixes. Hono 4.13 (or 5.0, a week old) would add a router and an adapter for three prefixes Pages already
  routes, so it is not added. Its `hono/proxy` helper is for F05-T03 to judge, when it builds the forwarding.
- **Local runtime for the tests:** `wrangler pages dev` from wrangler 4.167.0, as a zorzo-site devDependency.
  It is what Seam 2 names, and it applies `_routes.json` exactly as checked above. Not used:
  - `@cloudflare/vitest-pool-workers` targets Workers, not a Pages project with assets and `_routes.json`;
  - plain Miniflare would mean rebuilding the Pages pipeline that wrangler already has.
- **Infrastructure as code:** Terraform 1.17.2 with `cloudflare/cloudflare` pinned at `= 5.29.0`, and a
  committed `.terraform.lock.hcl` for `linux_amd64`, as the spec and ADR 0020 say. Not used:
  - OpenTofu, whose state encryption is its one gain here. The state bucket is private with its own scoped
    token, and switching tools would contradict the documents.
  - Pulumi and cdktf: another language on top of the same provider.
- **Terraform state:** an R2 bucket through the `s3` backend, in the same Cloudflare account (ADR 0020).
  Not used:
  - HCP Terraform: a HashiCorp account for one state file.
  - Local state: a lost laptop loses the state, and the state's secrets (later the Tunnel and Access tokens)
    would sit in a plain file on disk.

**Terraform** (decision owned; consumed by 03 and 04):

- **Layout:** one root module in `zorzo-api/infra/terraform/`, one state and no child modules (one
  environment), with one file per concern:

  | File | What it holds |
  | --- | --- |
  | `versions.tf` | `required_version`, the provider pin, the backend |
  | `providers.tf` | The provider; its token comes from `CLOUDFLARE_API_TOKEN` |
  | `variables.tf` | `account_id`, `zone_name` (`zorzo.dev.br`), `site_repo_owner`, `site_repo_name`, `waf_rate_limit` |
  | `zone.tf` | The zone, its settings, DNS, the `www` redirect |
  | `waf.tf` | The Free Managed Ruleset and the rate limiting rule |
  | `pages.tf` | The Pages project and its custom domain |
  | `outputs.tf` | `name_servers`, `zone_id`, `pages_subdomain` |

  F05-T03 adds `tunnel.tf` and `access.tf`, F05-T04 adds `r2.tf`, and each references
  `cloudflare_zone.site` and `var.account_id`. Each of them also adds the token scopes it needs to
  `infra/AGENTS.md`, and records its own reviewed plan in its folder, as AC2 does here.
- **State:** the bucket `zorzo-tfstate`, key `edge/terraform.tfstate`, using Cloudflare's backend block plus
  `use_lockfile = true`.
  - The endpoint and credentials come from `AWS_ENDPOINT_URL_S3`, `AWS_ACCESS_KEY_ID` and
    `AWS_SECRET_ACCESS_KEY`, which hold an R2 token with Object Read & Write on that bucket only.
  - The owner creates the bucket and its token by hand, and this Terraform never manages its own state
    bucket.
  - R2 has no versioning, so a damaged state is rebuilt with `import` blocks, since the resources are few.
    That risk is accepted.
  - If the first `init` shows the lock doesn't work on R2, the lock is dropped, since there is one operator,
    and the record says so.
- **How it is applied:** only from the owner's machine:
  `set -a; . infra/terraform/.env; set +a; terraform -chdir=infra/terraform plan -out=tfplan`, he reads the
  plan, then `terraform -chdir=infra/terraform apply tfplan`.
  - No CI plan or apply, so no GitHub secret can change the edge (HLD section 9).
  - CI runs `fmt -check`, `init -backend=false` and `validate`, with no credentials.
- **Protected resources:** the zone and the Pages project have `lifecycle { prevent_destroy = true }`.
- **The zone and DNS:**
  - `cloudflare_zone` is a `full` zone on the Free plan.
  - Settings: `always_use_https` on and `min_tls_version` 1.2. No HSTS yet: a mistake there sticks for its
    max-age.
  - The apex is a proxied `CNAME` to `cloudflare_pages_project.site.subdomain`, which the provider doesn't
    create, plus `cloudflare_pages_domain` for `zorzo.dev.br`.
  - `www` is a proxied `CNAME` to the apex, with one rule in `http_request_dynamic_redirect` that answers
    `301` to `https://zorzo.dev.br` with the same path and query. A typed `www` works, and one name stays
    canonical.
  - Any Registro.br record still in use is recreated before delegation (AC1).
- **The Pages project:** `zorzo-site`, production branch `main`.
  - `build_config` holds T01's command and `destination_dir = "dist"`, with `build_caching = false`: Astro's
    content cache must never carry an old corpus into a build, and the site is small.
  - `source` is GitHub `andrezorzo/zorzo-site`, with `preview_deployment_setting = "all"`,
    `pr_comments_enabled` and `production_deployments_enabled`.
  - `deployment_configs` is left to `wrangler.toml` (below). If the plan drifts on it, it goes in
    `ignore_changes`, with the reason in a comment.
- **The WAF:**
  - A `cloudflare_ruleset` in phase `http_request_firewall_managed` executes the Free Managed Ruleset. If
    the zone already has the entrypoint, it is imported.
  - A `cloudflare_ruleset` in phase `http_ratelimit` has one rule: expression
    `(http.request.uri.path wildcard "/api/*")`, or `starts_with(...)` if Free refuses the operator;
    characteristics `ip.src` and `cf.colo.id`; `period = 10`; `mitigation_timeout = 10`; `action = "block"`;
    `requests_per_period = var.waf_rate_limit`.
  - The limit defaults to a provisional **20**, so a page load and a few questions never come near it while
    a flood stops. The comment says it is provisional until F05-T05 (LLD section 9).
- **The token and the state stay off the VPS:** Terraform's credentials live in `infra/terraform/.env`,
  git-ignored, with a committed `.env.example`, and not in `infra/.env`, which becomes the VPS's env file.
  See the decision below.

**The edge function** (decision owned; consumed by 03 and 04):

- **Structure in zorzo-site:**
  - `functions/api/[[path]].js`, `functions/dash/[[path]].js` and `functions/data/[[path]].js` are one-line
    entries, each exporting `onRequest` from a module in `edge/`.
  - In this task all three export `unwired` from `edge/unwired.js` (the `503` above).
  - F05-T03 points `api` and `dash` at its `edge/backend.js`, and F05-T04 points `data` at its
    `edge/data.js`.
  - The logic lives in `edge/` so that tests and later tasks import it without Pages treating it as a route.
  - No `functions/_middleware.js` now. A rule for every route goes in a middleware there, which the test
    probe below chains after.
- **The host rule for the backend routes** (LLD section 3 "Security", edge access): `*.pages.dev` skips the
  zone's WAF, so `edge/backend.js` forwards only when the host is `zorzo.dev.br`, read from a `SITE_HOST`
  var in `wrangler.toml`, and answers `503` otherwise.
  - Previews therefore show the offline state, and the rate limit can't be skipped.
  - F05-T03 builds and tests it.
  - `/data/*` is public data and is served on any host.
  - Not chosen: Bulk Redirects of `zorzo-site.pages.dev`, which cover only the production alias and not the
    previews' hosts.
- **`_routes.json`** lives in `zorzo-site/public/` and so lands in `dist/`:
  `{"version": 1, "include": ["/api/*", "/dash/*", "/data/*"], "exclude": []}`.
  - It is written by hand so it is the reviewed list, not one generated from the folders: a new file under
    `functions/` can never widen what invokes the Function.
  - F05-T03 and F05-T04 keep it as it is. A new prefix is a change to this file and to AC3's list.
- **`wrangler.toml`** at zorzo-site's root owns the Function's runtime config, in production and in the local
  runtime alike, so the tests run with production's settings:
  - `name = "zorzo-site"`, `pages_build_output_dir = "dist"`, `compatibility_date = "2026-11-23"` (the
    pinned workerd's).
  - F05-T03 adds `[vars]` (`SITE_HOST`, the Tunnel host), and F05-T04 its `[[r2_buckets]]`.
  - Secrets (F05-T03's Access token) are Pages project secrets, and F05-T03 decides how they are set. If
    Terraform sets them, F05-T03 checks that this doesn't drift against the file.
- **Node in the Pages build:** `zorzo-site/.node-version` with `24`, the version the site's CI uses. The
  build image's 22.23.4 just meets Astro's floor, and a version file is read there and locally alike.
- **404 pages:** `src/pages/404.astro` (English) and `src/pages/pt/404.astro` (Portuguese).
  - Each is one page in one language, with the layout, a line and a link home.
  - Without a top-level `404.html`, Pages answers any unknown path with the home page and `200`.
  - If Astro doesn't write `dist/pt/404.html`, the build moves it there. AC3's test is the contract.
- **No `_headers` in this task:** no criterion asks for one. Security and cache headers for the static files
  are a later task.

**The test seam** (consumed by 03 and 04):

- `tests/edge/runtime.mjs` exports `startEdge({ site = "dist-test", args = [] })`. It:
  - copies `functions/`, `edge/` and `wrangler.toml` into a temporary project and links `dist` to the site
    folder;
  - adds a probe `functions/_middleware.js` that sets `X-Test-Function: 1` and chains any real middleware;
  - starts `wrangler pages dev` on a free `127.0.0.1` port, with `WRANGLER_SEND_METRICS=false`;
  - returns `{ url, stop }`.
- The probe is how AC3 tells "no Function code ran" from "the Function passed through to the file", without a
  test hook in production code.
- F05-T03 passes `args` for its vars and points them at a fake upstream. F05-T04 passes `--r2` and
  `--persist-to` for a local bucket.
- `tests/edge/serve.mjs` runs the same helper for Playwright's `edge` project.

**The rebuild workflow** (decision owned):

- `zorzo-api/.github/workflows/site-rebuild.yml` runs:
  - `on: push` to `main` with `paths: ["domains/zorzo/src/domain_zorzo/**"]`, plus `workflow_dispatch` for
    a manual rebuild;
  - with `permissions: {}`, and `concurrency` group `site-rebuild` without cancelling, so no merge is
    dropped;
  - a single step:
    `test -n "$PAGES_DEPLOY_HOOK_URL" && curl -fsS --retry 3 --retry-all-errors --max-time 30 -X POST -o /dev/null "$PAGES_DEPLOY_HOOK_URL"`.
- The URL comes from the secret through `env`, so it never appears in the command, and GitHub masks it in
  the logs.
- The whole domain folder triggers it, as the spec and ADR 0021 say, not only the files T01's build reads
  today. A later build that reads another domain file needs no workflow change, and an extra build of an
  unchanged site costs only a Pages build (500 a month on Free).
- F05-T05's corpus-ingest workflow is separate and may share this trigger.

**Out of scope here:**

- the Turnstile widget's hostnames, which must include `zorzo.dev.br` before F05-T03's live question;
- DNSSEC;
- HSTS;
- the free-tier notice (spec "Out of scope").

- **Terraform's secrets live in `infra/terraform/.env`** on the owner's machine, not in `infra/.env`, which
  becomes the VPS's env file: a token that can rewrite the edge never sits on the server. `AGENTS.md`'s
  "Secrets" line gains this exception in this task's code PR (high risk, named by the owner) (owner's
  decision, 2026-12-08).
- **The domain sends and receives no email** (owner's decision, 2026-12-08): the zone publishes a null `MX`
  (`0 .`), `TXT "v=spf1 -all"` and `_dmarc` `TXT "v=DMARC1; p=reject"`, so nobody can send mail as the domain.

## Owner steps outside the repositories

In order. Each is recorded where its criterion says.

1. **Cloudflare account** (existing, the one with Turnstile): note the account id.
2. **State bucket:** create R2 bucket `zorzo-tfstate` and an R2 API token with Object Read & Write on it
   only. Put both, and the account's R2 endpoint, in `infra/terraform/.env`.
3. **API token** for Terraform, limited to this account. Permission names are checked in the dashboard when
   the token is made:
   - Account: Cloudflare Pages Edit.
   - All zones of the account: Zone Edit, which creates the zone; DNS Edit; Zone Settings Edit; Zone WAF
     Edit; Single Redirect (dynamic redirect) Edit.

   Once the zone exists, the zone scopes are narrowed to `zorzo.dev.br`. Put it in `infra/terraform/.env`.
4. **GitHub connection:** in Pages, "Connect to Git", authorizing the Cloudflare Pages app on `zorzo-site`
   only, then leaving without creating a project. The `source` block needs it.
5. **Before delegation:** list every record Registro.br holds for the domain (into `delegation.md`).
6. **First plan:** `terraform init`, then `plan -out=tfplan`. Read it, record the verdict, then
   `apply tfplan` (AC2).
7. **Registro.br:** set the two `name_servers` the apply outputs (DNSSEC off there), then wait until
   Cloudflare shows the zone active and Pages shows the custom domain active (AC1).
8. **Deploy hook:** Pages → `zorzo-site` → Settings → Builds → Deploy hooks, name `zorzo-api-domain`,
   branch `main`. Store the URL as zorzo-api's Actions secret `PAGES_DEPLOY_HOOK_URL`, never in a file
   (AC4).
9. **Checks:** a preview pull request and a domain-folder merge (AC4), the WAF burst (AC5), and the
   clean-checkout plan (AC2).

## Files and interfaces

zorzo-api:

- `infra/terraform/versions.tf`, `providers.tf`, `variables.tf`, `zone.tf`, `waf.tf`, `pages.tf`, `outputs.tf`
  (new): the resources above.
- `infra/terraform/.terraform.lock.hcl` (new, committed) and `infra/terraform/.env.example` (new: the
  variable names, no values).
- `infra/AGENTS.md` (new):
  - "Commands": loading the env, then plan, apply, and the output of the name servers;
  - the token scopes per task;
  - "Full verification": `terraform fmt -check -recursive`, `init -backend=false`, `validate`.
- `.github/workflows/site-rebuild.yml` (new).
- `.github/workflows/ci.yml`: a `terraform` job (`hashicorp/setup-terraform` at a release at least two weeks
  old, Terraform 1.17.2, fmt, init without a backend, validate).
- `.gitignore`: `.terraform/`, `*.tfstate`, `*.tfstate.*`, `tfplan`.
- If the first open question is approved, `AGENTS.md` "Secrets, costs and dependencies".
- This folder: `delegation.md`, `terraform-plans.md`, `pages-deploys.md` (records).

The `.github/`, `infra/` and possible `AGENTS.md` changes make the zorzo-api PR high risk, so the owner names
it.

zorzo-site:

- `functions/api/[[path]].js`, `functions/dash/[[path]].js`, `functions/data/[[path]].js` (new):
  `export { unwired as onRequest } from "../../edge/unwired.js"`.
- `edge/unwired.js` (new): `unwired(context) → Response`, the `503` above.
- `public/_routes.json` (new). `wrangler.toml` (new). `.node-version` (new).
- `src/pages/404.astro`, `src/pages/pt/404.astro` (new), with the strings in `src/i18n/{en,pt}.json`.
- `tests/edge/runtime.mjs`, `tests/edge/serve.mjs`, `tests/edge/routes.test.mjs` (new).
- `tests/e2e/edge-offline.spec.ts` (new).
- `playwright.config.ts`: a second web server (`node tests/edge/serve.mjs`) and an `edge` project that runs
  only `edge-*.spec.ts`. The default project ignores them.
- `package.json`:
  - `wrangler` 4.167.0 in devDependencies;
  - the script `test:edge` (`node --test tests/edge/`, which needs `dist-test/` from `npm run build:test`).
- `.github/workflows/ci.yml`: `npm run build:test` before `npm run test:edge`, with
  `WRANGLER_SEND_METRICS=false`.
- `.gitignore`: `.wrangler/`.
- `docs/lld.md`: a new section "Edge function" (structure, `_routes.json`, `wrangler.toml`, the test seam) and
  "Stack" (wrangler).
- `AGENTS.md` "Commands": `npm run test:edge`.

## Existing tests that change

None. The existing Playwright tests stay in the default project against `tools/serve.py`. The edge suite is
added beside them.

## Data change

None.

## Documents updated

- `docs/hld.md`, section "9. Deployment and environments" (Production): the Cloudflare side is one Terraform
  with its state in a private R2 bucket, applied from the owner's machine. No CI job or server holds a token
  that can change the edge.
- `docs/lld.md`, "Where each fact lives": two rows, one for the edge resources (`infra/terraform/`,
  `infra/AGENTS.md`) and one for the edge function's code and config (zorzo-site `functions/`, `edge/`,
  `public/_routes.json`, `wrangler.toml`).
- `docs/lld.md`, section 3 "Security", edge access (`planned`, detailed):
  - the three prefixes, bare included, through `_routes.json`;
  - the `503` of an unwired route;
  - the rule that backend routes forward only on the host `zorzo.dev.br`, because `*.pages.dev` skips the
    WAF.
- `docs/lld.md`, section 5 "Published data", FAQ and career narrative: the rebuild names its workflow
  (`site-rebuild.yml`) and trigger path (`domains/zorzo/src/domain_zorzo/**`).
- `docs/lld.md`, section 9, `WAF_RATE_LIMIT`: still to be set by F05-T05, with the Terraform's provisional 20
  marked as such.
- `docs/lld.md`, section 9, environment variables: `CLOUDFLARE_API_TOKEN`, `TF_VAR_account_id`, the state
  backend's `AWS_*` and `PAGES_DEPLOY_HOOK_URL`.
- `docs/lld.md`, section 10, "Edge pieces that don't exist locally" (existing, rule changed in place): the
  edge function now runs locally in zorzo-site's edge tests, in `wrangler pages dev`.
