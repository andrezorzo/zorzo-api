"""File helpers shared by the packages."""

import os
import tempfile
from pathlib import Path

PLAIN_FILE_MODE = 0o666  # what a plain write asks for, before the umask takes its bits away


def _umask_mode() -> int:
    """The mode a plain write gets under the process's umask (the umask can only be read by setting it)."""
    umask = os.umask(0)
    os.umask(umask)
    return PLAIN_FILE_MODE & ~umask


def atomic_write(path: Path, data: bytes, *, mode: int | None = None) -> None:
    """Writes `path` whole or not at all: a reader never sees half of it. The data goes to a temporary file in
    the same folder, which then replaces the target in one step. The file gets `mode`, or, with None, the mode
    a plain write gets under the umask."""
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temp = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.", suffix=".tmp")
    try:
        with os.fdopen(fd, "wb") as file:
            file.write(data)
            os.fchmod(file.fileno(), _umask_mode() if mode is None else mode)
        os.replace(temp, path)
    except BaseException:
        Path(temp).unlink(missing_ok=True)
        raise
