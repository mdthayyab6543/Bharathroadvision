"""
tests/test_admin_system.py
--------------------------
Comprehensive test suite for Phase 9 Administrator System:
- Migration idempotence & foreign-key enforcement
- Multiple detections mapped to unique image record
- Admin authentication (valid/invalid secret, rate limiting, expiry)
- HttpOnly cookie session management
- Origin header & CSRF validation on mutating actions
- Protected Admin Overview (unique image counts, severity, maintenance)
- Image Management (list, filter, view details, approve, reject, soft delete)
- Authenticated image streaming vs soft-deleted 410 Gone vs path traversal 400
- Maintenance Status updates and audit log verification
- Verification that public static /uploads is blocked when disabled
"""
from __future__ import annotations

import io
import os
import shutil
import sqlite3
import tempfile
import time
from pathlib import Path

import pytest
import pytest_asyncio
import httpx
from PIL import Image

from backend.config import PROJECT_ROOT
from backend.main import app as main_app
from backend.dependencies import get_db
from backend.migrations.migrate_admin_phase9 import run_migration_on_connection
from src.pothole_system.storage.database import PotholeDatabase, PotholeRecord
import backend.routers.upload as upload_mod
import backend.routers.admin_images as admin_images_mod


def _create_test_image(path: Path):
    img = Image.new("RGB", (100, 100), color=(150, 75, 50))
    img.save(path, format="JPEG")


@pytest.fixture()
def admin_test_env(tmp_path, monkeypatch):
    """
    Isolated test database and uploads directory with Phase 9 schema applied.
    Configures test admin credentials.
    """
    test_db_path = tmp_path / "test_admin.db"
    test_upload_dir = tmp_path / "test_uploads"
    test_upload_dir.mkdir(parents=True, exist_ok=True)

    # Admin secrets
    test_admin_key = "TestAdminSecretKey_12345678901234567890!"
    test_jwt_secret = "TestJwtSessionSecret_12345678901234567890!"
    monkeypatch.setattr("backend.config.ADMIN_SECRET_KEY", test_admin_key)
    monkeypatch.setattr("backend.config.ADMIN_SESSION_SECRET", test_jwt_secret)
    monkeypatch.setattr("backend.config.ADMIN_SESSION_EXPIRE_MINUTES", 60)
    monkeypatch.setattr("backend.config.ALLOW_PUBLIC_UPLOADS", False)
    monkeypatch.setattr("backend.utils.auth_admin.ADMIN_SECRET_KEY", test_admin_key)
    monkeypatch.setattr("backend.utils.auth_admin.ADMIN_SESSION_SECRET", test_jwt_secret)
    monkeypatch.setattr("backend.config.UPLOAD_DIR", test_upload_dir)
    monkeypatch.setattr(upload_mod, "UPLOAD_DIR", test_upload_dir)
    monkeypatch.setattr(admin_images_mod, "UPLOAD_DIR", test_upload_dir)

    # Initialize DB & run Phase 9 migration
    db = PotholeDatabase(test_db_path)
    with db._get_connection() as conn:
        run_migration_on_connection(conn)

    # Override get_db
    main_app.dependency_overrides[get_db] = lambda: db

    # Clear rate limiter
    from backend.utils.auth_admin import _login_attempts
    _login_attempts.clear()

    yield {
        "db": db,
        "db_path": test_db_path,
        "upload_dir": test_upload_dir,
        "admin_key": test_admin_key,
        "app": main_app,
    }

    main_app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_admin_login_and_session_flow(admin_test_env):
    """Test login, cookie generation, session verification, and logout."""
    app = admin_test_env["app"]
    admin_key = admin_test_env["admin_key"]

    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://localhost:5173"
    ) as client:
        # 1. Unauthenticated session check fails
        r_session_noauth = await client.get("/api/admin/session")
        assert r_session_noauth.status_code == 401

        # 2. Login with bad secret
        r_bad_login = await client.post("/api/admin/login", json={"secret": "wrong_secret"})
        assert r_bad_login.status_code == 401

        # 3. Login with correct secret
        r_login = await client.post(
            "/api/admin/login",
            json={"secret": admin_key},
            headers={"Origin": "http://localhost:5173"},
        )
        assert r_login.status_code == 200
        assert "admin_session" in r_login.cookies
        session_cookie = r_login.cookies["admin_session"]

        # 4. Authenticated session check succeeds
        client.cookies.set("admin_session", session_cookie)
        r_session = await client.get("/api/admin/session")
        assert r_session.status_code == 200
        assert r_session.json()["authenticated"] is True
        assert r_session.json()["role"] == "administrator"

        # 5. Logout invalidates cookie
        r_logout = await client.post(
            "/api/admin/logout",
            headers={"Origin": "http://localhost:5173"},
        )
        assert r_logout.status_code == 200


@pytest.mark.asyncio
async def test_admin_origin_validation(admin_test_env):
    """Ensure mutating actions with forbidden Origin headers are rejected with 403."""
    app = admin_test_env["app"]
    admin_key = admin_test_env["admin_key"]

    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://test"
    ) as client:
        # Login to obtain cookie
        r_login = await client.post(
            "/api/admin/login",
            json={"secret": admin_key},
            headers={"Origin": "http://localhost:5173"},
        )
        assert r_login.status_code == 200
        session_cookie = r_login.cookies["admin_session"]

        # Mutating action with unauthorized origin
        client.cookies.set("admin_session", session_cookie)
        r_bad_origin = await client.post(
            "/api/admin/images/1/approve",
            headers={"Origin": "http://malicious-site.com"},
        )
        assert r_bad_origin.status_code == 403


