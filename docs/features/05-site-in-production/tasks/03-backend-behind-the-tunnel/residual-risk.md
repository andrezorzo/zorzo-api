# Residual risk (F05-T03)

Coverage gaps accepted in review, with what stands behind each.

- **Two of the edge cache's per-visitor directives aren't proven by a test.** zorzo-site's `edge/backend.js`
  `cacheable()` refuses to store a dashboard answer whose `Cache-Control` has `private`, `no-store` or
  `no-cache` (zorzo-api LLD, section 8 "Dashboard pages"). Mutation runs on `tests/edge/backend.test.mjs`
  catch a revert of `public`, of `max-age` above zero, of `private` (unquoted `private=Set-Cookie`), of the
  directive-name match and of the `Vary` rule; a revert of `no-store` or `no-cache` passes, because the local
  runtime's Cache API (miniflare, on `http-cache-semantics`) refuses those answers on its own, every form
  tried. A unit test of `cacheable` would need an export the plan didn't agree on. What stands behind it: the
  public dashboard process sends neither directive on its cached pages, and Cloudflare's Cache API follows
  the same HTTP caching rules; whether it refuses them the same way is not verified.
