"""The VPS's swap step, `infra/swap.sh` (F05-T30 AC1; plan "The swap step").

The script runs for real against temporary paths, through its test overrides (`SWAP_FILE`, `SWAP_SIZE_BYTES`,
`FSTAB`, `SYSCTL_FILE`). `mkswap`, `swapon`, `swapoff` and `sysctl` are stubs first on `PATH`, written by the
fixture into `tmp_path`: each one logs its call and keeps the machine's state in files, the active swap areas
and the running `vm.swappiness`.
"""

import os
import subprocess
from dataclasses import dataclass
from pathlib import Path

import pytest

from tests.conftest import ROOT

SWAP_SH = ROOT / "infra/swap.sh"
PROVISION_SH = ROOT / "infra/provision.sh"
SIZE_BYTES = 1024 * 1024  # 1 MiB stands in for the 4 GiB
OLD_SIZE_BYTES = 2 * SIZE_BYTES
SWAP_MODE = 0o600
DEFAULT_SWAPPINESS = "60"  # the kernel's default
SWAPPINESS = "10"  # LLD section 9, VM_SWAPPINESS
SCRIPT_TIMEOUT_S = 30
SEEDED_FSTAB = "# /etc/fstab: static file system information.\nUUID=abc / ext4 defaults 0 1\n"
MEM_AVAILABLE_KIB = 4 * 1024 * 1024  # free memory on the machine: 4 GiB
SWAPOFF_HEADROOM_KIB = 1024 * 1024  # LLD section 9, SWAPOFF_HEADROOM: left free after swapoff
PROC_SWAPS_HEADER = "Filename\t\t\t\tType\t\tSize\t\tUsed\t\tPriority\n"
SWAP_CALLS = ("mkswap", "swapoff", "swapon ")  # swapon's --show queries change nothing

# The stubs. STUB_STATE holds `active` (one path per line), `swappiness`, `log` and, when a test asks for it,
# `swapoff-fails`.
STUBS = {
    "mkswap": r"""#!/usr/bin/env bash
set -eu
echo "mkswap $*" >>"$STUB_STATE/log"
[[ $1 == --file && $2 == --size ]] || { echo "mkswap stub: unexpected arguments: $*" >&2; exit 2; }
size=$3 path=$4
[[ ! -e $path ]] || { echo "mkswap: $path: can't set permissions on an existing file" >&2; exit 1; }
truncate -s "$size" "$path"
chmod 0600 "$path"
""",
    "swapon": r"""#!/usr/bin/env bash
set -eu
if [[ $1 == --show=NAME && $2 == --noheadings ]]; then
	cat "$STUB_STATE/active"
	exit 0
fi
echo "swapon $*" >>"$STUB_STATE/log"
echo "$1" >>"$STUB_STATE/active"
""",
    "swapoff": r"""#!/usr/bin/env bash
set -eu
echo "swapoff $*" >>"$STUB_STATE/log"
if [[ -e $STUB_STATE/swapoff-fails ]]; then
	echo "swapoff: $1: swapoff failed: Cannot allocate memory" >&2
	exit 1
fi
grep -vxF "$1" "$STUB_STATE/active" >"$STUB_STATE/active.new" || true
mv "$STUB_STATE/active.new" "$STUB_STATE/active"
""",
    "sysctl": r"""#!/usr/bin/env bash
set -eu
if [[ $1 == -n && $2 == vm.swappiness ]]; then
	cat "$STUB_STATE/swappiness"
elif [[ $1 == -p ]]; then
	sed -n 's/^vm\.swappiness *= *//p' "$2" >"$STUB_STATE/swappiness"
else
	echo "sysctl stub: unexpected arguments: $*" >&2
	exit 2
fi
""",
}


