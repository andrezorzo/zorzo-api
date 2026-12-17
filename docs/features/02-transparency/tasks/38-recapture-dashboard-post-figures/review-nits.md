# Review nits for F02-T38

Recorded for a later cleanup task; not fixed here.

## zorzo-api (`feature/f02-t38-recapture-figures`, 2026-12-11)

**Simplify:** applied the highlight trace's cost computed before its insert, one branch for a span's model
columns, one fallback flag in `seed_days`, the fallback rule explained once, and `figures.mjs`'s staging through
`bypassCSP` and a style tag (in place of a copy of `check.mjs`'s CSSOM insertion) with a flatter figures table.
**Code review, high:** one important finding, fixed in `35bfbcb` (the capture had no reduced motion, so the
script-driven beam and lit rims made two captures differ); the fix's round came back clean. **Security audit**
(guidance mode, on the diff): nothing; a local dev seed with parameterized SQL and its throwaway-name guard, and
a capture script that only reads a local dashboard.

- `tools/browser-check/figures.mjs`, the figures loop: the two trace figures open one context each and load the
  same page twice. Suggested fix: one context for both, the timeline first, then hide `.t-steps` for the header
  and claims.
  **Status (F05-T17):** kept: as A2, it waits for the next recapture.
- `tools/browser-check/figures.mjs`, the arguments: `parseArgs`, the usage exit, the base URL's trailing slash
  and the default temp folder repeat `check.mjs`'s. Suggested fix: leave as is unless a third script appears,
  then move them to a shared module.
  **Status (F05-T17):** kept: the item's condition, a third script, isn't met (`check.mjs` and `figures.mjs` only).

## zorzo-site (`feature/f02-t38-recapture-figures`, 2026-12-11)

**Simplify, code review (high), security audit:** nothing (four PNGs and three `figures.yaml`, no code).
