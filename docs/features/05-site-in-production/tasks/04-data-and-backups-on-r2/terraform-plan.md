# Terraform plan (F05-T04, AC4)

## Plan of `r2.tf` (owner step 2, 2026-12-26)

`terraform init` then `terraform plan -out=tfplan`, run by the owner from the `feature/f05-t04` checkout, provider
`cloudflare/cloudflare` 5.30.0, state in the R2 bucket `zorzo-tfstate` (key `edge/terraform.tfstate`). The token
had "Account: Workers R2 Storage Edit" added first (owner step 1).

**Result:** `Plan: 5 to add, 0 to change, 0 to destroy.` Every existing resource (zone, DNS, WAF, Pages, Tunnel,
Access) refreshed with no change. New outputs: `backup_bucket = "zorzo-backups"`, `data_bucket = "zorzo-data"`,
`r2_endpoint` (the account's `r2.cloudflarestorage.com` URL).

| Resource | What it creates |
| --- | --- |
| `cloudflare_r2_bucket.data` | `zorzo-data`, location `enam`, `Standard` |
| `cloudflare_r2_bucket.backups` | `zorzo-backups`, location `enam`, `Standard` |
| `cloudflare_r2_managed_domain.data` | `r2.dev` URL of `zorzo-data`, `enabled = false` |
| `cloudflare_r2_managed_domain.backups` | `r2.dev` URL of `zorzo-backups`, `enabled = false` |
| `cloudflare_r2_bucket_lifecycle.backups` | `expire-dumps`: prefix `pg/`, delete at age 1209600 s (14 days, `backup_retention_days`); `abort-multipart`: abort incomplete uploads after 86400 s |

**Warning shown:** "Resource Destruction Considerations" on the two `cloudflare_r2_managed_domain` resources (and
one more of the same kind): they can't be destroyed from Terraform and stay in the API until deleted by hand. Expected:
they only hold the `r2.dev` switch off; nothing in this task destroys them.

**Verdict:** matches the plan's `r2.tf` (two buckets, `r2.dev` off on both, the lifecycle at `BACKUP_RETENTION`),
nothing changed or destroyed. Approved for `apply tfplan`. (owner, 2026-12-26)

## Apply

`terraform -chdir=infra/terraform apply tfplan`, run by the owner on 2026-12-26: `Apply complete! Resources: 5 added, 0 changed,
0 destroyed.` Both buckets, both `r2.dev` switches (off) and the lifecycle created; the same "Resource
Destruction Considerations" warning as the plan.

## Clean plan after apply

Pending: a later `plan -detailed-exitcode` exiting `0`.
