# Plan for F05-T30: Swap on the VPS, so an eval run fits beside the running API

Task: [task.md](task.md) · Spec: [spec.md](../../spec.md) · PRD: [prd.md](../../prd.md)

**Size: not small** (a `plan.md`). It changes `infra/` and `.github/workflows/ci.yml`, both in the high risk tier, so
the owner names the pull request, and it sets two values in LLD section 9. It touches one repository (zorzo-api),
adds no package dependency, and creates or changes no route, event, table or environment variable.

Planned in one wave with F05-T31 (an activation gate sized to the change) and F05-T33 (answers within the request
deadline on the VPS). The three share no decision. T31's AC2 and T33's runs on the VPS run beside the API because of
this task's swap.

## What is known

Checked on 2026-12-23. Nothing was run on the VPS, and no key or billable call was used.

- **The kill, from the task and the owner's session on the VPS** (Contabo, Ubuntu 26.04, 4 vCPU, 7.75 GB of RAM, no
  swap, Docker 29, Compose 5.8): `rag_evals --version 2` took about 3.3 GB, the API about 2.2 GB and Ollama with
  `bge-m3` about 1.35 GB. The run was killed twice (`OOMKilled=true`, exit 137) and ran only with the API stopped.
  Postgres, the two dashboard processes, `cloudflared`, Docker and the OS were not measured. A rough guess is about
  1 GB together, which puts the stack with a run at about 7.9 GB, over the RAM.
- **`infra/provision.sh` today** (F05-T03): ten numbered steps, run as root. Phase one (steps 1 to 7) runs on every
  run. It ends at step 7 when `infra/.env` is missing, and phase two (steps 8 to 10) runs when the file exists.
  Every step checks before it writes (`write_file` writes only content that differs). The script exits on its first
  failure (`set -euo pipefail`). The only check in CI is `shellcheck infra/provision.sh`. No test runs it, since it
  needs root, Ubuntu 26.04 and `/opt/zorzo-api`.
- **F05-T05's plan** (committed, no code yet) changes the same script: `jq`, a new step after step 4, `pull` in
  step 8, the nightly timer's exception removed. It widens CI's step to `shellcheck infra/*.sh` and adds stubs in
  `tests/infra/stubs/` for its own scripts. Whichever task merges second rebases. The two changes don't overlap in
  behavior, only in the step numbers.
- **util-linux 2.41.3** (Ubuntu 26.04.1, the VPS's release; read in `mkswap(8)` and tried on a 1 MiB file as a
  normal user): `mkswap --file --size <bytes> <path>` creates the file with mode `0600` and its blocks allocated,
  at exactly that size, and sets the no-copy-on-write attribute on a new file (2.41). Run as a normal user on a
  file that already exists, it fails to set the permissions, so the script deletes the old file first and the test
  stubs `mkswap`. `swapon --show=NAME --noheadings` lists the active swap areas.
- **systemd** (`systemd.swap(5)` on the same machine): a swap line in `/etc/fstab` becomes a swap unit at boot
  (`systemd-fstab-generator`), with `Requires=` and `After=` on the mount of the file's directory. Ubuntu's own
  installer writes `/swap.img none swap sw 0 0` (that line is on this 26.04 machine).
- **sysctl on Ubuntu 26.04:** `/etc/sysctl.conf` is gone. The files in `/usr/lib/sysctl.d/` (`10-` to `55-`) don't
  set `vm.swappiness`, whose default is 60. `systemd-sysctl` applies `/etc/sysctl.d/*.conf` at boot in name order.
- **Docker without memory limits:** a container with no `mem_limit` can use the host's swap. The kernel's OOM
  killer picks the process with the highest badness: its resident memory, swap and page tables, plus
  `oom_score_adj`. Today every container's `oom_score_adj` is 0, and the eval run, the biggest process, is the one
  it picked.
- **Not verified, checked on the VPS (AC2):** the VPS's free disk (Contabo's plan is 75 GB NVMe or more), the
  filesystem of `/`, and whether `docker compose run` gives the run's container the service's `oom_score_adj`
  (recorded from `docker inspect`).

## Criteria

### AC1

**Mark:** integration test.

