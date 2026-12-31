import os
import sqlite3
import tempfile

from datetime import datetime
from pathlib import Path
from contextlib import closing

from .db import BASE_DIR, DEFAULT_DB_PATH


def create_backup() -> Path:
    """Create and verify a timestamped SQLite database backup."""

    db_path = Path(
        os.getenv("NEXUS_DB", str(DEFAULT_DB_PATH))
    ).expanduser()

    if not db_path.exists():
        raise FileNotFoundError(f"Database not found: {db_path}")

    backup_dir = BASE_DIR / "backups"
    backup_dir.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_path = backup_dir / f"nexus_backup_{timestamp}.db"

    try:
        with closing(sqlite3.connect(str(db_path))) as source:
            with closing(sqlite3.connect(str(backup_path))) as destination:
                source.backup(destination)

                result = destination.execute(
                    "PRAGMA integrity_check"
                ).fetchone()[0]

                if result != "ok":
                    raise RuntimeError(
                        f"Backup integrity check failed: {result}"
                    )

        return backup_path

    except Exception:
        if backup_path.exists():
            backup_path.unlink()
        raise


def restore_backup(backup_path: Path) -> Path:
    """Safely restore a verified backup using a temporary database."""

    backup_path = Path(backup_path).expanduser().resolve()

    db_path = Path(
        os.getenv("NEXUS_DB", str(DEFAULT_DB_PATH))
    ).expanduser().resolve()

    if not backup_path.exists():
        raise FileNotFoundError(f"Backup not found: {backup_path}")

    if backup_path == db_path:
        raise ValueError(
            "Backup and database paths must be different."
        )

    db_path.parent.mkdir(parents=True, exist_ok=True)

    temporary_path = None

    try:
        # Verify the original backup before restoring it.
        with closing(sqlite3.connect(str(backup_path))) as source:

            result = source.execute(
                "PRAGMA integrity_check"
            ).fetchone()[0]

            if result != "ok":
                raise RuntimeError(
                    f"Backup integrity check failed: {result}"
                )

            # Create a temporary database in the same directory.
            # This keeps the final replacement on the same filesystem.
            with tempfile.NamedTemporaryFile(
                suffix=".db",
                prefix="nexus_restore_",
                dir=db_path.parent,
                delete=False,
            ) as temporary_file:
                temporary_path = Path(temporary_file.name)

            # Restore into the temporary database.
            with closing(
                sqlite3.connect(str(temporary_path))
            ) as destination:

                source.backup(destination)

                result = destination.execute(
                    "PRAGMA integrity_check"
                ).fetchone()[0]

                if result != "ok":
                    raise RuntimeError(
                        f"Temporary database integrity check failed: {result}"
                    )

        # Replace the live database only after verification succeeds.
        # Stop the NEXUS server before calling this function.
        os.replace(temporary_path, db_path)

        return db_path

    except Exception:
        # Remove an incomplete temporary database.
        if temporary_path is not None:
            if temporary_path.exists():
                temporary_path.unlink()

            journal_path = Path(str(temporary_path) + "-journal")

            if journal_path.exists():
                journal_path.unlink()

        raise