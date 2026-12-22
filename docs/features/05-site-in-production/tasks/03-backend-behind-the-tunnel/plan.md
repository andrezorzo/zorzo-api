# Plan for F05-T03: Backend live behind the Tunnel

Task: [task.md](task.md) · Spec: [spec.md](../../spec.md) · PRD: [prd.md](../../prd.md)

Blocked by F05-T02, which has an approved plan and no code yet. The owner waived the stop, so this plan builds
on T02's plan:

- the one Terraform root in `infra/terraform/`, its state in R2, applied only from the owner's machine with
  `infra/terraform/.env`;
- the edge function's entries `functions/{api,dash}/[[path]].js`, which this task points at `edge/backend.js`;
- `_routes.json`, kept as it is;
- the host rule (forward only when the host is `SITE_HOST`, else `503`);
- `wrangler.toml` as the owner of the function's runtime config;
- the test seam `tests/edge/runtime.mjs` `startEdge({ site, args })`;
- `infra/.env` as the VPS's env file.

The code goes to two places:

- **zorzo-api:** the provisioning script, the production compose, the Terraform for the Tunnel and Access, the
  client IP change and its tests, and the slow-stream fake.
- **zorzo-site:** `edge/backend.js`, its tests, and the front's `524` and `530`, in a PR merged after T02's.

The production records go in this folder. ADRs 0018 and 0019 are what this task carries out.

F05-T04 is planned beside this task. It owns the R2 buckets, `/data/*` in `edge/data.js`, the backup and the
restore test. This plan leaves those alone and gives T04 one hook: the provisioning script installs every unit
in `infra/systemd/`.

## What is known

Checked on 2026-12-08, in the package code or the official docs as noted:

- **Releases at least two weeks old:**
  - `cloudflare/cloudflared` **2026.11.2** (2026-11-23, GitHub releases and Docker Hub; 2026.12.0 came out
    2026-12-03). Its multi-arch digest is
    `sha256:55c7e3e8d89d5e8d20b75a82f3602cbf98e06db406e73e282073cfdc5a9a3af6`.
  - Hono **4.13.20** (2026-11-22), read for its proxy helper only.
  - wrangler 4.167.0 and the Cloudflare provider 5.29.0 stay as T02 pinned them.
- **cloudflared 2026.11.2, read in its source at the tag:**
  - `tunnel run` reads its token from `TUNNEL_TOKEN` (`cmd/cloudflared/tunnel/subcommands.go`).
  - It flushes every write of a `text/event-stream` response (`connection/connection.go`,
    `flushableContentTypes`).
  - An ingress rule's `path` is a regular expression matched against the decoded path (`ingress/ingress.go`), so
    `/dash/%61dmin/` matches a rule for `/dash/admin`.
  - `http_status:<code>` answers without an origin.
  - The image is distroless and runs as `nonroot` (`Dockerfile`).
- **Provider 5.29.0 docs** (`docs/` at the tag):
  - `cloudflare_zero_trust_tunnel_cloudflared` takes `config_src = "cloudflare"` for a remotely managed tunnel.
  - `cloudflare_zero_trust_tunnel_cloudflared_config` holds the ingress list (`hostname`, `path`, `service`,
    `http_status:404`). Its `origin_request.access` (`required`, `team_name`, `aud_tag`) makes `cloudflared`
    refuse a request that lacks Access's signed token.
  - The data source `cloudflare_zero_trust_tunnel_cloudflared_token` returns the token, marked sensitive.
  - `cloudflare_zero_trust_access_service_token` returns `client_id` and a sensitive `client_secret`. Its
    `duration` defaults to one year, and `forever` makes a token that doesn't expire. Raising
    `client_secret_version` rotates the secret.
  - `cloudflare_zero_trust_access_application` (`type = "self_hosted"`, `destinations`,
    `service_auth_401_redirect`) exposes `aud`.
  - `cloudflare_zero_trust_access_policy` takes `decision = "non_identity"` with an `include` of
    `service_token`.
- **wrangler 4.167.0, read in its package:**
  - In `pages dev`, a `--binding KEY=VALUE` wins over the same name in `wrangler.toml`'s `[vars]`
    (`getBindings$1` spreads the CLI bindings last).
  - `pages secret put` reads the value from stdin when stdin isn't a terminal. It defaults to the
    `production` environment. It PATCHes only that variable into `deployment_configs`, carrying over the
    project's `wrangler_config_hash`, so it doesn't fight `wrangler.toml`.
- **miniflare 5.20261123.0-beta** (the build wrangler 4.167.0 pins), read in its package:
  - The local runtime sets `CF-Connecting-IP` from the socket only when the request has none, so a test can
    send its own.
  - It strips `CF-Connecting-IP` from the function's outbound fetches.
  - The Cache API is on by default (`dev.cacheAPI ?? true`) and honors `max-age`, through
    `http-cache-semantics`.
- **Cloudflare docs:**
  - **HTTP headers:** on a same-zone Worker subrequest, `CF-Connecting-IP` reflects `x-real-ip`, which the
    Worker can change. On a cross-zone one it is the Worker's address `2a06:98c0:3600::103`.
  - **WAF rate limiting:** Free allows one rule that matches only on the path and verified bots. Its
    troubleshooting page says same-zone Worker subrequests may be counted as separate requests, and the fix it
    gives (`cf.worker.upstream_zone`) is a field Free's rule can't use.
