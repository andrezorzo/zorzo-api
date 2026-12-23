# Cloudflare Access in front of the Tunnel's hostname: only the edge function's service token gets through,
# and any other request gets 401 (LLD "3. Security", edge access).

# The edge function's credential (ACCESS_CLIENT_ID, ACCESS_CLIENT_SECRET, Pages production secrets). It doesn't
# expire: with the one-year default the site would go offline silently on the token's birthday. To rotate it,
# raise client_secret_version, with previous_client_secret_expires_at as the overlap, then put the new secret
# in Pages (infra/AGENTS.md, "Edge secrets").
resource "cloudflare_zero_trust_access_service_token" "edge" {
  account_id = var.account_id
  name       = "zorzo-edge-function"
  duration   = "forever"
}

resource "cloudflare_zero_trust_access_policy" "edge_only" {
  account_id = var.account_id
  name       = "zorzo-edge-function-only"
  decision   = "non_identity"

  include = [
    {
      service_token = {
        token_id = cloudflare_zero_trust_access_service_token.edge.id
      }
    },
  ]
}

resource "cloudflare_zero_trust_access_application" "backend" {
  account_id = var.account_id
  name       = "zorzo-backend"
  type       = "self_hosted"

  destinations = [
    {
      type = "public"
      uri  = local.backend_hostname
    },
  ]

  policies = [
    {
      id         = cloudflare_zero_trust_access_policy.edge_only.id
      precedence = 1
    },
  ]

  # A refusal is a 401, not a redirect to a login page.
  service_auth_401_redirect = true
  app_launcher_visible      = false
}
