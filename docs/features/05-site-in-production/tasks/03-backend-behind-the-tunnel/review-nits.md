# Review nits (F05-T03)

Nits from the review rounds, left for a later cleanup task (AGENTS.md, "Review findings").

## zorzo-api

- `infra/provision.sh`, `key_fingerprint`: the awk reads only the first `fpr` line, so a downloaded key file
  with a second key appended would pass, and `Signed-By` trusts every key in the file. Count the `pub`
  records and require exactly one. (Needs a compromise of `download.docker.com` over TLS.)
- `infra/compose.production.yaml`: the app services have `build` and `image: zorzo-api/<target>:local` but no
  `pull_policy: build`, so Compose tries a registry pull first; and provisioning's `compose build` skips the
  profile services, so the first `run --rm ingest` builds then. Add `pull_policy: build` until F05-T05 sets
  `IMAGE_REPO`, or build with `--profile ingest --profile evals`.
- `infra/terraform/tunnel.tf`: the `/dash/admin` 404 rule is case-sensitive (`/dash/Admin` reaches the public
  dashboard, which has no admin route). Defense in depth only.
- `infra/provision.sh`: `chown -R zorzo /opt/zorzo-api` lets `zorzo` edit the script and units root then runs;
  `zorzo` already has `docker` and `sudo`, so it adds no privilege.
- The Terraform state holds the service token's secret and the tunnel token; the outputs are `sensitive`, and
  the state is the private R2 bucket (`zorzo-tfstate`), read with a bucket-scoped token.
- `infra/systemd/*`: the header comments still say the units are installed by hand at deploy time;
  `provision.sh` installs them now.

## zorzo-site

- `edge/backend.js`, `cacheable`: no status check, so a `4xx`/`5xx` with `public, max-age` would be cached;
  require `200`.
- `edge/backend.js`: `lang` and `window` are forwarded as sent, so random values give a cache miss each; forward
  only the values the dashboard accepts.
- `edge/backend.js`: `redirect: "manual"` passes a `3xx` and its `Location` through; an Access redirect would
  show the team name and the Tunnel's hostname (both public). Map an off-site `Location` to `502`, or leave it.
- `tests/edge/backend.test.mjs`: the cache-failure paths (a throwing `match` or `put`) have no test; the local
  runtime can't make the Cache API throw without a hook in shipped code.
- `tools/serve.py`, `tools/pack_brain.py`: docstrings still name CloudFront.