- **The repository today:**
  - `client_ip.py` reads `CloudFront-Viewer-Address` (`ip:port`); `test_gate.py` and `test_client_ip.py` send it.
  - `infra/systemd/` holds three services and their timers. Each refuses to run without a `COMPOSE_FILE`
    drop-in, and each runs from `/opt/zorzo-api`.
  - `tests/infra/` already checks the local compose file and the units by parsing them.
  - The front (`assets/js/data/api.js` on zorzo-site's `main`, `src/scripts/` after T01) takes the offline
    state on `502`, `503` and `504` for a question. Any non-2xx health check reads as offline already.
- **Not verified, checked at implementation or in production:**
  - whether Cloudflare treats the function's request to `backend.zorzo.dev.br` as same-zone (a Pages project on
    a custom domain of the zone). It decides what `CF-Connecting-IP` holds on that request (moot, decision
    below) and whether the WAF counts it (measured, AC2);
  - whether a `cloudflare_zero_trust_tunnel_cloudflared` with `config_src = "cloudflare"` needs a
    `tunnel_secret`. If it does, it comes from `hashicorp/random`'s `random_bytes`, pinned at a release at least
    two weeks old;
  - whether Cloudflare Zero Trust's Free plan asks for a payment method at signup;
  - whether Cloudflare's edge buffers a `text/event-stream` answer a function passes through (AC6 proves it);
  - the exact names of the new token permission groups in the dashboard;
  - whether Contabo's Ubuntu 26.04 image takes an SSH key for root at order time, and whether its
    `sshd_config.d` has a file that turns passwords on. The script checks `sshd -T` either way.

## Criteria

### AC1

**Mark:** human review.

**Scenario:** Given `provisioning.md` in this folder, when the reviewer reads it, then it shows:

- the VPS's plan, region and image;
- both runs of `infra/provision.sh` (before and after the env file), with their summary output;
- `docker compose ps` with every long-running service up;
- `sudo ufw status verbose`, showing deny incoming and only `22/tcp` limited;
- `ss -tlnp` on the VPS, where only `sshd` listens on a public address and `docker-proxy` only on
  `127.0.0.1:8002`;
- from the owner's machine, `nmap -Pn -p-` of the IPv4 and IPv6 addresses and `nmap -Pn -sU --top-ports 100`
  of the IPv4 one, with only `22/tcp` open;
- an SSH login with a password and one as `root` both refused (`Permission denied (publickey)`);
- `systemctl list-timers 'zorzo-*'` with every timer in `infra/systemd/` enabled.

Supporting checks, not the proof:

- `tests/infra/test_compose_production.py` (new) checks the production compose file:
  - no published port but the admin's on `127.0.0.1`;
  - `restart: unless-stopped` on every long-running service and `"no"` on `migrate`;
  - the start order;
  - `TUNNEL_TOKEN` only in `cloudflared`;
  - `APP_ENV=production` in every app;
  - the file renders with `docker compose config`.
- The zorzo-api CI runs `shellcheck infra/provision.sh`.

### AC2

**Mark:** human review.

**Scenario:** Given `edge-access.md` and `terraform-plans.md` in this folder, when the reviewer reads them, then:

- `terraform-plans.md` holds the reviewed plan of `tunnel.tf`, `access.tf` and any `pages.tf` change, with the
  owner's verdict and date, as T02's AC2 does for its own;
- `edge-access.md` shows:
  - `curl -sS -i https://backend.zorzo.dev.br/api/healthz` answering `401` from Access, with no token and with
    a made-up `CF-Access-Client-Id` and `CF-Access-Client-Secret`;
  - the same path through `https://zorzo.dev.br/api/healthz` answering `200` with the API's health body;
  - the WAF count: a burst of `waf_rate_limit + 5` requests to `https://zorzo.dev.br/api/healthz` within
    10 s from one address, and the request number at which `429` starts. If that number is about half the
    limit, a forwarded request counts twice;
  - one request from a second address (the phone on mobile data) answering `200` while the first is blocked,
    so the bucket is the visitor's, not one shared by every visitor.

### AC3

**Mark:** integration test.

**Scenario:** Given the fixture build served by Pages' local runtime with `edge/backend.js`, bound with
`SITE_HOST=127.0.0.1`, `BACKEND_ORIGIN` pointing at a fake upstream on `127.0.0.1`, and test values for
`ACCESS_CLIENT_ID` and `ACCESS_CLIENT_SECRET`:

- **Forwarding:**
  - when a client sends `POST /api/v1/ask` with a JSON body, `CF-Connecting-IP: 203.0.113.7`, its own
    `Visitor-IP: 198.51.100.1`, a cookie and an `Authorization` header, then the upstream receives:
    - the same method, path, query and body;
    - `CF-Access-Client-Id` and `CF-Access-Client-Secret` with the test values;
    - `Visitor-IP: 203.0.113.7`;
    - `Accept`, `Accept-Language` and `Content-Type` as sent, and no cookie, `Authorization` or
      `CF-Connecting-IP`;
  - the client gets the upstream's status, headers and body.
  - The same holds for `GET /api/healthz` and `GET /dash/t/<uuid>?lang=pt`.
- **Streaming:** when the upstream answers `text/event-stream`, writes one event, and writes the next only
  after the client has read the first, then the client reads each event as it is written. A quiet gap of a
  few seconds between events doesn't end the stream.
- **Body cap:** a body of `MAX_BODY_BYTES + 1` bytes, with `Content-Length` and sent chunked without it, answers
  `422` with `{"error": {"code": "invalid_input", ...}}`, and the upstream receives nothing. A body of exactly
  `MAX_BODY_BYTES` is forwarded.
- **The `/dash/*` cache:**
  - two `GET /dash/?lang=pt&window=7` within the page's `max-age` reach the upstream once;
  - a different path, `lang` or `window` reaches it again;
  - `?window=7&lang=pt&x=1` shares the entry of `?lang=pt&window=7`, and the upstream receives
    `?lang=pt&window=7`;
  - after `max-age` it reaches the upstream again;
  - an answer without `public` and a `max-age` (the plain-text 404), a `POST` and any `/api/*` answer are never
    cached.
