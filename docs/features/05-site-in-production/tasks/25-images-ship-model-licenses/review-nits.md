# F05-T25 review nits

Recorded for a later cleanup task; none blocks the task (AGENTS.md, "Review findings").

- **`infra/Dockerfile`, `base`'s `COPY --chmod=444 NOTICE /app/NOTICE` (simplify, efficiency).** As `base`'s last
  instruction, an edit to `NOTICE` invalidates every target's later layers: the dashboard's `collectstatic`, the
  ingest's apt install and gitleaks download, and the api's model download (which F05-T24's `COPY` already
  invalidated). The placement is plan-fixed (decision 2) and `NOTICE` rarely changes. Suggested fix, if rebuilds
  ever hurt: copy `NOTICE` as the last instruction of each target stage instead, with the test checking each
  target rather than `base`.
