# The Tunnel that carries the edge function's requests to the VPS (ADR 0018, 0019; LLD "3. Security", edge
# access). Remotely managed: cloudflared on the VPS runs with the token below, and the ingress lives here, where
# the owner reviews it in the plan.

locals {
  backend_hostname = "${var.backend_subdomain}.${var.zone_name}"
}

# config_src "cloudflare" needs no tunnel_secret: that is a locally managed tunnel's credential (provider
# 5.30.0's schema has it optional; Cloudflare generates the token's secret).
resource "cloudflare_zero_trust_tunnel_cloudflared" "backend" {
  account_id = var.account_id
  name       = "zorzo-backend"
  config_src = "cloudflare"
}

# The rules run in order and the first match wins. A rule's path is a regular expression matched against the
# decoded path, so /dash/%61dmin/ meets the admin rule too, which must come before /dash.
resource "cloudflare_zero_trust_tunnel_cloudflared_config" "backend" {
  account_id = var.account_id
  tunnel_id  = cloudflare_zero_trust_tunnel_cloudflared.backend.id

  config = {
    ingress = [
      {
        # The owner's admin answers only through the SSH tunnel.
        hostname = local.backend_hostname
        path     = "^/dash/admin(/|$)"
        service  = "http_status:404"
      },
      {
        hostname = local.backend_hostname
        path     = "^/api(/|$)"
        service  = "http://api:8000"
      },
      {
        hostname = local.backend_hostname
        path     = "^/dash(/|$)"
        service  = "http://dashboard:8001"
      },
      {
        service = "http_status:404"
      },
    ]

    # cloudflared refuses a request without Access's signed token for the backend application, so a mistake
    # in the Access policy doesn't open the origin.
    origin_request = {
      access = {
        required  = true
        team_name = var.access_team_name
        aud_tag   = [cloudflare_zero_trust_access_application.backend.aud]
      }
    }
  }
}

resource "cloudflare_dns_record" "backend" {
  zone_id = cloudflare_zone.site.id
  name    = local.backend_hostname
  type    = "CNAME"
  content = "${cloudflare_zero_trust_tunnel_cloudflared.backend.id}.cfargotunnel.com"
  proxied = local.dns_proxied
  ttl     = local.dns_ttl
}

# The token cloudflared runs with (TUNNEL_TOKEN in the VPS's infra/.env).
data "cloudflare_zero_trust_tunnel_cloudflared_token" "backend" {
  account_id = var.account_id
  tunnel_id  = cloudflare_zero_trust_tunnel_cloudflared.backend.id
}