- **Refusals:**
  - on another host (`SITE_HOST=zorzo.dev.br`, the file's value) or with no Access secrets bound, `/api/*` and
    `/dash/*` answer `503` with the unwired body, and the upstream receives nothing;
  - with the upstream down, the answer is `502` with `{"error": {"code": "unavailable", ...}}`;
  - an upstream `530` reaches the client as `530`.

**Planned test:** integration, `zorzo-site/tests/edge/backend.test.mjs` (new, `node:test`, `startEdge` with
`--binding` args, and a fake upstream in `tests/edge/upstream.mjs` that records each request and scripts its
answers):

- "forwards the backend routes with the Access token and the visitor's address only";
- "passes a streamed answer through event by event";
- "refuses a body over MAX_BODY_BYTES without forwarding it";
- "caches a dashboard page by path, lang and window for its max-age";
- "never caches an answer without a public max-age, a POST or an API answer";
- "answers 503 on another host or without the Access secrets";
- "answers 502 when the Tunnel can't be reached and passes Cloudflare's errors through".

### AC4

**Mark:** integration test and document.

**Scenario:** Given the API with `APP_ENV=production` in the gate tests:

- when a question carries `Visitor-IP: 198.x.y.z`, then the rate limit counts that address, and two addresses
  count apart;
- with an IPv6 address, the `/64` rule still holds;
- when the header is missing, or only `CloudFront-Viewer-Address` is sent, then the answer is `503 unavailable`
  with the `viewer_address_missing` error log;
- when it isn't a bare address (`203.0.113.7:4431`, `not an address`), it is refused in any environment;
- with `APP_ENV=local` and no header, the socket peer is used.

The document part, zorzo-api LLD "Security", took the new rule in this plan's commit ("Documents updated").

**Planned test:**

- e2e of the API, `tests/api/test_gate.py`: `asking()` sends `Visitor-IP`. The changed case is "refuses without
  a visitor address in production", and the new one is "refuses CloudFront's header in production".
- Unit, `tests/core/test_client_ip.py`: "reads the visitor address header" (IPv4, IPv6), "refuses a value that
  isn't a bare address" and "falls back to the socket only locally".

### AC5

**Mark:** Playwright test and document.

**Scenario:** Given the built site, when a question's request answers `524` or `530`, then the page goes
offline as it does for `502`, `503` and `504`. zorzo-api's LLD "Front against the API" took the change in this
plan's commit, and zorzo-site's `docs/lld.md` ("Front against the API" reactions) takes it in the code PR.

**Planned test:** Playwright, `zorzo-site/tests/e2e/health.spec.ts`: the loop "an unavailable API (status)
goes offline" over `502, 503, 504, 524, 530`.

### AC6

**Mark:** human review.

**Scenario:** Given `stream-check.md` in this folder, when the reviewer reads it, then it shows the slow fake
stream and a real question.

The slow fake stream comes from the `slow-stream` service, which stands in for the API for the check (decision
below). It sends six events 25 s apart, with only `: ping` every `PING_INTERVAL` between them, about 150 s in
all. The record shows:

- a reader run in the browser's console on `https://zorzo.dev.br/` (the snippet is in the record), logging each
  event with the time it arrived and the `sent_at` the fake wrote in it;
- every event arriving within 1 s of `sent_at` and about 25 s after the one before, and the stream ending with
  the last event, not cut;
- the same through `curl -sN` with a timestamp per line.

For the real question, the record shows one asked on `https://zorzo.dev.br/` with its steps appearing one by
one (screenshots taken while it streams, or a short screen recording), and the trace link opening
`/dash/t/<id>`.

The task's PR then closes the HLD's open question on SSE through the edge function and the Tunnel, pointing at
this record.

### AC7

**Mark:** human review.

**Scenario:** Given `edge-access.md`, when the reviewer reads it, then:

- `curl -sS -o /dev/null -w '%{http_code}'` of `https://zorzo.dev.br/dash/admin/`,
  `https://zorzo.dev.br/dash/admin/login/` and `https://zorzo.dev.br/dash/%61dmin/` each answer `404`;
- through `ssh -L 8002:127.0.0.1:8002 zorzo@<vps>`, `http://127.0.0.1:8002/dash/admin/login/` answers `200`;
- `tunnel.tf`'s ingress puts the `/dash/admin` rule before the `/dash` one.

Supporting check, not the proof: the existing `tests/dashboard/test_admin.py`
"the public dashboard has no admin" keeps passing.

## Contract

The API's routes keep their shape. One request header changes, and the edge gains its forwarding.

### `POST /api/v1/ask` · changed

| Item | Before | After |
| --- | --- | --- |
| Header read | `CloudFront-Viewer-Address`, `ip:port` | `Visitor-IP`, a bare IPv4 or IPv6 address |
| `503 unavailable` | Header missing in production | Header missing in production, `CloudFront-Viewer-Address` alone included |
| Refused anywhere | A header that doesn't parse as `ip:port` | A value that isn't a bare address |

### `ANY /api/*`, `/dash/*` on `zorzo.dev.br` · edge function · changed (was `503`, from T02)

| Item | What it is |
| --- | --- |
| Authentication | Public. The function adds the Access token |
| Forwarded to | `BACKEND_ORIGIN` with the same method, path and body. The query is kept on `/api/*`; on `/dash/*` only `lang` and `window` are kept, in that order |
| Headers forwarded | `Accept`, `Accept-Language`, `Content-Type`, plus `CF-Access-Client-Id`, `CF-Access-Client-Secret` and `Visitor-IP` (from `CF-Connecting-IP`) |
| Response | The upstream's status, headers and body, the body streamed. A `/dash/*` `GET` may come from the edge cache within its `max-age` |
| Errors | `422 invalid_input` for a body over `MAX_BODY_BYTES`. `502 unavailable` when the Tunnel's hostname can't be reached. `503 unavailable`, T02's unwired body, on another host or with no Access secrets. Cloudflare's `524` and `530` pass through |

### `https://backend.zorzo.dev.br/*` · the Tunnel's hostname · new

| Item | What it is |
| --- | --- |
| Authentication | Cloudflare Access, the edge function's service token only. Any other request gets `401` from Access, and `cloudflared` also requires Access's signed token |
| Routing (in order) | `/dash/admin` and below → `404`. `/api` and below → `http://api:8000`. `/dash` and below → `http://dashboard:8001`. Anything else → `404` |

## Contract verification

- `Visitor-IP` read, refused in production without it, malformed refused: AC4.
- The forwarding, its headers, the stream, the body cap, the `/dash/*` cache, the `503`, the `502` and the
  pass-through of Cloudflare's errors: AC3.
- `401` on the Tunnel's hostname without the token, and `200` through `zorzo.dev.br`: AC2.
- `404` on `/dash/admin`: AC7. The catch-all `404` needs no criterion: no public path reaches it, since the
  function forwards only `/api/*` and `/dash/*`, and Access refuses anyone else first.

## Decisions

**Libraries before our code**, one verdict per piece:

- **Forwarding in the edge function:** plain `fetch`, returning `new Response(upstream.body, upstream)`. The
  runtime pipes the body without our code touching each chunk, so the stream costs no CPU time against
  Free's 10 ms.
  - Hono's `hono/proxy` (read in 4.13.20) is `fetch` plus header cleanup. It forwards every request header
    unless told otherwise, where this task needs an allowlist. It drops `Accept-Encoding` and
    `Content-Encoding`, and it has no body cap or cache. It would add Hono for about ten lines, so it is not
    added.
- **The `/dash/*` cache:** the Workers Cache API (`caches.default`), which is built in. It honors the stored
  answer's `Cache-Control`, and the local runtime runs it too, as checked above. No library covers more.
- **The body cap:** our own reader over `request.body`, about fifteen lines. The runtime has no cap setting
  for a function.
- **The Tunnel's connector:** `cloudflare/cloudflared:2026.11.2@sha256:55c7e3e8…` as a compose service, run with
  `tunnel --no-autoupdate run` and `TUNNEL_TOKEN`. It is remotely managed, so its ingress lives in
  `tunnel.tf`, where the owner reviews it in the plan.
  - Not used: a locally managed tunnel, which needs a credentials file and a `config.yml` on the VPS instead of
    one token, and puts the ingress outside Terraform's review.
  - Not used: `cloudflared` installed on the host as a systemd service, a second lifecycle beside compose.
- **Provisioning:** one idempotent bash script, `infra/provision.sh`, that can be run again any time.
  - Not used: Ansible, a control-node toolchain and an inventory for one machine.
  - Not used: cloud-init user data. Contabo's support for it is unverified, and it runs once, so it can't
    resync the units.
  - Docker comes from Docker's own apt repository and signing key. Its convenience script (`get.docker.com`)
    is one Docker's docs say not to use in production.
- **Firewall:** `ufw`, Ubuntu's own front end. Docker's published ports skip `ufw`'s rules (Docker docs,
  "Packet filtering and firewalls"), so the production compose publishes no port but the admin's on
  `127.0.0.1`. That rule is the one AC1's tests and scan check.
  - fail2ban is not added: SSH takes keys only, and `ufw limit` slows guessing.
