# Residual risk (F02-T06)

| Risk | Why it is accepted | What would show it |
| --- | --- | --- |
| A render runs 6 queries and scans the window of `public_traces` 4 times (T32-31). | Bounded by retention, F02-T31's indexes and the edge cache. | The activity page's render showing in latency. (F02-T32) |
| `activity(now=…)` sets the window start from Python's clock while the SQL compares `expires_at` with the database's `now()` (T32-32). | The dashboard and Postgres share one host clock in production. | The dashboard and the database running on hosts with clock skew. (F02-T32) |
| The page's statements share no snapshot, so a trace inserted between them can make the day columns differ by one from the questions figure (T32-33). | The mismatch is transient and rare, and the review offered to accept it. | The owner seeing the day columns disagree with the questions figure. (F02-T32) |
