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
    DB_PATH = Path(__file__).resolve().parents[2] / "data" / "pothole_geospatial.db"

# Directories
BACKUP_DIR = DB_PATH.parent.parent / "backups"
BACKUP_DIR.mkdir(parents=True, exist_ok=True)

# ---------------------------------------------------------------------------
# Helper utilities (same as previous script)
# ---------------------------------------------------------------------------

def backup_db(original: Path) -> Path:
    timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_path = BACKUP_DIR / f"{original.name}.bak_{timestamp}"
    shutil.copy2(original, backup_path)
    return backup_path

def copy_to_temp(src: Path) -> Path:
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

# ---------------------------------------------------------------------------
# Existing migration steps (admin columns + activity log) – extracted for reuse
# ---------------------------------------------------------------------------

def apply_admin_schema(conn: sqlite3.Connection) -> None:
    target_table = "pothole_records"
    admin_columns: List[Tuple[str, str, str]] = [
        ("review_status", "TEXT", "'PENDING_REVIEW'"),
        ("reviewed_at", "TEXT", "NULL"),
        ("rejection_reason", "TEXT", "NULL"),
        ("deleted_at", "TEXT", "NULL"),
        ("maintenance_status", "TEXT", "'PENDING'"),
        ("maintenance_note", "TEXT", "NULL"),
        ("maintenance_updated_at", "TEXT", "NULL"),
    ]
    for col, typ, default in admin_columns:
        if not column_exists(conn, target_table, col):
            conn.execute(
                f"ALTER TABLE {target_table} ADD COLUMN {col} {typ} DEFAULT {default};"
            )
    if not table_exists(conn, "admin_activity_logs"):
        conn.execute(
            """
            CREATE TABLE admin_activity_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                admin_action TEXT NOT NULL,
                performed_at TEXT NOT NULL,
                details TEXT
            );
            """
        )
    conn.commit()

# ---------------------------------------------------------------------------
# New design migration – uploaded_images table & FK
# ---------------------------------------------------------------------------

def apply_uploaded_images_schema(conn: sqlite3.Connection) -> None:
    # 1. Create uploaded_images table if not exists
    if not table_exists(conn, "uploaded_images"):
        conn.execute(
            """
            CREATE TABLE uploaded_images (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                image_filename TEXT NOT NULL,
                image_path TEXT NOT NULL,
                review_status TEXT NOT NULL DEFAULT 'PENDING_REVIEW',
                reviewed_at TEXT,
                rejection_reason TEXT,
                deleted_at TEXT,
                uploaded_at TEXT NOT NULL
            );
            """
        )
    # 2. Add image_id foreign key column to pothole_records if missing
    if not column_exists(conn, "pothole_records", "image_id"):
        conn.execute(
            "ALTER TABLE pothole_records ADD COLUMN image_id INTEGER;"
        )
    conn.commit()

    # 3. Populate uploaded_images with distinct images from pothole_records
    cur = conn.cursor()
    cur.execute(
        """
        SELECT DISTINCT image_filename, image_path, created_at
        FROM pothole_records;
        """
    )
    distinct_images = cur.fetchall()
    for filename, path, created_at in distinct_images:
        # Insert only if not already present
        cur.execute(
            "SELECT id FROM uploaded_images WHERE image_filename=? AND image_path=?;",
            (filename, path),
        )
        if cur.fetchone() is None:
            cur.execute(
                "INSERT INTO uploaded_images (image_filename, image_path, uploaded_at) VALUES (?,?,?);",
                (filename, path, created_at),
            )
    conn.commit()

    # 4. Link pothole_records to uploaded_images via image_id
    cur.execute("SELECT id, image_filename, image_path FROM pothole_records;")
    rows = cur.fetchall()
    for rec_id, fname, fpath in rows:
        cur.execute(
            "SELECT id FROM uploaded_images WHERE image_filename=? AND image_path=?;",
            (fname, fpath),
        )
        result = cur.fetchone()
        if result:
            image_id = result[0]
            cur.execute(
                "UPDATE pothole_records SET image_id=? WHERE id=?;",
                (image_id, rec_id),
            )
    conn.commit()
    conn.execute("PRAGMA foreign_keys = ON;")

def apply_full_migration(temp_db: Path) -> None:
    conn = sqlite3.connect(temp_db)
    try:
        apply_admin_schema(conn)
        apply_uploaded_images_schema(conn)
    finally:
        conn.close()

# ---------------------------------------------------------------------------
# Verification helpers
# ---------------------------------------------------------------------------

def verify_migration(temp_db: Path) -> Tuple[bool, List[str]]:
    messages: List[str] = []
    conn = sqlite3.connect(temp_db)
    try:
        if table_exists(conn, "uploaded_images"):
            messages.append("uploaded_images table exists")
        else:
            messages.append("uploaded_images table missing")
        if column_exists(conn, "pothole_records", "image_id"):
            messages.append("image_id column exists in pothole_records")
        else:
            messages.append("image_id column missing in pothole_records")
        cur = conn.execute("SELECT COUNT(*) FROM pothole_records WHERE image_id IS NULL AND image_filename IS NOT NULL;")
        count_null = cur.fetchone()[0]
        if count_null == 0:
            messages.append("All records linked to uploaded_images")
        else:
            messages.append(f"{count_null} records NOT linked to uploaded_images")
    finally:
        conn.close()
    success = all("missing" not in m.lower() for m in messages)
    return success, messages

# ---------------------------------------------------------------------------
# Main dry‑run routine
# ---------------------------------------------------------------------------

def run_dry_migration() -> Path:
    if not DB_PATH.is_file():
        raise FileNotFoundError(f"Database not found at {DB_PATH}")
    backup_path = backup_db(DB_PATH)
    print(f"Backup created at {backup_path}")
    temp_path = copy_to_temp(backup_path)
    print(f"Temp copy for migration: {temp_path}")
    apply_full_migration(temp_path)
    ok, msgs = verify_migration(temp_path)
    for m in msgs:
        print(m)
    if not ok:
        raise RuntimeError("Migration verification failed")
    print("Dry‑run migration (v2) completed successfully.")
    return temp_path

if __name__ == "__main__":
    run_dry_migration()
