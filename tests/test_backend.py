"""
tests/test_backend.py
---------------------
Phase 8 backend integration tests.

Uses httpx.AsyncClient with FastAPI's ASGI transport so the tests run
against the real application code without starting a live server.
A temporary SQLite database (via tmp_path) is injected so production data
is never touched.

Run:
    .venv/Scripts/python.exe -m pytest tests/test_backend.py -v
"""
from __future__ import annotations

import io
import sys
from pathlib import Path

import pytest
import pytest_asyncio
import httpx
from PIL import Image

# ---------------------------------------------------------------------------
# Ensure project root is on sys.path (same as backend/main.py does at runtime)
# ---------------------------------------------------------------------------
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


# ---------------------------------------------------------------------------
# Helpers — synthetic images
# ---------------------------------------------------------------------------

def _make_jpeg_bytes(width: int = 100, height: int = 100, color=(128, 128, 128)) -> bytes:
    """Create a valid JPEG image in memory."""
    buf = io.BytesIO()
    img = Image.new("RGB", (width, height), color=color)
    img.save(buf, format="JPEG")
    return buf.getvalue()


def _make_png_bytes(width: int = 50, height: int = 50, color=(200, 200, 200)) -> bytes:
    buf = io.BytesIO()
    img = Image.new("RGB", (width, height), color=color)
    img.save(buf, format="PNG")
    return buf.getvalue()


def _make_corrupt_bytes() -> bytes:
    return b"\xff\xd8\xff\xe0NOTAJPEG_CORRUPT_DATA" + b"\x00" * 100


# ---------------------------------------------------------------------------
# App fixture — isolated test database via FastAPI dependency overrides
# ---------------------------------------------------------------------------

@pytest.fixture()
def test_app(tmp_path, monkeypatch):
    """
    Returns a FastAPI test app with a temporary SQLite database.
    The YOLO model is NOT loaded (too slow for general unit tests).
    FastAPI dependency_overrides[get_db] guarantees complete isolation
    from the production database without module reloads.
    """
    from backend.main import app as _app
    from backend.dependencies import get_db
    from src.pothole_system.storage.database import PotholeDatabase
    import backend.routers.upload as upload_mod

    # Isolated test database in pytest's temporary directory
    test_db = PotholeDatabase(tmp_path / "test_pothole.db")
    _app.dependency_overrides[get_db] = lambda: test_db

    # Uploads directory in pytest's temporary directory
    temp_upload_dir = tmp_path / "uploads"
    temp_upload_dir.mkdir(parents=True, exist_ok=True)
    monkeypatch.setattr(upload_mod, "UPLOAD_DIR", temp_upload_dir)

    # Do NOT run lifespan (model load) — set model to None for general tests
    _app.state.model = None

    yield _app

    # Teardown: remove dependency overrides so production state is clean
    _app.dependency_overrides.clear()


@pytest.fixture()
def test_app_with_model(tmp_path, monkeypatch):
    """
    App fixture that loads the actual fine-tuned YOLO model.
    Used exclusively for inference and upload end-to-end tests.
    Uses an isolated test database via dependency overrides.
    """
    from backend.main import app as _app
    from backend.dependencies import get_db
    from src.pothole_system.storage.database import PotholeDatabase
    import backend.routers.upload as upload_mod
    from ultralytics import YOLO

    model_path = PROJECT_ROOT / "outputs" / "training" / "cpu_pilot_5ep" / "weights" / "best.pt"
    if not model_path.is_file():
        pytest.skip("Fine-tuned model checkpoint not found — skipping model-dependent tests.")

    test_db = PotholeDatabase(tmp_path / "test_pothole_model.db")
    _app.dependency_overrides[get_db] = lambda: test_db

    temp_upload_dir = tmp_path / "uploads_model"
    temp_upload_dir.mkdir(parents=True, exist_ok=True)
    monkeypatch.setattr(upload_mod, "UPLOAD_DIR", temp_upload_dir)

    _app.state.model = YOLO(str(model_path))

    yield _app

    _app.dependency_overrides.clear()


# ---------------------------------------------------------------------------
# Tests — health
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_health_no_model(test_app):
    """Health endpoint returns 200 even when model is not loaded (degraded)."""
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=test_app), base_url="http://test"
    ) as client:
        resp = await client.get("/api/health")
    assert resp.status_code == 200
    data = resp.json()
    assert "status" in data
    assert "model_loaded" in data
    assert data["model_loaded"] is False


@pytest.mark.asyncio
async def test_health_with_model(test_app_with_model):
    """Health endpoint reports model_loaded=True when model is set."""
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=test_app_with_model), base_url="http://test"
    ) as client:
        resp = await client.get("/api/health")
    assert resp.status_code == 200
    data = resp.json()
    assert data["model_loaded"] is True
    assert data["status"] == "ok"


