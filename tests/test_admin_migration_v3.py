import pathlib
import shutil
import sqlite3
import datetime
from backend.migrations.run_admin_migration_v3 import apply_full_migration, verify_migration, backup_db, copy_to_temp

def get_temp_db_path():
    # Use the original DB path from config
    from backend.config import DB_PATH
    backup_path = backup_db(DB_PATH)
    temp_path = copy_to_temp(backup_path)
    return temp_path

def test_migration_v3_schema():
    temp_db = get_temp_db_path()
    # Apply full migration (admin + uploaded_images + FK)
    apply_full_migration(temp_db)
    ok, msgs = verify_migration(temp_db)
    assert ok, f"Migration verification failed: {msgs}"
    # Additional checks: ensure review columns are not present in pothole_records
    conn = sqlite3.connect(temp_db)
    try:
        cur = conn.execute("PRAGMA table_info(pothole_records);")
        cols = {row[1] for row in cur.fetchall()}
        for col in {"review_status", "reviewed_at", "rejection_reason", "deleted_at"}:
            assert col not in cols, f"Unexpected column {col} in pothole_records"
        # Ensure foreign key exists
        fks = conn.execute("PRAGMA foreign_key_list(pothole_records);").fetchall()
        assert any(row[2] == "uploaded_images" for row in fks), "FK to uploaded_images missing"
        # Ensure that each detection row links to an uploaded_images entry
        cur = conn.execute("SELECT COUNT(*) FROM pothole_records WHERE image_id IS NULL AND image_filename IS NOT NULL;")
        count_null = cur.fetchone()[0]
        assert count_null == 0, f"{count_null} detection rows lack image_id"
    finally:
        conn.close()
