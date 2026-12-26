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
    (dynamic redirect) Edit. All zones of the account (one today): the dashboard disables "Specific zone"
    while Zone: Edit is in the policy.
  - State: a separate R2 API token with Object Read & Write on `zorzo-tfstate` only
    (`AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`).
  - The Pages project's `source` needs the Cloudflare Pages GitHub app authorized on `zorzo-site` first.
- **F05-T03** (Tunnel, Access), added to the same token, in the dashboard's "Cloudflare One / Zero Trust"
  category (names confirmed by the owner, 2026-12-23):
  - Account: Cloudflare Tunnel Edit; Access: Apps and Policies Edit; Access: Service Tokens Edit.
  - Zero Trust's Free plan turned on in the account first, and its team name in `infra/terraform/.env` as
    `TF_VAR_access_team_name`.

- **F05-T04** (R2 buckets, their lifecycle and `r2.dev` setting, `r2.tf`), added to the same token:
  - Account: Workers R2 Storage Edit.
  - Two R2 API tokens made by hand in the dashboard (R2 → Manage API tokens), never by Terraform, which would
    need the right to mint tokens and keep both secrets in the state; each limited to the VPS's address if the
    form offers it, and kept only in the VPS's `infra/.env`:
    - `zorzo-data-writer`: Object Read & Write on `zorzo-data` only (`R2_DATA_WRITER_ACCESS_KEY_ID`,
      `R2_DATA_WRITER_SECRET_ACCESS_KEY`), for the ingest;
    - `zorzo-backup-writer`: Object Read & Write on `zorzo-backups` only (`R2_BACKUP_WRITER_ACCESS_KEY_ID`,
      `R2_BACKUP_WRITER_SECRET_ACCESS_KEY`), for the backup job, whose restore test reads with it. R2 has no
      write-only token.
  - With them in `infra/.env`: `R2_ENDPOINT` (`terraform output r2_endpoint`), `DATA_BUCKET` and
    `BACKUP_BUCKET` (`output data_bucket`, `output backup_bucket`). The production compose requires all seven.

## R2 access check

`infra/check_r2_access.py` (F05-T04 AC3) has each writer token write, read and delete a probe key in
`zorzo-data`, `zorzo-backups` and `zorzo-tfstate`, and prints `allowed`, `denied` or the error's code per token,
bucket and operation, never a key; it exits 0 only when the data writer is allowed only in `zorzo-data` and the
backup writer only in `zorzo-backups`. On the VPS from `/opt/zorzo-api`, in the backup image, with the env file's
values passed by name:

```
set -a; . infra/.env; set +a
docker compose -f infra/compose.production.yaml run --rm --no-deps -T \
    -v "$PWD/infra/check_r2_access.py:/app/check_r2_access.py:ro" \
    -e R2_DATA_WRITER_ACCESS_KEY_ID -e R2_DATA_WRITER_SECRET_ACCESS_KEY -e DATA_BUCKET \
    --entrypoint python backup check_r2_access.py
```

The rest of AC3's record is read by hand: an anonymous `GET` of each bucket's S3 URL refused, `npx wrangler r2
bucket dev-url get <bucket>` disabled on both, the Pages project's Functions bindings showing only `DATA` →
`zorzo-data`, and `curl -sSI https://zorzo.dev.br/data/manifest.json` answering `200` with
`Cache-Control: no-cache`.

## Edge secrets

The Tunnel's and the edge function's credentials go from Terraform's outputs to where they are used without
being shown: each `output -raw` is piped straight into its destination, never printed or saved to a file.

- **Pages production secrets** (owner step 7), from the zorzo-site checkout, with `infra/terraform/.env` loaded,
  `export CLOUDFLARE_ACCOUNT_ID=$TF_VAR_account_id WRANGLER_SEND_METRICS=false`, and `<zorzo-api>` the path of
  this checkout:

  ```
  terraform -chdir=<zorzo-api>/infra/terraform output -raw access_client_id | npx wrangler pages secret put ACCESS_CLIENT_ID --project-name zorzo-site
  terraform -chdir=<zorzo-api>/infra/terraform output -raw access_client_secret | npx wrangler pages secret put ACCESS_CLIENT_SECRET --project-name zorzo-site
  ```

  Then a new production deployment (the deploy hook, or "Retry deployment"): Pages applies secrets to new
  deployments only. After a rotation (`access.tf`), the same two commands and a new deployment.
- **The Tunnel token** (owner step 8), from this checkout's root, after the VPS's `infra/.env` is written:

  ```
  { printf 'TUNNEL_TOKEN='; terraform -chdir=infra/terraform output -raw tunnel_token; echo; } | ssh zorzo@<vps> 'cat >> /opt/zorzo-api/infra/.env'
  ```

  The token is base64, with no `$` for Compose to expand, so it needs none of the quotes the other secrets
  take (`infra/.env.production.example`).

## Provisioning

`infra/provision.sh` takes a fresh Ubuntu 26.04 VPS to the running stack and can run again any time; what each
step does is in its comments. The stack is `infra/compose.production.yaml`, with `infra/.env` (from
`infra/.env.production.example`) as its env file on the VPS.

| What | Command |
| --- | --- |
| First run, as root, phase one (asks for `zorzo`'s sudo password) | `git clone https://github.com/andrezorzo/zorzo-api /opt/zorzo-api && /opt/zorzo-api/infra/provision.sh` |
| Then | write `/opt/zorzo-api/infra/.env` on the VPS (typed, or `scp`), then append the Tunnel token ("Edge secrets") |
| Second run and any re-run, as `zorzo` | `sudo /opt/zorzo-api/infra/provision.sh` |
| Compose on the VPS, from `/opt/zorzo-api` | `docker compose -f infra/compose.production.yaml ps` (or `logs`, `exec`, `run --rm`) |
| The admin, from the owner's machine | `ssh -L 8002:127.0.0.1:8002 zorzo@<vps>`, then `http://127.0.0.1:8002/dash/admin/` |
| The swap file and the swappiness (values in LLD section 9, `SWAP_SIZE` and `VM_SWAPPINESS`) | `free -m`, `swapon --show` and `sysctl vm.swappiness` |

**The stream check** (F05-T03 AC6), on the VPS from `/opt/zorzo-api`, with `C="docker compose -f
infra/compose.production.yaml"`: the slow fake stream stands in for the API under its name, so the Tunnel reaches
it unchanged. Before launch only, since the API is down meanwhile.

```
$C stop api
$C --profile streamcheck up -d slow-stream
# read https://zorzo.dev.br/api/healthz from the browser and with curl -sN (any path answers the stream)
$C --profile streamcheck rm -sf slow-stream
$C start api
```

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
terraform -chdir=infra/terraform init -backend=false && terraform -chdir=infra/terraform validate`, and
`shellcheck infra/*.sh`.
