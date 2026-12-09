# Residual risk (F05-T02)

| Risk | Why it is accepted | What would show it |
| --- | --- | --- |
| zorzo-site's `npm audit` reports three high-severity advisories in `ws` (GHSA-37g9-w4hg-h9qr), pulled in through miniflare by wrangler 4.167.0. | wrangler is a dev dependency that runs only the local Pages runtime of the edge tests, bound to `127.0.0.1`; nothing of it ships to Pages. The fix is wrangler ≥ 4.171, newer than the two-week pinning rule allows today. A later task moves wrangler to a release that fixes it. (owner, 2026-12-09) | A `ws` advisory that reaches a shipped file, or wrangler's runtime listening beyond loopback in the tests. |
