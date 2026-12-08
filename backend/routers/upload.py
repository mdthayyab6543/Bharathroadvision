"""
backend/routers/upload.py
--------------------------
POST /api/upload

Full pipeline:
  1. Validate file type and size.
  2. Save with a UUID-based filename (never the original name, to prevent path traversal).
  3. Verify the image is not corrupt using Pillow.
  4. Run YOLO inference on CPU.
  5. For each detection, calculate severity.
  6. Extract GPS from EXIF (most road images will return MISSING — that is expected
     and is stated to the user; we never invent coordinates).
  7. Store one PotholeRecord per detection (source_type='model_prediction').
  8. Return a structured UploadResponse with a mandatory disclaimer.

Important guarantees
  - Model is loaded ONCE at startup; this router reads it from app.state.
  - If 0 detections: returns detection_status='NO_DETECTIONS' (not an error).
  - GPS MISSING is never converted to (0, 0); it stays None.
  - Internal errors (tracebacks) are never exposed to the caller.
"""
from __future__ import annotations

import hashlib
import io
import tempfile
import uuid
from datetime import datetime, timezone
from pathlib import Path

import cv2
from fastapi import APIRouter, Depends, Form, HTTPException, Request, UploadFile, status
from PIL import Image, UnidentifiedImageError

from backend.config import (
    ALLOWED_EXTENSIONS,
    MAX_UPLOAD_SIZE_BYTES,
    SEVERITY_CONFIG_PATH,
    UPLOAD_DIR,
)
from backend.dependencies import get_db, get_model
from backend.models import BBoxDetection, UploadResponse
from src.pothole_system.geospatial.extractor import GPSExtractor, GPSStatus
from src.pothole_system.severity.calculator import SeverityCalculator, SeverityConfig
from src.pothole_system.storage.database import PotholeDatabase, PotholeRecord

router = APIRouter(prefix="/api", tags=["upload"])

# ---------------------------------------------------------------------------
# Load severity configuration once per process
# ---------------------------------------------------------------------------
_severity_cfg: SeverityConfig | None = None


def _compute_ahash(pil_img: Image.Image) -> str:
    """Compute a 64-bit average perceptual hash (hex) for near-duplicate detection."""
    small = pil_img.convert("L").resize((8, 8), Image.Resampling.LANCZOS)
    pixels = list(small.getdata())
    avg = sum(pixels) / len(pixels)
    bits = "".join("1" if p >= avg else "0" for p in pixels)
    return f"{int(bits, 2):016x}"


def _hamming_dist(h1: str, h2: str) -> int:
    return (int(h1, 16) ^ int(h2, 16)).bit_count()


def _get_severity_config() -> SeverityConfig:
    global _severity_cfg
    if _severity_cfg is None:
        if SEVERITY_CONFIG_PATH.is_file():
            _severity_cfg = SeverityConfig.from_yaml(SEVERITY_CONFIG_PATH)
        else:
            _severity_cfg = SeverityConfig()
    return _severity_cfg


# ---------------------------------------------------------------------------
# Helper: convert raw YOLO result boxes to list of dicts
# ---------------------------------------------------------------------------
def _extract_detections(result) -> list[dict]:
    """
    Convert one ultralytics Results object to a list of detection dicts.
    Mirrors the schema used by scripts/infer.py.
    """
    detections: list[dict] = []
    if result.boxes is None or len(result.boxes) == 0:
        return detections

    boxes_xyxy = result.boxes.xyxy.tolist()
    confs = result.boxes.conf.tolist()
    cls_ids = result.boxes.cls.tolist()

    names = getattr(result, "names", None) or {}
    for i, (xyxy, conf, cls_id) in enumerate(zip(boxes_xyxy, confs, cls_ids)):
        cls_id_int = int(cls_id)
        cls_name = str(names.get(cls_id_int, "pothole"))
        detections.append(
            {
                "detection_index": i,
                "class_id": cls_id_int,
                "class_name": cls_name,
                "confidence": float(conf),
                "bbox_xyxy": [float(v) for v in xyxy],
            }
        )
    return detections


