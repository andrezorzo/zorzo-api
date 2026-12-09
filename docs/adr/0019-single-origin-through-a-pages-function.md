---
status: accepted
---

# 0019 · One Pages domain as the single origin, with a Pages Function in front of the backend

The browser talks only to `zorzo.dev.br`, the custom domain of the site's Pages project. A Pages Function
answers `/api/*`, `/dash/*` and `/data/*`; `_routes.json` sends no other path to it, so the static pages stay
free and unlimited. For `/api/*` and `/dash/*` it forwards the request to the Tunnel's hostname (ADR 0018)
and passes the response through without buffering, so SSE streams; it sends the visitor's address, from
`CF-Connecting-IP`, in a header the API reads for its rate limits. The Tunnel's hostname sits behind
Cloudflare Access with a service token that only the Function holds, so nothing reaches the API around
it. `/data/*` (brain and corpus data, manifest) is read from an R2 bucket bound to the Function, where
ingest writes it (ADR 0020). There is no CORS, the WAF and its rate limit run on `zorzo.dev.br` before the
Function, and the VPS address is never an entry point (kept from ADR 0003).

Discarded: `api.` and `dash.` subdomains pointed at the Tunnel (no VPS exposed, but CORS preflights and
the Turnstile token crossing origins come back, ADR 0003's reason); a standalone Worker on a route of the
Pages domain (the same limits as a Function, and a second deploy unit outside the site's repo); `/data/`
on a public R2 domain (a second origin for the brain and corpus files).

Cost accepted: every request to `/api/*`, `/dash/*` and `/data/*` counts against the Workers Free quota of
100,000 a day (shared with any other Worker on the account), and when it runs out the Function fails
closed: the backend and the data are unreachable until midnight UTC, the site degrades instead of billing;
the Free plan's 10 ms of CPU per request (waiting on `fetch` doesn't count) keeps the Function a thin
pass-through; the CDN doesn't cache a Function's responses, so the `/dash/*` edge cache (`DASH_CACHE_TTL`)
goes through the Function's Cache API; Cloudflare closes a connection after about 100 s without bytes, so
SSE through the Function and the Tunnel must be proven before launch, as CloudFront's was (the `ping`
heartbeat runs every `PING_INTERVAL`, well inside that); the API trusts a header the Function sets, and
that trust rests on the Access token.
