"""
backend/migrations/migrate_complaints.py
----------------------------------------
Automated, transactional, and idempotent SQLite migration for Phase 1A
Citizen Road Damage Complaints:

1. Creates `citizen_complaints` table if not exists
2. Creates indexes for efficient lookups
3. Guarantees:
   - Does not overwrite or delete existing tables
   - Idempotent: safe to run multiple times
"""
from __future__ import annotations

from typing import Any


def table_exists(conn, table: str) -> bool:
    cur = conn.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name=?;", (table,)
    )
    return cur.fetchone() is not None


def run_migration_on_connection(conn) -> dict[str, Any]:
    """Execute complaint migration steps inside a transaction."""
    stats = {"complaints_created": 0}

    with conn:
        # Step 1: Create citizen_complaints table
        if not table_exists(conn, "citizen_complaints"):
            conn.execute(
                """
                CREATE TABLE citizen_complaints (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    complaint_reference TEXT NOT NULL UNIQUE,
                    pothole_record_id INTEGER,
                    uploaded_image_id INTEGER,
                    image_path TEXT,
                    image_filename TEXT,
                    description TEXT,
                    latitude REAL,
                    longitude REAL,
                    location_accuracy REAL,
                    reporter_name TEXT,
                    reporter_phone TEXT,
                    issue_category TEXT NOT NULL DEFAULT 'POTHOLE',
                    ai_detection_summary TEXT,
                    ai_confidence REAL,
                    severity_category TEXT,
                    severity_score REAL,
                    submitted_at TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'SUBMITTED',
                    review_status TEXT,
                    reviewed_at TEXT,
                    rejection_reason TEXT,
                    admin_note TEXT,
                    deleted_at TEXT,
                    FOREIGN KEY (pothole_record_id) REFERENCES pothole_records(id) ON DELETE SET NULL,
                    FOREIGN KEY (uploaded_image_id) REFERENCES uploaded_images(id) ON DELETE SET NULL
                );
                """
            )
            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_complaints_ref ON citizen_complaints(complaint_reference);"
            )
            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_complaints_status ON citizen_complaints(status);"
            )
            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_complaints_submitted ON citizen_complaints(submitted_at);"
            )
            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_complaints_record_id ON citizen_complaints(pothole_record_id);"
            )
            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_complaints_image_id ON citizen_complaints(uploaded_image_id);"
            )
            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_complaints_deleted ON citizen_complaints(deleted_at);"
            )

    return stats


def apply_migration_to_db(db_path) -> dict[str, Any]:
    """Open database at path and apply complaint migration."""
    import sqlite3
    from pathlib import Path

    p = Path(db_path)
    if not p.is_file():
        raise FileNotFoundError(f"Database file not found: {p}")
    conn = sqlite3.connect(str(p))
    try:
        stats = run_migration_on_connection(conn)
        return stats
    finally:
        conn.close()