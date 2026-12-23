output "name_servers" {
  description = "The two name servers to set at Registro.br."
  value       = cloudflare_zone.site.name_servers
}

output "zone_id" {
  description = "The zone's id, for the tasks that add resources to it."
  value       = cloudflare_zone.site.id
}

output "pages_subdomain" {
  description = "The Pages project's *.pages.dev host, the apex CNAME's target."
  value       = cloudflare_pages_project.site.subdomain
}

# The three below are credentials: read only with `output -raw` piped where they go (infra/AGENTS.md), never
# printed.
output "tunnel_token" {
  description = "cloudflared's token, TUNNEL_TOKEN in the VPS's infra/.env."
  value       = data.cloudflare_zero_trust_tunnel_cloudflared_token.backend.token
  sensitive   = true
}

output "access_client_id" {
  description = "The edge function's Access service token id, the Pages secret ACCESS_CLIENT_ID."
  value       = cloudflare_zero_trust_access_service_token.edge.client_id
  sensitive   = true
}

output "access_client_secret" {
  description = "The edge function's Access service token secret, the Pages secret ACCESS_CLIENT_SECRET."
  value       = cloudflare_zero_trust_access_service_token.edge.client_secret
  sensitive   = true
}
