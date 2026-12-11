# AGENTS.md — infra

The edge on Cloudflare as code: one Terraform root module in `infra/terraform/`, one state in the private R2
bucket `zorzo-tfstate` (key `edge/terraform.tfstate`), applied only from the owner's machine (ADR 0020).
No CI job or server holds a token that can change the edge. The rest of `infra/` (compose, Dockerfile,
systemd units) is the VPS side; its env file, `infra/.env`, never holds Terraform's credentials.

## Commands

Run from the repository root. First copy `infra/terraform/.env.example` to `infra/terraform/.env` (git-ignored)
and fill it in; never print its values.

| What | Command |
| --- | --- |
| Load Terraform's env | `set -a; . infra/terraform/.env; set +a` |
| Init with the R2 backend | `terraform -chdir=infra/terraform init` |
| Plan, saved for review | `terraform -chdir=infra/terraform plan -out=tfplan` |
| Apply the reviewed plan | `terraform -chdir=infra/terraform apply tfplan` |
| The name servers to set at Registro.br | `terraform -chdir=infra/terraform output name_servers` |

The owner reads every plan before applying it, and each task records its reviewed plan in its folder. Only
`apply tfplan` runs, never a bare `apply`. Agents never run `plan` or `apply`.

## Token scopes

Each task that adds resources adds the scopes it needs here. Permission names are checked in the dashboard
when the token is made.

- **F05-T02** (zone, DNS, WAF, Pages), API token `CLOUDFLARE_API_TOKEN`, limited to this account:
  - Account: Cloudflare Pages Edit.
  - Zones: Zone Edit (creates the zone), DNS Edit, Zone Settings Edit, Zone WAF Edit, Single Redirect
    (dynamic redirect) Edit. All zones of the account until the zone exists, then narrowed to
    `zorzo.dev.br`.
  - State: a separate R2 API token with Object Read & Write on `zorzo-tfstate` only
    (`AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`).
  - The Pages project's `source` needs the Cloudflare Pages GitHub app authorized on `zorzo-site` first.

## Practices

- One file per concern; later tasks add their own file (`tunnel.tf`, `access.tf`, `r2.tf`) referencing
  `cloudflare_zone.site` and `var.account_id`, with no child modules.
- Terraform and the provider stay pinned (`versions.tf`), and `.terraform.lock.hcl` is committed for
  `linux_amd64`: after a provider change, regenerate it with
  `terraform -chdir=infra/terraform providers lock -platform=linux_amd64`.
- `*.tfvars` and `*_override.tf` files are not git-ignored, on purpose: they never hold a credential, which
  lives only in `infra/terraform/.env`, so whatever they hold can be committed.
- The zone and the Pages project have `prevent_destroy`. An attribute that drifts goes in
  `lifecycle.ignore_changes` with the reason in a comment and in the task's plan record.

## Full verification

From the repository root, with no credentials: `terraform -chdir=infra/terraform fmt -check -recursive &&
terraform -chdir=infra/terraform init -backend=false && terraform -chdir=infra/terraform validate`.
