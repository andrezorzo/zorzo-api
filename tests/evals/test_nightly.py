"""F03-T05 AC2: a production nightly run refuses to start without both Telegram values, so a regression
can't go unheard (LLD "6.12 Eval run", "Nightly run"). The command runs as a subprocess, with fake keys and a
database URL where nothing listens: the refusal comes before any database or model call."""

import os
import subprocess
import sys

import pytest

from tests.conftest import ROOT

COMMAND_TIMEOUT_S = 120
# Nothing listens on port 9: a database call would fail with a connection error, not the refusal.
UNREACHABLE_DB = "postgresql://zorzo:a-production-db-password@127.0.0.1:9/zorzo"
TELEGRAM = ("TELEGRAM_BOT_TOKEN", "TELEGRAM_CHAT_ID")
FAKE_KEYS = {
    "OPENROUTER_API_KEY": "test-openrouter-key",
    "GOOGLE_AI_API_KEY": "test-google-key",
    "GROQ_API_KEY": "test-groq-key",
}


@pytest.mark.parametrize("present", [(), ("TELEGRAM_BOT_TOKEN",), ("TELEGRAM_CHAT_ID",)],
                         ids=["neither", "token only", "chat only"])  # fmt: skip
def test_a_production_nightly_run_without_both_telegram_values_refuses_to_start(
    present: tuple[str, ...],
) -> None:
    inherited = {k: v for k, v in os.environ.items() if k not in TELEGRAM}
    result = subprocess.run(
        [sys.executable, "-m", "rag_evals", "--nightly"],
        cwd=ROOT,
        env={
            **inherited,
            **FAKE_KEYS,
            **{name: "42" for name in present},
            "APP_ENV": "production",
            "DOMAIN": "zorzo",
            "DATABASE_URL": UNREACHABLE_DB,
            "OLLAMA_URL": "http://127.0.0.1:9",
        },
        capture_output=True,
        text=True,
        timeout=COMMAND_TIMEOUT_S,
    )

    assert result.returncode == 1, result.stdout + result.stderr
    assert "refusing to start" in result.stderr
    assert "TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID" in result.stderr
    assert "eval_failed" not in result.stderr and result.stdout == ""  # no run began
    assert not any(key in result.stdout + result.stderr for key in FAKE_KEYS.values())
