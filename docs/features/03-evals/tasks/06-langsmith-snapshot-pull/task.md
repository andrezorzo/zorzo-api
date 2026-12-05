# 06: LangSmith snapshot pull

**Status:** in progress

**What to build:** The snapshot pull command also pulls LangSmith's project stats and experiment results (never raw traces) into `external_snapshots`, each source on its own, skipped without its key, keeping the last snapshot on a failure as UptimeRobot does. The task decides what `/dash/evals` shows of them; if they add nothing the PRD asks for, it leaves them out of the page and updates the LLD and HLD lines that name them (spec "LangSmith snapshot pull").

**Decisions owned:**
- What the page shows of the LangSmith snapshots, or that it shows none.

**Decisions consumed from other tasks:**
- The page's sections (01).

**Blocked by:** 01 Evals page with the current results.

- [ ] **AC1** · A good pull adds the LangSmith snapshots under their own kinds; a failed one writes the `snapshot_failed` log row and keeps the last; without the key no call is made; UptimeRobot's pull is unaffected either way.
- [ ] **AC2** · The page shows what the plan decided, with the snapshot's time, or nothing, with the LLD ("Dashboard pages", "7. Background processes", "4. Data") and HLD ("6.5 Dashboard data") updated to match.
