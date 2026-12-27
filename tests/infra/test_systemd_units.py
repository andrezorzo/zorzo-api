"""The systemd units of the background jobs (LLD "7. Background processes"): the retention job nightly
(F01-T15 AC6), the snapshot pull every SNAPSHOT_INTERVAL (F02-T03 AC4) and the nightly eval run at
NIGHTLY_EVAL_SCHEDULE (F03-T05 AC3), the weekly full eval run at WEEKLY_EVAL_SCHEDULE and both eval runs
under the VPS lock (F05-T31 AC3), and the nightly backup at BACKUP_SCHEDULE and the monthly restore test at
RESTORE_TEST_SCHEDULE (F05-T04)."""

import configparser
import re
import shlex
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
UNITS = ROOT / "infra/systemd"
COMPOSE_FILE_CHECK = 'test -n "$$COMPOSE_FILE" && test -f "$$COMPOSE_FILE"'
# The nightly eval's check of the compose setup, once, before the wait.
COMPOSE_CONFIG_CHECK = ["/usr/bin/docker", "compose", "config", "-q"]
# The nightly eval's wait for Postgres before a catch-up run at boot: 5 minutes by the clock, a try every 5 s,
# a probe that names the role, the database and a TCP host (F02-T28, task 18's named item).
POSTGRES_WAIT = (
    'end=$$(($$(date +%%s) + 300)); while [ "$$(date +%%s)" -lt "$$end" ]; do'
    " /usr/bin/docker compose exec -T postgres pg_isready -q -U zorzo -d zorzo -h localhost && exit 0;"
    " sleep 5; done; exit 1"
)
# The VPS lock of deploy.sh and ingest.sh (F05-T05), waited for up to DEPLOY_LOCK_WAIT (3 h) (F05-T31).
VPS_LOCK = ["/usr/bin/flock", "-w", "10800", "/run/lock/zorzo-deploy.lock"]
EVALS_RUN = ["/usr/bin/docker", "compose", "run", "--rm", "--no-deps", "-T", "evals"]
BACKUP_RUN = ["/usr/bin/docker", "compose", "run", "--rm", "--no-deps", "-T", "backup"]
# Each backup job's unit, its command, and its timer's OnCalendar (LLD section 9).
BACKUP_JOBS = {
    "zorzo-backup": ("dump", "*-*-* 05:00:00 UTC"),  # BACKUP_SCHEDULE, after retention and the nightly eval
    "zorzo-restore-test": ("restore-test", "*-*-01 06:00:00 UTC"),  # RESTORE_TEST_SCHEDULE, the 1st
}


def parse(path: Path) -> configparser.ConfigParser:
    unit = configparser.ConfigParser(interpolation=None, strict=False)
    unit.optionxform = str  # type: ignore[assignment,method-assign]  # systemd keys are case-sensitive
    unit.read_string(path.read_text())
    return unit


def test_the_retention_timer_runs_the_command_nightly() -> None:
    service = parse(UNITS / "zorzo-retention.service")
    timer = parse(UNITS / "zorzo-retention.timer")

    assert service["Service"]["Type"] == "oneshot"
    command = shlex.split(service["Service"]["ExecStart"])
    # `--no-deps`: the job starts no other service (the `dashboard` service depends on `migrate`, F02-T01);
    # `-T`: no TTY under systemd, so compose never waits on or asks for one.
    assert command[1:7] == ["compose", "run", "--rm", "--no-deps", "-T", "dashboard"]
    assert command[7:] == ["python", "apps/dashboard/manage.py", "retention"]
    assert timer["Timer"]["OnCalendar"] == "*-*-* 03:30:00 UTC"  # RETENTION_SCHEDULE (LLD 9)
    assert timer["Timer"]["Persistent"] == "true"
    assert timer["Timer"]["Unit"] == "zorzo-retention.service"


def test_the_retention_service_fails_without_a_compose_file() -> None:
    """No default: without a drop-in naming the production compose file, the unit would otherwise start the
    local one, find an empty database and exit 0 having deleted nothing."""
    service = parse(UNITS / "zorzo-retention.service")["Service"]

    assert "COMPOSE_FILE" not in service.get("Environment", "")
    check = shlex.split(service["ExecStartPre"])
    assert check[:2] == ["/bin/sh", "-c"]
    assert check[2] == COMPOSE_FILE_CHECK


