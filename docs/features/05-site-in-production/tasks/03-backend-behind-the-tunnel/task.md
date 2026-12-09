# 03: Backend live behind the Tunnel

**Status:** in progress

**What to build:** A visitor asks a question on `zorzo.dev.br` and watches the steps and the answer stream live from the production backend; traces and dashboard pages open on the same address. The VPS runs the production compose with `cloudflared`, opens no web port, and answers only requests the edge function sends with its Access token; each visitor is counted by their own address (spec "The backend behind the Tunnel").

**Decisions owned:**
- The provisioning script that takes a fresh VPS to a running stack.
- The production compose: restart policy and start order (LLD "Open questions").
- The name of the header that carries the visitor's address (LLD "Open questions").

**Decisions consumed from other tasks:**
- The edge function's structure and the Terraform's layout (02).

**Blocked by:** 02 Edge on Cloudflare with the static site.

- [ ] **AC1** · The owner buys the VPS; the provisioning script takes it from a fresh install to the running stack, and a port scan from outside shows only SSH (recorded in this task folder).
- [ ] **AC2** · A request to the Tunnel's hostname without the edge function's Access token is refused; the same request through `zorzo.dev.br` reaches the API.
- [ ] **AC3** · The edge function forwards `/api/*` and `/dash/*` with the token and the visitor's address, passes a streamed body through chunk by chunk, refuses a body over `MAX_BODY_BYTES`, and caches `/dash/*` by path, `lang` and `window` for the page's `max-age` (tested in the local Pages runtime against a fake upstream).
- [ ] **AC4** · The API reads the visitor's address from the new header and refuses a production request without it, as it did with CloudFront's (gate tests); zorzo-api LLD "Security" takes the planned change in place of the current rule.
- [ ] **AC5** · The front treats `524` and `530` as the offline state, like `502` and `504` (browser test); zorzo-site's LLD and zorzo-api LLD "Client" take the planned change.
- [ ] **AC6** · A slow fake stream with quiet gaps longer than `PING_INTERVAL` reaches the browser event by event through `zorzo.dev.br`, and a question answered in production shows its steps live (recorded in this task folder).
- [ ] **AC7** · The admin answers only through the SSH tunnel; `/dash/admin/` on `zorzo.dev.br` answers 404.
