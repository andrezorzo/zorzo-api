terraform {
  required_version = "= 1.17.2"

  required_providers {
    cloudflare = {
      source  = "cloudflare/cloudflare"
      version = "= 5.29.0"
    }
  }

  # State in the private R2 bucket zorzo-tfstate, with Cloudflare's documented flags for R2. The endpoint
  # (AWS_ENDPOINT_URL_S3) and the bucket-scoped R2 token (AWS_ACCESS_KEY_ID, AWS_SECRET_ACCESS_KEY) come
  # from infra/terraform/.env, never from this file.
  backend "s3" {
    bucket = "zorzo-tfstate"
    key    = "edge/terraform.tfstate"
    region = "auto"

    skip_credentials_validation = true
    skip_metadata_api_check     = true
    skip_region_validation      = true
    skip_requesting_account_id  = true
    skip_s3_checksum            = true
    use_path_style              = true

    # Relies on R2 evaluating If-None-Match atomically on PutObject. If the first init shows the lock
    # doesn't work on R2, it is dropped (one operator) and the task's record says so.
    use_lockfile = true
  }
}
