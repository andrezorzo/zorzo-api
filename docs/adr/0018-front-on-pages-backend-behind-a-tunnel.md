---
status: accepted
---

# 0018 · Static front on Cloudflare Pages, backend on one VPS reached only through a Cloudflare Tunnel

The front is static files, built by Astro (ADR 0021) and served by Cloudflare Pages, close to visitors
everywhere and at no cost; it stays up when the VPS is down. The backend (API, dashboard, Postgres, Ollama)
runs on one always-on VPS: Contabo Cloud VPS 4 in US East (4 vCPU, 8 GB, about US$8.50/month, bought at
M1), near the main audience, so a recruiter's first question of the day is as fast as any other (kept from
ADR 0002). The VPS opens no web port to the internet: `cloudflared`, a docker compose service next to the
API and the dashboard, holds an outbound Cloudflare Tunnel and routes by path to them, and Cloudflare
reaches the backend only through it. That removes the reverse proxy, its TLS certificate and the origin
secret from the VPS. The only open port is SSH, key only, used by the owner's admin tunnel. The site exists
to show the backend, so the edge is the part that should take the least of the owner's time, and a VPS
with nothing listening on the web can't be reached around the edge at all.

Discarded: S3 + CloudFront with an origin secret (ADR 0002 and 0003: the VPS keeps 443 open to the
internet behind a shared header and a Caddy to check it, and the owner has already run CloudFront in
production, so the site gains nothing as a showcase from it); serverless or PaaS free tiers (ADR 0002's
reasons stand: cold starts, too little RAM, paid managed services); everything on the VPS behind the
Tunnel, front included (the front would go down with the VPS, and Pages' build and preview per branch,
which ADR 0021 uses, would be lost).

Cost accepted: one machine is a single point of failure (non-goal 2); `cloudflared` is one more container,
and when it stops the API and the dashboard are offline while the front stays up; Cloudflare sits in the
path of every request, the same dependency CloudFront was; the VPS leaves about US$1.50/month of margin
under the cap.
