# Review nits left for later

Findings the F02-T03 reviews rated as nits or accepted risks, left out of the PR on purpose: none of them
changes behaviour today. A later cleanup task picks them up.

| File | Problem | Suggested fix | Status |
| --- | --- | --- | --- |
| `apps/dashboard/data/snapshots.py`, `_pull_one` | No test covers the `transaction.atomic()` around a source's inserts: UptimeRobot returns one row, so a failure halfway through a source can't be set up through the command (the only approved seam). Accepted risk until a source returns several rows. | When F03 adds the LangSmith source, test a two-row pull whose second insert fails at the seam that task approves. | open |
| `infra/systemd/zorzo-snapshots.service` (and the retention unit it copies) | `ExecStartPre` tests `$COMPOSE_FILE` as one path, but compose accepts a colon-separated list; a base plus override setup would make the unit fail on every tick. | Split on `:` and test each file, or document that one file is supported. | fixed in zorzo-api #TBD-infra: the units say one file is supported (the nightly unit too) (F02-T28) |
| `apps/dashboard/data/snapshots.py`, `_utc` | Fractions of a second in UptimeRobot's `from`/`to` are dropped, so the stored window can be up to a second wider than the one the figure covers. | Accept, or refuse answers whose times carry fractions. | open |
| `apps/dashboard/data/snapshots.py`, `_iso` | A naive datetime would come out with no zone suffix; every caller passes an aware UTC time today. | Assert a zero UTC offset in `_iso`. | open |
| `tests/infra/test_systemd_units.py` | The retention test still spells out the compose-file check string that the snapshot test reads from `COMPOSE_FILE_CHECK` (the retention tests were left as on main, per the plan). | Use the constant in both tests in a later change. | open |
| `apps/dashboard/data/management/commands/pull_snapshots.py` | Besides "uptimerobot: failed (<class>)", Django also prints "CommandError: snapshot pull failed" on stderr; the plan names only the first line. | Accept (it's how `CommandError` exits non-zero), or exit with `sys.exit(1)` after the line. | open |
