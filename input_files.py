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
            if len(data) > MAX_INPUT_BYTES:
                raise ValueError(size_error)
            finished = os.fstat(stream.fileno())
            current = path.lstat()
            # Compare the same descriptor's metadata before/after reading.
            # Path stat and descriptor ctime can have different semantics on
            # Windows, so compare their identity, size and mtime separately.
            if (
                (initial.st_size, initial.st_mtime_ns)
                != (opened.st_size, opened.st_mtime_ns)
                or (opened.st_size, opened.st_mtime_ns, opened.st_ctime_ns)
                != (finished.st_size, finished.st_mtime_ns, finished.st_ctime_ns)
                or not stat.S_ISREG(current.st_mode)
                or (finished.st_ino and current.st_ino
                    and not os.path.samestat(finished, current))
                or (finished.st_size, finished.st_mtime_ns)
                != (current.st_size, current.st_mtime_ns)
                or len(data) != finished.st_size
            ):
                raise ValueError("input changed while reading")
    except OSError as exc:
        raise ValueError(invalid_file) from exc
    try:
        return io.StringIO(data.decode("utf-8-sig"), newline=newline)
    except UnicodeDecodeError as exc:
        raise ValueError("input is not valid UTF-8") from exc
