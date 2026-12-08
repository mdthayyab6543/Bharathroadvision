"""
backend/routers/admin_maintenance.py
-----------------------------------
Protected endpoints for Road Maintenance Status Tracking:
- GET   /api/admin/maintenance               — Paginated pothole records with maintenance status
- PATCH /api/admin/maintenance/{record_id}   — Update maintenance status, notes, and timestamp
"""
from __future__ import annotations

import datetime
import io
import uuid
from pathlib import Path
from typing import Any, Literal

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from fastapi.responses import FileResponse
from PIL import Image, UnidentifiedImageError
from pydantic import BaseModel, Field

from backend.config import ALLOWED_EXTENSIONS, MAX_UPLOAD_SIZE_BYTES, UPLOAD_DIR
from backend.dependencies import admin_required, get_db
from src.pothole_system.storage.database import PotholeDatabase

router = APIRouter(prefix="/api/admin/maintenance", tags=["admin-maintenance"])

MaintenanceStatusType = Literal["PENDING", "IN_PROGRESS", "COMPLETED"]


class MaintenanceUpdatePayload(BaseModel):
    maintenance_status: MaintenanceStatusType = Field(..., description="Target status: PENDING, IN_PROGRESS, COMPLETED")
    maintenance_note: str | None = Field(None, max_length=1000, description="Optional engineering maintenance notes")
    assigned_crew: str | None = Field(None, max_length=120, description="Assigned municipal repair crew or contractor")
    ward_name: str | None = Field(None, max_length=120, description="Municipal ward or highway corridor")


class MaintenanceItem(BaseModel):
    id: int
    image_id: int | None
    image_filename: str
    detection_id: int
    severity_category: str | None
    severity_score: float | None
    confidence: float | None
    latitude: float | None
    longitude: float | None
    gps_status: str
    maintenance_status: str
    maintenance_note: str | None
    assigned_crew: str | None = None
    ward_name: str | None = None
    repair_photo_filename: str | None = None
    maintenance_updated_at: str | None
    created_at: str


def _ensure_maintenance_columns(conn) -> None:
    cols = {row[1] for row in conn.execute("PRAGMA table_info(pothole_records);").fetchall()}
    if "assigned_crew" not in cols:
        conn.execute("ALTER TABLE pothole_records ADD COLUMN assigned_crew TEXT;")
    if "ward_name" not in cols:
        conn.execute("ALTER TABLE pothole_records ADD COLUMN ward_name TEXT;")
    if "repair_photo_filename" not in cols:
        conn.execute("ALTER TABLE pothole_records ADD COLUMN repair_photo_filename TEXT;")


class MaintenanceListResponse(BaseModel):
    total: int
    page: int
    page_size: int
    records: list[MaintenanceItem]


