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
