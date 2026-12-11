locals {
  # 1 is Cloudflare's automatic TTL, which every record here uses (a proxied record takes no other).
  dns_ttl     = 1
  dns_proxied = true
}

# A full zone; a new zone starts on the Free plan, which the provider exposes only as a read-only attribute.
resource "cloudflare_zone" "site" {
  account = {
    id = var.account_id
  }
  name = var.zone_name
  type = "full"

  lifecycle {
    prevent_destroy = true
  }
}

resource "cloudflare_zone_setting" "always_use_https" {
  zone_id    = cloudflare_zone.site.id
  setting_id = "always_use_https"
  value      = "on"
}

# No HSTS yet: a mistake there sticks for its max-age.
resource "cloudflare_zone_setting" "min_tls_version" {
  zone_id    = cloudflare_zone.site.id
  setting_id = "min_tls_version"
  value      = "1.2"
}

# Pages' custom domain doesn't create its DNS record, so the apex CNAME is here (flattened at the apex).
resource "cloudflare_dns_record" "apex" {
  zone_id = cloudflare_zone.site.id
  name    = var.zone_name
  type    = "CNAME"
  content = cloudflare_pages_project.site.subdomain
  proxied = local.dns_proxied
  ttl     = local.dns_ttl
}

# www exists only to be redirected to the apex by the rule below.
resource "cloudflare_dns_record" "www" {
  zone_id = cloudflare_zone.site.id
  name    = "www.${var.zone_name}"
  type    = "CNAME"
  content = var.zone_name
  proxied = local.dns_proxied
  ttl     = local.dns_ttl
}

resource "cloudflare_ruleset" "www_redirect" {
  zone_id     = cloudflare_zone.site.id
  name        = "www to apex"
  description = "One canonical host: www answers 301 to the apex with the same path and query."
  kind        = "zone"
  phase       = "http_request_dynamic_redirect"

  rules = [
    {
      description = "www to apex, same path and query"
      expression  = "(http.host eq \"www.${var.zone_name}\")"
      action      = "redirect"
      action_parameters = {
        from_value = {
          status_code           = 301
          preserve_query_string = true
          target_url = {
            expression = "concat(\"https://${var.zone_name}\", http.request.uri.path)"
          }
        }
      }
    },
  ]
}

# The domain sends and receives no email (owner's decision, 2026-12-08): a null MX (RFC 7505), an SPF that
# allows no sender and a DMARC policy that rejects, so nobody can send mail as the domain.
resource "cloudflare_dns_record" "null_mx" {
  zone_id  = cloudflare_zone.site.id
  name     = var.zone_name
  type     = "MX"
  content  = "."
  priority = 0
  ttl      = local.dns_ttl
}

resource "cloudflare_dns_record" "spf" {
  zone_id = cloudflare_zone.site.id
  name    = var.zone_name
  type    = "TXT"
  content = "\"v=spf1 -all\""
  ttl     = local.dns_ttl
}

resource "cloudflare_dns_record" "dmarc" {
  zone_id = cloudflare_zone.site.id
  name    = "_dmarc.${var.zone_name}"
  type    = "TXT"
  content = "\"v=DMARC1; p=reject\""
  ttl     = local.dns_ttl
}
