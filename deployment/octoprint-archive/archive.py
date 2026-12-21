"""Archive inactive local G-code via OctoPrint's loopback API."""

from __future__ import annotations

import argparse
import json
import logging
import os
import shutil
from contextlib import closing, contextmanager
from datetime import UTC, datetime, timedelta
from hashlib import file_digest
from http.client import HTTPConnection, HTTPException
from io import BufferedReader
from pathlib import Path
from subprocess import (  # ruff: ignore[suspicious-subprocess-import] — GNU dd provides aligned direct reads.
    PIPE,
    Popen,
)
from tempfile import NamedTemporaryFile, mkdtemp
from typing import TYPE_CHECKING, NotRequired, TypedDict, cast
from urllib.parse import quote
from uuid import uuid4

if TYPE_CHECKING:
    from collections.abc import Generator, Iterator

UPLOADS = Path.home() / ".octoprint/uploads"
ARCHIVE = Path.home() / "print-archive"
LOGGER = logging.getLogger(__name__)
STAGING = "OctoPrintArchiveStaging"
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
    hash: NotRequired[str | None]
    prints: NotRequired[Prints | None]
    children: NotRequired[list[Entry]]


def request(key: str, endpoint: str, *, move_to: str | None = None) -> dict[str, object]:
    """Call OctoPrint without forwarding credentials through redirects or proxies.

    Args:
        key: OctoPrint application key.
        endpoint: Path relative to the API root.
        move_to: Optional non-overwriting destination inside local storage.

    Returns:
        The JSON response from OctoPrint.

    Raises:
        RuntimeError: The server returned an unexpected status.
    """
    with closing(HTTPConnection("127.0.0.1", 5000, timeout=60)) as connection:
        headers = {"X-Api-Key": key}
        body = None
        if move_to:
            headers["Content-Type"] = "application/json"
            body = json.dumps({"command": "move", "destination": move_to})

        method = "POST" if move_to else "GET"
        connection.request(method, f"/api/{endpoint}", body, headers)
        response = connection.getresponse()
        if response.status != (201 if move_to else 200):
            raise RuntimeError(f"OctoPrint returned {response.status} for {endpoint}")

        return json.load(response)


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
        if entry.get("path") == STAGING:
            continue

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


@contextmanager
def disk_reader(path: Path) -> Generator[BufferedReader]:
    """Read a regular file on OctoPi without using the filesystem page cache.

    Args:
        path: File on the local archive or upload filesystem.

    Yields:
        Stream of bytes read directly from disk.

    Raises:
        OSError: The direct read could not be completed.
    """
    with Popen(  # ruff: ignore[subprocess-without-shell-equals-true] — Fixed executable and flags, with a literal input path.
        ["/bin/dd", f"if={path}", "iflag=direct", "bs=1M", "status=none"],
        stdout=PIPE,
    ) as reader:
        if not isinstance(reader.stdout, BufferedReader):
            raise OSError(f"No direct read stream for {path}")

        with reader.stdout as stream:
            yield stream

        if reader.wait():
            raise OSError(f"Direct read failed for {path}")


def checksum(path: Path) -> bytes:
    """Hash the complete file.

    Args:
        path: File to read.

    Returns:
        SHA-256 digest.
    """
    with disk_reader(path) as stream:
        return file_digest(stream, "sha256").digest()


def verify_archive(path: Path, digest: bytes, upload_hash: str | None) -> None:
    """Verify the archive against the source and OctoPrint's upload record.

    Args:
        path: Temporary or existing archive copy.
        digest: SHA-256 of the source file.
        upload_hash: OctoPrint's SHA-1 when recorded.

    Raises:
        OSError: The copy differs from either reference.
    """
    if checksum(path) != digest:
        raise OSError("Archive differs from the source")

    if upload_hash:
        with disk_reader(path) as stream:
            if file_digest(stream, "sha1").hexdigest() != upload_hash:
                raise OSError("Archive differs from the recorded upload")


def copy_verified(source: Path, target: Path, upload_hash: str | None) -> None:
    """Publish a complete copy without overwriting another archive.

    Args:
        source: Original G-code.
        target: Destination under the archive root.
        upload_hash: OctoPrint's SHA-1 when recorded.

    Raises:
        FileExistsError: The archive path is a symbolic link.
    """
    target.parent.mkdir(parents=True, exist_ok=True)
    digest = checksum(source)
    if target.exists():
        if target.is_symlink():
            raise FileExistsError(f"Archive conflict at {target}")

        verify_archive(target, digest, upload_hash)
    else:
        with NamedTemporaryFile(dir=target.parent) as temp, disk_reader(source) as stream:
            shutil.copyfileobj(stream, temp)
            temp.flush()
            os.fsync(temp.fileno())
            verify_archive(Path(temp.name), digest, upload_hash)

            os.link(temp.name, target)

    with target.open("rb") as archive:
        os.fsync(archive.fileno())

    for parent in target.parents:
        directory = os.open(parent, os.O_RDONLY | os.O_DIRECTORY)
        try:
            os.fsync(directory)
        finally:
            os.close(directory)

        if parent == ARCHIVE.parent:
            break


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


