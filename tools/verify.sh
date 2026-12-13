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

# A bounded load, so the run leaves the machine usable (a run with 8 workers and a thread per core in each froze
# a 12-core, 22 GB machine beside a browser and Ollama, 2026-12-12): at most VERIFY_WORKERS pytest workers, and
# one thread per worker in the libraries that read these variables (OpenMP, MKL, OpenBLAS). onnxruntime doesn't
# read them: the one test that loads the real ONNX reranker still starts a thread per core, for a few seconds.
# CI calls pytest itself.
: "${VERIFY_WORKERS:=4}"
: "${OMP_NUM_THREADS:=1}"
: "${MKL_NUM_THREADS:=1}"
: "${OPENBLAS_NUM_THREADS:=1}"
export OMP_NUM_THREADS MKL_NUM_THREADS OPENBLAS_NUM_THREADS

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
run uv run pytest -n "$VERIFY_WORKERS" -q
run uv run pytest -m network -q
