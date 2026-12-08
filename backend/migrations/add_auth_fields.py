# backend/migrations/add_auth_fields.py
"""Run this script to ensure the `is_confirmed` and `rework_done` columns exist.
It can be executed safely multiple times – it checks the schema first.
"""

from pathlib import Path
import sqlite3

# Load DB path from config
import sys
from pathlib import Path

# Ensure the project root is on sys.path so that `backend.config` can be imported
_PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

from backend.config import DB_PATH

conn = sqlite3.connect(str(DB_PATH))
conn.row_factory = sqlite3.Row

# Check existing columns
existing = {row["name"] for row in conn.execute('PRAGMA table_info(pothole_records)')}

for col, definition in [
    ("is_confirmed", "INTEGER DEFAULT 0"),
    ("rework_done", "INTEGER DEFAULT 0"),
]:
    if col not in existing:
        conn.execute(f"ALTER TABLE pothole_records ADD COLUMN {col} {definition}")
        print(f"Added column {col}")
    else:
        print(f"Column {col} already exists")

conn.commit()
conn.close()


conn = sqlite3.connect(str(DB_PATH))
conn.row_factory = sqlite3.Row

# Check existing columns
existing = {row["name"] for row in conn.execute('PRAGMA table_info(pothole_records)')}

for col, definition in [
    ("is_confirmed", "INTEGER DEFAULT 0"),
    ("rework_done", "INTEGER DEFAULT 0"),
]:
    if col not in existing:
        conn.execute(f"ALTER TABLE pothole_records ADD COLUMN {col} {definition}")
        print(f"Added column {col}")
    else:
        print(f"Column {col} already exists")

conn.commit()
conn.close()
