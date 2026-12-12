"""File helpers shared by the packages."""

import os
import secrets
from pathlib import Path

PLAIN_FILE_MODE = 0o666  # what a plain write asks for; the kernel takes the umask's bits away
TEMP_NAME_BYTES = 8  # random bytes in a temporary file's name


def atomic_write(path: Path, data: bytes, *, mode: int | None = None) -> None:
    """Writes `path` whole or not at all: a reader never sees half of it. The data goes to a new temporary
    file in the same folder, which then replaces the target in one step. The file gets exactly `mode` (the
    umask doesn't apply), or, with None, the mode a plain write gets under the process's umask."""
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.parent / f".{path.name}.{secrets.token_hex(TEMP_NAME_BYTES)}.tmp"
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0)
    try:
        fd = os.open(temp, flags, PLAIN_FILE_MODE if mode is None else mode)
        with os.fdopen(fd, "wb") as file:
            if mode is not None:
                os.fchmod(file.fileno(), mode)
            file.write(data)
        os.replace(temp, path)
    except BaseException:
        temp.unlink(missing_ok=True)
        raise
