locals {
  # The Cloudflare Free Managed Ruleset, available on every plan. Id from the WAF docs ("Managed rulesets",
  # developers.cloudflare.com/waf/managed-rules/); the check below confirms it against the zone's own ruleset
  # list on every plan once the zone exists. The owner confirms it at the first plan after the zone exists.
  free_managed_ruleset_id = "77454fe2d30c4220b5701f6fdfb893ba"
}

# A new zone may already have this phase's entrypoint. If the first apply fails because the entrypoint
# exists, it is imported (an import block with its id) instead of created.
resource "cloudflare_ruleset" "managed_waf" {
  zone_id     = cloudflare_zone.site.id
  name        = "Managed WAF"
  description = "Executes the Cloudflare Free Managed Ruleset."
  kind        = "zone"
  phase       = "http_request_firewall_managed"

  rules = [
    {
      description = "Cloudflare Free Managed Ruleset"
      expression  = "true"
      action      = "execute"
      action_parameters = {
        id = local.free_managed_ruleset_id
      }
    },
  ]
}

check "free_managed_ruleset_id" {
  data "cloudflare_rulesets" "zone" {
    zone_id = cloudflare_zone.site.id
  }

  assert {
    condition = contains(
      [for r in data.cloudflare_rulesets.zone.rulesets : r.id if r.kind == "managed" && r.phase == "http_request_firewall_managed"],
      local.free_managed_ruleset_id,
    )
    error_message = "The zone lists no managed ruleset with free_managed_ruleset_id in http_request_firewall_managed; read the right id from the zone's ruleset list."
  }
}

# The Free plan's one rate limiting rule: it matches only on the path, counts by IP (cf.colo.id is required
# alongside it) over a fixed 10 s period and blocks for 10 s. It covers every path that runs the edge
# function, the same prefixes as zorzo-site's public/_routes.json (/api/*, /dash/*, /data/*, bare prefix
# included), because every Function invocation counts against the Free Workers quota (owner's decision,
# 2026-12-09).
# - How production Pages matches those prefixes (case, bare prefix) is unverified: only the local runtime was
#   read (wrangler's pages-dev-util). It is probed after the first apply, in the AC5 record.
# - It covers only the zorzo.dev.br zone: *.pages.dev hosts run the same Function outside the WAF (accepted,
#   in the task's residual-risk.md).
# - eq, or and starts_with() were checked in Cloudflare's docs as allowed on Free (the plan limits the fields
#   to the path and the matches operator); the first apply is the test that confirms it.
resource "cloudflare_ruleset" "rate_limit" {
  zone_id     = cloudflare_zone.site.id
  name        = "Edge function rate limit"
  description = "Rate limit on every path that runs the edge function: /api, /dash and /data, bare or below."
  kind        = "zone"
  phase       = "http_ratelimit"

  rules = [
    {
      # Provisional until F05-T05 sets WAF_RATE_LIMIT (var.waf_rate_limit).
      description = "/api, /dash, /data (bare or below) per IP per 10 s, provisional until F05-T05 sets WAF_RATE_LIMIT"
      expression = format("(%s)", join(" or ", [
        "http.request.uri.path eq \"/api\"", "starts_with(http.request.uri.path, \"/api/\")",
        "http.request.uri.path eq \"/dash\"", "starts_with(http.request.uri.path, \"/dash/\")",
        "http.request.uri.path eq \"/data\"", "starts_with(http.request.uri.path, \"/data/\")",
      ]))
      action = "block"
      ratelimit = {
        characteristics     = ["ip.src", "cf.colo.id"]
        period              = 10
        mitigation_timeout  = 10
        requests_per_period = var.waf_rate_limit
      }
    },
  ]
}
