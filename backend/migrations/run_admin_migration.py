import os
import shutil
import sqlite3
import datetime
from pathlib import Path
from typing import List, Tuple

# Load DB_PATH from backend config. Fallback to default location if import fails.
try:
    from ..config import DB_PATH  # type: ignore
except Exception:
    # When running tests without package context.
    DB_PATH = Path(__file__).resolve().parents[2] / "data" / "pothole_geospatial.db"

# Directory for backups (outside the data folder to keep backups separate).
BACKUP_DIR = DB_PATH.parent.parent / "backups"
BACKUP_DIR.mkdir(parents=True, exist_ok=True)

# ---------------------------------------------------------------------------
# Helper utilities
# ---------------------------------------------------------------------------

def backup_db(original: Path) -> Path:
    """Create a timestamped backup of *original* inside ``BACKUP_DIR``.
    Returns the backup file path.
    """
    timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_path = BACKUP_DIR / f"{original.name}.bak_{timestamp}"
    shutil.copy2(original, backup_path)
    return backup_path


def copy_to_temp(src: Path) -> Path:
    """Create a temporary copy of *src* in the system temp directory and return its path.
    The caller is responsible for deleting the file when done.
    """
    temp_dir = Path(os.getenv("TEMP", ".")) / "antigravity_migration_tmp"
    temp_dir.mkdir(parents=True, exist_ok=True)
    temp_path = temp_dir / f"{src.name}.tmp_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}"
    shutil.copy2(src, temp_path)
    return temp_path


def column_exists(conn: sqlite3.Connection, table: str, column: str) -> bool:
    cur = conn.execute(f"PRAGMA table_info({table});")
    return any(row[1] == column for row in cur.fetchall())


def table_exists(conn: sqlite3.Connection, table: str) -> bool:
    cur = conn.execute("SELECT name FROM sqlite_master WHERE type='table' AND name=?;", (table,))
    return cur.fetchone() is not None


def apply_migration(temp_db: Path) -> None:
    """Apply the admin‑related schema changes to *temp_db*.
    This function is idempotent – it only adds columns/tables that are missing.
    """
    conn = sqlite3.connect(temp_db)
    try:
        # --- Add columns to pothole_records ---------------------------------------------------
        target_table = "pothole_records"
        new_columns: List[Tuple[str, str, str]] = [
            ("review_status", "TEXT", "'PENDING_REVIEW'"),
            ("reviewed_at", "TEXT", "NULL"),
            ("rejection_reason", "TEXT", "NULL"),
            ("deleted_at", "TEXT", "NULL"),
            ("maintenance_status", "TEXT", "'PENDING'"),
            ("maintenance_note", "TEXT", "NULL"),
            ("maintenance_updated_at", "TEXT", "NULL"),
        ]
        for col_name, col_type, default in new_columns:
            if not column_exists(conn, target_table, col_name):
                conn.execute(
                    f"ALTER TABLE {target_table} ADD COLUMN {col_name} {col_type} DEFAULT {default};"
                )
                print(f"Added column {col_name} to {target_table}")
        # --- Create admin_activity_logs ------------------------------------------------------
        logs_table = "admin_activity_logs"
        if not table_exists(conn, logs_table):
            conn.execute(
                f"""
                CREATE TABLE {logs_table} (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    admin_action TEXT NOT NULL,
                    performed_at TEXT NOT NULL,
                    details TEXT
                );
                """
            )
            print(f"Created table {logs_table}")
        conn.commit()
    finally:
        conn.close()


def verify_migration(temp_db: Path) -> Tuple[bool, List[str]]:
    """Return (success, messages) describing whether the expected schema is present.
    """
    messages: List[str] = []
    conn = sqlite3.connect(temp_db)
    try:
        expected_columns = {
            "pothole_records": [
                "review_status",
                "reviewed_at",
                "rejection_reason",
                "deleted_at",
                "maintenance_status",
                "maintenance_note",
                "maintenance_updated_at",
            ]
        }
        for table, cols in expected_columns.items():
            for col in cols:
                if column_exists(conn, table, col):
                    messages.append(f"Column {col} exists in {table}")
                else:
                    messages.append(f"Missing column {col} in {table}")
        if table_exists(conn, "admin_activity_logs"):
            messages.append("Table admin_activity_logs exists")
        else:
            messages.append("Missing table admin_activity_logs")
    finally:
        conn.close()
    success = all("Missing" not in m for m in messages)
    return success, messages


def run_dry_migration() -> Path:
    """Perform a full dry‑run migration:
    1. Backup the live DB.
    2. Copy the backup to a temporary location.
    3. Apply migration on the temp copy.
    4. Verify the schema.
    Returns the path to the migrated temporary DB.
    """
    if not DB_PATH.is_file():
        raise FileNotFoundError(f"Database not found at {DB_PATH}")
    backup_path = backup_db(DB_PATH)
    print(f"Backup created at {backup_path}")
    temp_path = copy_to_temp(backup_path)
    print(f"Temp copy for migration: {temp_path}")
    apply_migration(temp_path)
    ok, msgs = verify_migration(temp_path)
    for m in msgs:
        print(m)
    if not ok:
        raise RuntimeError("Migration verification failed")
    print("Dry‑run migration completed successfully.")
    return temp_path

if __name__ == "__main__":
    run_dry_migration()
