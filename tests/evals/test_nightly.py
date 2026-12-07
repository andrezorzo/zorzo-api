"""F03-T05 AC2: a production nightly run refuses to start without both Telegram values, so a regression
can't go unheard (LLD "6.12 Eval run", "Nightly run"). The refusal comes before the config is read, so before
any database or model call: checked in process for each missing value, and once as a subprocess (smoke), with
fake keys and a database URL where nothing listens."""

import os
import subprocess
import sys
from typing import Any

import pytest
from rag_evals import __main__ as command
from rag_evals import wiring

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
PRODUCTION = {
    **FAKE_KEYS,
    "APP_ENV": "production",
    "DOMAIN": "zorzo",
    "DATABASE_URL": UNREACHABLE_DB,
    "OLLAMA_URL": "http://127.0.0.1:9",
}
REFUSAL = "rag-evals: refusing to start: TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID are required in production"


@pytest.mark.parametrize("present", [(), ("TELEGRAM_BOT_TOKEN",), ("TELEGRAM_CHAT_ID",)],
                         ids=["neither", "token only", "chat only"])  # fmt: skip
def test_a_production_nightly_run_without_both_telegram_values_refuses_to_start(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], present: tuple[str, ...]
) -> None:
    for name in TELEGRAM:
        monkeypatch.delenv(name, raising=False)
    for name, value in {**PRODUCTION, **dict.fromkeys(present, "42")}.items():
        monkeypatch.setenv(name, value)
    monkeypatch.setattr(sys, "argv", ["rag_evals", "--nightly"])
    monkeypatch.setattr(wiring, "configure_logging", lambda *args: None)  # the session keeps its logging

    def read_config(*args: Any, **kwargs: Any) -> None:
        raise AssertionError("the config was read: the refusal must come first")

    monkeypatch.setattr(wiring, "read_config", read_config)

    with pytest.raises(SystemExit) as exited:
        command.main()

    assert exited.value.code == 1
    out, err = capsys.readouterr()
    assert REFUSAL in err and out == ""
    assert not any(key in out + err for key in FAKE_KEYS.values())


def test_the_refusal_holds_in_the_real_command() -> None:
    inherited = {k: v for k, v in os.environ.items() if k not in TELEGRAM}
    result = subprocess.run(
        [sys.executable, "-m", "rag_evals", "--nightly"],
        cwd=ROOT,
        env={**inherited, **PRODUCTION},
        capture_output=True,
        text=True,
        timeout=COMMAND_TIMEOUT_S,
    )

    assert result.returncode == 1, result.stdout + result.stderr
    assert REFUSAL in result.stderr
    assert "eval_failed" not in result.stderr and result.stdout == ""  # no run began