**Scenario:** Given a machine with no swap and `vm.swappiness` at 60, when the swap step runs, then
`/swap.img` is a 4 GiB swap area turned on, `/etc/fstab` has its one line, `/etc/sysctl.d/90-zorzo-swap.conf` sets
`vm.swappiness = 10` and the running value is 10. When the step runs again, nothing is created, turned off or
written. Given a swap file of another size, the next run replaces it. Given a `swapoff` that fails, the run stops
with the reason and leaves the old swap on. And `provision.sh` runs the step in phase one, before the env file
check.

**Planned test:** integration, `tests/infra/test_swap.py` (new). It runs `infra/swap.sh` with `subprocess`. The
paths and the size come from the script's test overrides: a temporary `SWAP_FILE`, `FSTAB` and `SYSCTL_FILE`, and
`SWAP_SIZE_BYTES` at 1 MiB. Stubs for `mkswap`, `swapon`, `swapoff` and `sysctl` go first on `PATH`. The fixture
writes them into `tmp_path`, so they never meet F05-T05's `tests/infra/stubs/`. Each stub appends its call to a log
and keeps a little state in files: the active swap areas and the running swappiness. `mkswap --file --size N path`
makes a file of N bytes with mode `0600`. `swapoff` fails when a test asks it to. The cases:

- "a fresh machine gets the swap file, its fstab line and the swappiness": exit 0. The file has the size, mode
  `0600` and is active. `FSTAB` keeps its seeded lines and gains exactly `<file> none swap sw 0 0`. `SYSCTL_FILE`
  holds `vm.swappiness = 10`, and the running value is 10.
- "a second run changes nothing": exit 0, no `mkswap`, `swapon <file>` or `swapoff` call in the log after the first
  run, and `FSTAB` and `SYSCTL_FILE` keep their bytes and modification times.
- "a swap file of another size is replaced": an active 2 MiB file becomes an active 1 MiB file, through `swapoff`,
  `mkswap` and `swapon`, in that order.
- "an inactive swap file is made again and turned on": a file of the right size that isn't active.
- "a failed swapoff stops the run and leaves the old swap on": exit non-zero, the message names the free memory and
  the re-run, and the old file is still active at its old size.
- "an fstab line for the file with other options is replaced": the other lines are kept byte for byte.
- "a swappiness changed by hand is set back": the running value 60 with the file already right becomes 10.

One more case, in the same file, reads `infra/provision.sh`: "the swap step runs in phase one". The script's call
of `infra/swap.sh` comes before its phase-one `exit 0`. Supporting check: CI's `shellcheck` covers
`infra/swap.sh`.

### AC2

**Mark:** human review.

**Scenario:** Given `eval-beside-api.md` in this folder, when the reviewer reads it, then it shows, on the VPS,
after `provision.sh`'s run with this task's code:

- the run's "Swap" step output, then `swapon --show`, `sysctl vm.swappiness`, the `/swap.img` line of
  `/etc/fstab`, and `df -h /`;
- a second `provision.sh` run whose "Swap" step reports it unchanged;
- `docker compose ps` before the eval run, with `postgres`, `ollama`, `api`, `dashboard`, `dashboard-admin` and
  `cloudflared` up, and the `api` container's `StartedAt` and `RestartCount`;
- the pre-release run (`rag_evals --version <N>`) started in the `evals` service with the stack up, and its report
  and JSON summary line. The run completes when it stores its result, passing or failing: exit 0 or 1, never 137.
  Its verdict belongs to F05-T33 and the activation, not to this criterion;
- `free -m` sampled every minute through the run, with the highest swap used;
- after the run: `docker inspect` of the run's container showing `OOMKilled=false`, its exit code and
  `OomScoreAdj` 500; `docker inspect` of `api` with the same `StartedAt` and
  `RestartCount` as before; `docker compose ps` with every service still up; and
  `journalctl -k --since <start>` with no `Out of memory` or `oom-kill` line;
- for F05-T33, as data and not as the proof: `vmstat 60` swap-in and swap-out through the run, and the run's
  unmeasured cases ("degraded deadline") next to the 23 of the run of 2026-12-23 with the API stopped.

