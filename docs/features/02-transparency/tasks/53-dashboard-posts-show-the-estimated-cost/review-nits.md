# Review nits: F02-T53

Findings from the review loop that were not applied. None of them changes behavior.

## simplify (2026-12-19)

- `seed.py`, `apply_paid_share`: it writes `budget_daily` with an INSERT and then an UPDATE; writing each row
  once would be simpler. Skipped: it would change the rng draw order the oracle fixes.
- `seed.py`, `apply_paid_share`: the UPDATEs could go through `executemany`. Skipped: at most 14 rows, a
  throwaway database.
