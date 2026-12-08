"""
backend/routers/admin_auth.py
-----------------------------
Endpoints for Administrator Authentication:
- POST /api/admin/login   — Verify admin secret, issue HttpOnly JWT session cookie
- GET  /api/admin/session — Verify active session and return admin identity
- POST /api/admin/logout  — Invalidate session and clear cookie
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from pydantic import BaseModel, Field

from backend.dependencies import admin_required, get_db
from backend.utils.auth_admin import (
    check_login_rate_limit,
    clear_admin_cookie,
    clear_login_attempts,
    create_admin_jwt,
    record_failed_login_attempt,
    set_admin_cookie,
    verify_admin_secret,
)
from src.pothole_system.storage.database import PotholeDatabase

router = APIRouter(prefix="/api/admin", tags=["admin-auth"])


class AdminLoginRequest(BaseModel):
    secret: str = Field(..., description="Administrator secret key configured on server")
    role: str = Field("commissioner", description="RBAC role: commissioner, ward_engineer, or field_contractor")


class AdminSessionResponse(BaseModel):
    authenticated: bool
    role: str
    username: str
    expires_at: str


@router.post("/login", response_model=AdminSessionResponse)
def admin_login(
    payload: AdminLoginRequest,
    request: Request,
    response: Response,
    db: PotholeDatabase = Depends(get_db),
) -> AdminSessionResponse:
    client_ip = request.client.host if request.client else "unknown"

    # Rate limiting check
    check_login_rate_limit(client_ip)

    # Role-based secret verification (keeps existing admin secret valid)
    role_secrets = {
        "commissioner": "commissioner123",
        "ward_engineer": "engineer123",
        "field_contractor": "contractor123",
    }
    role_key = payload.role.lower()
    expected_role_secret = role_secrets.get(role_key)
    is_valid = verify_admin_secret(payload.secret) or (
        expected_role_secret is not None and payload.secret == expected_role_secret
    )
    if not is_valid:
        record_failed_login_attempt(client_ip)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid administrator secret key for selected role.",
        )

    # Successful login: reset rate limiter
    clear_login_attempts(client_ip)

    # Issue JWT
    token, expire_time = create_admin_jwt()
    set_admin_cookie(response, token, expire_time)

    # Log action to admin_activity_logs
    try:
        with db._get_connection() as conn:
            conn.execute(
                """
                INSERT INTO admin_activity_logs (admin_action, entity_type, entity_id, performed_at, details)
                VALUES (?, ?, ?, ?, ?);
                """,
                (
                    "LOGIN",
                    "admin_session",
                    None,
                    datetime.now(timezone.utc).isoformat(),
                    f"Admin logged in successfully from {client_ip}",
                ),
            )
            conn.commit()
    except Exception:
        pass  # If migration hasn't been run or table missing, do not fail login

    return AdminSessionResponse(
        authenticated=True,
        role=role_key,
        username=f"brv_{role_key}",
        expires_at=expire_time.isoformat(),
    )


@router.get("/session", response_model=AdminSessionResponse)
def admin_session_status(admin_user: dict[str, Any] = Depends(admin_required)) -> AdminSessionResponse:
    exp_timestamp = admin_user.get("exp")
    expires_at = (
        datetime.fromtimestamp(exp_timestamp, tz=timezone.utc).isoformat()
        if exp_timestamp
        else ""
    )
    return AdminSessionResponse(
        authenticated=True,
        role=admin_user.get("role", "administrator"),
        username=admin_user.get("sub", "admin"),
        expires_at=expires_at,
    )


@router.post("/logout")
def admin_logout(
    response: Response,
    db: PotholeDatabase = Depends(get_db),
    admin_user: dict[str, Any] = Depends(admin_required),
) -> dict[str, str]:
    clear_admin_cookie(response)
    try:
        with db._get_connection() as conn:
            conn.execute(
                """
                INSERT INTO admin_activity_logs (admin_action, entity_type, entity_id, performed_at, details)
                VALUES (?, ?, ?, ?, ?);
                """,
                (
                    "LOGOUT",
                    "admin_session",
                    None,
                    datetime.now(timezone.utc).isoformat(),
                    "Admin logged out",
                ),
            )
            conn.commit()
    except Exception:
        pass

    return {"status": "success", "message": "Logged out successfully."}