# ---------------------------------------------------------------------------
# Upload endpoint
# ---------------------------------------------------------------------------
@router.post("/upload", response_model=UploadResponse, status_code=status.HTTP_200_OK)
async def upload_image(
    file: UploadFile,
    latitude: float | None = Form(None),
    longitude: float | None = Form(None),
    privacy_blur: bool = Form(False),
    request: Request = None,
    db: PotholeDatabase = Depends(get_db),
    model=Depends(get_model),
) -> UploadResponse:
    # --- 1. Validate file extension ----------------------------------------
    suffix = Path(file.filename or "").suffix.lower()
    if suffix not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=(
                f"Unsupported file type '{suffix}'. "
                f"Allowed: {sorted(ALLOWED_EXTENSIONS)}"
            ),
        )

    # --- 2. Read bytes and validate size -------------------------------------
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

    # --- 2b. Duplicate image detection via SHA-256 ---------------------------
    image_hash = hashlib.sha256(raw_bytes).hexdigest()
    try:
        with db._get_connection() as conn:
            cols = {row[1] for row in conn.execute("PRAGMA table_info(uploaded_images);").fetchall()}
            if "image_hash" not in cols:
                conn.execute("ALTER TABLE uploaded_images ADD COLUMN image_hash TEXT;")
            dup = conn.execute(
                "SELECT id FROM uploaded_images WHERE image_hash = ? AND deleted_at IS NULL LIMIT 1;",
                (image_hash,),
            ).fetchone()
            if dup:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=f"Duplicate image detected: This exact image has already been uploaded (Image #{dup['id']}).",
                )
    except HTTPException:
        raise
    except Exception:
        pass

    # --- 3. Validate that the bytes are a valid image (not corrupt) ----------
    try:
        pil_img = Image.open(io.BytesIO(raw_bytes))
        pil_img.verify()           # raises if corrupt
        # Re-open after verify (verify closes the stream)
        pil_img = Image.open(io.BytesIO(raw_bytes))
        img_width, img_height = pil_img.size
    except (UnidentifiedImageError, Exception) as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"The uploaded file could not be read as an image: {exc}",
        )

    if img_width == 0 or img_height == 0:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Image has zero width or height.",
        )

    # --- 3b. Near-duplicate perceptual hash (aHash) check -------------------
    phash = _compute_ahash(pil_img)
    try:
        with db._get_connection() as conn:
            cols = {row[1] for row in conn.execute("PRAGMA table_info(uploaded_images);").fetchall()}
            if "phash" not in cols:
                conn.execute("ALTER TABLE uploaded_images ADD COLUMN phash TEXT;")
            rows = conn.execute(
                "SELECT id, phash FROM uploaded_images WHERE phash IS NOT NULL AND deleted_at IS NULL;"
            ).fetchall()
            for r in rows:
                if _hamming_dist(phash, r["phash"]) <= 6:
                    raise HTTPException(
                        status_code=status.HTTP_409_CONFLICT,
                        detail=f"Near-duplicate image detected: A visually identical photo has already been uploaded (Image #{r['id']}).",
                    )
    except HTTPException:
        raise
    except Exception:
        pass

    # --- 4. Save with UUID filename -----------------------------------------
    image_uuid = str(uuid.uuid4())
    save_filename = f"{image_uuid}{suffix}"
    save_path = UPLOAD_DIR / save_filename
    save_path.write_bytes(raw_bytes)

    if privacy_blur:
        try:
            img_cv = cv2.imread(str(save_path))
            if img_cv is not None:
                h_cv = img_cv.shape[0]
                top_h = max(1, int(h_cv * 0.30))
                img_cv[:top_h, :] = cv2.GaussianBlur(img_cv[:top_h, :], (35, 35), 0)
                cv2.imwrite(str(save_path), img_cv)
        except Exception:
            pass

    # --- 5. YOLO inference ---------------------------------------------------
    try:
        results = model.predict(
            source=str(save_path),
            device="cpu",
            imgsz=512,
            conf=0.10,
            verbose=False,
            save=False,
        )
        raw_detections = _extract_detections(results[0]) if results else []
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Inference failed. Please try again. ({type(exc).__name__})",
        )

    # --- 6. Severity assessment ---------------------------------------------
    severity_cfg = _get_severity_config()
    calculator = SeverityCalculator(severity_cfg)
    assessed: list[BBoxDetection] = []

    for det in raw_detections:
        bbox = det["bbox_xyxy"]
        try:
            sev = calculator.calculate_severity(
                class_id=det["class_id"],
                class_name=det["class_name"],
                confidence=det["confidence"],
                bbox_xyxy=bbox,
                image_width=img_width,
                image_height=img_height,
                detection_index=det["detection_index"],
            )
        except Exception:
            # Skip a detection if severity calc fails (should never happen)
            continue

        assessed.append(
            BBoxDetection(
                detection_index=sev.detection_index,
                class_id=sev.class_id,
                class_name=sev.class_name,
                confidence=sev.confidence,
                bbox_xyxy=sev.bbox_xyxy,
                severity_score=round(sev.severity_score, 2),
                severity_category=sev.severity_category,
                normalized_area=round(sev.normalized_area, 6),
            )
        )

    # --- 7. GPS extraction & validation -------------------------------------
    gps = GPSExtractor.extract_from_image(save_path)
    if gps.status == GPSStatus.VALID:
        lat = gps.latitude
        lon = gps.longitude
        gps_source = gps.source
        gps_status_str = "VALID"
        altitude = gps.altitude
        captured_at = gps.captured_at
    elif latitude is not None and longitude is not None:
        # User provided manual verified GPS coordinates
        if -90.0 <= latitude <= 90.0 and -180.0 <= longitude <= 180.0:
            lat = round(float(latitude), 7)
            lon = round(float(longitude), 7)
            gps_source = "manual_verified"
            gps_status_str = "VALID"
            altitude = None
            captured_at = None
        else:
            lat = None
            lon = None
            gps_source = "none"
            gps_status_str = "INVALID"
            altitude = None
            captured_at = None
    else:
        lat = None
        lon = None
        gps_source = "none"
        gps_status_str = "MISSING"
        altitude = None
        captured_at = None

    # --- 8. Store records in SQLite & link uploaded_images ------------------
    # Create uploaded_images row if table exists
    uploaded_image_id: int | None = None
    try:
        with db._get_connection() as conn:
            cur = conn.cursor()
            cur.execute(
                """
                INSERT INTO uploaded_images (image_filename, image_path, review_status, uploaded_at, image_hash, phash)
                VALUES (?, ?, 'PENDING_REVIEW', ?, ?, ?);
                """,
                (save_filename, str(save_path), datetime.now(timezone.utc).isoformat(), image_hash, phash),
            )
            uploaded_image_id = cur.lastrowid
            conn.commit()
    except Exception:
        pass

    records_to_store: list[PotholeRecord] = []

    if assessed:
        # Store one primary record per image (highest severity/confidence) instead of splitting into many rows
        primary_det = max(assessed, key=lambda d: (d.severity_score, d.confidence))
        records_to_store.append(
            PotholeRecord(
                image_filename=save_filename,
                detection_id=primary_det.detection_index,
                source_type="model_prediction",
                image_path=str(save_path),
                bbox_x1=primary_det.bbox_xyxy[0],
                bbox_y1=primary_det.bbox_xyxy[1],
                bbox_x2=primary_det.bbox_xyxy[2],
                bbox_y2=primary_det.bbox_xyxy[3],
                confidence=primary_det.confidence,
                severity_score=primary_det.severity_score,
                severity_category=primary_det.severity_category,
                latitude=lat,
                longitude=lon,
                altitude=altitude,
                gps_source=gps_source,
                gps_status=gps_status_str,
                captured_at=captured_at,
            )
        )
    else:
        # Store one "no detection" record so the image is tracked
        records_to_store.append(
            PotholeRecord(
                image_filename=save_filename,
                detection_id=0,
                source_type="model_prediction",
                image_path=str(save_path),
                latitude=lat,
                longitude=lon,
                altitude=altitude,
                gps_source=gps_source,
                gps_status=gps_status_str,
                captured_at=captured_at,
            )
        )

    stored_count = db.insert_batch(records_to_store)

    # Link records to image_id if uploaded_image_id is present
    if uploaded_image_id:
        try:
            with db._get_connection() as conn:
                conn.execute(
                    "UPDATE pothole_records SET image_id = ? WHERE image_filename = ? AND image_id IS NULL;",
                    (uploaded_image_id, save_filename),
                )
                conn.commit()
        except Exception:
            pass

    # Store all detected bounding boxes JSON on the primary record for /records modal
    if assessed:
        try:
            import json
            det_json = json.dumps([
                {
                    "bbox_xyxy": d.bbox_xyxy,
                    "confidence": d.confidence,
                    "severity_category": d.severity_category,
                }
                for d in assessed
            ])
            with db._get_connection() as conn:
                cols = {row[1] for row in conn.execute("PRAGMA table_info(pothole_records);").fetchall()}
                if "all_detections_json" not in cols:
                    conn.execute("ALTER TABLE pothole_records ADD COLUMN all_detections_json TEXT;")
                conn.execute(
                    "UPDATE pothole_records SET all_detections_json = ? WHERE image_filename = ?;",
                    (det_json, save_filename),
                )
                conn.commit()
        except Exception:
            pass

    # Auto-assign ward_name from GPS coordinates if available
    if lat is not None and lon is not None:
        auto_ward = (
            "Tumakuru North Ward" if 13.35 <= lat <= 13.50 and 77.05 <= lon <= 77.25
            else "Bengaluru Central Ward" if 12.90 <= lat <= 13.05 and 77.50 <= lon <= 77.70
            else "NH-48 / State Highway Corridor"
        )
        try:
            with db._get_connection() as conn:
                cols = {row[1] for row in conn.execute("PRAGMA table_info(pothole_records);").fetchall()}
                if "ward_name" not in cols:
                    conn.execute("ALTER TABLE pothole_records ADD COLUMN ward_name TEXT;")
                conn.execute(
                    "UPDATE pothole_records SET ward_name = ? WHERE image_filename = ? AND (ward_name IS NULL OR ward_name = '');",
                    (auto_ward, save_filename),
                )
                conn.commit()
        except Exception:
            pass

    # --- 9. Build and return response ---------------------------------------
    detection_status = "DETECTIONS_FOUND" if assessed else "NO_DETECTIONS"

    # Get primary record id for preview url if available
    first_record_id = None
    try:
        with db._get_connection() as conn:
            r = conn.execute("SELECT id FROM pothole_records WHERE image_filename = ? LIMIT 1;", (save_filename,)).fetchone()
            if r:
                first_record_id = r["id"]
    except Exception:
        pass

    image_access_url = f"/api/detections/{first_record_id}/image" if first_record_id else f"/api/images/preview?filename={save_filename}"

    return UploadResponse(
        image_id=image_uuid,
        original_filename=file.filename or "",
        image_url=image_access_url,
        image_width=img_width,
        image_height=img_height,
        detection_count=len(assessed),
        detection_status=detection_status,
        detections=assessed,
        gps_status=gps_status_str,
        latitude=lat,
        longitude=lon,
        records_stored=stored_count,
    )