Supporting check, not the proof: `tests/infra/test_compose_production.py`'s new case "the eval run is the process
the kernel kills first, and no service has a memory limit" (the `evals` service has `oom_score_adj: 500`, and no
service has `mem_limit`, `memswap_limit` or `deploy.resources.limits.memory`).

## Contract

The contract doesn't change: no route, event or table. The three new values are in LLD section 9 ("Documents
updated").

## Contract verification

None.

## Decisions

**Libraries before our code**, one verdict per piece. These are operating system settings, so the "libraries" are
the system's own tools:

- **The swap file:** util-linux's `mkswap --file --size` (2.41.3 on Ubuntu 26.04, What is known). One command
  sets the size, the allocated blocks, the mode and the no-copy-on-write attribute, in place of `fallocate`,
  `chmod` and `mkswap`.
- **Turning it on at boot:** one `/etc/fstab` line, the same one Ubuntu's installer writes, which systemd turns
  into a swap unit.
  - Not used: a hand-written `swap.img.swap` unit. It works the same, but `fstab` is where Ubuntu, `swapon -a` and
    an operator look.
- **Swappiness:** a file in `/etc/sysctl.d/`, which `systemd-sysctl` applies at boot.
- **Not used:**
  - zram (`systemd-zram-generator`, `zram-tools`): compressed swap kept in RAM. The biggest parts of the eval run
    and the API are model weights, which compress poorly, and zram's pages come out of the same 7.75 GB. Judged
    from their docs; neither is installed.
  - `swapspace`: a daemon that adds and removes swap files under load, so the size changes and a re-run has no
    fixed state to check.
  - `dphys-swapfile`: Raspberry Pi OS's tool, not Ubuntu's.
  - Ansible and cloud-init: F05-T03's verdict stands.
- **What stays ours:** about forty lines of `infra/swap.sh`. The checks before each write and the resize can't come
  from a tool.

**The swap step** (decision owned): a script of its own, `infra/swap.sh`, called by `provision.sh`. Only that
script can be tested: `provision.sh` needs root, Ubuntu 26.04 and `/opt/zorzo-api` from its first line.

- **Where it runs:** a new step 7, "Swap", after the firewall and before "The checkout and the env file", so it runs
  in phase one and on every run (steps 7 to 10 become 8 to 11). On a fresh VPS the swap is on before phase two
  builds the images. On the running VPS, the owner's next `sudo provision.sh` turns it on.
- **Its interface:** `infra/swap.sh`, executable, run as root by `provision.sh` with no arguments. It prints one line
  per thing it changes, or that each was already right. Its constants come first. The production values are the
  defaults, and four of them can be overridden from the environment, as a test seam only: `SWAP_FILE`
  (`/swap.img`), `SWAP_SIZE_BYTES` (4 GiB), `FSTAB` (`/etc/fstab`) and `SYSCTL_FILE`
  (`/etc/sysctl.d/90-zorzo-swap.conf`). `SWAPPINESS` (10) is not overridable. `sudo` resets the environment, so the
  owner's run gets the defaults.
- **The file**, in this order:
  1. It is right when it is active (in `swapon --show=NAME --noheadings`) and its size (`stat -c %s`) is
     `SWAP_SIZE_BYTES`. Then nothing is done.
  2. Otherwise:
     - if it is active, `swapoff` runs. If that fails, the script stops with "can't turn `<file>` off: not enough
       free memory to take its pages back; run again when no eval run is running", and the old file stays on;
     - then the file is deleted, `mkswap --file --size` makes it again, and `swapon` turns it on.
  3. This covers each case: a missing file, a file of another size (the script owns the size), an inactive file
     of the right size, and a half-made file from a failed run (a full disk stops `mkswap`, and the next run makes
     the file again).
  4. Other swap areas, not ours, are left alone. The image has none (What is known).
- **The fstab line:** exactly one line whose first field is the file, `/swap.img none swap sw 0 0`. A missing line
  is added, and a line with other fields is replaced. Every other line keeps its bytes. The new content is written
  to a temporary file beside `fstab`, given mode `0644` and moved over it, so a failed write never leaves a cut
  `fstab`. A matching line means no write. The line is written after the file is on, so a run that stops before
  that adds no line for a file that doesn't exist.
