"""
backend/migrations/migrate_admin_phase9.py
-----------------------------------------
Automated, transactional, and idempotent SQLite migration for Phase 9:
1. Creates `uploaded_images` table if not exists
2. Populates `uploaded_images` with unique image records from `pothole_records`
3. Adds foreign key `image_id` from `pothole_records` to `uploaded_images(id)`
4. Adds maintenance tracking columns to `pothole_records`:
   - maintenance_status ('PENDING', 'IN_PROGRESS', 'COMPLETED')
   - maintenance_note
   - maintenance_updated_at
5. Creates `admin_activity_logs` table for audit logging
6. Guarantees:
   - Does not overwrite or delete existing pothole records, detections, bboxes, or GPS data.
   - Enforces foreign key constraints with PRAGMA foreign_keys = ON.
   - Idempotent: safe to run multiple times without failure or duplicated state.
"""
from __future__ import annotations

import datetime
import os
import shutil
import sqlite3
from pathlib import Path
from typing import Any


def column_exists(conn: sqlite3.Connection, table: str, column: str) -> bool:
    cur = conn.execute(f"PRAGMA table_info({table});")
    return any(row[1] == column for row in cur.fetchall())


def table_exists(conn: sqlite3.Connection, table: str) -> bool:
    cur = conn.execute("SELECT name FROM sqlite_master WHERE type='table' AND name=?;", (table,))
    return cur.fetchone() is not None


def run_migration_on_connection(conn: sqlite3.Connection) -> dict[str, Any]:
    """Execute migration steps inside a transaction on an active SQLite connection."""
    conn.execute("PRAGMA foreign_keys = ON;")
    stats = {"images_created": 0, "records_updated": 0, "logs_created": 0}

    with conn:
        # Step 1: Create uploaded_images table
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
            conn.execute("CREATE INDEX IF NOT EXISTS idx_uploaded_images_status ON uploaded_images(review_status);")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_uploaded_images_deleted ON uploaded_images(deleted_at);")

        # Step 2: Create admin_activity_logs table
        if not table_exists(conn, "admin_activity_logs"):
            conn.execute(
                """
                CREATE TABLE admin_activity_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    admin_action TEXT NOT NULL,
                    entity_type TEXT NOT NULL,
                    entity_id INTEGER,
                    performed_at TEXT NOT NULL,
                    details TEXT
                );
                """
            )
            conn.execute("CREATE INDEX IF NOT EXISTS idx_admin_logs_action ON admin_activity_logs(admin_action);")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_admin_logs_time ON admin_activity_logs(performed_at);")

        # Step 3: Populate uploaded_images from existing pothole_records
        cur = conn.cursor()
        cur.execute(
            """
            SELECT DISTINCT image_filename, COALESCE(image_path, ''), MIN(created_at)
            FROM pothole_records
            WHERE image_filename IS NOT NULL AND image_filename != ''
            GROUP BY image_filename, COALESCE(image_path, '');
            """
        )
        existing_groups = cur.fetchall()

        for filename, path, created_at in existing_groups:
            # Check if already present
            cur.execute(
                "SELECT id FROM uploaded_images WHERE image_filename = ? AND image_path = ?;",
                (filename, path),
            )
            row = cur.fetchone()
            if not row:
                cur.execute(
                    """
                    INSERT INTO uploaded_images (image_filename, image_path, review_status, uploaded_at)
                    VALUES (?, ?, 'PENDING_REVIEW', ?);
                    """,
                    (filename, path, created_at or datetime.datetime.now(datetime.timezone.utc).isoformat()),
                )
                stats["images_created"] += 1

        # Step 4: Add maintenance columns to pothole_records if missing
        if not column_exists(conn, "pothole_records", "maintenance_status"):
            conn.execute("ALTER TABLE pothole_records ADD COLUMN maintenance_status TEXT NOT NULL DEFAULT 'PENDING';")
        if not column_exists(conn, "pothole_records", "maintenance_note"):
            conn.execute("ALTER TABLE pothole_records ADD COLUMN maintenance_note TEXT;")
        if not column_exists(conn, "pothole_records", "maintenance_updated_at"):
            conn.execute("ALTER TABLE pothole_records ADD COLUMN maintenance_updated_at TEXT;")

        # Step 5: Check if pothole_records has image_id and proper FK
        fks = conn.execute("PRAGMA foreign_key_list(pothole_records);").fetchall()
        has_fk = any(row[2] == "uploaded_images" for row in fks)

        if not has_fk:
            # We rebuild table safely to establish proper FOREIGN KEY and remove duplicate review fields if any
            cur = conn.execute("PRAGMA table_info(pothole_records);")
            cols_info = cur.fetchall()
            keep_cols = []
            col_defs = []
            for cid, name, typ, notnull, dflt, pk in cols_info:
                # Strip out any legacy review columns if present from older experiments
                if name in {"review_status", "reviewed_at", "rejection_reason", "deleted_at"}:
                    continue
                keep_cols.append(name)
                col_def = f"{name} {typ}"
                if pk:
                    col_def += " PRIMARY KEY AUTOINCREMENT" if typ.upper() == "INTEGER" else " PRIMARY KEY"
                elif notnull:
                    col_def += " NOT NULL"
                if dflt is not None:
                    col_def += f" DEFAULT {dflt}"
                col_defs.append(col_def)

            if "image_id" not in keep_cols:
                keep_cols.append("image_id")
                col_defs.append("image_id INTEGER")

            fk_clause = "FOREIGN KEY(image_id) REFERENCES uploaded_images(id) ON DELETE SET NULL"
            create_sql = f"CREATE TABLE pothole_records_v9 ({', '.join(col_defs)}, {fk_clause});"

            conn.execute(create_sql)

            # Copy existing data
            cols_str = ", ".join(keep_cols)
            # Find matching cols in source
            src_col_set = {r[1] for r in cols_info}
            select_cols = [c if c in src_col_set else "NULL" for c in keep_cols]
            select_str = ", ".join(select_cols)

            conn.execute(f"INSERT INTO pothole_records_v9 ({cols_str}) SELECT {select_str} FROM pothole_records;")
            conn.execute("DROP TABLE pothole_records;")
            conn.execute("ALTER TABLE pothole_records_v9 RENAME TO pothole_records;")

            # Recreate indices
            conn.execute("CREATE INDEX IF NOT EXISTS idx_pothole_geo ON pothole_records (latitude, longitude) WHERE latitude IS NOT NULL;")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_pothole_severity ON pothole_records (severity_category);")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_pothole_image ON pothole_records (image_filename);")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_pothole_image_id ON pothole_records (image_id);")

        # Step 6: Link pothole_records.image_id to uploaded_images.id
        cur.execute(
            """
            UPDATE pothole_records
            SET image_id = (
                SELECT u.id FROM uploaded_images u
                WHERE u.image_filename = pothole_records.image_filename
                  AND (u.image_path = pothole_records.image_path OR pothole_records.image_path IS NULL OR pothole_records.image_path = '')
                LIMIT 1
            )
            WHERE image_id IS NULL;
            """
        )
        stats["records_updated"] = cur.rowcount

    return stats


def apply_migration_to_db(db_path: Path | str) -> dict[str, Any]:
    """Open database at path and apply Phase 9 migration."""
    p = Path(db_path)
    if not p.is_file():
        raise FileNotFoundError(f"Database file not found: {p}")
    conn = sqlite3.connect(str(p))
    try:
        stats = run_migration_on_connection(conn)
        return stats
    finally:
        conn.close()
