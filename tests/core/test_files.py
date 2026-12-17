"""`atomic_write` (F02-T25): the file is whole or absent, and its mode is the caller's."""

import asyncio
import os
import stat
from collections.abc import Iterator
from pathlib import Path

import pytest
from rag_core.adapters.local_publisher import LocalDataPublisher
from rag_core.files import atomic_write


@pytest.fixture
def restore_umask() -> Iterator[None]:
    previous = os.umask(0)
    os.umask(previous)
    yield
    os.umask(previous)


def _mode(path: Path) -> int:
    return stat.S_IMODE(path.stat().st_mode)


def test_atomic_write_replaces_the_file_and_leaves_no_temporary(tmp_path: Path) -> None:
    target = tmp_path / "out" / "data.json"
    atomic_write(target, b"one")
    atomic_write(target, b"two")

    assert target.read_bytes() == b"two"
    assert [p.name for p in target.parent.iterdir()] == ["data.json"]


@pytest.mark.usefixtures("restore_umask")
def test_atomic_write_gives_exactly_the_mode_the_caller_names(tmp_path: Path) -> None:
    os.umask(0o000)
    target = tmp_path / "results.json"
    atomic_write(target, b"{}", mode=0o600)

    assert _mode(target) == 0o600


@pytest.mark.usefixtures("restore_umask")
def test_atomic_write_gives_a_mode_wider_than_the_umask_allows(tmp_path: Path) -> None:
    os.umask(0o077)
    target = tmp_path / "results.json"
    atomic_write(target, b"{}", mode=0o644)

    assert _mode(target) == 0o644


@pytest.mark.usefixtures("restore_umask")
@pytest.mark.parametrize(("umask", "expected"), [(0o027, 0o640), (0o077, 0o600), (0o022, 0o644)])
def test_atomic_write_without_a_mode_follows_the_umask(tmp_path: Path, umask: int, expected: int) -> None:
    os.umask(umask)
    target = tmp_path / "manifest.json"
    atomic_write(target, b"{}")

    assert _mode(target) == expected


@pytest.mark.usefixtures("restore_umask")
def test_the_published_manifest_follows_the_umask(tmp_path: Path) -> None:
    os.umask(0o022)
    asyncio.run(LocalDataPublisher(tmp_path).publish("data/v1", {"a.json": b"{}"}, b"{}"))

    assert _mode(tmp_path / "manifest.json") == 0o644
