#!/usr/bin/env bash
# The full verification that closes a task (apps/api/AGENTS.md, "Full verification"), with CI's environment.
#
# Unset variables take CI's values (.github/workflows/ci.yml, job "check"), so mypy's Django plugin and the
# database fixtures find what they need in any checkout or worktree; a variable already set wins.
# One run at a time per machine: a second run waits on the lock instead of starting, because two parallel runs
# share the local Postgres and their pytest-xdist workers together can run the machine out of memory.
set -euo pipefail

LOCK_FILE="${VERIFY_LOCK_FILE:-${TMPDIR:-/tmp}/zorzo-api-verify.lock}"

: "${APP_ENV:=local}"
: "${DATABASE_URL:=postgresql://zorzo:zorzo@localhost:5432/zorzo}"
: "${TEST_DATABASE_ADMIN_URL:=postgresql://zorzo:zorzo@localhost:5432/postgres}"
: "${ORT_DISABLE_TELEMETRY:=1}"
export APP_ENV DATABASE_URL TEST_DATABASE_ADMIN_URL ORT_DISABLE_TELEMETRY

cd "$(dirname "$0")/.."

exec 9>"$LOCK_FILE"
if ! flock -n 9; then
    echo "verify: another full verification is running; waiting for it to finish" >&2
    flock 9
fi

uv run ruff check .
uv run ruff format --check .
uv run mypy .
uv run pytest -n auto -q
uv run pytest -m network -q
