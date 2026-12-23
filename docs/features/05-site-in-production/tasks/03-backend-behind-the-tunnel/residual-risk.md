# Residual risk (F05-T03)

Coverage gaps accepted in review, with what stands behind each.

- **The edge cache's per-visitor directives aren't proven by a test.** zorzo-site's `edge/backend.js`
  `cacheable()` refuses to store a dashboard answer whose `Cache-Control` has `private`, `no-store` or
  `no-cache` (also as `private="..."`), and one with a `Vary` other than `Accept-Encoding` (zorzo-api LLD,
  section 8 "Dashboard pages"). The `Vary` refusal is caught by `tests/edge/backend.test.mjs` when reverted;
  the three directives aren't: the local runtime's Cache API (miniflare, on `http-cache-semantics`) refuses
  those answers on its own, so a revert of the edge's check changes nothing a test can see. A unit test of
  `cacheable` would need an export the plan didn't agree on. What stands behind it: the public dashboard
  process sends none of those directives on its cached pages, and Cloudflare's Cache API follows the same
  HTTP caching rules; whether it refuses each one the same way is not verified.