- **Swappiness:** `SYSCTL_FILE` holds `vm.swappiness = 10` and is written only when it differs. If
  `sysctl -n vm.swappiness` isn't 10, `sysctl -p <file>` loads that one file and nothing else (not `--system`),
  and the script checks the value again and stops if it still differs.
- **`provision.sh`'s summary** adds `free -m`, `swapon --show` and `sysctl vm.swappiness`.

**The size: 4 GiB** (decision owned, the task's proposal). The stack with a run is about 7.9 GB against 7.75 GB
(What is known), so a single run overflows by a few hundred MB to 1 GB. The worst case in sight is two eval-image
processes at once: a nightly run at 04:00 UTC during an ingest's pre-release run or a deploy's smoke run, since F05-T05's lock covers
deploy and ingest but not the timer. That is another 3.3 GB, about 3.5 GB over, and 4 GiB holds it. A bigger file
wouldn't help: with more than that in swap the runs would be paging their own model weights, and their cases would
miss `REQUEST_DEADLINE` (F05-T33's subject). The 4 GiB come out of the VPS's disk, checked in AC2 (`df -h /`).

**`vm.swappiness`: 10** (decision owned), persisted in `/etc/sysctl.d/90-zorzo-swap.conf`. The `90-` prefix puts it
after every vendor file. At the default of 60 the kernel swaps the processes' memory early, and the API's
models and heap would go to disk while page cache stays. At 10 the kernel drops page cache first and swaps only
under real pressure, which is what a run beside the API brings. 0 and 1 are not used: they keep the processes'
memory out of swap until almost no page cache is left, closer to the OOM kill this task is avoiding. The reason
goes in LLD section 9 (`VM_SWAPPINESS`).

**No per-service memory limits** (decision owned): the compose file sets no `mem_limit` or `memswap_limit`.

- On `api`, a limit turns a peak into an OOM kill of the API inside its own group, which means an outage and a
  restart that reloads its models. That is the opposite of the owner's "the API is never stopped for an eval run".
- On `evals`, a limit below its 3.3 GB would push the run's own pages into swap and slow its cases into the deadline.
  A limit above 3.3 GB wouldn't stop the sum from overflowing, since the sum is the problem.
- Limits need measured peaks per service, which no one has taken, and a wrong number fails only in production.
- If measurements show they are needed, they come back as their own task.

**The AC2 run** (decision owned): the owner runs it, with a few cents of paid calls (`EVAL_RUN_BUDGET_USD`). It is the
next pre-release run he makes anyway (F05-T33's run after its fix, or the activation of version 2 or its
successor), not a run only for this check. Each step is an owner step on the VPS, from `/opt/zorzo-api` as
`zorzo`, with `C="docker compose -f infra/compose.production.yaml"`:

1. `git pull`, then `sudo infra/provision.sh`, twice. Record the "Swap" step's output each time, then
   `swapon --show`, `sysctl vm.swappiness`, `grep swap.img /etc/fstab` and `df -h /`.
2. `$C ps`, then `docker inspect -f '{{.State.StartedAt}} {{.RestartCount}}' $($C ps -q api)`.
3. The run and the sampler, as transient systemd units, so neither dies with the SSH session (one of the three
   kills on 2026-12-23):
   - `sudo systemd-run --unit=t30-free sh -c 'while sleep 60; do date -u +%T; free -m; done'`;
   - `sudo systemd-run --unit=t30-vmstat vmstat 60`;
   - `sudo systemd-run --unit=t30-eval --working-directory=/opt/zorzo-api docker compose -f
     infra/compose.production.yaml run --name zorzo-eval-t30 --no-deps -T evals --version <N>`.

   There is no `--rm`, so the container stays for `docker inspect`.
4. When `t30-eval` ends: `journalctl -u t30-eval` (the report and the summary line), `journalctl -u t30-free` and
   `-u t30-vmstat`, then `sudo systemctl stop t30-free t30-vmstat`.
5. `docker inspect -f '{{.State.OOMKilled}} {{.State.ExitCode}} {{.HostConfig.OomScoreAdj}}' zorzo-eval-t30`,
   step 2's `inspect` of `api` again, `$C ps`, and
   `sudo journalctl -k --since "<the run's start>" | grep -iE 'out of memory|oom-kill' || echo none`.
6. `docker rm zorzo-eval-t30`.

**Records after the merge:** the code pull request merges when the owner names it, and the task stays "in
progress", since AC2 runs on the VPS from `main`. A records pull request then brings `eval-beside-api.md`, AC2's
box ticked and the Status "done". The same split as F05-T16's live check. Not chosen: checking out this task's
branch on the VPS before the merge, which would leave the VPS off `main` until then.

**Out of scope here:**

- enabling `zorzo-nightly-eval.timer`, which is F05-T05's;
- the deadline misses that swapping may add to a run beside the API: AC2 records them for F05-T33;
- a lock between the nightly timer and an ingest's run, which F05-T05's flock leaves out: the size covers both runs at
  once instead;
- zswap, left at Ubuntu's default.

**The eval run is the process the kernel kills first** (owner's decision, 2026-12-23, option A as recommended):
`oom_score_adj: 500` on the `evals` service, with a comment naming LLD section 9's `EVAL_OOM_SCORE_ADJ`.

- Every run uses that service: the nightly unit, an ingest's run, the smoke run and the owner's. So when RAM and
  swap are both full, the kernel picks the run and never the API or Postgres.
- Today it picks the run only because the run is the biggest process. A run mostly swapped out, or an API grown
  after a leak, could change that.
- `docker compose run` is expected to give the run's container the service's value. AC2's `docker inspect` records
  it (`OomScoreAdj` 500).
- `test_compose_production.py` holds it, and holds the decision of no memory limits too (AC2's supporting check).
- Discarded: nothing in the compose file, the swap alone with the kernel's own choice.

## Files and interfaces

- `infra/swap.sh` (new, mode `0755`): the swap step above, with the constants `SWAP_FILE`, `SWAP_SIZE_BYTES`,
  `FSTAB`, `SYSCTL_FILE` (test-overridable) and `SWAPPINESS`, and a header comment naming LLD section 9's
  `SWAP_SIZE` and `VM_SWAPPINESS`.
- `infra/provision.sh`: step 7 "Swap" (`"$REPO_DIR/infra/swap.sh"`), steps 8 to 11 renumbered, and the header comment's
  phase one naming the swap. The summary adds `free -m`, `swapon --show` and `sysctl vm.swappiness`.
- `infra/compose.production.yaml`: `oom_score_adj: 500` on `evals`, with its comment.
- `.github/workflows/ci.yml`: the "Shell scripts" step runs `shellcheck infra/*.sh`, the form F05-T05's plan
  names.
- `infra/AGENTS.md`: "Full verification" says `shellcheck infra/*.sh`. "Provisioning" gains one line saying the swap
  file and the swappiness are checked with `free -m`, `swapon --show` and `sysctl vm.swappiness`, with the values in
  LLD section 9.
- `tests/infra/test_swap.py` (new): AC1's cases, with the stubs written by a fixture.
- `tests/infra/test_compose_production.py`: the new case "the eval run is the process the kernel kills first, and no
  service has a memory limit".
- This folder: `eval-beside-api.md` (AC2's record, in the records pull request).

The `infra/` and `.github/` changes make the pull request high risk, so the owner names it.

## Existing tests that change

None. `test_compose_production.py` gains a case, and its other cases keep their assertions.

## Data change

None.

## Documents updated

- `docs/lld.md`, "Where each fact lives": the VPS provisioning row names `infra/swap.sh` (planned, F05-T30).
- `docs/lld.md`, section 9 "Values and configuration", rule values: new rows `SWAP_SIZE` (4 GiB) and `VM_SWAPPINESS`
  (10), each with its reason and `infra/swap.sh` as the source; and `EVAL_OOM_SCORE_ADJ` (500), with its reason and
  `compose.production.yaml` as the source.
- `docs/hld.md`, section 11 "Risks and technical debt": a row for the VPS's 8 GB of RAM against the API, Ollama and
  an eval run, mitigated by the swap file, with a bigger VPS as the next step.
- `task.md`: Status "in progress".
