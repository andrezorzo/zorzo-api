# Review nits (F05-T22)

| File | Problem | Suggested fix | Status |
| --- | --- | --- | --- |
| zorzo-site `.github/workflows/dependency-audit.yml` (and `ci.yml`) | `actions/checkout@v4` is a tag that can move, while zorzo-api pins the commit SHA (code-review). The plan kept the site's convention. | Pin the site's actions by SHA with the version in a comment, as zorzo-api does, in both workflows. | open |
| both `.github/osv-scanner.toml` | The same `reason` is repeated on each entry of one package (4 orjson, 3 css-what), so a renewal edits identical strings that can drift (simplify). | Keep one full reason and "Same as <id>" on the others, if osv-scanner's log stays readable. | open |
| both `.github/osv-scanner.toml` headers | The entry rules are written in the header, in `AGENTS.md` and in the LLD (simplify). | A two-line header pointing to `AGENTS.md`. | open |
| zorzo-site `docs/lld.md` wrangler row | It repeats the `compatibility_date` reasoning the `wrangler.toml` comment already holds (simplify). | Keep it in one place. | open |
