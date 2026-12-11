#!/usr/bin/env bash
# The full verification that closes a task (apps/api/AGENTS.md, "Full verification"), with CI's environment.
#
# Unset variables take CI's values (.github/workflows/ci.yml, job "check"), so mypy's Django plugin and the
# database fixtures find what they need in any checkout or worktree; a variable already set wins.
# One run at a time per machine: a second run waits on the lock instead of starting, because two parallel runs
# share the local Postgres and their pytest-xdist workers together can run the machine out of memory.
set -euo pipefail

# In the user's own cache folder, not $TMPDIR: TMPDIR differs between sessions and sandboxes, and a lock at two
# paths doesn't serialize anything.
LOCK_FILE="${VERIFY_LOCK_FILE:-${XDG_CACHE_HOME:-$HOME/.cache}/zorzo-api-verify.lock}"

: "${APP_ENV:=local}"
: "${DATABASE_URL:=postgresql://zorzo:zorzo@localhost:5432/zorzo}"
: "${TEST_DATABASE_ADMIN_URL:=postgresql://zorzo:zorzo@localhost:5432/postgres}"
: "${ORT_DISABLE_TELEMETRY:=1}"
export APP_ENV DATABASE_URL TEST_DATABASE_ADMIN_URL ORT_DISABLE_TELEMETRY

SCRIPT="$(cd "$(dirname "$0")" && pwd)/$(basename "$0")"
cd "$(dirname "$SCRIPT")/.."

# Re-run this script under flock: `-o` keeps the lock's descriptor out of the commands, so a test's leftover
# subprocess can't hold the lock after the run ends; flock itself holds it until the script exits.
if [ -z "${VERIFY_LOCKED:-}" ]; then
    mkdir -p "$(dirname "$LOCK_FILE")"
    if ! flock -n "$LOCK_FILE" true; then
        echo "verify: another full verification is running; waiting for it to finish" >&2
    fi
    exec env VERIFY_LOCKED=1 flock -o "$LOCK_FILE" "$SCRIPT" "$@"
fi

uv run ruff check .
uv run ruff format --check .
uv run mypy .
uv run pytest -n auto -q
uv run pytest -m network -q
