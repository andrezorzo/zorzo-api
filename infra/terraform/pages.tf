# Needs the Cloudflare Pages GitHub app already authorized on the site repository (infra/AGENTS.md).
resource "cloudflare_pages_project" "site" {
  account_id        = var.account_id
  name              = "zorzo-site"
  production_branch = "main"

  # build_caching off: Astro's content cache must never carry an old corpus into a build.
  build_config = {
    build_command   = "npm run fetch-api && ZORZO_API_DIR=.zorzo-api npm run build"
    destination_dir = "dist"
    build_caching   = false
  }

  source = {
    type = "github"
    config = {
      owner                          = var.site_repo_owner
      repo_name                      = var.site_repo_name
      production_branch              = "main"
      production_deployments_enabled = true
      preview_deployment_setting     = "all"
      pr_comments_enabled            = true
    }
  }

  # deployment_configs is left to zorzo-site's wrangler.toml, which owns the Function's runtime config, and to
  # `wrangler pages secret put`, which writes the edge function's Access secrets into it (F05-T03): Terraform
  # would otherwise plan to erase both.
  lifecycle {
    prevent_destroy = true
    ignore_changes  = [deployment_configs]
  }
}

resource "cloudflare_pages_domain" "apex" {
  account_id   = var.account_id
  project_name = cloudflare_pages_project.site.name
  name         = var.zone_name
}
