"""F03-T05 AC2: a production nightly run refuses to start without both Telegram values, so a regression
can't go unheard (LLD "6.12 Eval run", "Nightly run"). The refusal comes before the config is read, so before
any database or model call: checked in process for each missing value, and once as a subprocess (smoke), with
fake keys and a database URL where nothing listens."""

import os
import subprocess
import sys
from types import SimpleNamespace
from typing import Any

import pytest
from rag_core.evals.metrics import GATED, missed
from rag_core.evals.nightly import EVAL_REGRESSION, EVAL_REGRESSION_FULL, nightly_alert
from rag_core.evals.optional import NO_PICKS, parse_picks
from rag_core.evals.runner import RunReport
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


class RecordingAlerts:
    """The alerts a nightly run opens and clears, as `(kind, message)` and `kind`."""

    def __init__(self) -> None:
        self.raised: list[tuple[str, str]] = []
        self.cleared: list[str] = []

    async def raise_(self, kind: str, message: str) -> None:
        self.raised.append((kind, message))

    async def clear(self, kind: str) -> None:
        self.cleared.append(kind)


def _fixed_metric(passed: bool = True) -> dict[str, Any]:
    return {"value": 1.0, "target": 0.9, "passed": passed, "n": 4}


def _nightly_report(format_adherence: dict[str, Any]) -> RunReport:
    """A failed nightly run whose English `format_adherence` is the given metric, a gated pick."""
    language = {name: _fixed_metric() for name in GATED}
    met = {"value": 1.0, "target": 0.9, "passed": True, "n": 6}
    english = {**language, "format_adherence": format_adherence}
    report = RunReport("harness@abc", 3, partial=False, run_kind="nightly", passed=False, picks=NO_PICKS)
    report.metrics = {"languages": {"en": english, "pt": {**language, "format_adherence": met}}}
    report.picks = parse_picks("format_adherence: {target: 0.9}", "metrics.yaml")
    return report


async def test_a_missed_gated_optional_pick_is_named_in_the_regression_alert() -> None:
    report = _nightly_report({"value": 0.5, "target": 0.9, "passed": False, "n": 6})
    alerts = RecordingAlerts()

    await nightly_alert(report, 9, alerts)  # type: ignore[arg-type]

    assert alerts.raised == [
        (EVAL_REGRESSION, "nightly run 9 on corpus version 3 missed: format_adherence en 0.5 (target 0.9)")
    ]
    assert missed(report.metrics, report.picks) == [("format_adherence", "en", 0.5, 0.9)]
    assert missed(report.metrics, NO_PICKS) == []  # the fixed metrics alone name nothing


async def test_a_met_gated_optional_pick_adds_nothing_to_the_alert() -> None:
    report = _nightly_report({"value": 1.0, "target": 0.9, "passed": True, "n": 6})
    alerts = RecordingAlerts()

    await nightly_alert(report, 9, alerts)  # type: ignore[arg-type]

    assert alerts.raised == []  # failed on cases that failed to measure only: the alert stays as it is


@pytest.mark.parametrize(
    ("kind", "run_name"),
    [(EVAL_REGRESSION, "nightly run"), (EVAL_REGRESSION_FULL, "weekly full run")],
    ids=["subset", "weekly"],
)
async def test_a_regression_on_a_version_that_went_live_on_a_short_run_names_that_run(
    kind: str, run_name: str
) -> None:
    """F05-T31: each alert names the short run the active version went live on, when it did."""
    report = _nightly_report({"value": 0.5, "target": 0.9, "passed": False, "n": 6})
    alerts = RecordingAlerts()

    await nightly_alert(report, 9, alerts, kind=kind, short_run=4)  # type: ignore[arg-type]

    assert alerts.raised == [
        (
            kind,
            f"{run_name} 9 on corpus version 3 (live on short run 4) missed: format_adherence en 0.5"
            " (target 0.9)",
        )
    ]


async def test_the_alert_goes_out_when_the_short_run_cant_be_read(monkeypatch: pytest.MonkeyPatch) -> None:
    """F05-T31 code review: naming the short run is extra; a failed read of it never stops the alert."""

    class BrokenStore:
        def __init__(self, *args: Any) -> None:
            pass

        async def active_linked_run(self) -> None:
            raise RuntimeError("the database went away")

    class Alerter:
        async def close(self) -> None:
            pass

    sent: list[dict[str, Any]] = []

    async def record(report: RunReport, run_id: int | None, alerts: Any, **kwargs: Any) -> None:
        sent.append({"run_id": run_id, **kwargs})

    monkeypatch.setattr(command, "PgCorpusStore", BrokenStore)
    monkeypatch.setattr(command, "build_alerter", lambda settings: Alerter())
    monkeypatch.setattr(command, "PostgresAlertStore", lambda db: None)
    monkeypatch.setattr(command, "Alerts", lambda *args: None)
    monkeypatch.setattr(command, "nightly_alert", record)
    config = SimpleNamespace(limits=None, domain=SimpleNamespace(languages=("en", "pt")), weekly=True)
    started: Any = SimpleNamespace(settings=None, config=config)
    run: Any = SimpleNamespace(db=None)

    await command._nightly_alert(started, run, _nightly_report({"value": 1.0}), 9)

    assert sent == [{"run_id": 9, "kind": EVAL_REGRESSION_FULL, "short_run": None}]
