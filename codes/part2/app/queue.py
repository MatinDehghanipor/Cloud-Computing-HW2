"""Queue stored as one name per line.

The HTTP server must call these functions. Tests call them directly,
with a temporary directory, and do not start Docker.
"""

from __future__ import annotations

import fcntl
import os
import tempfile
from pathlib import Path


def join(path: str | Path, name: str) -> int:
    """Append one person and return the ticket number.

    The ticket number is how many names are in the file after this join.
    Strip spaces around the name before storing it.
    Raise ValueError, and do not create or change the file, when the
    stripped name is empty, longer than 40 characters, or the original
    name contains a newline.
    """

    # Validate the original name before modifying the file.
    if "\n" in name or "\r" in name:
        raise ValueError("Name must not contain a newline")

    name = name.strip()

    if not name:
        raise ValueError("Name cannot be empty")

    if len(name) > 40:
        raise ValueError("Name cannot exceed 40 characters")

    path = Path(path)
    lock_path = path.parent / "queue.lock"

    # Lock the entire read-modify-write operation.
    with lock_path.open("a", encoding="utf-8") as lock_file:
        fcntl.flock(lock_file.fileno(), fcntl.LOCK_EX)

        try:
            if path.exists():
                with path.open("r", encoding="utf-8") as file:
                    ticket_number = sum(
                        1 for line in file if line.strip()
                    )
            else:
                ticket_number = 0

            ticket_number += 1

            with path.open("a", encoding="utf-8") as file:
                file.write(name + "\n")

            return ticket_number

        finally:
            fcntl.flock(lock_file.fileno(), fcntl.LOCK_UN)


def take(path: str | Path) -> str:
    """Remove and return the first name.

    Raise LookupError when the file is missing or has no names.
    """

    path = Path(path)
    lock_path = path.parent / "queue.lock"

    with lock_path.open("a", encoding="utf-8") as lock_file:
        fcntl.flock(lock_file.fileno(), fcntl.LOCK_EX)

        try:
            if not path.exists():
                raise LookupError("Queue file does not exist")

            with path.open("r", encoding="utf-8") as file:
                names = file.readlines()

            names = [line.strip() for line in names if line.strip()]

            if not names:
                raise LookupError("Queue is empty")

            first_name = names.pop(0)

            # Create a temporary file in the same directory.
            temp_path = None

            try:
                with tempfile.NamedTemporaryFile(
                    mode="w",
                    encoding="utf-8",
                    dir=path.parent,
                    prefix=".queue-",
                    suffix=".tmp",
                    delete=False,
                ) as temp_file:
                    temp_path = Path(temp_file.name)

                    for name in names:
                        temp_file.write(name + "\n")

                # Atomically replace the original queue file.
                os.replace(temp_path, path)

            finally:
                # Remove the temporary file if replacement failed.
                if temp_path is not None:
                    temp_path.unlink(missing_ok=True)

            return first_name

        finally:
            fcntl.flock(lock_file.fileno(), fcntl.LOCK_UN)