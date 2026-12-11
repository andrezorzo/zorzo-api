"""F02-T01 review: the dashboard's `LOGGING` dict is accepted by `logging.config.dictConfig`.

The in-process setup (`bind_dashboard`) leaves Django's logging unconfigured so the session keeps its own, so
a config `dictConfig` rejects would otherwise fail only when the dashboard boots. Applying it here would close
and strip the session's handlers (pytest's log file among them), so a fresh interpreter applies it.
"""

import os
import subprocess
import sys

from tests.conftest import ROOT

APPLY = "import logging.config; from django.conf import settings; logging.config.dictConfig(settings.LOGGING)"
APPLY_TIMEOUT_S = 60


def test_the_dashboards_logging_config_is_accepted_by_dictconfig(database_url: str) -> None:
    result = subprocess.run(
        [sys.executable, "-c", APPLY],
        cwd=ROOT,
        env={
            **os.environ,
            "DJANGO_SETTINGS_MODULE": "rag_dashboard.settings",
            "DATABASE_URL": database_url,
            "APP_ENV": "local",
        },
        capture_output=True,
        text=True,
        timeout=APPLY_TIMEOUT_S,
    )
    assert result.returncode == 0, result.stderr  # raises on an unknown key, a bad level or a bad handler
