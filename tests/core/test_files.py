"""`atomic_write` (F02-T25): the file is whole or absent, and its mode is the caller's."""

import os
import stat
from pathlib import Path

from rag_core.files import atomic_write


def _mode(path: Path) -> int:
    return stat.S_IMODE(path.stat().st_mode)


def test_atomic_write_replaces_the_file_and_leaves_no_temporary(tmp_path: Path) -> None:
    target = tmp_path / "out" / "data.json"
    atomic_write(target, b"one")
    atomic_write(target, b"two")

    assert target.read_bytes() == b"two"
    assert [p.name for p in target.parent.iterdir()] == ["data.json"]


def test_atomic_write_gives_the_mode_the_caller_names(tmp_path: Path) -> None:
    target = tmp_path / "results.json"
    atomic_write(target, b"{}", mode=0o600)

    assert _mode(target) == 0o600


def test_atomic_write_without_a_mode_follows_the_umask(tmp_path: Path) -> None:
    previous = os.umask(0o027)
    try:
        target = tmp_path / "manifest.json"
        atomic_write(target, b"{}")
    finally:
        os.umask(previous)

    assert _mode(target) == 0o640
