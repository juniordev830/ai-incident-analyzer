"""Bounded local input for both command-line readers."""
from __future__ import annotations

import io
import os
from pathlib import Path
import stat

MAX_INPUT_BYTES = 20 * 1024 * 1024


def open_input(path: Path, *, newline: str | None = None) -> io.StringIO:
    """Read at most the documented byte limit from an opened regular file.

    Reject final-component links and special files before opening and verify
    the file descriptor before reading. Nonblocking/no-follow flags add
    protection on systems that provide them.
    """
    invalid_file = "input must be an existing regular file (not a symbolic link)"
    size_error = "input exceeds the 20 MiB safety limit"
    try:
        initial = path.lstat()
        if not stat.S_ISREG(initial.st_mode):
            raise ValueError(invalid_file)
        flags = os.O_RDONLY | getattr(os, "O_BINARY", 0)
        flags |= getattr(os, "O_NONBLOCK", 0) | getattr(os, "O_NOFOLLOW", 0)
        with os.fdopen(os.open(path, flags), "rb") as stream:
            opened = os.fstat(stream.fileno())
            if not stat.S_ISREG(opened.st_mode):
                raise ValueError(invalid_file)
            if initial.st_ino and opened.st_ino and not os.path.samestat(initial, opened):
                raise ValueError("input changed while opening")
            if opened.st_size > MAX_INPUT_BYTES:
                raise ValueError(size_error)
            data = stream.read(MAX_INPUT_BYTES + 1)
    except OSError as exc:
        raise ValueError(invalid_file) from exc
    if len(data) > MAX_INPUT_BYTES:
        raise ValueError(size_error)
    try:
        return io.StringIO(data.decode("utf-8-sig"), newline=newline)
    except UnicodeDecodeError as exc:
        raise ValueError("input is not valid UTF-8") from exc
