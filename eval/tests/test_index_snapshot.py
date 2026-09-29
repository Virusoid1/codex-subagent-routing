"""Exercise source-preserving index captures with synthetic databases."""

import hashlib
import sqlite3
import sys
from contextlib import closing
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import index_snapshot as capture
from usage_data import read_index


@pytest.fixture
def database(tmp_path):
    home = tmp_path / "source"
    home.mkdir()
    path = home / "state_5.sqlite"
    with closing(sqlite3.connect(path)) as db, db:
        db.execute("CREATE TABLE threads (id TEXT PRIMARY KEY, rollout_path TEXT)")
        db.execute("INSERT INTO threads VALUES ('root', 'root.jsonl')")
    return path


def test_sqlite_only_opens_private_copy_and_keeps_original_log_paths(
    database, monkeypatch
):
    connect = sqlite3.connect
    connections = []

    def open_copy(location, **kwargs):
        connections.append(location)
        assert database.parent.as_uri() not in location
        assert location.endswith("?mode=ro")
        return connect(location, **kwargs)

    monkeypatch.setattr(sqlite3, "connect", open_copy)
    threads = read_index(database.parent)
    assert threads["root"].path == database.parent / "root.jsonl"
    assert len(connections) == 1


@pytest.mark.parametrize("journal_mode", ["DELETE", "WAL"])
def test_retry_captures_commit_between_reads(database, monkeypatch, journal_mode):
    original = capture._read_bundle
    captures = []
    with closing(sqlite3.connect(database)) as writer:
        writer.execute(f"PRAGMA journal_mode={journal_mode}")
        writer.execute("PRAGMA wal_autocheckpoint=0")

        def change_after_capture(path, target=None):
            result = original(path, target)
            if target is not None:
                captures.append(target)
                if len(captures) == 1:
                    writer.execute("INSERT INTO threads VALUES ('new', 'new.jsonl')")
                    writer.commit()
            return result

        monkeypatch.setattr(capture, "_read_bundle", change_after_capture)
        assert set(read_index(database.parent)) == {"root", "new"}
    assert len(captures) == 2
    assert not any(path.exists() for path in captures)


def test_checkpoint_removing_wal_during_capture_is_retried(database, monkeypatch):
    original = capture._read_part
    with closing(sqlite3.connect(database)) as writer:
        writer.execute("PRAGMA journal_mode=WAL")
        writer.execute("PRAGMA wal_autocheckpoint=0")
        writer.execute("INSERT INTO threads VALUES ('new', 'new.jsonl')")
        writer.commit()
        changed = False

        def checkpoint_between_parts(path, target):
            nonlocal changed
            result = original(path, target)
            if path == database and target is not None and not changed:
                changed = True
                assert (
                    writer.execute("PRAGMA wal_checkpoint(TRUNCATE)").fetchone()[0] == 0
                )
            return result

        monkeypatch.setattr(capture, "_read_part", checkpoint_between_parts)
        assert set(read_index(database.parent)) == {"root", "new"}
        assert changed


def test_continuously_changing_index_fails_and_cleans_private_copies(
    database, tmp_path, monkeypatch
):
    scratch = tmp_path / "scratch"
    scratch.mkdir()
    monkeypatch.setattr(capture.tempfile, "gettempdir", lambda: str(scratch))
    original = capture._read_bundle
    attempts = 0
    with closing(sqlite3.connect(database)) as writer:

        def always_change(path, target=None):
            nonlocal attempts
            result = original(path, target)
            if target is not None:
                attempts += 1
                writer.execute(
                    "INSERT INTO threads VALUES (?, 'new.jsonl')", (str(attempts),)
                )
                writer.commit()
            return result

        monkeypatch.setattr(capture, "_read_bundle", always_change)
        with pytest.raises(ValueError, match="stable index after 3 attempts"):
            read_index(database.parent)
    assert attempts == 3
    assert list(scratch.iterdir()) == []


def test_rollback_journal_fails_without_modifying_source(database):
    journal = Path(str(database) + "-journal")
    journal.write_bytes(b"preserved journal")
    before = {p.name: p.read_bytes() for p in database.parent.iterdir()}
    with pytest.raises(ValueError, match="rollback journal"):
        read_index(database.parent)
    assert {p.name: p.read_bytes() for p in database.parent.iterdir()} == before


def test_temp_directory_inside_source_is_rejected_before_writing(database, monkeypatch):
    monkeypatch.setattr(capture.tempfile, "gettempdir", lambda: str(database.parent))
    before = set(database.parent.iterdir())
    with pytest.raises(ValueError, match="outside"):
        read_index(database.parent)
    assert set(database.parent.iterdir()) == before


def test_corrupt_database_is_not_reported_as_empty_usage(database):
    database.write_bytes(b"not a SQLite database")
    before = hashlib.sha256(database.read_bytes()).hexdigest()
    with pytest.raises(sqlite3.DatabaseError):
        read_index(database.parent)
    assert hashlib.sha256(database.read_bytes()).hexdigest() == before
