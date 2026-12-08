"""
backend/dependencies.py
-----------------------
FastAPI dependency injectors for:
- SQLite Database connection
- YOLO model checkpoint
- Administrator authorization via HttpOnly session cookie
"""
from __future__ import annotations

from typing import Any
from fastapi import Depends, HTTPException, Request, status

from src.pothole_system.storage.database import PotholeDatabase
from backend.config import DB_PATH
from backend.utils.auth_admin import COOKIE_NAME, decode_admin_jwt, validate_admin_origin


# ---------------------------------------------------------------------------
# Database — creates a fresh connection per request
# ---------------------------------------------------------------------------
def get_db() -> PotholeDatabase:
    return PotholeDatabase(DB_PATH)


# ---------------------------------------------------------------------------
# YOLO model — read from app.state (set during lifespan startup)
# ---------------------------------------------------------------------------
def get_model(request: Request):
    model = getattr(request.app.state, "model", None)
    if model is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Model is not loaded. The server may still be starting up.",
        )
    return model


# ---------------------------------------------------------------------------
# Administrator Authorization Dependency
# ---------------------------------------------------------------------------
def admin_required(request: Request) -> dict[str, Any]:
    """
    Validate that the incoming request contains a valid, non-expired administrator
    session cookie (HttpOnly) and enforces origin validation on state-changing methods.
    Returns the decoded token payload.
    Raises HTTPException(401) or HTTPException(403) on failure.
    """
    # 1. Enforce Origin check on mutating requests
    validate_admin_origin(request)

    # 2. Extract cookie
    token = request.cookies.get(COOKIE_NAME)
    if not token:
        # Also check Authorization header as fallback for testing tools
        auth_header = request.headers.get("Authorization")
        if auth_header and auth_header.startswith("Bearer "):
            token = auth_header.split(" ", 1)[1]

    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required. No active administrator session found.",
        )

    # 3. Decode & verify token
    payload = decode_admin_jwt(token)
    return payload
