"""Archive inactive local G-code via OctoPrint's loopback API."""

from __future__ import annotations

import argparse
import json
import logging
import os
import shutil
from contextlib import closing
from datetime import UTC, datetime, timedelta
from hashlib import file_digest
from http.client import HTTPConnection
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import TYPE_CHECKING, NotRequired, TypedDict, cast
from urllib.parse import quote

if TYPE_CHECKING:
    from collections.abc import Iterator

UPLOADS = Path.home() / ".octoprint/uploads"
ARCHIVE = Path.home() / "print-archive"
LOGGER = logging.getLogger(__name__)
IDLE = frozenset({"Operational", "Offline"})


class LastPrint(TypedDict):
    """Latest print recorded by OctoPrint."""

    date: float
    success: bool


class Prints(TypedDict):
    """Print statistics relevant to retention."""

    last: LastPrint | None


class Entry(TypedDict):
    """Local file or folder from the OctoPrint API."""

    path: str
    type: str
    date: float
    prints: NotRequired[Prints | None]
    children: NotRequired[list[Entry]]


def request(key: str, endpoint: str, *, delete: bool = False) -> dict[str, object]:
    """Call OctoPrint without forwarding credentials through redirects or proxies.

    Args:
        key: OctoPrint application key.
        endpoint: Path relative to the API root.
        delete: Remove a verified file instead of reading metadata.

    Returns:
        The JSON response or an empty mapping for a successful deletion.

    Raises:
        RuntimeError: The server returned an unexpected status.
    """
    with closing(HTTPConnection("127.0.0.1", 5000, timeout=60)) as connection:
        connection.request(
            "DELETE" if delete else "GET", f"/api/{endpoint}", headers={"X-Api-Key": key}
        )
        response = connection.getresponse()
        if response.status != (204 if delete else 200):
            raise RuntimeError(f"OctoPrint returned {response.status} for {endpoint}")

        return {} if delete else json.load(response)


def printer_status(key: str) -> tuple[str, str | None]:
    """Read the current printer state and selection.

    Args:
        key: OctoPrint application key.

    Returns:
        Printer state and selected path, if any.
    """
    data = request(key, "job")
    job = cast("dict[str, dict[str, str | None]]", data["job"])
    return str(data["state"]), job["file"]["path"]


def gcode(entries: list[Entry]) -> Iterator[Entry]:
    """Walk OctoPrint's local file tree.

    Args:
        entries: Files and folders from a recursive listing.

    Yields:
        Local machine code entries.
    """
    for entry in entries:
        if entry["type"] == "folder":
            yield from gcode(entry.get("children", []))
        elif entry["type"] == "machinecode":
            yield entry


def destination(entry: Entry, now: datetime) -> Path | None:
    """Choose an archive month using the most recent upload or print.

    Args:
        entry: Local OctoPrint file record.
        now: UTC retention reference time.

    Returns:
        The archive path when due, otherwise None.
    """
    last = prints["last"] if (prints := entry.get("prints")) else None
    activity = max(entry["date"], last["date"]) if last else entry["date"]
    timestamp = datetime.fromtimestamp(activity, UTC)
    days = 7 if last and last.get("success") is True else 30
    if now - timestamp < timedelta(days=days):
        return None

    return ARCHIVE / timestamp.strftime("%Y/%m") / entry["path"]


def checksum(path: Path) -> bytes:
    """Hash the complete file.

    Args:
        path: File to read.

    Returns:
        SHA-256 digest.
    """
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").digest()


def copy_verified(source: Path, target: Path) -> None:
    """Publish a complete copy without overwriting another archive.

    Args:
        source: Original G-code.
        target: Destination under the archive root.

    Raises:
        OSError: The copy failed or the destination contains different bytes.
    """
    target.parent.mkdir(parents=True, exist_ok=True)
    digest = checksum(source)
    if target.exists():
        if target.is_symlink() or checksum(target) != digest:
            raise FileExistsError(f"Archive conflict at {target}")

        return

    with NamedTemporaryFile(dir=target.parent) as temp, source.open("rb") as stream:
        shutil.copyfileobj(stream, temp)
        temp.flush()
        os.fsync(temp.fileno())
        if checksum(Path(temp.name)) != digest:
            raise OSError(f"Copy verification failed for {source}")

        os.link(temp.name, target)


def local_files(key: str) -> Iterator[Entry]:
    """Fetch the local library and refresh a malformed listing once.

    Args:
        key: OctoPrint application key.

    Returns:
        An iterator over local G-code files.
    """
    try:
        listing = request(key, "files/local?recursive=true")
    except json.JSONDecodeError:
        LOGGER.warning("Invalid file listing, requesting a fresh copy")
        listing = request(key, "files/local?recursive=true&force=true")

    return gcode(cast("list[Entry]", listing["files"]))


def run(key: str, *, apply: bool) -> None:
    """Preview or archive inactive files while the printer is idle.

    Args:
        key: OctoPrint application key.
        apply: Allow verified copies and API removal.
    """
    state, selected = printer_status(key)
    if apply and state not in IDLE:
        LOGGER.info("Skipping archive while printer is %s", state)
        return

    now = datetime.now(UTC)
    count = 0

    for entry in local_files(key):
        path = entry["path"]
        if path == selected or (target := destination(entry, now)) is None:
            continue

        source = UPLOADS / path
        if (
            Path(path).is_absolute()
            or ".." in source.parts
            or source.resolve() != source
            or not target.resolve().is_relative_to(ARCHIVE)
        ):
            LOGGER.warning("Skipping unsafe path %r", path)
            continue

        if not apply:
            LOGGER.info("Would archive %s to %s", path, target)
            count += 1
            continue

        before = source.stat()
        if not source.is_file():
            LOGGER.warning("Skipping non-file %s", path)
            continue

        try:
            copy_verified(source, target)
        except FileExistsError:
            LOGGER.warning("Keeping %s due to an archive conflict", path)
            continue

        endpoint = f"files/local/{quote(path)}"
        current = request(key, endpoint)
        state, selected = printer_status(key)
        after = source.stat()
        if state not in IDLE:
            LOGGER.info("Stopping archive while printer is %s", state)
            break

        if (
            path == selected
            or any(
                current.get(k) != entry.get(k) for k in ("date", "hash", "size", "prints")
            )
            or after.st_ino != before.st_ino
            or after.st_ctime_ns != before.st_ctime_ns
        ):
            LOGGER.warning("Keeping changed or selected file %s", path)
            continue

        request(key, endpoint, delete=True)
        LOGGER.info("Archived %s to %s", path, target)
        count += 1

    LOGGER.info("%s %d files", "Archived" if apply else "Would archive", count)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply", action="store_true", help="Perform the archive")
    args = parser.parse_args()

    api_key = (Path.home() / ".config/octoprint-archive.key").read_text().strip()
    run(api_key, apply=args.apply)
