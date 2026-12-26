variable "account_id" {
  description = "Cloudflare account id that owns the zone and the Pages project."
  type        = string
}

variable "zone_name" {
  description = "The site's domain, the zone's apex and the one canonical host."
  type        = string
  default     = "zorzo.dev.br"
}

variable "site_repo_owner" {
  description = "GitHub owner of the site repository Pages builds from."
  type        = string
  default     = "andrezorzo"
}

variable "site_repo_name" {
  description = "GitHub repository Pages builds from."
  type        = string
  default     = "zorzo-site"
}

# 20 is provisional: F05-T05 sets WAF_RATE_LIMIT (docs/lld.md section 9) from one page load's requests on
# /api, /dash and /data, dashboard assets included.
variable "waf_rate_limit" {
  description = "Requests per IP per 10 s on the edge function's paths (/api, /dash, /data) before Cloudflare blocks; provisional until F05-T05 sets WAF_RATE_LIMIT."
  type        = number
  default     = 20

  validation {
    condition     = var.waf_rate_limit >= 1 && floor(var.waf_rate_limit) == var.waf_rate_limit
    error_message = "waf_rate_limit must be a positive whole number."
  }
}

variable "backend_subdomain" {
  description = "Subdomain of the Tunnel's hostname, which only the edge function reaches through Access."
  type        = string
  default     = "backend"
}

# Not secret, but the account's, like account_id: TF_VAR_access_team_name in infra/terraform/.env.
variable "access_team_name" {
  description = "The account's Zero Trust team name, which cloudflared's Access check needs."
  type        = string

  validation {
    condition     = length(var.access_team_name) > 0
    error_message = "access_team_name must be the account's Zero Trust team name."
  }
}

# The owner of BACKUP_RETENTION (docs/lld.md section 9): the backup bucket's lifecycle deletes pg/ dumps
# after this many days.
variable "backup_retention_days" {
  description = "Days a nightly dump stays in the backup bucket (BACKUP_RETENTION)."
  type        = number
  default     = 14

  validation {
    condition     = var.backup_retention_days >= 1 && floor(var.backup_retention_days) == var.backup_retention_days
    error_message = "backup_retention_days must be a positive whole number."
  }
}