@dataclass
class Machine:
    """A machine with no swap and `vm.swappiness` at 60, in `tmp_path`."""

    state: Path
    swap_file: Path
    fstab: Path
    sysctl_file: Path
    proc_swaps: Path
    env: dict[str, str]

    def run(self) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [str(SWAP_SH)],
            env=self.env,
            capture_output=True,
            text=True,
            timeout=SCRIPT_TIMEOUT_S,
            check=False,
        )

    def active(self) -> list[str]:
        return (self.state / "active").read_text().splitlines()

    def swappiness(self) -> str:
        return (self.state / "swappiness").read_text().strip()

    def log(self) -> list[str]:
        log = self.state / "log"
        return log.read_text().splitlines() if log.exists() else []

    def clear_log(self) -> None:
        (self.state / "log").unlink(missing_ok=True)

    def make_swap(self, size: int, *, active: bool, used_kib: int = 0) -> None:
        """A swap file left by an earlier run; when active, `used_kib` of it hold pages (`/proc/swaps`)."""
        with self.swap_file.open("wb") as file:
            file.truncate(size)
        self.swap_file.chmod(SWAP_MODE)
        if active:
            (self.state / "active").write_text(f"{self.swap_file}\n")
            self.proc_swaps.write_text(
                f"{PROC_SWAPS_HEADER}{self.swap_file}\t\t\t\tfile\t\t{size // 1024}\t\t{used_kib}\t\t-2\n"
            )


@pytest.fixture
def machine(tmp_path: Path) -> Machine:
    bin_dir = tmp_path / "bin"
    state = tmp_path / "state"
    bin_dir.mkdir()
    state.mkdir()
    for name, body in STUBS.items():
        stub = bin_dir / name
        stub.write_text(body)
        stub.chmod(0o755)
    (state / "active").write_text("")
    (state / "swappiness").write_text(f"{DEFAULT_SWAPPINESS}\n")
    fstab = tmp_path / "fstab"
    fstab.write_text(SEEDED_FSTAB)
    proc_swaps = tmp_path / "proc/swaps"
    proc_meminfo = tmp_path / "proc/meminfo"
    proc_swaps.parent.mkdir()
    proc_swaps.write_text(PROC_SWAPS_HEADER)
    proc_meminfo.write_text(
        f"MemTotal:        8126464 kB\nMemFree:          512000 kB\nMemAvailable:   {MEM_AVAILABLE_KIB} kB\n"
    )
    swap_file = tmp_path / "swap.img"
    sysctl_file = tmp_path / "sysctl.d/90-zorzo-swap.conf"
    env = {
        "PATH": f"{bin_dir}:{os.environ['PATH']}",
        "STUB_STATE": str(state),
        "SWAP_FILE": str(swap_file),
        "SWAP_SIZE_BYTES": str(SIZE_BYTES),
        "FSTAB": str(fstab),
        "SYSCTL_FILE": str(sysctl_file),
        "PROC_SWAPS": str(proc_swaps),
        "PROC_MEMINFO": str(proc_meminfo),
    }
    return Machine(state, swap_file, fstab, sysctl_file, proc_swaps, env)


def fstab_line(machine: Machine) -> str:
    return f"{machine.swap_file} none swap sw 0 0\n"


def test_a_fresh_machine_gets_the_swap_file_its_fstab_line_and_the_swappiness(machine: Machine) -> None:
    result = machine.run()

    assert result.returncode == 0, result.stderr
    assert machine.swap_file.stat().st_size == SIZE_BYTES
    assert machine.swap_file.stat().st_mode & 0o777 == SWAP_MODE
    assert machine.active() == [str(machine.swap_file)]
    assert machine.fstab.read_text() == SEEDED_FSTAB + fstab_line(machine)
    assert machine.sysctl_file.read_text() == f"vm.swappiness = {SWAPPINESS}\n"
    assert machine.swappiness() == SWAPPINESS


def test_a_second_run_changes_nothing(machine: Machine) -> None:
    assert machine.run().returncode == 0
    machine.clear_log()
    written = {
        path: (path.read_bytes(), path.stat().st_mtime_ns) for path in (machine.fstab, machine.sysctl_file)
    }

    result = machine.run()

    assert result.returncode == 0, result.stderr
    assert [call for call in machine.log() if call.startswith(SWAP_CALLS)] == []
    assert machine.active() == [str(machine.swap_file)]
    for path, (content, mtime) in written.items():
        assert path.read_bytes() == content, path
        assert path.stat().st_mtime_ns == mtime, path


def test_a_swap_file_of_another_size_is_replaced(machine: Machine) -> None:
    machine.make_swap(OLD_SIZE_BYTES, active=True)

    result = machine.run()

    assert result.returncode == 0, result.stderr
    swap_file = str(machine.swap_file)
    assert [call for call in machine.log() if call.startswith(SWAP_CALLS)] == [
        f"swapoff {swap_file}",
        f"mkswap --file --size {SIZE_BYTES} {swap_file}",
        f"swapon {swap_file}",
    ]
    assert machine.swap_file.stat().st_size == SIZE_BYTES
    assert machine.active() == [swap_file]


