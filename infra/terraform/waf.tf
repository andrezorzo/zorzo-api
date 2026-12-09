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
# alongside it) over a fixed 10 s period and blocks for 10 s.
resource "cloudflare_ruleset" "rate_limit" {
  zone_id     = cloudflare_zone.site.id
  name        = "API rate limit"
  description = "Rate limit on /api/*."
  kind        = "zone"
  phase       = "http_ratelimit"

  rules = [
    {
      # Provisional until F05-T05 sets WAF_RATE_LIMIT (var.waf_rate_limit).
      description = "/api/* per IP per 10 s, provisional until F05-T05 sets WAF_RATE_LIMIT"
      # If the Free plan refuses the wildcard operator, the fallback is
      # (http.request.uri.path eq "/api" or starts_with(http.request.uri.path, "/api/")).
      expression = "(http.request.uri.path wildcard \"/api/*\")"
      action     = "block"
      ratelimit = {
        characteristics     = ["ip.src", "cf.colo.id"]
        period              = 10
        mitigation_timeout  = 10
        requests_per_period = var.waf_rate_limit
      }
    },
  ]
}
