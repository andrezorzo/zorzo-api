# 02: Edge on Cloudflare with the static site

**Status:** in progress

**What to build:** A visitor opens `zorzo.dev.br` over HTTPS and gets the Astro site from Cloudflare Pages, in either language; questions show the offline state, since no backend is wired yet. The edge is code: a Terraform with the Cloudflare provider holds the zone, DNS, the WAF, the Pages project with its custom domain, and the edge function's routes, which answer `503` until later tasks fill them in. A pull request on zorzo-site gets a preview, and a corpus change merged in zorzo-api rebuilds the site through the deploy hook (spec "The edge").

**Decisions owned:**
- The Terraform's layout, where its state lives and how it is applied; consumed by 03 and 04.
- The edge function's structure and `_routes.json`; consumed by 03 and 04.
- The zorzo-api workflow that calls the deploy hook, and which paths trigger it.

**Decisions consumed from other tasks:**
- The Astro build, its output and how it reads zorzo-api (01).

**Blocked by:** 01 Site built by Astro.

- [ ] **AC1** · `zorzo.dev.br` and `zorzo.dev.br/pt/` serve the built site over HTTPS with a valid certificate, after the owner delegates the name servers at Registro.br (recorded in this task folder).
- [ ] **AC2** · `terraform plan` on a clean checkout shows no change against the live zone; the owner reviewed the first plan (recorded in this task folder).
- [ ] **AC3** · Requests to `/api/*`, `/dash/*` and `/data/*` invoke the edge function and get `503`; every other path is served as a static file without invoking it (tested in the local Pages runtime), and the front shows its offline state.
- [ ] **AC4** · A pull request on zorzo-site gets a preview URL; a push to its `main` deploys; a change merged to zorzo-api's domain folder calls the deploy hook and the next deploy records that zorzo-api commit.
- [ ] **AC5** · The WAF has the Free Managed Ruleset on and one rate limiting rule on every path that runs the edge function (`/api`, `/dash` and `/data`, bare or with a path below; owner's decision, 2026-12-09) at a provisional value, marked as such until 05 sets `WAF_RATE_LIMIT`.