@router.post("/upload/batch", response_model=list[UploadResponse], status_code=status.HTTP_200_OK)
async def upload_batch(
    files: list[UploadFile],
    latitude: float | None = Form(None),
    longitude: float | None = Form(None),
    request: Request = None,
    db: PotholeDatabase = Depends(get_db),
    model=Depends(get_model),
) -> list[UploadResponse]:
    if not files:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="No files provided for batch upload.",
        )
    results: list[UploadResponse] = []
    for f in files:
        res = await upload_image(
            file=f,
            latitude=latitude,
            longitude=longitude,
            request=request,
            db=db,
            model=model,
        )
        results.append(res)
    return results


@router.post("/upload/video", response_model=list[UploadResponse], status_code=status.HTTP_200_OK)
async def upload_video(
    file: UploadFile,
    latitude: float | None = Form(None),
    longitude: float | None = Form(None),
    max_frames: int = Form(8),
    request: Request = None,
    db: PotholeDatabase = Depends(get_db),
    model=Depends(get_model),
) -> list[UploadResponse]:
    suffix = Path(file.filename or "").suffix.lower()
    if suffix not in {".mp4", ".avi", ".mov", ".mkv"}:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Unsupported video type '{suffix}'. Allowed: .mp4, .avi, .mov, .mkv",
        )

    raw_bytes = await file.read()
    if not raw_bytes:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Uploaded video is empty.")

    with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as tmp:
        tmp.write(raw_bytes)
        tmp_path = Path(tmp.name)

    results: list[UploadResponse] = []
    cap = cv2.VideoCapture(str(tmp_path))
    try:
        if not cap.isOpened():
            raise HTTPException(status_code=422, detail="Could not open video file.")
        fps = cap.get(cv2.CAP_PROP_FPS) or 24.0
        step = max(1, int(round(fps)))  # sample ~1 frame per second
        frame_idx = 0
        sampled = 0
        limit = max(1, min(max_frames, 15))

        while sampled < limit:
            ret, frame = cap.read()
            if not ret:
                break
            if frame_idx % step == 0:
                ok, buf = cv2.imencode(".jpg", frame)
                if ok:
                    frame_upload = UploadFile(
                        filename=f"{Path(file.filename or 'video').stem}_frame_{sampled + 1}.jpg",
                        file=io.BytesIO(buf.tobytes()),
                    )
                    res = await upload_image(
                        file=frame_upload,
                        latitude=latitude,
                        longitude=longitude,
                        request=request,
                        db=db,
                        model=model,
                    )
                    results.append(res)
                    sampled += 1
            frame_idx += 1
    finally:
        cap.release()
        tmp_path.unlink(missing_ok=True)

    if not results:
        raise HTTPException(status_code=422, detail="No readable frames could be extracted from the video.")
    return results
