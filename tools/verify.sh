#!/usr/bin/env bash
# The full verification that closes a task (apps/api/AGENTS.md, "Full verification"), with CI's environment.
#
# Unset variables take CI's values (.github/workflows/ci.yml, job "check"), so mypy's Django plugin and the
# database fixtures find what they need in any checkout or worktree; a variable already set wins.
# One run at a time per machine: a second run waits on the lock instead of starting, because two parallel runs
# share the local Postgres and their pytest-xdist workers together can run the machine out of memory.
set -euo pipefail

# A fixed path, not $TMPDIR or $HOME: those differ between sessions and sandboxes, and a lock at two paths doesn't
# serialize anything.
LOCK_FILE="${VERIFY_LOCK_FILE:-/tmp/zorzo-api-verify-$(id -u).lock}"

: "${APP_ENV:=local}"
: "${DATABASE_URL:=postgresql://zorzo:zorzo@localhost:5432/zorzo}"
: "${TEST_DATABASE_ADMIN_URL:=postgresql://zorzo:zorzo@localhost:5432/postgres}"
: "${ORT_DISABLE_TELEMETRY:=1}"
export APP_ENV DATABASE_URL TEST_DATABASE_ADMIN_URL ORT_DISABLE_TELEMETRY

cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.."

# The script holds the lock on fd 9 and runs each check in the foreground with fd 9 closed: a check's leftover
# subprocess can't keep the lock after the run, and Ctrl-C reaches pytest, which drops its test databases. A signal
# sent to this script alone (not its process group) frees the lock while the running check goes on, an accepted
# gap: Ctrl-C and a tool timeout stop the whole group.
exec 9>>"$LOCK_FILE"
if ! flock -n 9; then
    echo "verify: another full verification is running; waiting for it to finish" >&2
    flock 9
fi
uv run ruff check . 9>&-
uv run ruff format --check . 9>&-
uv run mypy . 9>&-
uv run pytest -n auto -q 9>&-
uv run pytest -m network -q 9>&-
