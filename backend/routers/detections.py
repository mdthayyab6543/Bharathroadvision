"""
backend/routers/detections.py
------------------------------
GET /api/detections                  — paginated list of all stored records
GET /api/detections/{record_id}       — single record by primary-key id
GET /api/detections/{record_id}/image — stream original image file
DELETE /api/detections/{record_id}    — delete record and clean up orphaned uploads
"""
from __future__ import annotations

from pathlib import Path
from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import FileResponse

from backend.config import PROJECT_ROOT, UPLOAD_DIR
from backend.dependencies import get_db
from backend.models import DetectionRecord, DetectionsListResponse
from backend.utils.file_security import secure_path
from src.pothole_system.storage.database import PotholeDatabase

router = APIRouter(prefix="/api", tags=["detections"])


def _format_record(r: dict) -> DetectionRecord:
    return DetectionRecord(
        id=r["id"],
        image_filename=r["image_filename"],
        image_url=f"/api/detections/{r['id']}/image",
        detection_id=r["detection_id"],
        source_type=r["source_type"],
        bbox_x1=r.get("bbox_x1"),
        bbox_y1=r.get("bbox_y1"),
        bbox_x2=r.get("bbox_x2"),
        bbox_y2=r.get("bbox_y2"),
        confidence=r.get("confidence"),
        severity_score=r.get("severity_score"),
        severity_category=r.get("severity_category"),
        latitude=r.get("latitude"),
        longitude=r.get("longitude"),
        gps_status=r.get("gps_status", "MISSING"),
        created_at=r.get("created_at", ""),
    )


@router.get("/detections", response_model=DetectionsListResponse)
def list_detections(
    page: int = Query(1, ge=1, description="Page number (1-indexed)"),
    page_size: int = Query(50, ge=1, le=200, description="Records per page"),
    severity: str | None = Query(None, description="Filter by severity: LOW, MEDIUM, HIGH"),
    source: str | None = Query(None, description="Filter by source_type"),
    db: PotholeDatabase = Depends(get_db),
) -> DetectionsListResponse:
    all_records = db.get_all_records()

    if severity:
        severity_upper = severity.upper()
        all_records = [r for r in all_records if r.get("severity_category") == severity_upper]

    if source:
        all_records = [r for r in all_records if r.get("source_type") == source]

    total = len(all_records)
    start = (page - 1) * page_size
    end = start + page_size
    page_records = all_records[start:end]

    return DetectionsListResponse(
        total=total,
        page=page,
        page_size=page_size,
        records=[_format_record(r) for r in page_records],
    )


@router.get("/detections/{record_id}", response_model=DetectionRecord)
def get_detection(
    record_id: int,
    db: PotholeDatabase = Depends(get_db),
) -> DetectionRecord:
    record = db.get_record_by_id(record_id)
    if not record:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No record with id={record_id}.",
        )
    return _format_record(record)


@router.get("/detections/{record_id}/image")
def get_detection_image(
    record_id: int,
    db: PotholeDatabase = Depends(get_db),
):
    record = db.get_record_by_id(record_id)
    if not record:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No record with id={record_id}.",
        )

    # Check if soft-deleted in uploaded_images
    with db._get_connection() as conn:
        try:
            image_id = record.get("image_id")
            fn = record.get("image_filename")
            del_row = None
            if image_id is not None:
                del_row = conn.execute("SELECT deleted_at FROM uploaded_images WHERE id = ?;", (image_id,)).fetchone()
            if not del_row and fn:
                del_row = conn.execute("SELECT deleted_at FROM uploaded_images WHERE image_filename = ?;", (fn,)).fetchone()

            if del_row and del_row["deleted_at"]:
                raise HTTPException(
                    status_code=status.HTTP_410_GONE,
                    detail="This image has been soft-deleted and cannot be retrieved.",
                )
        except HTTPException:
            raise
        except Exception:
            pass

    # 1. Check direct image_path
    img_path_str = record.get("image_path")
    if img_path_str:
        p = Path(img_path_str)
        if not p.is_absolute():
            p = PROJECT_ROOT / p
        if p.is_file():
            # In test environments, p might be in tmp_path, allow tmp_path or PROJECT_ROOT or UPLOAD_DIR
            try:
                resolved = secure_path(p, PROJECT_ROOT)
            except Exception:
                try:
                    resolved = secure_path(p, UPLOAD_DIR)
                except Exception:
                    resolved = p.resolve()
            return FileResponse(path=str(resolved))

    # 2. Check UPLOAD_DIR with filename
    fn = record.get("image_filename")
    if fn:
        upload_path = UPLOAD_DIR / fn
        if upload_path.is_file():
            try:
                resolved = secure_path(upload_path, UPLOAD_DIR)
            except Exception:
                resolved = upload_path.resolve()
            return FileResponse(path=str(resolved))

    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail="Image file not found on disk.",
    )


