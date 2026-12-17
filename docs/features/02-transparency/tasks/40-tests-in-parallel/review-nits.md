# Review nits for F02-T40

Recorded for a later cleanup task; not fixed here.

- `docs/features/02-transparency/tasks/40-tests-in-parallel/measurements.md`, AC1 table, "Parallel (run 1
  below)" row: repeats AC2's run 1 figures. Suggested fix: keep only the command, workers and largest process,
  and point to AC2's run 1.
  **Status (F05-T17):** fixed in zorzo-api #298
- `pyproject.toml`, the `addopts` comment: "(the full verification and CI pass `-n auto`)" names the callers,
  one more place to update if they change. Suggested fix: drop the parenthetical.
  **Status (F05-T17):** fixed in zorzo-api #298