# ---------------------------------------------------------------------------
# Tests — detections list
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_detections_empty_list(test_app):
    """GET /api/detections returns an empty list when db has no records."""
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=test_app), base_url="http://test"
    ) as client:
        resp = await client.get("/api/detections")
    assert resp.status_code == 200
    data = resp.json()
    assert "records" in data
    assert isinstance(data["records"], list)
    assert data["total"] == 0


@pytest.mark.asyncio
async def test_detections_pagination(test_app):
    """Pagination parameters are accepted and returned."""
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=test_app), base_url="http://test"
    ) as client:
        resp = await client.get("/api/detections?page=1&page_size=10")
    assert resp.status_code == 200
    data = resp.json()
    assert data["page"] == 1
    assert data["page_size"] == 10


@pytest.mark.asyncio
async def test_detection_not_found(test_app):
    """GET /api/detections/999 returns 404 when record does not exist."""
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=test_app), base_url="http://test"
    ) as client:
        resp = await client.get("/api/detections/999")
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_delete_detection_not_found(test_app):
    """DELETE /api/detections/999 returns 404 when record does not exist."""
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=test_app), base_url="http://test"
    ) as client:
        resp = await client.delete("/api/detections/999")
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_get_image_and_delete_detection_flow(test_app_with_model):
    """Tests viewing detection image and deleting detection record."""
    jpeg_bytes = _make_jpeg_bytes(width=200, height=200)
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=test_app_with_model),
        base_url="http://test",
        timeout=120.0,
    ) as client:
        # 1. Upload an image
        up_resp = await client.post(
            "/api/upload",
            files={"file": ("to_delete.jpg", jpeg_bytes, "image/jpeg")},
        )
        assert up_resp.status_code == 200

        # 2. Get list of records
        det_resp = await client.get("/api/detections")
        assert det_resp.status_code == 200
        records = det_resp.json()["records"]
        assert len(records) > 0
        rec_id = records[0]["id"]

        # 3. Stream image via /api/detections/{id}/image
        img_resp = await client.get(f"/api/detections/{rec_id}/image")
        assert img_resp.status_code == 200
        assert len(img_resp.content) > 0

        # 4. Delete the record
        del_resp = await client.delete(f"/api/detections/{rec_id}")
        assert del_resp.status_code == 200
        assert del_resp.json()["status"] == "success"

        # 5. Verify record is gone
        check_resp = await client.get(f"/api/detections/{rec_id}")
        assert check_resp.status_code == 404


# ---------------------------------------------------------------------------
# Tests — geospatial
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_geojson_empty(test_app):
    """GeoJSON endpoint returns a valid FeatureCollection with 0 features."""
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=test_app), base_url="http://test"
    ) as client:
        resp = await client.get("/api/geospatial/geojson")
    assert resp.status_code == 200
    data = resp.json()
    assert data["type"] == "FeatureCollection"
    assert isinstance(data["features"], list)


@pytest.mark.asyncio
async def test_clusters_empty(test_app):
    """Clusters endpoint returns 0 clusters when db is empty."""
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=test_app), base_url="http://test"
    ) as client:
        resp = await client.get("/api/clusters")
    assert resp.status_code == 200
    data = resp.json()
    assert data["cluster_count"] == 0
    assert isinstance(data["clusters"], list)


# ---------------------------------------------------------------------------
# Tests — dashboard stats
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_dashboard_stats_fields(test_app):
    """Dashboard stats returns all required top-level fields."""
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=test_app), base_url="http://test"
    ) as client:
        resp = await client.get("/api/dashboard/stats")
    assert resp.status_code == 200
    data = resp.json()
    required_fields = [
        "total_records",
        "geolocated_valid",
        "missing_gps",
        "invalid_gps",
        "severity_breakdown",
        "model_prediction_count",
        "ground_truth_count",
        "disclaimer",
    ]
    for field in required_fields:
        assert field in data, f"Missing field: {field}"
    assert "LOW" in data["severity_breakdown"]
    assert "MEDIUM" in data["severity_breakdown"]
    assert "HIGH" in data["severity_breakdown"]


# ---------------------------------------------------------------------------
# Tests — upload (model NOT loaded → 503)
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_upload_no_model_returns_503(test_app):
    """Upload returns 503 when model is not loaded."""
    jpeg_bytes = _make_jpeg_bytes()
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=test_app), base_url="http://test"
    ) as client:
        resp = await client.post(
            "/api/upload",
            files={"file": ("test.jpg", jpeg_bytes, "image/jpeg")},
        )
    assert resp.status_code == 503


