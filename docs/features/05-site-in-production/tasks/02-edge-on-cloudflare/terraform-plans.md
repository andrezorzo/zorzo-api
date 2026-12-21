# Terraform plans (F05-T02, AC2 and AC5)

## First plan (owner step 6, 2026-12-10)

`terraform init` then `terraform plan -out=tfplan`, Terraform 1.17.2, provider `cloudflare/cloudflare` 5.29.0,
state in the R2 bucket `zorzo-tfstate` (key `edge/terraform.tfstate`).

**Result:** `Plan: 13 to add, 0 to change, 0 to destroy.` Outputs `name_servers`, `pages_subdomain` and
`zone_id`, all known after apply.

| Resource | What it creates |
| --- | --- |
| `cloudflare_zone.site` | `zorzo.dev.br`, type `full` |
| `cloudflare_zone_setting.always_use_https` | `on` |
| `cloudflare_zone_setting.min_tls_version` | `1.2` |
| `cloudflare_dns_record.apex` | proxied `CNAME` to the Pages subdomain |
| `cloudflare_dns_record.www` | proxied `CNAME` to `zorzo.dev.br` |
| `cloudflare_dns_record.null_mx` | `MX 0 .` |
| `cloudflare_dns_record.spf` | `TXT "v=spf1 -all"` |
| `cloudflare_dns_record.dmarc` | `TXT "v=DMARC1; p=reject"` at `_dmarc` |
| `cloudflare_pages_project.site` | `zorzo-site`, branch `main`, GitHub `andrezorzo/zorzo-site`, previews `all`, PR comments on, `build_caching = false`, `destination_dir = "dist"` |
| `cloudflare_pages_domain.apex` | `zorzo.dev.br` on `zorzo-site` |
| `cloudflare_ruleset.www_redirect` | `http_request_dynamic_redirect`: `www` → `301` to `https://zorzo.dev.br` + path, query kept |
| `cloudflare_ruleset.managed_waf` | `http_request_firewall_managed`: executes the Free Managed Ruleset `77454fe2d30c4220b5701f6fdfb893ba` |
| `cloudflare_ruleset.rate_limit` | `http_ratelimit`: `/api`, `/dash`, `/data` (bare or below), 20 requests per 10 s per IP and colo, block for 10 s |

Plus `data.cloudflare_rulesets.zone`, read during apply for the managed ruleset check.

**Owner step 6 checks:**

- **Email Routing or old records:** none. The zone is new and the Registro.br zone was empty
  (`delegation.md`), so nothing undoes the null MX, SPF and DMARC.
- **Free Managed Ruleset id:** the `check` block can't evaluate on the first plan (warning "known after
  apply"), as `waf.tf` expects; it runs from the apply on.
- **Existing managed-phase entrypoint:** none possible on a new zone; no `import` block needed.
- **`use_lockfile` on R2:** works. The plan acquired and released the lock. (The first attempt failed with
  `PutObject 403` because the R2 token was read-only; the owner gave it Object Read & Write on
  `zorzo-tfstate`.)

**Warnings:** the check above, and two "Resource Destruction Considerations": the `cloudflare_zone_setting`
resources can't be destroyed from Terraform, which is expected for zone settings.

**Owner's verdict (2026-12-10):** approved in the chat ("sim, aprovo, roda o apply").

## Apply

`terraform apply tfplan`, 2026-12-10: `Apply complete! Resources: 13 added, 0 changed, 0 destroyed.`

- Outputs: `name_servers` = `cruz.ns.cloudflare.com`, `rudy.ns.cloudflare.com`; `pages_subdomain` =
  `zorzo-site.pages.dev`.
- The `free_managed_ruleset_id` check passed: no check warning once `data.cloudflare_rulesets.zone` was read.
- Only warnings: the two "Resource Destruction Considerations" on the zone settings, as in the plan.

## Rate limit and path checks (owner step 9, AC5)

A definir.

## Clean plan on a fresh clone (owner step 9, AC2)

A definir.
