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

Run 2026-12-23, after the deploy hook `zorzo-api-domain` (branch `main`) was stored as zorzo-api's Actions
secret `PAGES_DEPLOY_HOOK_URL` at 13:46 UTC.

**Preview:** zorzo-site pull request
[#51](https://github.com/andrezorzo/zorzo-site/pull/51) ("docs: describe how the site deploys"). Pages
commented on it with each pushed commit's preview: `https://89e1bc76.zorzo-site.pages.dev` for the first
commit (`b7c3333`) and `https://38cfe2e4.zorzo-site.pages.dev` for the last (`c03be9a`), plus the branch alias
`https://docs-readme-deploys.zorzo-site.pages.dev`. Both previews answered `200` on `/` and `/pt/`; the first,
checked further, had `<html lang="en">`, `/api/healthz` `503`, and meta `zorzo-api-commit` = `36803bf8`
(zorzo-api `main` then).

**Main:** #51 merged at 14:51:10 UTC as `57588fc`. Pages built it as production deployment `a12c17e2`
(its check run on `57588fc` passed); `https://a12c17e2.zorzo-site.pages.dev/` answered `200` at 14:52 UTC, and
`https://zorzo.dev.br/` served the same build.

**Hook:** zorzo-api pull request [#339](https://github.com/andrezorzo/zorzo-api/pull/339), touching only
`domains/zorzo/src/domain_zorzo/__init__.py`, merged at 14:47:03 UTC as `32cab56c`. Its `Site rebuild` run
[51360121529](https://github.com/andrezorzo/zorzo-api/actions/runs/51360121529) passed, and the hook's Pages
build put meta `zorzo-api-commit` = `32cab56c84e5a8c987f6eb94ebe81a0754c544cb` on `https://zorzo.dev.br/` by
14:48:39 UTC, about 1.5 minutes after the merge. No zorzo-api commit merged in between; the zorzo-site
production deployment `a12c17e2` that followed kept the same meta.

Every `Site rebuild` run on `main` before this one failed, as expected while the secret didn't exist.
