# R2 access (F05-T04, AC3)

Checked on 2026-12-27 (UTC), after the owner's `apply tfplan` and the two writer tokens in the VPS's `infra/.env`.

## Each token writes only its own bucket

`infra/check_r2_access.py` on the VPS, in the backup image (`infra/AGENTS.md`, "R2 access check"), exit 0:

| Token | Bucket | write | read | delete |
| --- | --- | --- | --- | --- |
| data writer | `zorzo-data` | allowed | allowed | allowed |
| data writer | `zorzo-backups` | denied | denied | denied |
| data writer | `zorzo-tfstate` | denied | denied | denied |
| backup writer | `zorzo-data` | denied | denied | denied |
| backup writer | `zorzo-backups` | allowed | allowed | allowed |
| backup writer | `zorzo-tfstate` | denied | denied | denied |

`access check: as expected`. Both tokens are limited to the VPS's IPv4 address and its IPv6 `/64` (Client IP
Address Filtering), with TTL forever.

## No public reader

- An anonymous `GET` of each bucket's S3 URL (`<account>.r2.cloudflarestorage.com/<bucket>/` and
  `/<bucket>/manifest.json`) answers `400` for both buckets.
- `r2.dev` is off on both: `cloudflare_r2_managed_domain` with `enabled = false` in the applied plan
  (`terraform-plan.md`).
- The only reader of `zorzo-data` is the Pages project's `DATA` binding (`wrangler.toml`).

## Through the edge

After the zorzo-site merge (PR #62) and a one-off publish of the active corpus version 3 with the data writer
(the ingest's `publish_active`, no database change; no command publishes an already active version):

- `GET https://zorzo.dev.br/data/manifest.json` → `200`, `application/json`, `Cache-Control: no-cache`, an ETag,
  `nosniff`; body `{"corpus_version": 3, "embed_model_tag": "bge-m3:567m", "path": "data/8cb55e0d…/", …}`.
- The same `GET` with that ETag in `If-None-Match` → `304`.
- `GET /data/8cb55e0d…/corpus.json` → `200`, `Cache-Control: public, max-age=31536000, immutable`.
- Before the publish, with the bucket empty, `/data/manifest.json` answered `404 not_found` (it answered `503`
  before this task).