def test_the_snapshot_timer_runs_the_pull_every_snapshot_interval() -> None:
    service = parse(UNITS / "zorzo-snapshots.service")["Service"]
    timer = parse(UNITS / "zorzo-snapshots.timer")["Timer"]

    assert service["Type"] == "oneshot"
    command = shlex.split(service["ExecStart"])
    # `--no-deps`: a pull never starts the services the dashboard depends on (the migrations among them).
    assert command[1:7] == ["compose", "run", "--rm", "--no-deps", "-T", "dashboard"]
    assert command[7:] == ["python", "apps/dashboard/manage.py", "pull_snapshots"]
    assert service["TimeoutStartSec"] == "5min"  # below SNAPSHOT_INTERVAL (15 min)
    assert timer["OnCalendar"] == "*-*-* *:00/15:00 UTC"  # SNAPSHOT_INTERVAL, on the quarter hour
    assert timer["Persistent"] == "true"
    assert timer["Unit"] == "zorzo-snapshots.service"


def test_the_snapshot_service_fails_without_a_compose_file() -> None:
    """Without a drop-in naming the production compose file, the pull would write into the local one's
    database."""
    service = parse(UNITS / "zorzo-snapshots.service")["Service"]

    assert "COMPOSE_FILE" not in service.get("Environment", "")
    check = shlex.split(service["ExecStartPre"])
    assert check[:2] == ["/bin/sh", "-c"]
    assert check[2] == COMPOSE_FILE_CHECK


def test_the_nightly_eval_timer_runs_the_nightly_mode_at_nightly_eval_schedule() -> None:
    service = parse(UNITS / "zorzo-nightly-eval.service")["Service"]
    timer = parse(UNITS / "zorzo-nightly-eval.timer")["Timer"]

    assert service["Type"] == "oneshot"
    command = shlex.split(service["ExecStart"])
    # The `evals` service's entrypoint is the eval command: the arguments follow the service name.
    assert command == [*VPS_LOCK, *EVALS_RUN, "--nightly", "--pause", "30"]  # NIGHTLY_EVAL_PAUSE (LLD 9)
    assert timer["OnCalendar"] == "*-*-* 04:00:00 UTC"  # NIGHTLY_EVAL_SCHEDULE (LLD 9), after retention
    assert timer["Persistent"] == "true"  # a run missed while the VPS was off runs at boot
    assert timer["Unit"] == "zorzo-nightly-eval.service"


def exec_start_pre(path: Path) -> list[list[str]]:
    """Every `ExecStartPre=` of a unit, in order, each split as a shell would (configparser keeps only the
    last of a repeated key)."""
    prefix = "ExecStartPre="
    lines = path.read_text().splitlines()
    return [shlex.split(line.removeprefix(prefix)) for line in lines if line.startswith(prefix)]


def test_the_nightly_eval_service_fails_without_a_compose_file() -> None:
    """Without a drop-in naming the production compose file, the run would measure the local stack."""
    unit = UNITS / "zorzo-nightly-eval.service"

    assert "COMPOSE_FILE" not in parse(unit)["Service"].get("Environment", "")
    assert exec_start_pre(unit)[0] == ["/bin/sh", "-c", COMPOSE_FILE_CHECK]  # first, before compose


def test_the_nightly_eval_service_waits_for_postgres_before_running() -> None:
    """A catch-up run at boot (`Persistent=true`) may start before Postgres: the unit waits up to 5 minutes
    for it, then fails, after the compose file check and the compose setup check, and before the run."""
    unit = UNITS / "zorzo-nightly-eval.service"

    checks = exec_start_pre(unit)
    assert len(checks) == 3
    assert checks[1] == COMPOSE_CONFIG_CHECK  # an error waiting can't fix fails once, not for the whole wait
    assert checks[2] == ["/bin/sh", "-c", POSTGRES_WAIT]
    command = shlex.split(parse(unit)["Service"]["ExecStart"])
    assert command == [*VPS_LOCK, *EVALS_RUN, "--nightly", "--pause", "30"]


def test_the_nightly_eval_unit_runs_under_the_vps_lock() -> None:
    """F05-T31: one eval process at a time beside the API; the run waits for a deploy or an ingest up to
    DEPLOY_LOCK_WAIT, then fails without running."""
    service = parse(UNITS / "zorzo-nightly-eval.service")["Service"]

    assert shlex.split(service["ExecStart"])[:4] == VPS_LOCK
    assert service["TimeoutStartSec"] == "280min"  # the lock wait (3 h) plus the 100 min the run had


