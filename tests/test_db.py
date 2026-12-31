import pytest
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
import sqlite3

from app.db import connect


def test_transaction_rolls_back_on_error(tmp_path, monkeypatch):
    # Use an isolated database for this test.
    monkeypatch.setenv("NEXUS_DB", str(tmp_path / "rollback.db"))

    # Simulate a database operation that fails halfway through.
    with pytest.raises(RuntimeError):
        with connect() as conn:
            conn.execute(
                """
                INSERT INTO facts (category, name, value, status)
                VALUES (?, ?, ?, ?)
                """,
                ("education", "test_degree", "Test qualification", "confirmed"),
            )

            raise RuntimeError("Simulated failure")

    # Verify that the incomplete transaction was rolled back.
    with connect() as conn:
        result = conn.execute(
            "SELECT * FROM facts WHERE name = ?",
            ("test_degree",),
        ).fetchone()

    assert result is None

def test_database_busy_timeout(tmp_path, monkeypatch):
    monkeypatch.setenv("NEXUS_DB", str(tmp_path / "timeout.db"))

    with connect() as conn:
        timeout = conn.execute("PRAGMA busy_timeout").fetchone()[0]

    assert timeout == 30000

def test_concurrent_database_writes(tmp_path, monkeypatch):
    monkeypatch.setenv("NEXUS_DB", str(tmp_path / "concurrent.db"))

    # Ensure the database and schema exist before starting workers.
    with connect():
        pass

    barrier = Barrier(2)

    def insert_fact(name):
        with connect() as conn:
            # Make both workers attempt their writes at roughly the same time.
            barrier.wait()

            conn.execute(
                """
                INSERT INTO facts (category, name, value, status)
                VALUES (?, ?, ?, ?)
                """,
                ("test", name, "Concurrent test", "confirmed"),
            )

    with ThreadPoolExecutor(max_workers=2) as executor:
        futures = [
            executor.submit(insert_fact, "worker_one"),
            executor.submit(insert_fact, "worker_two"),
        ]

        for future in futures:
            future.result()

    with connect() as conn:
        count = conn.execute(
            "SELECT COUNT(*) FROM facts WHERE category = 'test'"
        ).fetchone()[0]

    assert count == 2

def test_old_database_migrates_without_losing_data(
    tmp_path,
    monkeypatch
):
    db_path = tmp_path / "old_database.db"
    monkeypatch.setenv("NEXUS_DB", str(db_path))

    # Simulate an older NEXUS database without the newer columns.
    with sqlite3.connect(db_path) as old_db:
        old_db.execute(
            """
            CREATE TABLE jobs (
                id INTEGER PRIMARY KEY,
                company TEXT NOT NULL,
                title TEXT NOT NULL,
                location TEXT NOT NULL DEFAULT '',
                platform TEXT NOT NULL DEFAULT '',
                url TEXT NOT NULL DEFAULT '',
                description TEXT NOT NULL DEFAULT '',
                dedupe_key TEXT NOT NULL UNIQUE,
                found_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
            """
        )

        old_db.execute(
            """
            INSERT INTO jobs (
                company,
                title,
                dedupe_key
            )
            VALUES (?, ?, ?)
            """,
            ("Acme", "Python Developer", "acme-python-developer"),
        )

    # Opening the database should automatically run migrations.
    with connect() as conn:
        job = conn.execute(
            "SELECT * FROM jobs WHERE id = 1"
        ).fetchone()

        columns = {
            row["name"]
            for row in conn.execute("PRAGMA table_info(jobs)")
        }

    # Existing data must survive.
    assert job["company"] == "Acme"
    assert job["title"] == "Python Developer"

    # New columns must be added.
    assert "source_id" in columns
    assert "published_at" in columns

    # Existing records must receive safe default values.
    assert job["source_id"] == ""
    assert job["published_at"] == ""


def test_failed_schema_initialisation_rolls_back_partial_changes(
    tmp_path,
    monkeypatch
):
    db_path = tmp_path / "failed_migration.db"
    monkeypatch.setenv("NEXUS_DB", str(db_path))

    monkeypatch.setattr(
        "app.db.SCHEMA",
        """
        CREATE TABLE partial_schema_test (
            id INTEGER PRIMARY KEY
        );

        CREATE TABLE intentionally_invalid (
        """
    )

    with pytest.raises(sqlite3.OperationalError):
        with connect():
            pass

    with sqlite3.connect(db_path) as check_db:
        result = check_db.execute(
            """
            SELECT name
            FROM sqlite_master
            WHERE type = 'table'
            AND name = 'partial_schema_test'
            """
        ).fetchone()

    assert result is None
    # Force schema initialisation to fail.
    monkeypatch.setattr(
        "app.db.SCHEMA",
        "CREATE TABLE intentionally_invalid ("
    )

    with pytest.raises(sqlite3.OperationalError):
        with connect():
            pass

    # The failed initialisation must not leave a partial migration.
    with sqlite3.connect(db_path) as check_db:
        columns = {
            row[1]
            for row in check_db.execute("PRAGMA table_info(jobs)")
        }

    assert "source_id" not in columns
    assert "published_at" not in columns