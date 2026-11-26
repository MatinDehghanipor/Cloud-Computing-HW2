"""Queue stored as one name per line.

The HTTP server must call these functions. Tests call them directly,
with a temporary directory, and do not start Docker.
"""

from __future__ import annotations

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

    # Remove leading and trailing whitespace.
    name = name.strip()

    if not name:
        raise ValueError("Name cannot be empty")

    if len(name) > 40:
        raise ValueError("Name cannot exceed 40 characters")

    path = Path(path)

    # Count existing names to determine the next ticket number.
    if path.exists():
        with path.open("r", encoding="utf-8") as file:
            ticket_number = sum(1 for line in file if line.strip())
    else:
        ticket_number = 0

    ticket_number += 1

    # Append the new name.
    with path.open("a", encoding="utf-8") as file:
        file.write(name + "\n")

    return ticket_number


def take(path: str | Path) -> str:
    """Remove and return the first name.

    Raise LookupError when the file is missing or has no names.
    """

    path = Path(path)

    if not path.exists():
        raise LookupError("Queue file does not exist")

    with path.open("r", encoding="utf-8") as file:
        names = file.readlines()

    # Remove empty lines.
    names = [line.strip() for line in names if line.strip()]

    if not names:
        raise LookupError("Queue is empty")

    # Remove the first person.
    first_name = names.pop(0)

    # Rewrite the remaining queue.
    with path.open("w", encoding="utf-8") as file:
        for name in names:
            file.write(name + "\n")

    return first_name