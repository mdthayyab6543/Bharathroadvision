"""
tests/test_image_security_and_static_mount.py
---------------------------------------------
Tests for image route containment, public static route suppression,
and path traversal attacks.
"""
from __future__ import annotations

from pathlib import Path
import pytest
import httpx
from PIL import Image

from backend.main import app as main_app
from backend.dependencies import get_db
from backend.migrations.migrate_admin_phase9 import run_migration_on_connection
from src.pothole_system.storage.database import PotholeDatabase
import backend.routers.upload as upload_mod
import backend.routers.admin_images as admin_images_mod


@pytest.fixture()
def security_test_env(tmp_path, monkeypatch):
    test_db_path = tmp_path / "sec_test.db"
    test_upload_dir = tmp_path / "sec_uploads"
    test_upload_dir.mkdir(parents=True, exist_ok=True)

    test_admin_key = "TestAdminSecretKey_SafeContainment_32Bytes!!"
    test_jwt_secret = "TestJwtSessionSecret_SafeContainment_32Bytes!!"
    monkeypatch.setattr("backend.config.ADMIN_SECRET_KEY", test_admin_key)
    monkeypatch.setattr("backend.config.ADMIN_SESSION_SECRET", test_jwt_secret)
    monkeypatch.setattr("backend.config.ADMIN_SESSION_EXPIRE_MINUTES", 60)
    monkeypatch.setattr("backend.config.ALLOW_PUBLIC_UPLOADS", False)
    monkeypatch.setattr("backend.utils.auth_admin.ADMIN_SECRET_KEY", test_admin_key)
    monkeypatch.setattr("backend.utils.auth_admin.ADMIN_SESSION_SECRET", test_jwt_secret)
    monkeypatch.setattr("backend.config.UPLOAD_DIR", test_upload_dir)
    monkeypatch.setattr(upload_mod, "UPLOAD_DIR", test_upload_dir)
    monkeypatch.setattr(admin_images_mod, "UPLOAD_DIR", test_upload_dir)

    db = PotholeDatabase(test_db_path)
    with db._get_connection() as conn:
        run_migration_on_connection(conn)

    main_app.dependency_overrides[get_db] = lambda: db

    # Create dummy secret file outside upload directory
    secret_file = tmp_path / "secret_passwords.txt"
    secret_file.write_text("SUPER_SECRET_HOST_INFO", encoding="utf-8")

    yield {
        "db": db,
        "upload_dir": test_upload_dir,
        "admin_key": test_admin_key,
        "secret_file": secret_file,
    }

    main_app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_public_uploads_static_route_is_disabled(security_test_env):
    """Verify direct /uploads/filename is not served statically when ALLOW_PUBLIC_UPLOADS=false."""
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=main_app), base_url="http://localhost:5173"
    ) as client:
        r = await client.get("/uploads/any_image.jpg")
        assert r.status_code == 404


@pytest.mark.asyncio
async def test_path_traversal_attack_rejected(security_test_env):
    """Verify traversal paths (../../secret) are caught and rejected."""
    from backend.utils.file_security import secure_path
    from fastapi import HTTPException

    base_dir = security_test_env["upload_dir"]

    # Traversal attempt
    with pytest.raises(HTTPException) as exc_info:
        secure_path("../../secret_passwords.txt", base_dir)
    assert exc_info.value.status_code == 400

    # Absolute path attempt
    with pytest.raises(HTTPException) as exc_info2:
        secure_path("C:/Windows/System32/drivers/etc/hosts", base_dir)
    assert exc_info2.value.status_code == 400
