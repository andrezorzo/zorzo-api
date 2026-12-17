# F05-T16: off-site checklist

The owner's steps off the site ([task.md](task.md), "Off the site"; [plan.md](plan.md), "Order of the work, and the
pull requests"). They run after launch (F05-T02's Registro.br step), with AC4 (decision "The live site"); the records
pull request that sets the task "done" ticks them.

## Search engines

- [ ] **Google Search Console, Domain property** for `zorzo.dev.br` (search.google.com/search-console → Add property →
  Domain), so every scheme and subdomain is one property.
- [ ] **Its DNS TXT record** (`google-site-verification=…`) added in `infra/terraform/`, since Terraform owns the zone's
  records: a small zorzo-api pull request, high tier (the owner reads the diff and authorizes it by name). Applied, then
  "Verify" in Search Console.
- [ ] **The sitemap submitted** in Search Console (Sitemaps → `https://zorzo.dev.br/sitemap-index.xml`), and its status
  read as "Success" with the pages discovered.
- [ ] **Bing Webmaster Tools** (bing.com/webmasters): the site imported from Search Console, with no second
  verification; the sitemap comes with it (check it is listed).

## Links to the site

- [ ] **LinkedIn profile**: `https://zorzo.dev.br/` in the profile's website field (Contact info → Website) and in the
  "Featured" section.
- [ ] **LinkedIn posts**: a post that announces the site or a blog post links its page on `zorzo.dev.br`.
- [ ] **GitHub profile README** (`andrezorzo/andrezorzo`): a link to `https://zorzo.dev.br/`.
- [ ] **The public repositories' "Website" field** (About → Website): `https://zorzo.dev.br/` on `zorzo-api`,
  `zorzo-site` and the other public repositories.

## Republishing a post elsewhere

Only with the canonical link to the post on the site, so the site's page stays the one search engines rank:

- [ ] **dev.to**: `canonical_url: https://zorzo.dev.br/blog/<slug>/` in the post's front matter (or "Canonical URL" in
  its settings).
- [ ] **Medium**: through its import tool (Import a story → the post's URL), which sets the canonical link to the
  original.
