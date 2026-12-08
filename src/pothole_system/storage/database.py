from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
import sqlite3
from typing import Any, Sequence


@dataclass
class PotholeRecord:
    image_filename: str
    detection_id: int
    source_type: str  # 'model_prediction', 'ground_truth_annotation', 'manual_entry'
    image_path: str | None = None
    bbox_x1: float | None = None
    bbox_y1: float | None = None
    bbox_x2: float | None = None
    bbox_y2: float | None = None
    confidence: float | None = None
    severity_score: float | None = None
    severity_category: str | None = None  # 'LOW', 'MEDIUM', 'HIGH'
    latitude: float | None = None
    longitude: float | None = None
    altitude: float | None = None
    gps_source: str = 'none'  # 'exif', 'manual_verified', 'none'
    gps_status: str = 'MISSING'  # 'VALID', 'MISSING', 'INVALID'
    captured_at: str | None = None
    created_at: str | None = None
    id: int | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


class PotholeDatabase:
    '''Thread-safe SQLite storage for geolocated pothole detection & severity records.'''

    def __init__(self, db_path: Path | str) -> None:
        self.db_path = Path(db_path).resolve()
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.init_db()

    def _get_connection(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.db_path))
        conn.row_factory = sqlite3.Row
        return conn

    def init_db(self) -> None:
        with self._get_connection() as conn:
            conn.execute('''
                CREATE TABLE IF NOT EXISTS pothole_records (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    image_filename TEXT NOT NULL,
                    image_path TEXT,
                    detection_id INTEGER NOT NULL DEFAULT 0,
                    source_type TEXT NOT NULL DEFAULT 'model_prediction',
                    bbox_x1 REAL,
                    bbox_y1 REAL,
                    bbox_x2 REAL,
                    bbox_y2 REAL,
                    confidence REAL,
                    severity_score REAL,
                    severity_category TEXT,
                    latitude REAL,
                    longitude REAL,
                    altitude REAL,
                    gps_source TEXT NOT NULL DEFAULT 'none',
                    gps_status TEXT NOT NULL DEFAULT 'MISSING',
                    captured_at TEXT,
                    created_at TEXT NOT NULL,
                    UNIQUE(image_filename, detection_id, source_type)
                )
            ''')
            conn.execute('''
                CREATE INDEX IF NOT EXISTS idx_pothole_geo
                ON pothole_records (latitude, longitude)
                WHERE latitude IS NOT NULL
            ''')
            conn.execute('''
                CREATE INDEX IF NOT EXISTS idx_pothole_severity
                ON pothole_records (severity_category)
            ''')
            conn.execute('''
                CREATE INDEX IF NOT EXISTS idx_pothole_image
                ON pothole_records (image_filename)
            ''')
            conn.commit()

    def insert_record(self, record: PotholeRecord | dict[str, Any]) -> int:
        if isinstance(record, dict):
            data = record.copy()
        else:
            data = record.to_dict()

        if not data.get('created_at'):
            data['created_at'] = datetime.now(timezone.utc).isoformat()

        sql = '''
            INSERT INTO pothole_records (
                image_filename, image_path, detection_id, source_type,
                bbox_x1, bbox_y1, bbox_x2, bbox_y2,
                confidence, severity_score, severity_category,
                latitude, longitude, altitude,
                gps_source, gps_status, captured_at, created_at
            ) VALUES (
                :image_filename, :image_path, :detection_id, :source_type,
                :bbox_x1, :bbox_y1, :bbox_x2, :bbox_y2,
                :confidence, :severity_score, :severity_category,
                :latitude, :longitude, :altitude,
                :gps_source, :gps_status, :captured_at, :created_at
            )
            ON CONFLICT(image_filename, detection_id, source_type) DO UPDATE SET
                image_path = excluded.image_path,
                bbox_x1 = excluded.bbox_x1,
                bbox_y1 = excluded.bbox_y1,
                bbox_x2 = excluded.bbox_x2,
                bbox_y2 = excluded.bbox_y2,
                confidence = excluded.confidence,
                severity_score = excluded.severity_score,
                severity_category = excluded.severity_category,
                latitude = excluded.latitude,
                longitude = excluded.longitude,
                altitude = excluded.altitude,
                gps_source = excluded.gps_source,
                gps_status = excluded.gps_status,
                captured_at = excluded.captured_at
        '''
        with self._get_connection() as conn:
            cursor = conn.execute(sql, data)
            conn.commit()
            return cursor.lastrowid

    def insert_batch(self, records: Sequence[PotholeRecord | dict[str, Any]]) -> int:
        count = 0
        with self._get_connection() as conn:
            for rec in records:
                if isinstance(rec, dict):
                    data = rec.copy()
                else:
                    data = rec.to_dict()
                if not data.get('created_at'):
                    data['created_at'] = datetime.now(timezone.utc).isoformat()

                sql = '''
                    INSERT INTO pothole_records (
                        image_filename, image_path, detection_id, source_type,
                        bbox_x1, bbox_y1, bbox_x2, bbox_y2,
                        confidence, severity_score, severity_category,
                        latitude, longitude, altitude,
                        gps_source, gps_status, captured_at, created_at
                    ) VALUES (
                        :image_filename, :image_path, :detection_id, :source_type,
                        :bbox_x1, :bbox_y1, :bbox_x2, :bbox_y2,
                        :confidence, :severity_score, :severity_category,
                        :latitude, :longitude, :altitude,
                        :gps_source, :gps_status, :captured_at, :created_at
                    )
                    ON CONFLICT(image_filename, detection_id, source_type) DO UPDATE SET
                        image_path = excluded.image_path,
                        bbox_x1 = excluded.bbox_x1,
                        bbox_y1 = excluded.bbox_y1,
                        bbox_x2 = excluded.bbox_x2,
                        bbox_y2 = excluded.bbox_y2,
                        confidence = excluded.confidence,
                        severity_score = excluded.severity_score,
                        severity_category = excluded.severity_category,
                        latitude = excluded.latitude,
                        longitude = excluded.longitude,
                        altitude = excluded.altitude,
                        gps_source = excluded.gps_source,
                        gps_status = excluded.gps_status,
                        captured_at = excluded.captured_at
                '''
                try:
                    conn.execute(sql, data)
                except sqlite3.OperationalError as exc:
                    if "ON CONFLICT" in str(exc):
                        plain_sql = sql.split("ON CONFLICT")[0]
                        conn.execute(plain_sql, data)
                    else:
                        raise
                count += 1
            conn.commit()
        return count

    def get_all_records(self) -> list[dict[str, Any]]:
        with self._get_connection() as conn:
            rows = conn.execute('SELECT * FROM pothole_records ORDER BY id ASC').fetchall()
            return [dict(r) for r in rows]

    def get_geolocated_records(self) -> list[dict[str, Any]]:
        with self._get_connection() as conn:
            rows = conn.execute(
                "SELECT * FROM pothole_records WHERE gps_status = 'VALID' AND latitude IS NOT NULL AND longitude IS NOT NULL ORDER BY id ASC"
            ).fetchall()
            return [dict(r) for r in rows]

    def get_missing_gps_records(self) -> list[dict[str, Any]]:
        with self._get_connection() as conn:
            rows = conn.execute(
                "SELECT * FROM pothole_records WHERE gps_status != 'VALID' OR latitude IS NULL OR longitude IS NULL ORDER BY id ASC"
            ).fetchall()
            return [dict(r) for r in rows]

    def get_record_by_id(self, record_id: int) -> dict[str, Any] | None:
        with self._get_connection() as conn:
            row = conn.execute('SELECT * FROM pothole_records WHERE id = ?', (record_id,)).fetchone()
            return dict(row) if row else None

    def delete_record(self, record_id: int) -> bool:
        with self._get_connection() as conn:
            cursor = conn.execute('DELETE FROM pothole_records WHERE id = ?', (record_id,))
            conn.commit()
            return cursor.rowcount > 0

    def count_summary(self) -> dict[str, int]:
        with self._get_connection() as conn:
            total = conn.execute('SELECT COUNT(*) FROM pothole_records').fetchone()[0]
            valid = conn.execute("SELECT COUNT(*) FROM pothole_records WHERE gps_status = 'VALID'").fetchone()[0]
            missing = conn.execute("SELECT COUNT(*) FROM pothole_records WHERE gps_status = 'MISSING'").fetchone()[0]
            invalid = conn.execute("SELECT COUNT(*) FROM pothole_records WHERE gps_status = 'INVALID'").fetchone()[0]
            return {
                'total': total,
                'geolocated_valid': valid,
                'missing_gps': missing,
                'invalid_gps': invalid,
            }