- **The slow-stream fake:** about thirty lines of Starlette's `StreamingResponse` in `tools/slow_stream.py`,
  run with the API image's uvicorn, so there is no new dependency.

**The client IP header** (decision owned):

- The header is **`Visitor-IP`**: a bare address, which the function sets from the visitor's `CF-Connecting-IP`
  and which replaces any value the visitor sent.
- Why the API doesn't read `CF-Connecting-IP` straight:
  - On the function's request to the Tunnel's hostname, Cloudflare sets `CF-Connecting-IP` for that request.
    On a cross-zone request it is the Worker's address, the same for every visitor. On a same-zone one it comes
    from `x-real-ip`, which the function can change. Which case applies to a Pages project on the zone's custom
    domain is unverified.
  - Either way, the API would trust a header whose meaning depends on how Cloudflare classifies the request.
    `Visitor-IP` is written only by the function, and the Access token vouches for everything the function
    sends.
- Why this name:
  - A name of our own collides with nothing that Cloudflare, `cloudflared` or a browser sets. `X-Forwarded-For`
    gets Cloudflare's appends, and `True-Client-IP` is Cloudflare's Enterprise header.
  - It has no `X-` prefix (RFC 6648), and "visitor" is the documents' word.
- **In the API:**
  - `client_ip.VIEWER_HEADER` becomes `visitor-ip`, and `viewer_ip` parses a bare address with
    `ipaddress.ip_address`. The `ip:port` and `%scope` handling goes, since CloudFront is gone.
  - The rest stays: the `/64`, the IPv4-mapped rule, the daily HMAC, the `viewer_address_missing` log and the
    production refusal.
  - The comments in `gate.py` and `__main__.py` that name CloudFront change with it.

**The edge function's backend routes** (in zorzo-site, consuming T02's structure):