@router.get("", response_model=MaintenanceListResponse)
def list_maintenance_records(
    page: int = Query(1, ge=1),
    page_size: int = Query(25, ge=1, le=100),
    maintenance_status: str | None = Query(None, description="Filter: PENDING, IN_PROGRESS, COMPLETED, ALL"),
    severity: str | None = Query(None, description="Filter by severity: LOW, MEDIUM, HIGH"),
    has_gps: bool | None = Query(None, description="Filter records with valid GPS"),
    db: PotholeDatabase = Depends(get_db),
    admin_user: dict[str, Any] = Depends(admin_required),
) -> MaintenanceListResponse:
    with db._get_connection() as conn:
        _ensure_maintenance_columns(conn)
        conditions = []
        params = []

        if maintenance_status and maintenance_status.upper() != "ALL":
            conditions.append("COALESCE(p.maintenance_status, 'PENDING') = ?")
            params.append(maintenance_status.upper())

        if severity and severity.upper() != "ALL":
            conditions.append("p.severity_category = ?")
            params.append(severity.upper())

        if has_gps is True:
            conditions.append("p.gps_status = 'VALID' AND p.latitude IS NOT NULL")
        elif has_gps is False:
            conditions.append("(p.gps_status != 'VALID' OR p.latitude IS NULL)")

        where_clause = f"WHERE {' AND '.join(conditions)}" if conditions else ""

        total_sql = f"SELECT COUNT(*) FROM pothole_records p {where_clause};"
        total = conn.execute(total_sql, params).fetchone()[0]

        offset = (page - 1) * page_size
        query_sql = f"""
            SELECT
                p.id,
                p.image_id,
                p.image_filename,
                p.detection_id,
                p.severity_category,
                p.severity_score,
                p.confidence,
                p.latitude,
                p.longitude,
                p.gps_status,
                COALESCE(p.maintenance_status, 'PENDING') as maintenance_status,
                p.maintenance_note,
                p.assigned_crew,
                p.ward_name,
                p.repair_photo_filename,
                p.maintenance_updated_at,
                p.created_at
            FROM pothole_records p
            {where_clause}
            ORDER BY
                CASE COALESCE(p.maintenance_status, 'PENDING')
                    WHEN 'PENDING' THEN 1
                    WHEN 'IN_PROGRESS' THEN 2
                    WHEN 'COMPLETED' THEN 3
                    ELSE 4
                END ASC,
                p.severity_score DESC,
                p.id DESC
            LIMIT ? OFFSET ?;
        """
        rows = conn.execute(query_sql, params + [page_size, offset]).fetchall()

        items = []
        for r in rows:
            items.append(
                MaintenanceItem(
                    id=r["id"],
                    image_id=r["image_id"],
                    image_filename=r["image_filename"],
                    detection_id=r["detection_id"],
                    severity_category=r["severity_category"],
                    severity_score=r["severity_score"],
                    confidence=r["confidence"],
                    latitude=r["latitude"],
                    longitude=r["longitude"],
                    gps_status=r["gps_status"] or "MISSING",
                    maintenance_status=r["maintenance_status"],
                    maintenance_note=r["maintenance_note"],
                    assigned_crew=r["assigned_crew"],
                    ward_name=r["ward_name"],
                    repair_photo_filename=r["repair_photo_filename"],
                    maintenance_updated_at=r["maintenance_updated_at"],
                    created_at=r["created_at"] or "",
                )
            )

    return MaintenanceListResponse(
        total=total,
        page=page,
        page_size=page_size,
        records=items,
    )


@router.patch("/{record_id}")
def update_maintenance_status(
    record_id: int,
    payload: MaintenanceUpdatePayload,
    db: PotholeDatabase = Depends(get_db),
    admin_user: dict[str, Any] = Depends(admin_required),
) -> dict[str, Any]:
    new_status = payload.maintenance_status.upper()
    now = datetime.datetime.now(datetime.timezone.utc).isoformat()

    with db._get_connection() as conn:
        _ensure_maintenance_columns(conn)
        existing = conn.execute(
            "SELECT id, maintenance_status, image_filename FROM pothole_records WHERE id = ?;",
            (record_id,),
        ).fetchone()

        if not existing:
            raise HTTPException(status_code=404, detail=f"Pothole record #{record_id} not found.")

        old_status = existing["maintenance_status"] or "PENDING"

        conn.execute(
            """
            UPDATE pothole_records
            SET maintenance_status = ?, maintenance_note = ?, assigned_crew = ?, ward_name = ?, maintenance_updated_at = ?
            WHERE id = ?;
            """,
            (new_status, payload.maintenance_note, payload.assigned_crew, payload.ward_name, now, record_id),
        )

        # Log action in audit trail
        try:
            conn.execute(
                """
                INSERT INTO admin_activity_logs (admin_action, entity_type, entity_id, performed_at, details)
                VALUES (?, 'pothole_records', ?, ?, ?);
                """,
                (
                    "UPDATE_MAINTENANCE",
                    record_id,
                    now,
                    f"Updated record #{record_id} status from {old_status} to {new_status}. Note: {payload.maintenance_note or 'None'}",
                ),
            )
        except Exception:
            pass

        conn.commit()

    return {
        "status": "success",
        "record_id": record_id,
        "maintenance_status": new_status,
        "maintenance_note": payload.maintenance_note,
        "maintenance_updated_at": now,
    }


@router.post("/{record_id}/repair-photo")
async def upload_repair_photo(
    record_id: int,
    file: UploadFile = File(...),
    db: PotholeDatabase = Depends(get_db),
    admin_user: dict[str, Any] = Depends(admin_required),
) -> dict[str, Any]:
    suffix = Path(file.filename or "").suffix.lower()
    if suffix not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Unsupported file type '{suffix}'. Allowed: {sorted(ALLOWED_EXTENSIONS)}",
        )

    raw_bytes = await file.read()
    if len(raw_bytes) > MAX_UPLOAD_SIZE_BYTES:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"File exceeds maximum allowed size of {MAX_UPLOAD_SIZE_BYTES // (1024*1024)} MB.",
        )
    if len(raw_bytes) == 0:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Uploaded file is empty.",
        )

    try:
        pil_img = Image.open(io.BytesIO(raw_bytes))
        pil_img.verify()
    except (UnidentifiedImageError, Exception) as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"The uploaded file could not be read as an image: {exc}",
        )

    save_filename = f"repair_{uuid.uuid4()}{suffix}"
    save_path = UPLOAD_DIR / save_filename
    save_path.write_bytes(raw_bytes)
    now = datetime.datetime.now(datetime.timezone.utc).isoformat()

    with db._get_connection() as conn:
        _ensure_maintenance_columns(conn)
        existing = conn.execute(
            "SELECT id FROM pothole_records WHERE id = ?;",
            (record_id,),
        ).fetchone()
        if not existing:
            raise HTTPException(status_code=404, detail=f"Pothole record #{record_id} not found.")

        conn.execute(
            "UPDATE pothole_records SET repair_photo_filename = ?, maintenance_updated_at = ? WHERE id = ?;",
            (save_filename, now, record_id),
        )
        try:
            conn.execute(
                """
                INSERT INTO admin_activity_logs (admin_action, entity_type, entity_id, performed_at, details)
                VALUES (?, 'pothole_records', ?, ?, ?);
                """,
                ("UPLOAD_REPAIR_PHOTO", record_id, now, f"Uploaded post-repair photo {save_filename} for record #{record_id}"),
            )
        except Exception:
            pass
        conn.commit()

    return {
        "status": "success",
        "record_id": record_id,
        "repair_photo_filename": save_filename,
    }


@router.get("/{record_id}/repair-photo")
def get_repair_photo(
    record_id: int,
    db: PotholeDatabase = Depends(get_db),
) -> FileResponse:
    with db._get_connection() as conn:
        _ensure_maintenance_columns(conn)
        row = conn.execute(
            "SELECT repair_photo_filename FROM pothole_records WHERE id = ?;",
            (record_id,),
        ).fetchone()
        if not row or not row["repair_photo_filename"]:
            raise HTTPException(status_code=404, detail="Repair photo not found.")
        photo_path = UPLOAD_DIR / row["repair_photo_filename"]
        if not photo_path.is_file():
            raise HTTPException(status_code=404, detail="Repair photo file missing on disk.")
        return FileResponse(str(photo_path))


@router.get("/digest")
def get_maintenance_digest(
    period: Literal["daily", "weekly"] = Query("daily"),
    db: PotholeDatabase = Depends(get_db),
    admin_user: dict[str, Any] = Depends(admin_required),
) -> dict[str, Any]:
    now = datetime.datetime.now(datetime.timezone.utc)
    delta = datetime.timedelta(days=1 if period == "daily" else 7)
    cutoff = (now - delta).isoformat()
    sla_cutoff = (now - datetime.timedelta(hours=48)).isoformat()

    with db._get_connection() as conn:
        _ensure_maintenance_columns(conn)
        new_detections = conn.execute(
            "SELECT COUNT(*) FROM pothole_records WHERE created_at >= ?;",
            (cutoff,),
        ).fetchone()[0]
        resolved_tickets = conn.execute(
            "SELECT COUNT(*) FROM pothole_records WHERE COALESCE(maintenance_status, 'PENDING') = 'COMPLETED' AND maintenance_updated_at >= ?;",
            (cutoff,),
        ).fetchone()[0]
        pending_high = conn.execute(
            "SELECT COUNT(*) FROM pothole_records WHERE severity_category = 'HIGH' AND COALESCE(maintenance_status, 'PENDING') = 'PENDING';",
        ).fetchone()[0]
        overdue_high = conn.execute(
            "SELECT COUNT(*) FROM pothole_records WHERE severity_category = 'HIGH' AND COALESCE(maintenance_status, 'PENDING') = 'PENDING' AND created_at <= ?;",
            (sla_cutoff,),
        ).fetchone()[0]

    return {
        "period": period,
        "generated_at": now.isoformat(),
        "new_detections": new_detections,
        "resolved_tickets": resolved_tickets,
        "pending_high": pending_high,
        "overdue_high_sla": overdue_high,
    }


@router.get("/scorecard")
def get_contractor_scorecard(
    db: PotholeDatabase = Depends(get_db),
    admin_user: dict[str, Any] = Depends(admin_required),
) -> dict[str, Any]:
    with db._get_connection() as conn:
        _ensure_maintenance_columns(conn)
        rows = conn.execute(
            """
            SELECT
                COALESCE(NULLIF(TRIM(assigned_crew), ''), 'Unassigned') AS crew,
                COUNT(*) AS total,
                SUM(CASE WHEN COALESCE(maintenance_status, 'PENDING') = 'COMPLETED' THEN 1 ELSE 0 END) AS completed
            FROM pothole_records
            GROUP BY COALESCE(NULLIF(TRIM(assigned_crew), ''), 'Unassigned')
            ORDER BY completed DESC, total DESC
            LIMIT 10;
            """
        ).fetchall()

    crews = []
    for r in rows:
        total = r["total"] or 0
        completed = r["completed"] or 0
        pct = round((completed / total) * 100, 1) if total > 0 else 0.0
        crews.append({
            "crew": r["crew"],
            "total": total,
            "completed": completed,
            "sla_compliance_pct": pct,
        })
    return {"crews": crews}


class WebhookAlertPayload(BaseModel):
    webhook_url: str = Field(..., min_length=10, max_length=500)
    message: str = Field(..., min_length=1, max_length=2000)


@router.post("/webhook-alert")
def send_webhook_alert(
    payload: WebhookAlertPayload,
    admin_user: dict[str, Any] = Depends(admin_required),
) -> dict[str, Any]:
    import json
    import urllib.request

    data = json.dumps({"content": payload.message, "text": payload.message}).encode("utf-8")
    req = urllib.request.Request(
        payload.webhook_url,
        data=data,
        headers={"Content-Type": "application/json", "User-Agent": "BharatRoadVision/1.0"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=8) as resp:
            return {"status": "sent", "http_status": resp.status}
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Webhook delivery failed: {exc}")


class BulkAssignPayload(BaseModel):
    record_ids: list[int] = Field(..., min_length=1)
    assigned_crew: str = Field(..., min_length=1, max_length=120)
    ward_name: str | None = Field(None, max_length=120)


@router.post("/bulk-assign")
def bulk_assign_maintenance(
    payload: BulkAssignPayload,
    db: PotholeDatabase = Depends(get_db),
    admin_user: dict[str, Any] = Depends(admin_required),
) -> dict[str, Any]:
    now = datetime.datetime.now(datetime.timezone.utc).isoformat()
    with db._get_connection() as conn:
        _ensure_maintenance_columns(conn)
        placeholders = ",".join("?" for _ in payload.record_ids)
        if payload.ward_name:
            conn.execute(
                f"UPDATE pothole_records SET assigned_crew = ?, ward_name = ?, maintenance_status = 'IN_PROGRESS', maintenance_updated_at = ? WHERE id IN ({placeholders});",
                [payload.assigned_crew, payload.ward_name, now, *payload.record_ids],
            )
        else:
            conn.execute(
                f"UPDATE pothole_records SET assigned_crew = ?, maintenance_status = 'IN_PROGRESS', maintenance_updated_at = ? WHERE id IN ({placeholders});",
                [payload.assigned_crew, now, *payload.record_ids],
            )
        conn.commit()
    return {"status": "success", "updated_count": len(payload.record_ids)}
