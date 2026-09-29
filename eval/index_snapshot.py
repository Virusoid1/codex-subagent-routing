"""Capture an index and its WAL without opening the source through SQLite."""

from __future__ import annotations

import hashlib
import os
import tempfile
from collections.abc import Iterator
from contextlib import contextmanager, nullcontext
from pathlib import Path

FileMetadata = tuple[int, int, int, int, int]
Fingerprint = tuple[FileMetadata, str]


class SnapshotChangedError(ValueError):
    """The source changed while it was being captured."""


def _metadata(path: Path) -> FileMetadata | None:
    try:
        info = path.stat()
    except FileNotFoundError:
        return None
    return _stat_key(info)


def _stat_key(info: os.stat_result) -> FileMetadata:
    return (info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns)


def _read_part(path: Path, target: Path | None) -> Fingerprint | None:
    before = _metadata(path)
    try:
        stream = path.open("rb")
    except FileNotFoundError:
        return None
    with stream:
        handle_before = _stat_key(os.fstat(stream.fileno()))
        # Windows stat/fstat metadata differs across Python versions. Compare
        # identity and clocks through the same API, and cross-check only size.
        # The bundle's second read also checks every byte against its hash.
        if before is None or before[2] != handle_before[2]:
            raise SnapshotChangedError("Index file changed before reading")
        remaining = before[2]
        digest = hashlib.sha256()
        with target.open("xb") if target is not None else nullcontext() as output:
            while remaining:
                chunk = stream.read(min(1024 * 1024, remaining))
                if not chunk:
                    raise SnapshotChangedError("Index file was truncated")
                remaining -= len(chunk)
                digest.update(chunk)
                if output is not None:
                    output.write(chunk)
        if handle_before != _stat_key(os.fstat(stream.fileno())) or before != _metadata(
            path
        ):
            raise SnapshotChangedError("Index file changed while reading")
    return before, digest.hexdigest()


def _read_bundle(
    database: Path, target: Path | None = None
) -> dict[str, Fingerprint | None]:
    parts = {suffix: Path(str(database) + suffix) for suffix in ("", "-wal")}
    journal = Path(str(database) + "-journal")
    if journal.exists():
        raise SnapshotChangedError("A rollback journal is present")
    before = {suffix: _metadata(path) for suffix, path in parts.items()}
    result = {
        suffix: _read_part(path, Path(str(target) + suffix) if target else None)
        for suffix, path in parts.items()
    }
    if result[""] is None:
        raise SnapshotChangedError("Index disappeared")
    after = {suffix: _metadata(path) for suffix, path in parts.items()}
    captured = {suffix: value[0] if value else None for suffix, value in result.items()}
    if before != captured or before != after or journal.exists():
        raise SnapshotChangedError("Index files changed during capture")
    return result


@contextmanager
def index_snapshot(database: Path, home: Path) -> Iterator[Path]:
    """Yield a twice-checked private copy, including committed WAL contents.

    No SQLite connection touches the source. A busy or rollback-journal index
    fails explicitly after bounded retries instead of silently omitting its WAL.
    This is a verified file capture, not an atomic snapshot of the whole host.
    """
    database = database.resolve()
    temporary_root = Path(tempfile.gettempdir()).resolve()
    if any(
        temporary_root.is_relative_to(root.resolve())
        for root in (home, database.parent)
    ):
        raise ValueError(
            "Temporary directory must be outside the source index directory and Codex home"
        )
    with tempfile.TemporaryDirectory(
        prefix="codex-usage-index-", dir=temporary_root
    ) as folder:
        workspace = Path(folder).resolve()
        if workspace.parent != temporary_root:
            raise ValueError("Temporary snapshot escaped its expected directory")
        last_error = None
        for attempt in range(3):
            destination = workspace / str(attempt)
            destination.mkdir()
            copied = destination / "index.sqlite"
            try:
                captured = _read_bundle(database, copied)
                if captured != _read_bundle(database):
                    raise SnapshotChangedError(
                        "Index changed between verification reads"
                    )
            except SnapshotChangedError as exc:
                last_error = exc
                continue
            yield copied
            return
        raise ValueError(
            "Cannot capture a stable index after 3 attempts; it is changing or has a "
            "rollback journal. Retry when idle or use a preserved database with its WAL."
        ) from last_error