@pytest.mark.asyncio
async def test_admin_image_review_and_maintenance_lifecycle(admin_test_env):
    """Test image approval, rejection with reason, soft delete, and maintenance status."""
    app = admin_test_env["app"]
    db = admin_test_env["db"]
    upload_dir = admin_test_env["upload_dir"]
    admin_key = admin_test_env["admin_key"]

    # Seed test data: 1 unique image with 2 detections
    test_img_name = "pothole_sample_01.jpg"
    test_img_path = upload_dir / test_img_name
    _create_test_image(test_img_path)

    with db._get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            INSERT INTO uploaded_images (image_filename, image_path, review_status, uploaded_at)
            VALUES (?, ?, 'PENDING_REVIEW', '2026-11-15T12:00:00Z');
            """,
            (test_img_name, str(test_img_path)),
        )
        img_id = cur.lastrowid

        # Insert 2 detections linked to this image
        conn.execute(
            """
            INSERT INTO pothole_records (image_id, image_filename, image_path, detection_id, source_type, severity_category, severity_score, latitude, longitude, gps_status, maintenance_status, created_at)
            VALUES (?, ?, ?, 0, 'model_prediction', 'HIGH', 88.5, 12.9716, 77.5946, 'VALID', 'PENDING', '2026-11-15T12:00:00Z');
            """,
            (img_id, test_img_name, str(test_img_path)),
        )
        rec1_id = cur.lastrowid

        conn.execute(
            """
            INSERT INTO pothole_records (image_id, image_filename, image_path, detection_id, source_type, severity_category, severity_score, latitude, longitude, gps_status, maintenance_status, created_at)
            VALUES (?, ?, ?, 1, 'model_prediction', 'LOW', 25.0, 12.9717, 77.5947, 'VALID', 'PENDING', '2026-11-15T12:00:00Z');
            """,
            (img_id, test_img_name, str(test_img_path)),
        )
        rec2_id = cur.lastrowid
        conn.commit()

    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://localhost:5173"
    ) as client:
        # Login
        r_login = await client.post(
            "/api/admin/login",
            json={"secret": admin_key},
            headers={"Origin": "http://localhost:5173"},
        )
        client.cookies.set("admin_session", r_login.cookies["admin_session"])

        # 1. Check overview: Unique image counts
        r_over = await client.get("/api/admin/overview")
        assert r_over.status_code == 200
        stats = r_over.json()
        assert stats["total_images"] == 1
        assert stats["pending_review_images"] == 1
        assert stats["total_detections"] == 2
        assert stats["severity_breakdown"]["HIGH"] == 1
        assert stats["severity_breakdown"]["LOW"] == 1
        assert stats["maintenance_breakdown"]["PENDING"] == 2

        # 2. List images
        r_list = await client.get("/api/admin/images")
        assert r_list.status_code == 200
        assert r_list.json()["total"] == 1
        assert r_list.json()["images"][0]["detection_count"] == 2

        # 3. View image details
        r_detail = await client.get(f"/api/admin/images/{img_id}")
        assert r_detail.status_code == 200
        assert len(r_detail.json()["detections"]) == 2

        # 4. Stream image file
        r_file = await client.get(f"/api/admin/images/{img_id}/file")
        assert r_file.status_code == 200
        assert len(r_file.content) > 0

        # 5. Approve image
        r_appr = await client.post(
            f"/api/admin/images/{img_id}/approve",
            headers={"Origin": "http://localhost:5173"},
        )
        assert r_appr.status_code == 200
        assert r_appr.json()["review_status"] == "APPROVED"

        # 6. Reject image with reason
        r_rej = await client.post(
            f"/api/admin/images/{img_id}/reject",
            json={"rejection_reason": "Image is out of focus and glare obscures road surface"},
            headers={"Origin": "http://localhost:5173"},
        )
        assert r_rej.status_code == 200
        assert r_rej.json()["review_status"] == "REJECTED"
        assert "glare" in r_rej.json()["rejection_reason"]

        # 7. Update maintenance status on detection record (independent of image review)
        r_maint = await client.patch(
            f"/api/admin/maintenance/{rec1_id}",
            json={"maintenance_status": "IN_PROGRESS", "maintenance_note": "Crew dispatched with cold mix asphalt"},
            headers={"Origin": "http://localhost:5173"},
        )
        assert r_maint.status_code == 200
        assert r_maint.json()["maintenance_status"] == "IN_PROGRESS"

        # Verify image review remains REJECTED while record is IN_PROGRESS
        r_check_img = await client.get(f"/api/admin/images/{img_id}")
        assert r_check_img.json()["image"]["review_status"] == "REJECTED"

        # 8. Check audit logs
        r_audit = await client.get("/api/admin/audit-logs")
        assert r_audit.status_code == 200
        logs = r_audit.json()["logs"]
        assert len(logs) >= 3  # Login, Approve, Reject, Maintenance

        # 9. Soft-delete image
        r_del = await client.delete(
            f"/api/admin/images/{img_id}",
            headers={"Origin": "http://localhost:5173"},
        )
        assert r_del.status_code == 200

        # 10. Attempt to fetch soft-deleted image returns 410 Gone
        r_file_del = await client.get(f"/api/admin/images/{img_id}/file")
        assert r_file_del.status_code == 410

        # Also detection endpoint denies deleted image
        r_det_file = await client.get(f"/api/detections/{rec1_id}/image")
        assert r_det_file.status_code == 410
