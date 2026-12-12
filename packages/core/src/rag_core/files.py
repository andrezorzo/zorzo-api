"""File helpers shared by the packages."""

import os
import tempfile
from pathlib import Path

FILE_MODE = 0o644  # what a plain write gives under the usual umask: readable by the server that serves it


def atomic_write(path: Path, data: bytes) -> None:
    """Writes `path` whole or not at all: a reader never sees half of it. The data goes to a temporary file in
    the same folder, which then replaces the target in one step."""
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temp = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.", suffix=".tmp")
    try:
        with os.fdopen(fd, "wb") as file:
            file.write(data)
        os.chmod(temp, FILE_MODE)
        os.replace(temp, path)
    except BaseException:
        Path(temp).unlink(missing_ok=True)
        raise
