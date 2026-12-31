import os
import sqlite3
from pathlib import Path
from contextlib import contextmanager

BASE_DIR = Path(__file__).resolve().parent.parent
DEFAULT_DB_PATH = BASE_DIR / "nexus.db"

SCHEMA = """
CREATE TABLE IF NOT EXISTS facts (
  id INTEGER PRIMARY KEY,
  category TEXT NOT NULL,
  name TEXT NOT NULL,
  value TEXT NOT NULL,
  status TEXT NOT NULL CHECK (status IN ('confirmed','claimed','unverified')),
  updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
  UNIQUE (category, name)
);

CREATE TABLE IF NOT EXISTS jobs (
  id INTEGER PRIMARY KEY,
  company TEXT NOT NULL,
  title TEXT NOT NULL,
  location TEXT NOT NULL DEFAULT '',
  platform TEXT NOT NULL DEFAULT '',
  url TEXT NOT NULL DEFAULT '',
  description TEXT NOT NULL DEFAULT '',
  dedupe_key TEXT NOT NULL UNIQUE,
  found_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
  source_id TEXT NOT NULL DEFAULT '',
  published_at TEXT NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS applications (
  id INTEGER PRIMARY KEY,
  job_id INTEGER NOT NULL UNIQUE REFERENCES jobs(id),
  status TEXT NOT NULL DEFAULT 'draft',
  cv_file TEXT NOT NULL DEFAULT '',
  submitted_at TEXT
);

CREATE INDEX IF NOT EXISTS idx_applications_status
ON applications(status);

CREATE INDEX IF NOT EXISTS idx_applications_submitted_at
ON applications(submitted_at);

CREATE TABLE IF NOT EXISTS events (
  id INTEGER PRIMARY KEY,
  application_id INTEGER NOT NULL REFERENCES applications(id),
  status TEXT NOT NULL,
  note TEXT NOT NULL DEFAULT '',
  at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_events_application_id
ON events(application_id);

CREATE INDEX IF NOT EXISTS idx_events_status
ON events(status);

CREATE TABLE IF NOT EXISTS screening_results (
  job_id INTEGER PRIMARY KEY REFERENCES jobs(id) ON DELETE CASCADE,
  eligibility TEXT NOT NULL DEFAULT 'needs_review'
    CHECK (eligibility IN ('eligible','ineligible','needs_review')),
  experience_level TEXT NOT NULL DEFAULT 'unknown'
    CHECK (experience_level IN (
      'internship','graduate','junior','mid_level','senior','unknown'
    )),
  reasons TEXT NOT NULL DEFAULT '[]',
  screened_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_screening_eligibility
ON screening_results(eligibility);


"""
@contextmanager
def connect():
    """One short-lived connection per request; commits only on success."""

    db_path = Path(
        os.getenv("NEXUS_DB", str(DEFAULT_DB_PATH))
    ).expanduser()

    db_path.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(str(db_path), timeout=30)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")

    try:
        # Make schema creation and migrations one atomic operation.
        conn.execute("BEGIN")

        try:
            # Execute statements individually inside the transaction.
            for statement in SCHEMA.split(";"):
                if statement.strip():
                    conn.execute(statement)

            # Safely upgrade older databases.
            columns = {
                row["name"]
                for row in conn.execute("PRAGMA table_info(jobs)")
            }

            if "source_id" not in columns:
                conn.execute(
                    """
                    ALTER TABLE jobs
                    ADD COLUMN source_id TEXT NOT NULL DEFAULT ''
                    """
                )

            if "published_at" not in columns:
                conn.execute(
                    """
                    ALTER TABLE jobs
                    ADD COLUMN published_at TEXT NOT NULL DEFAULT ''
                    """
                )

            conn.commit()

        except Exception:
            conn.rollback()
            raise

        # Normal application operations.
        with conn:
            yield conn

    finally:
        conn.close()