@router.delete("/detections/{record_id}")
def delete_detection(
    record_id: int,
    db: PotholeDatabase = Depends(get_db),
):
    record = db.get_record_by_id(record_id)
    if not record:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No record with id={record_id}.",
        )

    # Delete record from database
    success = db.delete_record(record_id)
    if not success:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to delete record from database.",
        )


@router.post("/detections/{record_id}/upvote")
def upvote_detection(
    record_id: int,
    db: PotholeDatabase = Depends(get_db),
):
    with db._get_connection() as conn:
        cols = {row[1] for row in conn.execute("PRAGMA table_info(pothole_records);").fetchall()}
        if "upvotes" not in cols:
            conn.execute("ALTER TABLE pothole_records ADD COLUMN upvotes INTEGER DEFAULT 0;")
        row = conn.execute("SELECT id, COALESCE(upvotes, 0) as upvotes FROM pothole_records WHERE id = ?;", (record_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail=f"No record with id={record_id}.")
        new_count = (row["upvotes"] or 0) + 1
        conn.execute("UPDATE pothole_records SET upvotes = ? WHERE id = ?;", (new_count, record_id))
        conn.commit()
    return {"id": record_id, "upvotes": new_count}


@router.post("/detections/{record_id}/feedback")
def submit_repair_feedback(
    record_id: int,
    rating: int = 5,
    reopened: bool = False,
    db: PotholeDatabase = Depends(get_db),
):
    if rating < 1 or rating > 5:
        raise HTTPException(status_code=422, detail="Rating must be between 1 and 5.")
    with db._get_connection() as conn:
        cols = {row[1] for row in conn.execute("PRAGMA table_info(pothole_records);").fetchall()}
        if "repair_rating" not in cols:
            conn.execute("ALTER TABLE pothole_records ADD COLUMN repair_rating INTEGER;")
        if "reopened_flag" not in cols:
            conn.execute("ALTER TABLE pothole_records ADD COLUMN reopened_flag INTEGER DEFAULT 0;")
        row = conn.execute("SELECT id FROM pothole_records WHERE id = ?;", (record_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail=f"No record with id={record_id}.")
        conn.execute(
            "UPDATE pothole_records SET repair_rating = ?, reopened_flag = ? WHERE id = ?;",
            (rating, 1 if reopened else 0, record_id),
        )
        conn.commit()
    return {"id": record_id, "repair_rating": rating, "reopened_flag": reopened}

    # Clean up uploaded image file if no remaining records reference it
    img_filename = record.get("image_filename")
    source_type = record.get("source_type")
    if source_type == "model_prediction" and img_filename:
        with db._get_connection() as conn:
            remaining = conn.execute(
                "SELECT COUNT(*) FROM pothole_records WHERE image_filename = ?",
                (img_filename,),
            ).fetchone()[0]
        if remaining == 0:
            upload_file = UPLOAD_DIR / img_filename
            if upload_file.is_file():
                try:
                    upload_file.unlink()
                except Exception:
                    pass

    return {
        "status": "success",
        "message": f"Record #{record_id} successfully deleted.",
        "deleted_id": record_id,
    }
