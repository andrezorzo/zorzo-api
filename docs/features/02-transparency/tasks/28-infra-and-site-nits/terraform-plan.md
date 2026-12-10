# Terraform plan (F02-T28, AC2)

The infra PR (zorzo-api `feature/f02-t28-infra-nits`) refactors two files and must change no resource:
- `infra/terraform/zone.tf`: the DNS records' `ttl` and `proxied` move into `locals` (F05-T02 L31);
- `infra/terraform/waf.tf`: the ruleset id is inlined and the `check` block dropped, since F05-T02's recorded
  apply of 2026-12-10 passed the ruleset-id check (F05-T02 L33).

The SHA pins in `.github/workflows/ci.yml` touch no Terraform resource.

Agents never run `plan` (`infra/AGENTS.md`). The owner runs, on the infra branch:

```
set -a; . infra/terraform/.env; set +a
terraform -chdir=infra/terraform init
terraform -chdir=infra/terraform plan
```

**Expected:** `No changes.`

**Owner's verdict:** pending.
