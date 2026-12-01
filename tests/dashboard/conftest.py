"""Helpers shared by the dashboard command tests."""

import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
COMMAND_TIMEOUT_S = 60


def run_manage(command: str, url: str, **env: str) -> subprocess.CompletedProcess[str]:
    """`manage.py <command>` as a subprocess against the given database. A key of the developer's own shell
    (`UPTIMEROBOT_*`) never reaches it: a test passes what it needs in `env`."""
    base = {k: v for k, v in os.environ.items() if not k.startswith("UPTIMEROBOT_")}
    return subprocess.run(
        [sys.executable, str(ROOT / "apps/dashboard/manage.py"), command],
        cwd=ROOT,
        env={**base, "DATABASE_URL": url, "APP_ENV": "local", **env},
        capture_output=True,
        text=True,
        timeout=COMMAND_TIMEOUT_S,
    )
