# 03: Snapshot pull

**Status:** in progress

**What to build:** The uptime figure the status shows comes from UptimeRobot: a Django command, run by a systemd timer every `SNAPSHOT_INTERVAL`, pulls it into `external_snapshots`. A failed pull logs and keeps the last snapshot; without the key the command does nothing. The LangSmith part of the same command belongs to F03.

**Blocked by:** None (can start immediately).

- [ ] **AC1** · Against a fake UptimeRobot server, a good pull adds a snapshot with its time (seam 3).
- [ ] **AC2** · A failed pull writes a `log_event` and keeps the last snapshot.
- [ ] **AC3** · With no UptimeRobot key the command makes no call and exits cleanly.
- [ ] **AC4** · The timer unit runs the command every `SNAPSHOT_INTERVAL`, and the key is a secret of the env file (LLD "Values and configuration").
