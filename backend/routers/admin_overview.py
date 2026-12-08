"""
backend/routers/admin_overview.py
---------------------------------
GET /api/admin/overview
Provides real-time system metrics for the Administrator Dashboard:
- Unique image counts (total, pending review, approved, rejected, soft-deleted)
- Total detection count
- Severity counts (LOW, MEDIUM, HIGH)
- Maintenance status counts (PENDING, IN_PROGRESS, COMPLETED)
- Geolocated vs missing GPS records
- Recent administrative activity logs
"""
from __future__ import annotations

from typing import Any
from fastapi import APIRouter, Depends
from pydantic import BaseModel

from backend.dependencies import admin_required, get_db
from src.pothole_system.storage.database import PotholeDatabase

router = APIRouter(prefix="/api/admin", tags=["admin-overview"])


class AdminStats(BaseModel):
    # Unique image counts
    total_images: int
    pending_review_images: int
    approved_images: int
    rejected_images: int
    deleted_images: int

    # Detection & severity counts
    total_detections: int
    severity_breakdown: dict[str, int]

    # Maintenance counts
    maintenance_breakdown: dict[str, int]

    # GPS metrics
    geolocated_valid: int
    missing_gps: int

    # Recent activity
    recent_activities: list[dict[str, Any]]


@router.get("/overview", response_model=AdminStats)
def get_admin_overview(
    db: PotholeDatabase = Depends(get_db),
    admin_user: dict[str, Any] = Depends(admin_required),
) -> AdminStats:
    with db._get_connection() as conn:
        # 1. Unique images statistics (active non-deleted vs deleted)
        try:
            total_img = conn.execute("SELECT COUNT(*) FROM uploaded_images WHERE deleted_at IS NULL").fetchone()[0]
            pending_img = conn.execute("SELECT COUNT(*) FROM uploaded_images WHERE review_status = 'PENDING_REVIEW' AND deleted_at IS NULL").fetchone()[0]
            approved_img = conn.execute("SELECT COUNT(*) FROM uploaded_images WHERE review_status = 'APPROVED' AND deleted_at IS NULL").fetchone()[0]
            rejected_img = conn.execute("SELECT COUNT(*) FROM uploaded_images WHERE review_status = 'REJECTED' AND deleted_at IS NULL").fetchone()[0]
            deleted_img = conn.execute("SELECT COUNT(*) FROM uploaded_images WHERE deleted_at IS NOT NULL").fetchone()[0]
        except Exception:
            # Fallback if uploaded_images table is not yet migrated
            total_img = conn.execute("SELECT COUNT(DISTINCT image_filename) FROM pothole_records").fetchone()[0]
            pending_img = total_img
            approved_img = 0
            rejected_img = 0
            deleted_img = 0

        # 2. Total detections
        total_detections = conn.execute("SELECT COUNT(*) FROM pothole_records").fetchone()[0]

        # 3. Severity breakdown
        sev_counts = {"LOW": 0, "MEDIUM": 0, "HIGH": 0, "NO_DETECTIONS": 0}
        rows = conn.execute(
            "SELECT COALESCE(severity_category, 'NO_DETECTIONS'), COUNT(*) FROM pothole_records GROUP BY severity_category"
        ).fetchall()
        for cat, cnt in rows:
            if cat in sev_counts:
                sev_counts[cat] = cnt
            else:
                sev_counts[cat] = cnt

        # 4. Maintenance breakdown
        maint_counts = {"PENDING": 0, "IN_PROGRESS": 0, "COMPLETED": 0}
        try:
            m_rows = conn.execute(
                "SELECT COALESCE(maintenance_status, 'PENDING'), COUNT(*) FROM pothole_records GROUP BY maintenance_status"
            ).fetchall()
            for status_val, cnt in m_rows:
                maint_counts[status_val] = cnt
        except Exception:
            maint_counts["PENDING"] = total_detections

        # 5. GPS summary
        valid_gps = conn.execute("SELECT COUNT(*) FROM pothole_records WHERE gps_status = 'VALID' AND latitude IS NOT NULL").fetchone()[0]
        missing_gps = total_detections - valid_gps

        # 6. Recent activity logs
        recent_logs = []
        try:
            log_rows = conn.execute(
                """
                SELECT id, admin_action, entity_type, entity_id, performed_at, details
                FROM admin_activity_logs
                ORDER BY id DESC
                LIMIT 10;
                """
            ).fetchall()
            for r in log_rows:
                recent_logs.append(dict(r))
        except Exception:
            pass

    return AdminStats(
        total_images=total_img,
        pending_review_images=pending_img,
        approved_images=approved_img,
        rejected_images=rejected_img,
        deleted_images=deleted_img,
        total_detections=total_detections,
        severity_breakdown=sev_counts,
        maintenance_breakdown=maint_counts,
        geolocated_valid=valid_gps,
        missing_gps=missing_gps,
        recent_activities=recent_logs,
    )
