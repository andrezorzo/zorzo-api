# Delegation of zorzo.dev.br to Cloudflare (F05-T02, AC1)

## Before the change (owner step 5, 2026-12-10)

**Registro.br zone:** the domain uses Registro.br's DNS servers, in advanced mode, with no records ("Nenhum
dado encontrado" on the owner's screen).

Public DNS on the same day:

| Query | Answer |
| --- | --- |
| `dig NS zorzo.dev.br` | `a.sec.dns.br.`, `b.sec.dns.br.` |
| `dig DS zorzo.dev.br` | `10849 13 2 A832B3B9…501F26E2` (DNSSEC on, Registro.br's signing) |
| `A`, `AAAA`, `MX`, `TXT`, `CNAME` at the apex | none |
| `www.zorzo.dev.br` | none |

**Records the Terraform recreates:** none needed. No record is in use, so nothing is lost at delegation.

**DNSSEC:** on before the change. It must be off at Registro.br when the name servers change (owner step 7),
and `dig DS zorzo.dev.br` must come back empty afterwards; a DS left at the parent for keys Cloudflare doesn't
hold makes validating resolvers fail the whole domain.

## Delegation (owner step 7)

The owner set `cruz.ns.cloudflare.com` and `rudy.ns.cloudflare.com` at Registro.br, with DNSSEC off, on
2026-12-22. Registro.br removed the DS first and published the new name servers about two hours later: the
`.br` authority (`dig +norec NS zorzo.dev.br @a.dns.br`) answered with them from 23:55:26 UTC. The Pages
custom domain and its certificates were active the next morning; the checks below ran on 2026-12-23 at
13:40 UTC.

- `dig NS zorzo.dev.br`: `cruz.ns.cloudflare.com.`, `rudy.ns.cloudflare.com.`
- `dig DS zorzo.dev.br` (empty): empty, at the `.br` authority and at `1.1.1.1`
- `curl -sSI https://zorzo.dev.br/`: `HTTP/2 200`
- `curl -sSI https://zorzo.dev.br/pt/`: `HTTP/2 200`
- `curl -sSI http://zorzo.dev.br/` (`301` to HTTPS): `HTTP/1.1 301 Moved Permanently`, `Location:
  https://zorzo.dev.br/`
- `curl -sSI https://www.zorzo.dev.br/pt/` (`301` to `https://zorzo.dev.br/pt/`): `HTTP/2 301`, `location:
  https://zorzo.dev.br/pt/` (`https://www.zorzo.dev.br/` and `http://www.zorzo.dev.br/` also answer `301` to
  `https://zorzo.dev.br/`)
- Certificate subject, issuer and expiry (`openssl s_client`): apex `CN=zorzo.dev.br`, SAN `zorzo.dev.br`,
  issuer Google Trust Services `WE6`, valid 2026-12-23 10:08:35 UTC to 2027-02-21 09:08:34 UTC; `www` serves
  `CN=zorzo.dev.br` with SAN `*.zorzo.dev.br`, `zorzo.dev.br`
- Both pages in their language, with the offline state: `/` has `<html lang="en">` and `/pt/` has
  `<html lang="pt-BR">`; with `/api/healthz` answering `503` (no backend yet), a headless Chrome render of
  each shows the chat box with its offline line, "The backend is unreachable. The box comes back by itself
  when it returns." and "O backend está fora do ar. A caixa volta sozinha quando ele voltar."