def validate_paths(path: str, target: Path) -> None:
    """Check the upload and archive locations before accessing a file.

    Args:
        path: Relative upload path.
        target: Proposed archive location.

    Raises:
        OSError: The source is missing or either path is unsafe.
    """
    source = UPLOADS / path
    if (
        Path(path).is_absolute()
        or ".." in source.parts
        or source.resolve() != source
        or not target.resolve().is_relative_to(ARCHIVE)
        or not source.is_file()
    ):
        raise OSError(f"Unsafe or missing file {path!r}")


def retire_verified(
    key: str, endpoint: str, source: Path, target: Path, before: os.stat_result
) -> None:
    """Isolate the moved file from uploads before checking and unlinking it.

    Args:
        key: OctoPrint application key.
        endpoint: Source file API endpoint.
        source: Original upload path.
        target: Verified archive copy.
        before: Source identity before copying.

    Raises:
        OSError: The staging location or captured file is unsafe.
    """
    staging = UPLOADS / STAGING
    staging.mkdir(exist_ok=True)
    if staging.resolve() != staging or staging.stat().st_dev != target.stat().st_dev:
        raise OSError("Archive staging requires a local directory on the archive volume")

    staged = staging / f"{uuid4().hex}{source.suffix}"
    LOGGER.info("Moving %s via %s", source, staged)
    with source.open("rb") as original:
        pinned = os.fstat(original.fileno())
        if (
            not os.path.samestat(before, pinned)
            or pinned.st_ctime_ns != before.st_ctime_ns
        ):
            raise OSError("Upload changed before staging")

        request(key, endpoint, move_to=staged.relative_to(UPLOADS).as_posix())
        if not os.path.samestat(pinned, staged.lstat()):
            raise OSError(f"Replacement upload retained in OctoPrint at {staged}")

        private = Path(mkdtemp(dir=ARCHIVE, prefix=".pending-"))
        captured = private / source.name
        LOGGER.info("Isolating %s at %s", staged, captured)
        staged.rename(captured)
        same_file = os.path.samestat(before, captured.lstat())
        if not same_file or checksum(captured) != checksum(target):
            raise OSError(f"Changed upload preserved at {captured}")

        captured.unlink()
        private.rmdir()


def print_record(prints: Prints | None) -> dict[str, object]:
    """Normalize the print history returned by OctoPrint's list and detail APIs.

    Args:
        prints: Print statistics from either API.

    Returns:
        Print statistics with empty optional fields omitted.
    """
    if not prints:
        return {}

    record = {k: v for k, v in prints.items() if v is not None and k != "last"}
    if last := prints.get("last"):
        record["last"] = {k: v for k, v in last.items() if v is not None}

    return record


def archive_file(key: str, entry: Entry, target: Path) -> bool:
    """Remove one original only after verifying its archive and rechecking the job.

    Args:
        key: OctoPrint application key.
        entry: Listed file and print metadata.
        target: Archive destination.

    Returns:
        Whether the verified original was retired.
    """
    path = entry["path"]
    source = UPLOADS / path
    before = source.stat()
    copy_verified(source, target, entry.get("hash"))

    endpoint = f"files/local/{quote(path)}"
    current = request(key, f"{endpoint}?recursive=true")
    current_prints = cast("Prints | None", current.get("prints"))
    metadata_changed = any(
        current.get(k) != entry.get(k) for k in ("date", "hash", "size")
    ) or print_record(current_prints) != print_record(entry.get("prints"))

    state, selected = printer_status(key)
    after = source.stat()
    if (
        state not in IDLE
        or path == selected
        or metadata_changed
        or after.st_ino != before.st_ino
        or after.st_ctime_ns != before.st_ctime_ns
    ):
        LOGGER.warning("Skipping removal of %s after file or job change", path)
        return False

    retire_verified(key, endpoint, source, target, before)
    LOGGER.info("Archived %s to %s", path, target)
    return True


def run(key: str, *, apply: bool) -> int:
    """Preview or archive inactive files while the printer is idle.

    Args:
        key: OctoPrint application key.
        apply: Allow verified copies and API removal.

    Returns:
        Number of file failures after processing the batch.
    """
    state, selected = printer_status(key)
    if apply and state not in IDLE:
        LOGGER.info("Skipping archive while printer is %s", state)
        return 0

    now = datetime.now(UTC)
    count = 0
    failures = 0

    for entry in local_files(key):
        try:
            path = entry["path"]
            target = destination(entry, now)
        except KeyError, TypeError, ValueError, OverflowError, OSError:
            LOGGER.exception("Invalid file metadata for %r", entry.get("path"))
            failures += 1
            continue

        if target is None:
            continue

        if apply:
            state, selected = printer_status(key)
            if state not in IDLE:
                LOGGER.info("Stopping archive while printer is %s", state)
                break

        if path == selected:
            continue

        try:
            validate_paths(path, target)
            if not apply:
                LOGGER.info("Would archive %s to %s", path, target)
                count += 1
            else:
                count += int(archive_file(key, entry, target))
        except OSError, HTTPException, RuntimeError, json.JSONDecodeError:
            LOGGER.exception("Failed to archive %r", path)
            failures += 1

    LOGGER.info(
        "%s %d files, %d failed",
        "Archived" if apply else "Would archive",
        count,
        failures,
    )
    return failures


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply", action="store_true", help="Perform the archive")
    args = parser.parse_args()

    api_key = (Path.home() / ".config/octoprint-archive.key").read_text().strip()
    if run(api_key, apply=args.apply):
        raise SystemExit(1)
