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
