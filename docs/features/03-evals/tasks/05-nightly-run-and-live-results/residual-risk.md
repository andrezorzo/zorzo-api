# Residual risk: F03-T05

- **Postgres at boot (deploy):** the nightly unit waits up to 5 minutes for Postgres before a catch-up run, which
  works only if the production compose file restarts the postgres container at boot (`restart: unless-stopped` or
  similar). The local `infra/compose.yaml` has no restart policy; the deploy task must set one, or every catch-up
  run fails after the wait.
