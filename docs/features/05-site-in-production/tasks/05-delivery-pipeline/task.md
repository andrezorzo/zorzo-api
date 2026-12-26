# 05: Delivery pipeline

**Status:** in progress

**What to build:** A change merged to zorzo-api reaches production without manual steps: the image is built and pulled by the VPS, migrations run, a smoke test decides and a failure rolls back. A merged corpus change runs the ingest on the VPS, which activates the version only when its evals pass. The owner hears when the site is down, and the launch values the documents left open are set (spec "Delivery").

**Decisions owned:**
- The deploy workflow and the smoke test's golden question.
- `WAF_RATE_LIMIT`'s per-10 s value (LLD "Open questions").
- The uptime monitors and what they probe.

**Decisions consumed from other tasks:**
- The provisioning script and the production compose (03).
- The R2 adapter of the DataPublisher (04).
- Both eval timers held back until launch, `zorzo-nightly-eval.timer` and `zorzo-weekly-eval.timer` (F05-T31; LLD
  section 7, "Nightly eval" and "Weekly full eval"): where this task's plan names only the nightly timer (lines 17,
  418 and 489), launch removes the held-back list, enables both and checks both (owner's decision, 2026-12-24).
- The `backup` image sits in the `backup` profile, so a plain `docker compose build` or `pull` skips it: the deploy
  pulls (or builds) the `backup` target by `IMAGE_TAG` too, so the timers' runs use the deployed code (F05-T04;
  owner's decision, 2026-12-26).

**Blocked by:** 03 Backend live behind the Tunnel; 04 Data and backups on R2; 24 The API image ships the Llama license and notice; 25 The images ship their models' licenses; 26 The images ship their tools' licenses.

- [ ] **AC1** · A merge to zorzo-api's `main` builds the image, pushes it to GHCR, and the VPS runs it after the migrations; a deploy whose smoke test fails restores the previous image (recorded in this task folder).
- [ ] **AC2** · A merged corpus change runs the ingest on the VPS over SSH; a version whose evals fail stays inactive and the workflow fails with the report; a passing one goes live and publishes its data.
- [ ] **AC3** · `WAF_RATE_LIMIT` has its per-10 s value in the LLD and in the Terraform, set next to the app's own limits.
- [ ] **AC4** · UptimeRobot probes the home page and the health endpoint and emails the owner when either is down; a Telegram alert sent from production reaches the owner (recorded in this task folder).
- [ ] **AC5** · The HLD flows "6.3 Corpus ingestion and activation" and "6.4 Change delivery with the eval gate" match what was built, and the server can be rebuilt from the repositories and the latest backup (recorded in this task folder).
