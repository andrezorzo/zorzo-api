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

Run 2026-12-23 from one IP, about 13:46 to 13:51 UTC, with `waf_rate_limit` at its provisional 20 and no
backend (the function answers `503`).

| Burst (25 requests = `waf_rate_limit + 5`) | Window | Answers |
| --- | --- | --- |
| `https://zorzo.dev.br/api/healthz` | 13:49:57.5 to 13:50:01.4 | 20 × `503`, then 5 × `429` |
| `https://zorzo.dev.br/data/manifest.json` | 13:50:26.5 to 13:50:30.4 | 20 × `503`, then 5 × `429` |
| `https://zorzo.dev.br/dash` (bare) | 13:50:55.4 to 13:50:59.5 | 20 × `503`, then 5 × `429` |

Each burst sent one request every 0.15 s, 25 s apart so each started after the last block expired. Two
earlier tries are kept for what they show about the counter:

- All 25 at once (`xargs -P25`, under 1 s): only 1 `429` on `/api/healthz`, none on the others. Cloudflare
  counts asynchronously, so a burst that lands before the count catches up mostly passes; the rule bounds a
  sustained rate, not a single instantaneous spike.
- One at a time (about 0.5 s each, 12 to 13 s per burst): the 25 spread over more than one 10 s period, so
  only `/data/manifest.json` crossed 20 inside one period (5 × `429`).

Paths the function doesn't serve, each answering the static `404` (`text/html`, `Cache-Control: no-store`),
not the function's `503`, as the plan's residual risk describes:

| Path | Answer |
| --- | --- |
| `/API/healthz` | `404` |
| `/api%2Fx` | `404` |

## Clean plan on a fresh clone (owner step 9, AC2)

**First run, 2026-12-23, provider 5.29.0:** a fresh clone of `main` (`28f2d34d`) with only
`infra/terraform/.env` loaded; `terraform init` then `terraform plan -detailed-exitcode` exited `2`, `Plan: 0
to add, 1 to change, 0 to destroy`, an in-place update of `cloudflare_pages_project.site` with six attributes
the configuration never sets, each `(known after apply)`: `build_config.root_dir`,
`build_config.web_analytics_tag`, `build_config.web_analytics_token`, `build_image_auto_upgrade`,
`source.config.path_excludes` and `source.config.preview_branch_excludes`. In the state they were null.

- `lifecycle.ignore_changes` on those six paths didn't help: the plan was the same, with Terraform's
  "Redundant ignore_changes element" warning, since the diff isn't configuration against state but values
  the provider leaves unknown. So no `ignore_changes` was added.
- At the owner's request ("pode rodar o apply de acerto"), `plan -out=tfplan` (the same single update) and
  `apply tfplan` ran at 14:01 UTC: `Apply complete! Resources: 0 added, 1 changed, 0 destroyed.` The site
  kept answering `200`, and the state still held the six attributes null, because the API returns them
  empty. The next plan showed the same update again: a perpetual diff in provider 5.29.0.
- The same clone with only the provider pinned to 5.30.0 planned `No changes`.

**Fix:** `versions.tf` pins provider 5.30.0 and `.terraform.lock.hcl` is regenerated for `linux_amd64`
(`infra/AGENTS.md`). 5.30.0 (released 2026-12-05) lists `pages_project` fixes in its notes, plan churn among them.

**Clean run, 2026-12-23 14:02 UTC, provider 5.30.0:** the fresh clone with this pull request's `versions.tf`
and lock file, its `.terraform` removed, only `infra/terraform/.env` loaded: `terraform init` installed
cloudflare/cloudflare v5.30.0, and `terraform plan -detailed-exitcode` exited `0` with "No changes. Your
infrastructure matches the configuration."
