#!/usr/bin/env bash
# The full verification that closes a task (apps/api/AGENTS.md, "Full verification"), one run at a time per machine
# (AGENTS.md, "Full verification").
#
# mypy's Django plugin imports the dashboard's settings, which need APP_ENV and DATABASE_URL: unset, they take CI's
# values (.github/workflows/ci.yml, job "check"); a variable already set wins.
set -euo pipefail

# A fixed path, not $TMPDIR or $HOME, so every session shares one lock.
LOCK_FILE="${VERIFY_LOCK_FILE:-/tmp/zorzo-api-verify-$(id -u).lock}"

: "${APP_ENV:=local}"
: "${DATABASE_URL:=postgresql://zorzo:zorzo@localhost:5432/zorzo}"
export APP_ENV DATABASE_URL

cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.."

exec 9>>"$LOCK_FILE"
if ! flock -n 9; then
    echo "verify: another full verification is running; waiting for it to finish" >&2
    flock 9
fi

# Each check runs in the foreground, so Ctrl-C reaches pytest and its teardown drops the test databases, and with the
# lock's descriptor closed, so a leftover subprocess can't hold the lock after the run.
run() { "$@" 9>&-; }

run uv run ruff check .
run uv run ruff format --check .
run uv run mypy .
run uv run pytest -n auto -q
run uv run pytest -m network -q
