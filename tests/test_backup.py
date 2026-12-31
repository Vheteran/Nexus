import sqlite3

import pytest

from app import backup
from app.db import connect


def test_create_backup(tmp_path, monkeypatch):
    database_path = tmp_path / "test.db"

    monkeypatch.setenv("NEXUS_DB", str(database_path))
    monkeypatch.setattr(backup, "BASE_DIR", tmp_path)

    with connect() as conn:
        pass

    backup_path = backup.create_backup()

    assert backup_path.exists()
    assert backup_path.parent == tmp_path / "backups"

    with sqlite3.connect(str(backup_path)) as conn:
        result = conn.execute(
            "PRAGMA integrity_check"
        ).fetchone()[0]

        tables = {
            row[0]
            for row in conn.execute(
                "SELECT name FROM sqlite_master WHERE type = 'table'"
            )
        }

    assert result == "ok"
    assert {
        "facts",
        "jobs",
        "applications",
        "events",
    }.issubset(tables)


def test_restore_backup(tmp_path, monkeypatch):
    database_path = tmp_path / "test.db"

    monkeypatch.setenv("NEXUS_DB", str(database_path))
    monkeypatch.setattr(backup, "BASE_DIR", tmp_path)

    with connect() as conn:
        conn.execute(
            """
            INSERT INTO facts (category, name, value, status)
            VALUES (?, ?, ?, ?)
            """,
            ("education", "qualification", "Original value", "confirmed"),
        )

    backup_path = backup.create_backup()

    with connect() as conn:
        conn.execute(
            "UPDATE facts SET value = ? WHERE name = ?",
            ("Changed value", "qualification"),
        )

    restored_path = backup.restore_backup(backup_path)

    assert restored_path == database_path

    with connect() as conn:
        result = conn.execute(
            "SELECT value FROM facts WHERE name = ?",
            ("qualification",),
        ).fetchone()

    assert result["value"] == "Original value"


def test_corrupted_backup_is_rejected(tmp_path, monkeypatch):
    database_path = tmp_path / "test.db"

    monkeypatch.setenv("NEXUS_DB", str(database_path))

    with connect() as conn:
        conn.execute(
            """
            INSERT INTO facts (category, name, value, status)
            VALUES (?, ?, ?, ?)
            """,
            ("education", "qualification", "Original value", "confirmed"),
        )

    corrupted_backup = tmp_path / "corrupted.db"

    corrupted_backup.write_bytes(
        b"This is not a valid SQLite database"
    )

    with pytest.raises(sqlite3.DatabaseError):
        backup.restore_backup(corrupted_backup)

    with connect() as conn:
        result = conn.execute(
            "SELECT value FROM facts WHERE name = ?",
            ("qualification",),
        ).fetchone()

    assert result["value"] == "Original value"