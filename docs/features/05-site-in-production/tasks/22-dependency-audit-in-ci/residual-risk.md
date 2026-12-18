# F05-T22 residual risk

| Risk | Why it is accepted | What would end it |
| --- | --- | --- |
| GitHub disables a public repository's scheduled workflows after 60 days without activity, so the daily audit stops silently on an idle repository. | Both repositories change often; GitHub emails before disabling; the owner turns the schedule on again. | A task that adds a heartbeat if the repositories ever go quiet. |
| The vendored three.js copies (zorzo-site `src/vendor/three/`, zorzo-api's dashboard) have no lockfile entry, so osv-scanner never sees them. | A new three.js is already a reviewed, hand-made change; the copy runs in visitors' browsers on the site's own scenes only. | A small SBOM or custom lockfile listing the vendored version, read by the audit. |
| Out of scope of this audit: the Docker base image and its system packages, the gitleaks binary, the Terraform providers' lock, and the pinned GitHub Actions. | Each has its own pin and a hand-made upgrade; none comes through a lockfile osv-scanner reads. | A later task (image scanning, and a check of the actions' pins). |
| orjson 3.13.0 (PYSEC-2026-4403 to -4406) and css-what 7.0.0 (three advisories) are accepted until 2027-01-17. | No fixed orjson release; css-what's fix needs a major that svgo doesn't take, and it runs only at build time. The reasons are in each `.github/osv-scanner.toml`. | The daily audit fails on 2027-01-17, and each entry is bumped or renewed. |
