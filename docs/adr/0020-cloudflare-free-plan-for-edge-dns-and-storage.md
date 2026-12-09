---
status: accepted
---

# 0020 · Cloudflare's Free plan for CDN, WAF, DNS and object storage

Cloudflare's Free plan costs US$0 a month and covers the whole edge in one account: the CDN and Pages
(static requests free and unlimited), DNS, TLS certificates, DDoS protection, the Free Managed Ruleset and
one rate limiting rule, the Tunnel and Access (ADR 0018, 0019), and Turnstile, which the site already
uses. R2 holds the published `/data/` files and, in a separate bucket, the nightly Postgres dump: 10 GB
free, no egress fee, and an S3-compatible API, so ingest and the backup timer keep their S3 clients with a
different endpoint and scoped tokens. The domain stays registered at Registro.br, which delegates its name
servers to Cloudflare. The edge is kept as code, in one Terraform with the Cloudflare provider.

Discarded: the CloudFront flat-rate Free plan with Route 53 and S3 (ADR 0004: five WAF rules and a
configurable rate limit, but the edge splits between AWS and Cloudflare for Turnstile, and the VPS needs
an open port behind it, ADR 0018); Cloudflare's paid plans (beyond the budget); DNS at Registro.br alone
(Pages and the Tunnel need the zone at Cloudflare).

Cost accepted: the WAF is weaker than CloudFront's: one rate limiting rule with a fixed 10 s window and
block period, and only the Free Managed Ruleset, so `WAF_RATE_LIMIT` becomes a per-10 s value and the
app's own limits (gate, per hashed IP) carry more of the load; the plan's quotas shape the design (the
Workers quota of ADR 0019, R2's free operations); Cloudflare can change the plan.