- `functions/api/[[path]].js` and `functions/dash/[[path]].js` export `onRequest` from `edge/backend.js`.
- `edge/backend.js` exports `backend(context) → Promise<Response>`, which does, in order:
  1. **The host rule:** if the request's `hostname` isn't `env.SITE_HOST`, or `env.ACCESS_CLIENT_ID` or
     `env.ACCESS_CLIENT_SECRET` is empty, it returns T02's `unwired(context)`.
  2. **The URL:** `env.BACKEND_ORIGIN` plus the request's path. The query is kept on `/api/*`. On `/dash/*` it
     keeps only `lang`, then `window`. That URL is also the cache key.
  3. **The cache:** on a `GET` under `/dash/`, a hit in `caches.default` is returned as is.
  4. **The body cap:** a method other than `GET` and `HEAD` has its body read up to `MAX_BODY_BYTES + 1` bytes.
     A `Content-Length` over the cap is refused before reading. A body over the cap answers `422` with the
     "Errors" body: code `invalid_input`, message "The request body is too large.", `trace_id` null,
     `Cache-Control: no-store`. The front reads that as it reads the API's own `422`.
  5. **The headers:** the allowlisted ones, plus `CF-Access-Client-Id`, `CF-Access-Client-Secret` and
     `Visitor-IP`. If the request has no `CF-Connecting-IP`, there is no `Visitor-IP`, and the API refuses in
     production.
  6. **The fetch:** with `redirect: "manual"` and `signal: request.signal`, so a visitor who leaves cancels it.
     If `fetch` throws, it answers `502` with the "Errors" body (`unavailable`, "The backend can't be
     reached.") and `Cache-Control: no-store`.
  7. **The cache put:** a `GET` under `/dash/` whose answer's `Cache-Control` has `public` and a `max-age`
     above zero, and that has no `Set-Cookie`, is put in the cache under the key with `context.waitUntil`.
  8. **The answer:** `new Response(upstream.body, upstream)`, with status and headers unchanged.
- `MAX_BODY_BYTES = 8192` is a named constant at the top of `edge/backend.js`. Its comment names zorzo-api's
  LLD "Values and configuration" and `limits.yaml`'s `max_body_bytes`, to change together, as `api.js` does
  for `SESSION_TTL`. The API's own cap stands behind it, so a drift only changes which layer refuses.
- **`wrangler.toml` `[vars]`:** `SITE_HOST = "zorzo.dev.br"` and
  `BACKEND_ORIGIN = "https://backend.zorzo.dev.br"`. The secrets are not in the file (below).
- **Tests:** they pass `--binding SITE_HOST=127.0.0.1`, `--binding BACKEND_ORIGIN=http://127.0.0.1:<port>`
  and the two test secrets through `startEdge`'s `args`. That works because `--binding` wins over `[vars]`, as
  checked. T02's `routes.test.mjs` keeps answering `503` on `/api` and `/dash`, since its host `127.0.0.1` isn't
  the file's `SITE_HOST`.

**Terraform** (consuming T02's layout):

- **`tunnel.tf`:**
  - `cloudflare_zero_trust_tunnel_cloudflared.backend`: `name = "zorzo-backend"`, `config_src = "cloudflare"`.
  - `cloudflare_zero_trust_tunnel_cloudflared_config.backend`: the four ingress rules of the contract, on the
    hostname `"${var.backend_subdomain}.${var.zone_name}"`, in that order. `origin_request.access` is
    `{ required = true, team_name = var.access_team_name, aud_tag = [cloudflare_zero_trust_access_application.backend.aud] }`.
  - A proxied `CNAME` `cloudflare_dns_record.backend` to `<tunnel id>.cfargotunnel.com`.
  - The data source `cloudflare_zero_trust_tunnel_cloudflared_token.backend`, and the output `tunnel_token`,
    `sensitive = true`.
- **`access.tf`:**
  - `cloudflare_zero_trust_access_service_token.edge`: `name = "zorzo-edge-function"`,
    `duration = "forever"`.
  - `cloudflare_zero_trust_access_policy.edge_only`: `decision = "non_identity"`, including only that token.
  - `cloudflare_zero_trust_access_application.backend`: `type = "self_hosted"`, one public destination (the
    hostname), that policy, `service_auth_401_redirect = true` (a refusal is a `401`, not a redirect to a login
    page) and `app_launcher_visible = false`.
  - The outputs `access_client_id` and `access_client_secret`, both `sensitive = true`.
- **Why the token doesn't expire:** with the one-year default, the site goes offline silently on the token's
  birthday. `forever` plus a rotation by `client_secret_version` (with `previous_client_secret_expires_at`
  as the overlap) puts the change in the owner's hands. The token lives only in the state bucket and in the
  Pages project's production secrets.
- **Variables:**
  - `backend_subdomain`, default `"backend"`;
  - `access_team_name`, with no default, from `TF_VAR_access_team_name` in `infra/terraform/.env`. The team name
    is not secret, but it is the account's, like `account_id`.
- **`pages.tf`:** `wrangler pages secret put` writes into the project's `deployment_configs`, so T02's
  `ignore_changes` on `deployment_configs` (its "if the plan drifts" clause) is certain now. If T02's code
  doesn't have it yet, this task adds it, with the reason in a comment.
- **`infra/AGENTS.md`:**
  - the token scopes this task adds: Account, Cloudflare Tunnel Edit; Account, Access: Apps and Policies Edit;
    Account, Access: Service Tokens Edit. The names are checked in the dashboard.
  - the commands that move the outputs (owner steps 7 and 8). Neither prints a secret.
- **The WAF and the function's request:** Free's one rate limiting rule matches only on the path. The
  function's request to `backend.zorzo.dev.br/api/…` has a path under `/api/`, and the docs say a same-zone
  subrequest may be counted.
  - AC2's record measures it. If a visitor's request counts twice, the LLD's `WAF_RATE_LIMIT` line says so
    and F05-T05 sets the value with that factor.
  - If one bucket is shared by every visitor (AC2's second address blocked too), the launch stops there and the
    owner chooses the fix. The candidates are Workers VPC (a binding to the Tunnel with no public hostname, if
    Pages Functions can use it), or the rule removed until a paid plan.

**The production compose** (decision owned): `infra/compose.production.yaml`, a file of its own and not an
override of `compose.yaml`. The units' `COMPOSE_FILE` names one file, and production differs in almost every
service: no published ports, `APP_ENV`, secrets, restart policies and a new service.

- **`name: zorzo`, and the services:** `postgres`, `migrate`, `ollama`, `api`, `dashboard`, `dashboard-admin`,
  `cloudflared`; `ingest` and `evals` under their profiles, as locally; `slow-stream` under the profile
  `streamcheck`.
- **Images:** each app service has the local file's `build` plus
  `image: ${IMAGE_REPO:-zorzo-api}/<target>:${IMAGE_TAG:-local}`. This task builds on the VPS
  (`docker compose build`). F05-T05 points `IMAGE_REPO` at GHCR, sets `IMAGE_TAG` and pulls instead.
  `postgres` and `ollama` keep the local file's pinned images, and `cloudflared` is pinned by digest.
- **Restart and start order** (LLD "Open questions", closed):
  - `restart: unless-stopped` on `postgres`, `ollama`, `api`, `dashboard`, `dashboard-admin` and `cloudflared`;
    `migrate` has `restart: "no"`.
  - On `up`, `migrate` waits for Postgres to be healthy, and `api`, `dashboard` and `dashboard-admin` wait for
    `migrate` to complete. `api` also waits for `ollama` to start, and `cloudflared` for `api` and `dashboard`
    to start.
  - After a reboot Docker starts the containers without the compose order. An API that fails fast on a
    Postgres not yet ready is started again by its policy, and `migrate` doesn't run again, since the schema
    is already applied.
  - No healthcheck gates `cloudflared`: until the API answers, the Tunnel gets `502` and the front shows
    offline, which is the behavior the documents already promise.
- **Ports:** only `dashboard-admin`'s `127.0.0.1:8002:8002`, for the SSH tunnel. Postgres and Ollama publish
  nothing (`docker compose exec` reaches them).
- **Secrets per service:** each service gets only its own variables, through `environment:` interpolated from
  `infra/.env`, as the local file does, never `env_file:`, which would hand every secret to every container.
  `TUNNEL_TOKEN` reaches only `cloudflared`, required (`:?`). Every secret the apps need in production is
  required the same way, so `docker compose config` fails before a half-configured start.
- **Per service:**
  - `APP_ENV: production` everywhere, and `MODELS_FILE: config/models.yaml`.
  - `api`: `HOST: 0.0.0.0` (the compose network only), and the real `TURNSTILE_SECRET` from the file.
  - `dashboard`: `DJANGO_ALLOWED_HOSTS: backend.zorzo.dev.br`. `dashboard-admin`:
    `localhost,127.0.0.1`.
  - Both dashboard services: `DJANGO_SECRET_KEY`.
- **Logs:** the provisioning script sets Docker's default log driver to `journald` (`/etc/docker/daemon.json`),
  where the LLD says the JSON lines go. journald's own size cap keeps the disk from filling, which Docker's
  default `json-file` driver doesn't, since it has no rotation.
- **`infra/.env.production.example`:** every variable the production compose reads, with no values, and a
  comment per group. The VPS's file is `infra/.env`, as T02 decided.

**The provisioning script** (decision owned): `infra/provision.sh`, run as root on a fresh Contabo Cloud
VPS 4 with Ubuntu 26.04 LTS (supported to 2031, and the OS Docker's apt repository, `resolute`, and Contabo both
offer; 24.04 until the owner's change of 2026-12-22, for two more years of support and a newer image).
Its interface is `sudo /opt/zorzo-api/infra/provision.sh`, with `set -euo pipefail`. Each step leaves alone
what is already right:

1. It checks it runs as root on Ubuntu 26.04, from `/opt/zorzo-api`.
2. **Packages:** `apt-get update` and `upgrade`; `ca-certificates`, `curl`, `git`, `ufw` and
   `unattended-upgrades`, with security updates on.
3. **Docker:** from Docker's apt repository (`docker-ce`, `docker-ce-cli`, `containerd.io`,
   `docker-compose-plugin`), with `daemon.json` setting `"log-driver": "journald"`.
4. **The user `zorzo`:**
   - created with the groups `docker` and `sudo`;
   - given root's `authorized_keys` if it has none;
   - asked for its sudo password once (`passwd`), in a terminal, when it has none.

   The script stops before step 5 if `zorzo` has no key. The `docker` group is root on the machine, and that is
   accepted: there is one operator.
5. **SSH:** `/etc/ssh/sshd_config.d/00-zorzo.conf` holds `PermitRootLogin no`, `PasswordAuthentication no`,
   `KbdInteractiveAuthentication no` and `AuthenticationMethods publickey`.
   - It is named `00-` because sshd keeps the first value it reads, and cloud images ship a later file that
     turns passwords on.
   - The script runs `sshd -t`, reloads, then checks those four values in `sshd -T`, and fails if any differs.
6. **Firewall:** `ufw default deny incoming`, `default allow outgoing`, `limit 22/tcp`, `enable`. IPv6 is
   covered by Ubuntu's default `IPV6=yes`, and `cloudflared`'s outbound QUIC needs no rule.
7. **The checkout and the env file:**
   - `/opt/zorzo-api` is made owned by `zorzo`.
   - If `infra/.env` is missing, the script prints the next owner step and exits `0`: phase one is done.
   - Otherwise it sets the file to `zorzo:zorzo` with mode `0600`, and `docker compose config -q` must pass.
8. **The stack:**
   - `docker compose build`, then `up -d`;
   - `ollama pull` of `EMBED_MODEL_TAG` (default `bge-m3:567m`) inside the `ollama` container.
9. **The units:** every `*.service` and `*.timer` in `infra/systemd/` is copied to `/etc/systemd/system/`.
   - Each service gets a drop-in `<unit>.d/compose.conf` with
     `Environment=COMPOSE_FILE=/opt/zorzo-api/infra/compose.production.yaml`.
   - A `zorzo-*` unit that the folder no longer holds is disabled and removed.
   - Then `daemon-reload`, and `enable --now` for every timer.
   - That is the hook F05-T04 uses: it adds its units to the folder and nothing else.
10. **The summary:** `ufw status`, `docker compose ps` and `systemctl list-timers 'zorzo-*'`.

The first ingest and the admin account are owner steps (below), not the script's: one spends on evals, and the
other types a password.

**The production checks** (records in this folder):

- `provisioning.md` (AC1), `terraform-plans.md` (AC2), `edge-access.md` (AC2, AC7) and `stream-check.md`
  (AC6).
- **The slow stream (AC6):** the `slow-stream` service runs `tools/slow_stream.py` with the API image's
  uvicorn. The script is mounted read-only, since the image doesn't copy `tools/`. The service joins the compose
  network with the alias `api` on port 8000. For the check:
  1. `docker compose stop api`;
  2. `docker compose --profile streamcheck up -d slow-stream`;
  3. the reads from the browser and `curl`;
  4. `docker compose --profile streamcheck rm -sf slow-stream`;
  5. `docker compose start api`.

  `cloudflared`'s `http://api:8000` then reaches the fake with no Tunnel change. The check runs before launch,
  so the few minutes without the API cost nothing.
- **The fake:** any request answers `200 text/event-stream`, then six `event: step` frames with
  `data: {"n": <i>, "sent_at": "<UTC time>"}`, 25 s apart, with `: ping` every 10 s between them.
  `--gap` and `--ping` set the timing, and `tests/tools/test_slow_stream.py` runs its frame generator with
  short times.
- **Turnstile:** the widget's hostnames must include `zorzo.dev.br` before AC6's real question (T02's
  out-of-scope list). It is an owner step in the dashboard, since the widget predates the Terraform.

**Out of scope here:** F05-T04's buckets, `/data/*` and backup units; F05-T05's GHCR images, deploy key,
smoke test, automated ingest, `WAF_RATE_LIMIT` value and monitors; HSTS and DNSSEC (T02's list).

- **The owner runs the first ingest by hand over SSH** (owner's decision, 2026-12-08): AC6 needs a question
  answered in production and no corpus version is active on a new database, while F05-T05's automated ingest
  comes later. In production the ingest can't activate without a linked passing eval run, so the sequence
  is `docker compose -f infra/compose.production.yaml run --rm ingest`, then `rag_evals --version N` in the
  `evals` service, then `run --rm ingest --activate-version N` (corrected 2026-12-08 from a one-step
  `--activate`, which production refuses with `activation_refused`; owner's decision, F05-T05's plan), with the
  local publisher until F05-T04; the eval run calls the paid entry first, a few cents. Owner step 12, with the run's
  output in `stream-check.md`.
- **The nightly eval timer is installed but not enabled until launch** (owner's decision, 2026-12-08): the
  OpenRouter key has little left, and a nightly run spends about US$0.01 on the paid entry with no visitor to
  protect yet. The provisioning script installs every unit in `infra/systemd/` and enables every timer except
  `zorzo-nightly-eval.timer`, named in one constant of the script; F05-T05 enables it at launch and removes
  the exception. Recorded in `provisioning.md` (`systemctl is-enabled` shows it disabled).

## Owner steps outside the repositories

In order. Each is recorded where its criterion says.

1. **SSH key:** an `ed25519` key on the owner's machine, with a passphrase, used only for this VPS.
2. **VPS:** buy a Contabo Cloud VPS 4 in US East with Ubuntu 26.04, with the public key set for root at the
   order (or at a reinstall from the panel's standard images). Note the IPv4 and IPv6 addresses.
3. **Zero Trust:** in the Cloudflare account, turn on Zero Trust's Free plan and pick the team name. Put it in
   `infra/terraform/.env` as `TF_VAR_access_team_name`. A payment method may be asked for; the plan costs
   nothing.
4. **Token scopes:** add this task's three scopes (above) to the Terraform token.
5. **Plan and apply:** `terraform plan -out=tfplan` with `tunnel.tf` and `access.tf`. Read it, record the
   verdict (AC2), then `apply tfplan`.
6. **Turnstile:** add `zorzo.dev.br` to the widget's hostnames.
7. **Pages secrets**, from the zorzo-site checkout, with `infra/terraform/.env` loaded,
   `CLOUDFLARE_ACCOUNT_ID=$TF_VAR_account_id` and `WRANGLER_SEND_METRICS=false`:
   - `terraform -chdir=<zorzo-api>/infra/terraform output -raw access_client_id | npx wrangler pages secret put ACCESS_CLIENT_ID --project-name zorzo-site`;
   - the same for `access_client_secret` into `ACCESS_CLIENT_SECRET`;
   - then a new production deployment (the deploy hook, or "Retry deployment"), since Pages applies secrets
     to new deployments only.
8. **First run on the VPS:**
   - as root: `git clone https://github.com/andrezorzo/zorzo-api /opt/zorzo-api`, then
     `/opt/zorzo-api/infra/provision.sh` (phase one; it asks for `zorzo`'s sudo password);
   - write `/opt/zorzo-api/infra/.env` from `infra/.env.production.example`, typed on the VPS or copied with
     `scp`, never committed;
   - add the Tunnel token without showing it:
     `{ printf 'TUNNEL_TOKEN='; terraform -chdir=infra/terraform output -raw tunnel_token; echo; } | ssh zorzo@<vps> 'cat >> /opt/zorzo-api/infra/.env'`.
9. **Second run:** `sudo /opt/zorzo-api/infra/provision.sh` brings the stack up.
10. **Admin account:** `docker compose -f infra/compose.production.yaml run --rm dashboard-admin python apps/dashboard/manage.py createsuperuser`,
    typed at the prompt.
11. **Checks:** the scan and logins (AC1), the Access and WAF checks (AC2), the admin (AC7).
12. **First ingest** (ingest, eval run, activate; decision above), then the slow stream and the real question
    (AC6).

## Files and interfaces

zorzo-api:

- `infra/provision.sh` (new): the script above.
- `infra/compose.production.yaml` (new) and `infra/.env.production.example` (new).
- `infra/terraform/tunnel.tf`, `infra/terraform/access.tf` (new); `variables.tf` (`backend_subdomain`,
  `access_team_name`); `outputs.tf` (`tunnel_token`, `access_client_id`, `access_client_secret`, all sensitive);
  `pages.tf` (`ignore_changes`, if T02's code lacks it); `.env.example` (`TF_VAR_access_team_name`).
- `infra/AGENTS.md`: this task's token scopes, owner steps 7 and 8's commands, the provisioning commands
  (first run, re-run, the stream check), and `shellcheck infra/provision.sh` in "Full verification".
- `packages/core/src/rag_core/services/client_ip.py`: `VIEWER_HEADER = "visitor-ip"`, and
  `viewer_ip(header, peer, app_env) → str` parsing a bare address.
- `packages/core/src/rag_core/services/gate.py` and `apps/api/src/rag_api/__main__.py`: their comments.
- `tools/slow_stream.py` (new): `frames(events, gap, ping) → AsyncIterator[str]` and an ASGI `app`, with
  `--gap` and `--ping`.
- `tests/infra/test_compose_production.py` (new), `tests/tools/test_slow_stream.py` (new).
- `.github/workflows/ci.yml`: a `shellcheck` step on `infra/provision.sh`, and the compose render covered by the
  new test.
- This folder: `provisioning.md`, `terraform-plans.md`, `edge-access.md`, `stream-check.md` (records).

The `.github/` and `infra/` changes make the zorzo-api PR high risk, so the owner names it.

zorzo-site:

- `edge/backend.js` (new): `backend(context) → Promise<Response>`, with `MAX_BODY_BYTES`.
- `functions/api/[[path]].js`, `functions/dash/[[path]].js`:
  `export { backend as onRequest } from "../../edge/backend.js"`.
- `wrangler.toml`: `[vars]` `SITE_HOST`, `BACKEND_ORIGIN`.
- `src/scripts/data/api.js` (T01's path for `assets/js/data/api.js`): `OFFLINE_STATUS` adds `524` and `530`,
  and its comment names the edge function and Cloudflare instead of CloudFront and Caddy.
- `tests/edge/backend.test.mjs`, `tests/edge/upstream.mjs` (new).
- `tests/e2e/health.spec.ts`: the status loop.
- `docs/lld.md`: "Edge function" (T02's section) gains the backend routes, and "Front against the API" the two
  statuses.

## Existing tests that change

- **`tests/api/test_gate.py`:** `asking()` sends `Visitor-IP: <ip>` instead of
  `CloudFront-Viewer-Address: <ip>:4431`. The production refusal case deletes the new header. Every other case
  keeps its assertions.
- **`tests/core/test_client_ip.py`:** "reads the CloudFront viewer address" becomes "reads the visitor address
  header" with bare addresses. The `ip:port` and `%scope` forms move to the refusal cases.
- **zorzo-site `tests/e2e/health.spec.ts`:** the status loop gains `524` and `530`.
- **zorzo-site `tests/edge/routes.test.mjs` (T02):** unchanged. Its `503` on `/api` and `/dash` now comes from
  the host rule, with the same body and `Cache-Control`.

## Data change

None in the repositories. The first production ingest is an owner step (above).

## Documents updated

- `docs/lld.md`, "Where each fact lives": a row for the VPS provisioning and the production stack
  (`infra/provision.sh`, `infra/compose.production.yaml`, `infra/systemd/`, `infra/AGENTS.md`).
- `docs/lld.md`, section 3 "Security":
  - **Edge access** (`planned`, detailed): only the admin's port, on loopback, and SSH key only; the Tunnel's
    hostname and its ingress in order; Access's `401` and `cloudflared`'s own Access check; the forwarding
    rules (headers, body cap with `422`, streaming, `502`, Cloudflare's errors passed through).
  - **Client IP** (existing, rule changed in place at this plan commit, as the LLD's convention asks): the
    `Visitor-IP` header and why not `CF-Connecting-IP`. The "Alteração `planned`" line goes.
  - **Input:** the edge function also counts the bytes as they arrive.
- `docs/lld.md`, section 7 "Background processes": the provisioning script installs every unit of
  `infra/systemd/` with its `COMPOSE_FILE` drop-in; the nightly eval row points there instead of "only at
  deploy time".
- `docs/lld.md`, section 8 "Front against the API", reactions: `524` and `530` join the offline row, with who
  answers each status. The "Alteração `planned`" note goes.
- `docs/lld.md`, section 8 "Dashboard pages", window: the edge cache's key (the path with `lang` and `window`
  only, also what is forwarded), what is stored, and the per-data-center copy.
- `docs/lld.md`, section 9: `MAX_BODY_BYTES`'s source names `edge/backend.js`. Environment variables:
  - `TUNNEL_TOKEN`'s source;
  - new: `ACCESS_CLIENT_ID` and `ACCESS_CLIENT_SECRET`, `SITE_HOST` and `BACKEND_ORIGIN`, `IMAGE_REPO` and
    `IMAGE_TAG`, `TF_VAR_access_team_name`;
  - `HOST` in the production compose, and the public dashboard's `DJANGO_ALLOWED_HOSTS`.
- `docs/lld.md`, section 12 "Open questions":
  - the header name, closed: `Visitor-IP`;
  - the production restart policy, closed;
  - `WAF_RATE_LIMIT`: notes the possible double count of the function's request, measured here for F05-T05.
