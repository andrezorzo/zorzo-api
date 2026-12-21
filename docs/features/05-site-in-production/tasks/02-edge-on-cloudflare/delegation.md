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

A definir: date the two Cloudflare name servers were set, and the checks below.

- `dig NS zorzo.dev.br`:
- `dig DS zorzo.dev.br` (empty):
- `curl -sSI https://zorzo.dev.br/`:
- `curl -sSI https://zorzo.dev.br/pt/`:
- `curl -sSI http://zorzo.dev.br/` (`301` to HTTPS):
- `curl -sSI https://www.zorzo.dev.br/pt/` (`301` to `https://zorzo.dev.br/pt/`):
- Certificate subject, issuer and expiry (`openssl s_client`):
- Both pages in their language, with the offline state:
