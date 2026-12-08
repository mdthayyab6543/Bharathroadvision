"""
backend/routers/admin_images.py
-------------------------------
Protected endpoints for Administrator Image Management:
- GET    /api/admin/images                 — Paginated image listing with status/search filtering
- GET    /api/admin/images/{image_id}      — Detailed view with all linked detections and metadata
- GET    /api/admin/images/{image_id}/file — Authenticated streaming of full-size image file
- POST   /api/admin/images/{image_id}/approve — Approve image
- POST   /api/admin/images/{image_id}/reject  — Reject image with required reason
- DELETE /api/admin/images/{image_id}         — Soft-delete image
"""
from __future__ import annotations

import datetime
from pathlib import Path
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from backend.config import PROJECT_ROOT, UPLOAD_DIR
from backend.dependencies import admin_required, get_db
from backend.utils.file_security import secure_path
from src.pothole_system.storage.database import PotholeDatabase

router = APIRouter(prefix="/api/admin/images", tags=["admin-images"])


class RejectPayload(BaseModel):
    rejection_reason: str = Field(..., min_length=2, max_length=500, description="Reason for rejecting image")


class ImageListItem(BaseModel):
    id: int
    image_filename: str
    review_status: str
    reviewed_at: str | None
    rejection_reason: str | None
    uploaded_at: str
    detection_count: int
    severities: list[str]
    has_gps: bool


class ImageListResponse(BaseModel):
    total: int
    page: int
    page_size: int
    images: list[ImageListItem]


def _log_admin_action(conn, action: str, entity_id: int, details: str):
    try:
        conn.execute(
            """
            INSERT INTO admin_activity_logs (admin_action, entity_type, entity_id, performed_at, details)
            VALUES (?, 'uploaded_images', ?, ?, ?);
            """,
            (action, entity_id, datetime.datetime.now(datetime.timezone.utc).isoformat(), details),
        )
    except Exception:
        pass


@router.get("", response_model=ImageListResponse)
def list_admin_images(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    review_status: str | None = Query(None, description="Filter: PENDING_REVIEW, APPROVED, REJECTED, ALL"),
    search: str | None = Query(None, description="Filename search term"),
    include_deleted: bool = Query(False, description="Whether to include soft-deleted images"),
    db: PotholeDatabase = Depends(get_db),
    admin_user: dict[str, Any] = Depends(admin_required),
) -> ImageListResponse:
    with db._get_connection() as conn:
        conditions = []
        params = []

        if not include_deleted:
            conditions.append("u.deleted_at IS NULL")

        if review_status and review_status.upper() != "ALL":
            conditions.append("u.review_status = ?")
            params.append(review_status.upper())

        if search:
            conditions.append("u.image_filename LIKE ?")
            params.append(f"%{search.strip()}%")

        where_clause = f"WHERE {' AND '.join(conditions)}" if conditions else ""

        # Count total
        count_sql = f"SELECT COUNT(*) FROM uploaded_images u {where_clause};"
        total = conn.execute(count_sql, params).fetchone()[0]

        # Fetch page with detection aggregations
        offset = (page - 1) * page_size
        data_sql = f"""
            SELECT
                u.id,
                u.image_filename,
                u.review_status,
                u.reviewed_at,
                u.rejection_reason,
                u.uploaded_at,
                COUNT(p.id) as detection_count,
                GROUP_CONCAT(DISTINCT p.severity_category) as sev_categories,
                MAX(CASE WHEN p.gps_status = 'VALID' THEN 1 ELSE 0 END) as has_gps
            FROM uploaded_images u
            LEFT JOIN pothole_records p ON p.image_id = u.id OR (p.image_id IS NULL AND p.image_filename = u.image_filename)
            {where_clause}
            GROUP BY u.id
            ORDER BY u.id DESC
            LIMIT ? OFFSET ?;
        """
        rows = conn.execute(data_sql, params + [page_size, offset]).fetchall()

        items = []
        for r in rows:
            sevs = [s for s in (r["sev_categories"] or "").split(",") if s]
            items.append(
                ImageListItem(
                    id=r["id"],
                    image_filename=r["image_filename"],
                    review_status=r["review_status"],
                    reviewed_at=r["reviewed_at"],
                    rejection_reason=r["rejection_reason"],
                    uploaded_at=r["uploaded_at"] or "",
                    detection_count=r["detection_count"] or 0,
                    severities=sevs,
                    has_gps=bool(r["has_gps"]),
                )
            )

    return ImageListResponse(
        total=total,
        page=page,
        page_size=page_size,
        images=items,
    )


@router.get("/{image_id}")
def get_image_details(
    image_id: int,
    db: PotholeDatabase = Depends(get_db),
    admin_user: dict[str, Any] = Depends(admin_required),
) -> dict[str, Any]:
    with db._get_connection() as conn:
        img_row = conn.execute("SELECT * FROM uploaded_images WHERE id = ?;", (image_id,)).fetchone()
        if not img_row:
            raise HTTPException(status_code=404, detail=f"Image #{image_id} not found.")

        # Fetch all linked pothole detections
        det_rows = conn.execute(
            """
            SELECT * FROM pothole_records
            WHERE image_id = ? OR (image_id IS NULL AND image_filename = ?)
            ORDER BY detection_id ASC, id ASC;
            """,
            (image_id, img_row["image_filename"]),
        ).fetchall()

        detections = [dict(d) for d in det_rows]

    return {
        "image": dict(img_row),
        "detections": detections,
        "detection_count": len(detections),
        "file_url": f"/api/admin/images/{image_id}/file",
    }


@router.get("/{image_id}/file")
def stream_image_file(
    image_id: int,
    db: PotholeDatabase = Depends(get_db),
    admin_user: dict[str, Any] = Depends(admin_required),
):
    with db._get_connection() as conn:
        img_row = conn.execute("SELECT * FROM uploaded_images WHERE id = ?;", (image_id,)).fetchone()
        if not img_row:
            raise HTTPException(status_code=404, detail="Image record not found.")

        # Reject soft-deleted images from protected file endpoint
        if img_row["deleted_at"]:
            raise HTTPException(
                status_code=status.HTTP_410_GONE,
                detail="This image has been soft-deleted and cannot be retrieved.",
            )

        filename = img_row["image_filename"]
        stored_path = img_row["image_path"]

    # Secure path resolution
    candidate_path = None
    if stored_path:
        p = Path(stored_path)
        if p.is_file():
            candidate_path = p
        elif (PROJECT_ROOT / p).is_file():
            candidate_path = PROJECT_ROOT / p

    if not candidate_path or not candidate_path.is_file():
        # Check UPLOAD_DIR
        candidate_path = UPLOAD_DIR / filename

    if not candidate_path.is_file():
        raise HTTPException(status_code=404, detail="Image file not found on disk.")

    # Apply strict security containment
    # Ensure it resides either inside UPLOAD_DIR or PROJECT_ROOT / data
    try:
        resolved_file = secure_path(candidate_path, PROJECT_ROOT)
    except HTTPException:
        resolved_file = secure_path(candidate_path, UPLOAD_DIR)

    return FileResponse(
        path=str(resolved_file),
        media_type="image/jpeg",
        filename=filename,
    )


@router.post("/{image_id}/approve")
def approve_image(
    image_id: int,
    db: PotholeDatabase = Depends(get_db),
    admin_user: dict[str, Any] = Depends(admin_required),
) -> dict[str, Any]:
    now = datetime.datetime.now(datetime.timezone.utc).isoformat()
    with db._get_connection() as conn:
        img = conn.execute("SELECT id, review_status, deleted_at FROM uploaded_images WHERE id = ?;", (image_id,)).fetchone()
        if not img:
            raise HTTPException(status_code=404, detail=f"Image #{image_id} not found.")
        if img["deleted_at"]:
            raise HTTPException(status_code=400, detail="Cannot approve a deleted image.")

        conn.execute(
            """
            UPDATE uploaded_images
            SET review_status = 'APPROVED', reviewed_at = ?, rejection_reason = NULL
            WHERE id = ?;
            """,
            (now, image_id),
        )
        _log_admin_action(conn, "APPROVE_IMAGE", image_id, f"Approved image #{image_id} (previously {img['review_status']})")
        conn.commit()

    return {"status": "success", "image_id": image_id, "review_status": "APPROVED", "reviewed_at": now}


@router.post("/{image_id}/reject")
def reject_image(
    image_id: int,
    payload: RejectPayload,
    db: PotholeDatabase = Depends(get_db),
    admin_user: dict[str, Any] = Depends(admin_required),
) -> dict[str, Any]:
    reason = payload.rejection_reason.strip()
    if not reason:
        raise HTTPException(status_code=400, detail="Rejection reason is mandatory.")

    now = datetime.datetime.now(datetime.timezone.utc).isoformat()
    with db._get_connection() as conn:
        img = conn.execute("SELECT id, review_status, deleted_at FROM uploaded_images WHERE id = ?;", (image_id,)).fetchone()
        if not img:
            raise HTTPException(status_code=404, detail=f"Image #{image_id} not found.")
        if img["deleted_at"]:
            raise HTTPException(status_code=400, detail="Cannot reject a deleted image.")

        conn.execute(
            """
            UPDATE uploaded_images
            SET review_status = 'REJECTED', reviewed_at = ?, rejection_reason = ?
            WHERE id = ?;
            """,
            (now, reason, image_id),
        )
        _log_admin_action(conn, "REJECT_IMAGE", image_id, f"Rejected image #{image_id}: {reason}")
        conn.commit()

    return {
        "status": "success",
        "image_id": image_id,
        "review_status": "REJECTED",
        "rejection_reason": reason,
        "reviewed_at": now,
    }


@router.delete("/{image_id}")
def delete_image_soft(
    image_id: int,
    db: PotholeDatabase = Depends(get_db),
    admin_user: dict[str, Any] = Depends(admin_required),
) -> dict[str, Any]:
    now = datetime.datetime.now(datetime.timezone.utc).isoformat()
    with db._get_connection() as conn:
        img = conn.execute("SELECT id, image_filename, deleted_at FROM uploaded_images WHERE id = ?;", (image_id,)).fetchone()
        if not img:
            raise HTTPException(status_code=404, detail=f"Image #{image_id} not found.")
        if img["deleted_at"]:
            return {"status": "success", "message": f"Image #{image_id} is already deleted."}

        conn.execute(
            "UPDATE uploaded_images SET deleted_at = ? WHERE id = ?;",
            (now, image_id),
        )
        conn.execute(
            "DELETE FROM pothole_records WHERE image_id = ? OR image_filename = ?;",
            (image_id, img["image_filename"]),
        )
        _log_admin_action(conn, "SOFT_DELETE_IMAGE", image_id, f"Deleted image #{image_id} ({img['image_filename']}) and all linked records")
        conn.commit()

    return {"status": "success", "image_id": image_id, "deleted_at": now, "message": "Image marked as soft-deleted."}
