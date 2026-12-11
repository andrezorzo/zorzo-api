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

# The script holds the lock on fd 9 and runs each check with fd 9 closed, so a check's leftover subprocess can't keep
# the lock after the run; a stopped run stops its checks too, so the lock never frees while they still run.
exec 9>>"$LOCK_FILE"
if ! flock -n 9; then
    echo "verify: another full verification is running; waiting for it to finish" >&2
    flock 9
fi
trap 'trap - INT TERM; kill -- $(jobs -p) 2>/dev/null; pkill -TERM -P $$ 2>/dev/null; exit 143' INT TERM

check() { "$@" 9>&- & wait $!; }

check uv run ruff check .
check uv run ruff format --check .
check uv run mypy .
check uv run pytest -n auto -q
check uv run pytest -m network -q