# ---------------------------------------------------------------------------
# Tests — upload (model IS loaded)
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_upload_invalid_extension(test_app_with_model):
    """Upload with an unsupported extension returns 422."""
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=test_app_with_model), base_url="http://test"
    ) as client:
        resp = await client.post(
            "/api/upload",
            files={"file": ("malware.exe", b"fake content", "application/octet-stream")},
        )
    assert resp.status_code == 422


@pytest.mark.asyncio
async def test_upload_corrupt_image(test_app_with_model):
    """Upload with corrupt image bytes returns 422."""
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=test_app_with_model), base_url="http://test"
    ) as client:
        resp = await client.post(
            "/api/upload",
            files={"file": ("corrupt.jpg", _make_corrupt_bytes(), "image/jpeg")},
        )
    assert resp.status_code == 422


@pytest.mark.asyncio
async def test_upload_valid_image_no_detections(test_app_with_model):
    """
    Upload a plain grey image — the underfitted 5-epoch model should return
    NO_DETECTIONS (not an error).  The response schema must be valid.
    """
    jpeg_bytes = _make_jpeg_bytes(width=512, height=512, color=(128, 128, 128))
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=test_app_with_model),
        base_url="http://test",
        timeout=120.0,   # inference on CPU can be slow
    ) as client:
        resp = await client.post(
            "/api/upload",
            files={"file": ("grey.jpg", jpeg_bytes, "image/jpeg")},
        )
    assert resp.status_code == 200
    data = resp.json()
    assert data["detection_status"] in ("DETECTIONS_FOUND", "NO_DETECTIONS")
    assert data["image_width"] == 512
    assert data["image_height"] == 512
    assert "disclaimer" in data
    assert "gps_status" in data
    assert data["gps_status"] == "MISSING"   # plain JPEG has no EXIF GPS
    assert isinstance(data["detections"], list)


@pytest.mark.asyncio
async def test_upload_png_accepted(test_app_with_model):
    """PNG uploads are accepted."""
    png_bytes = _make_png_bytes()
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=test_app_with_model),
        base_url="http://test",
        timeout=120.0,
    ) as client:
        resp = await client.post(
            "/api/upload",
            files={"file": ("image.png", png_bytes, "image/png")},
        )
    assert resp.status_code == 200


@pytest.mark.asyncio
async def test_upload_stores_record_in_db(test_app_with_model, tmp_path):
    """
    After a successful upload, GET /api/detections should return >= 1 record
    for the uploaded image.
    """
    jpeg_bytes = _make_jpeg_bytes(width=200, height=200)
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=test_app_with_model),
        base_url="http://test",
        timeout=120.0,
    ) as client:
        upload_resp = await client.post(
            "/api/upload",
            files={"file": ("road.jpg", jpeg_bytes, "image/jpeg")},
        )
        assert upload_resp.status_code == 200
        image_id = upload_resp.json()["image_id"]

        # The image_id is the UUID part of the stored filename
        det_resp = await client.get("/api/detections")
        assert det_resp.status_code == 200
        det_data = det_resp.json()
        # At least one record should reference our upload
        filenames = [r["image_filename"] for r in det_data["records"]]
        assert any(image_id in fn for fn in filenames)


@pytest.mark.asyncio
async def test_upload_with_manual_gps_valid(test_app_with_model):
    """Providing valid manual GPS coordinates attaches them when image lacks EXIF."""
    jpeg_bytes = _make_jpeg_bytes(width=200, height=200)
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=test_app_with_model),
        base_url="http://test",
        timeout=120.0,
    ) as client:
        resp = await client.post(
            "/api/upload",
            files={"file": ("gps_road.jpg", jpeg_bytes, "image/jpeg")},
            data={"latitude": "12.9716", "longitude": "77.5946"},
        )
    assert resp.status_code == 200
    data = resp.json()
    assert data["gps_status"] == "VALID"
    assert data["latitude"] == 12.9716
    assert data["longitude"] == 77.5946


@pytest.mark.asyncio
async def test_upload_with_manual_gps_invalid(test_app_with_model):
    """Providing out-of-range GPS coordinates marks status as INVALID."""
    jpeg_bytes = _make_jpeg_bytes(width=200, height=200)
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=test_app_with_model),
        base_url="http://test",
        timeout=120.0,
    ) as client:
        resp = await client.post(
            "/api/upload",
            files={"file": ("invalid_gps.jpg", jpeg_bytes, "image/jpeg")},
            data={"latitude": "150.0", "longitude": "77.5946"},
        )
    assert resp.status_code == 200
    data = resp.json()
    assert data["gps_status"] == "INVALID"
    assert data["latitude"] is None
    assert data["longitude"] is None


# ---------------------------------------------------------------------------
# Tests — root redirect
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_root_endpoint(test_app):
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=test_app), base_url="http://test"
    ) as client:
        resp = await client.get("/")
    assert resp.status_code == 200
    data = resp.json()
    assert "docs" in data
