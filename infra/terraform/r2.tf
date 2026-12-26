# R2 for the published data and the backups (F05-T04; ADR 0019, LLD "5. Interfaces", "Published data", and
# "7. Background processes"). Both buckets are private: no r2.dev URL and no custom domain. The data bucket's
# only reader is the edge function's binding (zorzo-site's wrangler.toml); each writer is an R2 API token made
# by hand with Object Read & Write on one bucket only (infra/AGENTS.md, "Token scopes"), never by Terraform.

locals {
  seconds_per_day = 86400
}

# The brain and corpus data the ingest publishes, keyed as the URL under /data/.
resource "cloudflare_r2_bucket" "data" {
  account_id = var.account_id
  name       = "zorzo-data"
  # Near the VPS; honored only when the bucket is first created.
  location = "enam"
  # Infrequent Access bills a 30-day minimum per object.
  storage_class = "Standard"

  lifecycle {
    prevent_destroy = true
  }
}

# The nightly Postgres dumps, pg/<UTC date>.dump.
resource "cloudflare_r2_bucket" "backups" {
  account_id    = var.account_id
  name          = "zorzo-backups"
  location      = "enam"
  storage_class = "Standard"

  lifecycle {
    prevent_destroy = true
  }
}

# The public r2.dev URL, off on both, so "no public URL" is code and not a dashboard default.
resource "cloudflare_r2_managed_domain" "data" {
  account_id  = var.account_id
  bucket_name = cloudflare_r2_bucket.data.name
  enabled     = false
}

resource "cloudflare_r2_managed_domain" "backups" {
  account_id  = var.account_id
  bucket_name = cloudflare_r2_bucket.backups.name
  enabled     = false
}

# Replaces R2's default rule on the backup bucket: dumps are deleted at BACKUP_RETENTION, and an upload left
# incomplete is aborted after a day. The data bucket keeps R2's default rule: nothing in it expires.
resource "cloudflare_r2_bucket_lifecycle" "backups" {
  account_id  = var.account_id
  bucket_name = cloudflare_r2_bucket.backups.name

  rules = [
    {
      id         = "expire-dumps"
      enabled    = true
      conditions = { prefix = "pg/" }
      delete_objects_transition = {
        condition = { type = "Age", max_age = var.backup_retention_days * local.seconds_per_day }
      }
    },
    {
      id         = "abort-multipart"
      enabled    = true
      conditions = { prefix = "" }
      abort_multipart_uploads_transition = {
        condition = { type = "Age", max_age = local.seconds_per_day }
      }
    },
  ]
}