def test_the_weekly_eval_timer_runs_the_full_mode_at_weekly_eval_schedule_under_the_vps_lock() -> None:
    unit = UNITS / "zorzo-weekly-eval.service"
    service = parse(unit)["Service"]
    timer = parse(UNITS / "zorzo-weekly-eval.timer")["Timer"]

    assert service["Type"] == "oneshot"
    # WEEKLY_EVAL_PAUSE (LLD 9): the whole eval set, reserving against EVAL_RUN_BUDGET_USD.
    assert shlex.split(service["ExecStart"]) == [
        *VPS_LOCK,
        *EVALS_RUN,
        "--nightly",
        "--full",
        "--pause",
        "10",
    ]
    assert service["TimeoutStartSec"] == "7h"  # the lock wait, 1.5 times the run's estimate and the wait
    # The nightly unit's checks: the compose file, the compose setup, then the wait for Postgres.
    assert "COMPOSE_FILE" not in service.get("Environment", "")
    assert exec_start_pre(unit) == [
        ["/bin/sh", "-c", COMPOSE_FILE_CHECK],
        COMPOSE_CONFIG_CHECK,
        ["/bin/sh", "-c", POSTGRES_WAIT],
    ]
    assert timer["OnCalendar"] == "Sun *-*-* 05:00:00 UTC"  # WEEKLY_EVAL_SCHEDULE (LLD 9)
    assert timer["Persistent"] == "true"
    assert timer["Unit"] == "zorzo-weekly-eval.service"


TIMERS_NOT_ENABLED = re.compile(r"^TIMERS_NOT_ENABLED=\((?P<names>[^)]*)\)$", re.M)


def test_the_provisioning_holds_back_every_eval_timer_until_launch() -> None:
    """F05-T31 (owner's decision, 2026-12-24): like the nightly run, the weekly full run spends on the paid
    entries, so `infra/provision.sh` installs both eval timers but enables neither until launch (F05-T05)."""
    match = TIMERS_NOT_ENABLED.search((ROOT / "infra/provision.sh").read_text())
    assert match is not None, "provision.sh lost its TIMERS_NOT_ENABLED list"
    held = set(match["names"].split())
    eval_timers = {
        timer.name
        for timer in UNITS.glob("*.timer")
        if "evals" in shlex.split(parse(UNITS / parse(timer)["Timer"]["Unit"])["Service"]["ExecStart"])
    }
    assert eval_timers == {"zorzo-nightly-eval.timer", "zorzo-weekly-eval.timer"}
    assert held == eval_timers


def test_the_backup_timers_run_the_dump_nightly_and_the_restore_test_monthly() -> None:
    for name, (command, schedule) in BACKUP_JOBS.items():
        unit = UNITS / f"{name}.service"
        service = parse(unit)["Service"]
        timer = parse(UNITS / f"{name}.timer")["Timer"]

        assert service["Type"] == "oneshot", name
        # The `backup` service's entrypoint is the backup command: the subcommand follows the service name.
        assert shlex.split(service["ExecStart"]) == [*BACKUP_RUN, command], name
        assert service["TimeoutStartSec"] == "30min", name
        # The nightly eval's checks: the compose file (no default), the compose setup, then the wait for
        # Postgres, since a run missed while the VPS was off starts at boot.
        assert "COMPOSE_FILE" not in service.get("Environment", ""), name
        assert exec_start_pre(unit) == [
            ["/bin/sh", "-c", COMPOSE_FILE_CHECK],
            COMPOSE_CONFIG_CHECK,
            ["/bin/sh", "-c", POSTGRES_WAIT],
        ], name
        assert timer["OnCalendar"] == schedule, name
        assert timer["Persistent"] == "true", name
        assert timer["Unit"] == f"{name}.service", name
        assert parse(UNITS / f"{name}.timer")["Install"]["WantedBy"] == "timers.target", name


def test_the_restore_test_waits_for_a_dump_started_with_it_but_never_starts_one() -> None:
    unit = parse(UNITS / "zorzo-restore-test.service")["Unit"]

    assert unit["After"].split() == ["docker.service", "zorzo-backup.service"]
    assert "zorzo-backup.service" not in unit.get("Wants", "") + unit.get("Requires", "")
