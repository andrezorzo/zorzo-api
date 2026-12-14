# Pages deploys (F05-T02)

## GitHub connection and project settings (owner step 4, 2026-12-10)

- The Cloudflare Workers and Pages GitHub app is installed with "Only select repositories": `zorzo-site`.
  No app or project was created from the dashboard; `zorzo-site` came from the Terraform apply
  (`terraform-plans.md`).
- After the apply, Settings shows the Terraform's build configuration: `npm run fetch-api &&
  ZORZO_API_DIR=.zorzo-api npm run build`, output `dist`, build comments on, build cache off, production branch
  `main`, automatic deployments on.
- Variables and secrets: none. Bindings: none.
- Fork pull requests: Branch control has no fork option (production `main` with automatic deploys,
  previews "All non-Production branches"). Cloudflare's GitHub integration page says "preview URLs will not
  be created for pull requests created from forks of your repository", and documents no approval setting.
  The docs don't say whether a fork push still runs a hidden build; the project has no variables or secrets
  a fork's build could read.
- Functions "Fail open/closed": the default, fail open. Past the Functions free-tier daily limit, requests
  get the static assets instead of the function, so `/api`, `/dash` and `/data` answer the static `404`
  rather than an error page.

## First production deploy (2026-12-10)

Created from the dashboard on `main` ("Create deployment"); build succeeded. The owner checked the pages by
hand. `curl` on `https://zorzo-site.pages.dev`:

| Path | Answer |
| --- | --- |
| `/` | `200 text/html`, `<html lang="en">`, meta `zorzo-api-commit` = `8700cfb` (zorzo-api `main`) |
| `/pt/` | `200 text/html`, `<html lang="pt-BR">` |
| `/api/healthz` | `503 application/json`, `{"error":{"code":"unavailable","message":"The backend is not connected yet.","trace_id":null}}` |
| `/data/manifest.json` | `503 application/json` (the function answers until F05-T03/T04) |
| `/nao-existe` | `404 text/html` (the static 404) |

## Previews and production deploys (owner step 9)

A definir.