def test_an_inactive_swap_file_is_made_again_and_turned_on(machine: Machine) -> None:
    machine.make_swap(SIZE_BYTES, active=False)

    result = machine.run()

    assert result.returncode == 0, result.stderr
    swap_file = str(machine.swap_file)
    assert [call for call in machine.log() if call.startswith(SWAP_CALLS)] == [
        f"mkswap --file --size {SIZE_BYTES} {swap_file}",
        f"swapon {swap_file}",
    ]
    assert machine.active() == [swap_file]


def test_a_failed_swapoff_stops_the_run_and_leaves_the_old_swap_on(machine: Machine) -> None:
    machine.make_swap(OLD_SIZE_BYTES, active=True)
    (machine.state / "swapoff-fails").touch()

    result = machine.run()

    assert result.returncode != 0
    assert "not enough free memory" in result.stderr
    assert "run again when no eval run is running" in result.stderr
    assert machine.active() == [str(machine.swap_file)]
    assert machine.swap_file.stat().st_size == OLD_SIZE_BYTES
    assert not any(call.startswith("mkswap") for call in machine.log())


def test_an_fstab_line_for_the_file_with_other_options_is_replaced(machine: Machine) -> None:
    machine.make_swap(SIZE_BYTES, active=True)
    before = "# keep\tthis  spacing \n/dev/sdb1 /data ext4 defaults 0 2\n"
    after = "\n# last line, no newline after it is added back"
    machine.fstab.write_text(f"{before}{machine.swap_file}\tnone swap defaults,pri=5 0 0\n{after}")

    result = machine.run()

    assert result.returncode == 0, result.stderr
    assert machine.fstab.read_text() == f"{before}{fstab_line(machine)}{after}\n"
    assert machine.fstab.stat().st_mode & 0o777 == 0o644


def test_a_swappiness_changed_by_hand_is_set_back(machine: Machine) -> None:
    assert machine.run().returncode == 0
    (machine.state / "swappiness").write_text(f"{DEFAULT_SWAPPINESS}\n")

    result = machine.run()

    assert result.returncode == 0, result.stderr
    assert machine.swappiness() == SWAPPINESS


def test_the_swap_step_runs_in_phase_one() -> None:
    """Before the env file check's `exit 0`, so it runs on every run, the first one included."""
    script = PROVISION_SH.read_text()

    phase_one_exit = script.index("\texit 0", script.index("Phase one is done."))

    assert '"$REPO_DIR/infra/swap.sh"' in script
    assert script.index('"$REPO_DIR/infra/swap.sh"') < phase_one_exit
    assert SWAP_SH.stat().st_mode & 0o777 == 0o755


def test_a_swap_file_whose_used_pages_fit_in_free_memory_with_the_headroom_is_replaced(
    machine: Machine,
) -> None:
    machine.make_swap(OLD_SIZE_BYTES, active=True, used_kib=MEM_AVAILABLE_KIB - SWAPOFF_HEADROOM_KIB)

    result = machine.run()

    assert result.returncode == 0, result.stderr
    assert machine.swap_file.stat().st_size == SIZE_BYTES
    assert machine.active() == [str(machine.swap_file)]


def test_a_swap_file_whose_used_pages_dont_fit_with_the_headroom_is_left_on_and_the_run_stops(
    machine: Machine,
) -> None:
    """swapoff would OOM-kill rather than fail on Ubuntu's overcommit mode 0, and MemAvailable is an estimate
    (LLD section 9, SWAP_SIZE and SWAPOFF_HEADROOM)."""
    machine.make_swap(OLD_SIZE_BYTES, active=True, used_kib=MEM_AVAILABLE_KIB - SWAPOFF_HEADROOM_KIB + 1)

    result = machine.run()

    assert result.returncode != 0
    assert "not enough free memory" in result.stderr
    assert "run again when no eval run is running" in result.stderr
    assert machine.active() == [str(machine.swap_file)]
    assert machine.swap_file.stat().st_size == OLD_SIZE_BYTES
    assert [call for call in machine.log() if call.startswith(SWAP_CALLS)] == []
