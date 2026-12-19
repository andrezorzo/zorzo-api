# F05-T22 dependency audit check (AC1, AC2)

## AC1: the audit fails on a known vulnerability and passes on today's lockfiles

The first push of each pull request held the workflow and an accepted list with no entry; the second added the bump
and the accepted entries (plan, "Commit order").

| Repository | Run | Result | Advisories listed |
| --- | --- | --- | --- |
| zorzo-api #307 | [red](https://github.com/andrezorzo/zorzo-api/actions/runs/50389062230) | exit 1 | Django: GHSA-c7wh-8726-4mmj (critical), GHSA-fh3p-824r-m74q, GHSA-2q44-jvmf-fqjp, GHSA-6v66-qxmf-99r3, GHSA-hp5x-9rj6-742r, GHSA-863v-qwvv-xg3r, GHSA-q4vj-h54x-h77f; orjson: PYSEC-2026-4403, -4404, -4405, -4406 |
| zorzo-api #307 | [green](https://github.com/andrezorzo/zorzo-api/actions/runs/50389317569) | pass | the four orjson ones "filtered out because: <reason>"; no "unused ignores" line |
| zorzo-site #49 | [red](https://github.com/andrezorzo/zorzo-site/actions/runs/50389079258) | exit 1 | ws: GHSA-37g9-w4hg-h9qr; css-what: GHSA-4x64-245j-54h4, GHSA-2xp8-p559-r942, GHSA-9j36-46c5-8qff |
| zorzo-site #49 | [green](https://github.com/andrezorzo/zorzo-site/actions/runs/50389327087) | pass | the three css-what ones "filtered out because: <reason>"; no "unused ignores" line |

**Expired entries, local run (2026-12-18):** with each repository's `.github/osv-scanner.toml` copied and every
`effectiveUntil` set to 2026-12-17, `osv-scanner scan source --config <copy> --recursive .` (osv-scanner 2.7.1, the
binary whose SHA-256 the workflows pin) exited 1 in both: zorzo-api listed PYSEC-2026-4403 to -4406, zorzo-site
the three css-what advisories.

**ws:** wrangler 4.171.0 brought ws 8.23.1, and the edge tests passed on it (4 of 4); the plan's fallback (an npm
override of ws) wasn't needed.

## AC2: a new advisory reaches the owner without a pull request

To fill after the merge, for each repository: the first run started by `schedule`, a run started by hand with
`rehearse_failure` (it fails, listing the accepted advisories), and the owner's confirmation that GitHub's email
for the failed run arrived (owner step 2).

| Repository | Scheduled run | Rehearsal run | Email arrived (owner) |
| --- | --- | --- | --- |
| zorzo-api | [success](https://github.com/andrezorzo/zorzo-api/actions/runs/50502524364), 2026-12-19 15:04 UTC | [failed as intended](https://github.com/andrezorzo/zorzo-api/actions/runs/50394756361) | yes, 2026-12-18 |
| zorzo-site | [success](https://github.com/andrezorzo/zorzo-site/actions/runs/50502383863), 2026-12-19 15:02 UTC | [failed as intended](https://github.com/andrezorzo/zorzo-site/actions/runs/50394761227) | yes, 2026-12-18 |

The schedule asks for 09:23 UTC; GitHub started both runs about five and a half hours late, which its docs allow
for scheduled workflows under load. A passing scheduled run sends no email; the rehearsal runs proved the failure
path and its email.
