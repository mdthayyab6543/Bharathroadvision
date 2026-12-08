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
# Admin schema (review fields moved out of pothole_records)
# ---------------------------------------------------------------------------

def apply_admin_schema(conn: sqlite3.Connection) -> None:
    # Add maintenance columns to pothole_records (if missing)
    target_table = "pothole_records"
    maintenance_cols: List[Tuple[str, str, str]] = [
        ("maintenance_status", "TEXT", "'PENDING'"),
        ("maintenance_note", "TEXT", "NULL"),
        ("maintenance_updated_at", "TEXT", "NULL"),
    ]
    for col, typ, default in maintenance_cols:
        if not column_exists(conn, target_table, col):
            conn.execute(
                f"ALTER TABLE {target_table} ADD COLUMN {col} {typ} DEFAULT {default};"
            )
    # Create admin_activity_logs table if missing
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
# Uploaded images table and FK migration (idempotent, rebuild with FK)
# ---------------------------------------------------------------------------

def ensure_uploaded_images_table(conn: sqlite3.Connection) -> None:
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
        conn.commit()

def populate_uploaded_images(conn: sqlite3.Connection) -> None:
    # Insert distinct images from existing pothole_records (including created_at as uploaded_at)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT DISTINCT image_filename, image_path, created_at
        FROM pothole_records;
        """
    )
    distinct = cur.fetchall()
    for filename, path, created_at in distinct:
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

def add_image_id_column(conn: sqlite3.Connection) -> None:
    if not column_exists(conn, "pothole_records", "image_id"):
        conn.execute("ALTER TABLE pothole_records ADD COLUMN image_id INTEGER;")
        conn.commit()

def rebuild_pothole_records_with_fk(conn: sqlite3.Connection) -> None:
    """Rebuild pothole_records to include a proper foreign‑key constraint.
    This is done only if the FK is not yet present.
    """
    # Check existing FK list
    cur = conn.execute("PRAGMA foreign_key_list(pothole_records);")
    fks = cur.fetchall()
    has_fk = any(row[2] == "uploaded_images" for row in fks)
    if has_fk:
        return  # Already has FK

    # Get current columns (including the new image_id but excluding review columns that we want to drop)
    cur = conn.execute("PRAGMA table_info(pothole_records);")
    cols_info = cur.fetchall()
    # Build column definitions for the new table (exclude review_status, reviewed_at, rejection_reason, deleted_at)
    keep_cols = []
    col_defs = []
    for cid, name, typ, notnull, dflt, pk in cols_info:
        if name in {"review_status", "reviewed_at", "rejection_reason", "deleted_at"}:
            continue  # drop these from the new table
        keep_cols.append(name)
        col_def = f"{name} {typ}"
        if pk:
            col_def += " PRIMARY KEY"
        if notnull:
            col_def += " NOT NULL"
        if dflt is not None:
            col_def += f" DEFAULT {dflt}"
        col_defs.append(col_def)
    # Ensure image_id column exists (will be added if missing)
    if "image_id" not in keep_cols:
        keep_cols.append("image_id")
        col_defs.append("image_id INTEGER")
    # Add foreign key clause
    fk_clause = "FOREIGN KEY(image_id) REFERENCES uploaded_images(id) ON DELETE SET NULL"
    # Create new table
    conn.execute(f"CREATE TABLE pothole_records_new ({', '.join(col_defs)}, {fk_clause});")
    # Copy data
    cols_csv = ", ".join(keep_cols)
    placeholders = ", ".join(["?" for _ in keep_cols])
    src_rows = conn.execute(f"SELECT {cols_csv} FROM pothole_records;").fetchall()
    conn.executemany(f"INSERT INTO pothole_records_new ({cols_csv}) VALUES ({placeholders});", src_rows)
    conn.commit()
    # Drop old table and rename new
    conn.execute("DROP TABLE pothole_records;")
    conn.execute("ALTER TABLE pothole_records_new RENAME TO pothole_records;")
    conn.commit()

def apply_uploaded_images_migration(conn: sqlite3.Connection) -> None:
    ensure_uploaded_images_table(conn)
    add_image_id_column(conn)
    populate_uploaded_images(conn)
    # Now link records to uploaded_images
    cur = conn.cursor()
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
    # Rebuild table with proper FK constraint
    rebuild_pothole_records_with_fk(conn)
    # Enable foreign key enforcement for this connection
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.commit()

def apply_full_migration(temp_db: Path) -> None:
    conn = sqlite3.connect(temp_db)
    try:
        conn.execute("PRAGMA foreign_keys = ON;")
        apply_admin_schema(conn)
        apply_uploaded_images_migration(conn)
    finally:
        conn.close()

# ---------------------------------------------------------------------------
# Verification helpers
# ---------------------------------------------------------------------------

def verify_migration(temp_db: Path) -> Tuple[bool, List[str]]:
    messages: List[str] = []
    conn = sqlite3.connect(temp_db)
    try:
        # uploaded_images table
        if table_exists(conn, "uploaded_images"):
            messages.append("uploaded_images table exists")
        else:
            messages.append("uploaded_images table missing")
        # image_id column
        if column_exists(conn, "pothole_records", "image_id"):
            messages.append("image_id column exists")
        else:
            messages.append("image_id column missing")
        # FK list
        fks = conn.execute("PRAGMA foreign_key_list(pothole_records);").fetchall()
        if any(row[2] == "uploaded_images" for row in fks):
            messages.append("FK to uploaded_images present")
        else:
            messages.append("FK to uploaded_images missing")
        # No review columns in pothole_records
        review_cols = {"review_status", "reviewed_at", "rejection_reason", "deleted_at"}
        cur = conn.execute("PRAGMA table_info(pothole_records);")
        cols = {row[1] for row in cur.fetchall()}
        if review_cols.isdisjoint(cols):
            messages.append("Review columns correctly removed from pothole_records")
        else:
            messages.append(f"Unexpected review columns still in pothole_records: {review_cols & cols}")
        # All records linked
        cur = conn.execute("SELECT COUNT(*) FROM pothole_records WHERE image_id IS NULL AND image_filename IS NOT NULL;")
        count_null = cur.fetchone()[0]
        if count_null == 0:
            messages.append("All detection rows linked to uploaded_images")
        else:
            messages.append(f"{count_null} rows still lack image_id")
    finally:
        conn.close()
    success = all("missing" not in m.lower() and "unexpected" not in m.lower() for m in messages)
    return success, messages

# ---------------------------------------------------------------------------
# Main dry‑run routine
# ---------------------------------------------------------------------------

def run_dry_migration() -> Path:
    if not DB_PATH.is_file():
        raise FileNotFoundError(f"Database not found at {DB_PATH}")
    backup_path = backup_db(DB_PATH)
    print(f"Backup created at {backup_path} (timestamp from system time)")
    temp_path = copy_to_temp(backup_path)
    print(f"Temp copy for migration: {temp_path}")
    apply_full_migration(temp_path)
    ok, msgs = verify_migration(temp_path)
    for m in msgs:
        print(m)
    if not ok:
        raise RuntimeError("Migration verification failed")
    print("Dry‑run migration (v3) completed successfully.")
    return temp_path

if __name__ == "__main__":
    run_dry_migration()
