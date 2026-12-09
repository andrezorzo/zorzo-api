# Owner steps (F05-T02)

The steps that only the owner can take, in order, and the record each one feeds. The plan's "Owner steps outside
the repositories" is the approved list; this file adds the checks the reviews asked for. Commands are in
`infra/AGENTS.md`.

1. **Cloudflare account:** note the account id (`TF_VAR_account_id` in `infra/terraform/.env`).
2. **State bucket:** create the R2 bucket `zorzo-tfstate` and an R2 token with Object Read & Write on it only;
   put the token and the account's R2 endpoint in `infra/terraform/.env`.
3. **API token** for Terraform, scopes as `infra/AGENTS.md` lists; narrow the zone scopes to `zorzo.dev.br`
   once the zone exists.
4. **GitHub connection:** Pages → "Connect to Git", the Cloudflare Pages app on `zorzo-site` only, without
   creating a project. Then check in Pages' settings that:
   - builds of pull requests from forks need a collaborator's approval;
   - the project has no build or preview environment variables or secrets.
5. **Before delegation:** list every record Registro.br holds for the domain → `delegation.md`.
6. **First plan:** `terraform init`, then `plan -out=tfplan`; read it, record the resource list, the counts
   and the verdict → `terraform-plans.md`; then `apply tfplan`. Look for:
   - Email Routing records or old imported records that would undo the null MX, SPF and DMARC;
   - the Free Managed Ruleset id in `waf.tf` (the `check` block warns from the second plan on);
   - an existing managed-phase entrypoint (then an `import` block, as `waf.tf` explains);
   - `use_lockfile` failing on R2 (then drop it and say so in the record).
7. **Registro.br:** set the two `name_servers` the apply outputs (DNSSEC off), wait until the zone and the
   Pages custom domain are active → `delegation.md` (`dig NS`, `curl -sSI` of `/` and `/pt/`, the `http` and
   `www` redirects, the certificate from `openssl s_client`, both pages with the offline state).
8. **Deploy hook:** Pages → `zorzo-site` → Settings → Builds → Deploy hooks, name `zorzo-api-domain`, branch
   `main`; store the URL as zorzo-api's Actions secret `PAGES_DEPLOY_HOOK_URL`, never in a file.
9. **Checks:**
   - a zorzo-site pull request with its preview URL, its merge and the production deploy, then a zorzo-api
     merge touching `domains/zorzo/src/domain_zorzo/` with its `site-rebuild` run and the `zorzo-api-commit`
     meta on `https://zorzo.dev.br/` → `pages-deploys.md`;
   - bursts of `waf_rate_limit + 5` requests within 10 s on `/api/healthz`, `/data/manifest.json` and bare
     `/dash`, the requests over the limit answered `429`; and `/API/healthz` and `/api%2Fx` answering the
     static `404`, not the function's `503` (residual risk) → `terraform-plans.md`, AC5;
   - `terraform init && terraform plan -detailed-exitcode` on a fresh clone with only `infra/terraform/.env`,
     exiting `0` → `terraform-plans.md`, AC2.
