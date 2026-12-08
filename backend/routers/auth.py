# backend/routers/auth.py
"""Authorization router providing secret‑key validation and protected CRUD endpoints.

- POST /api/auth/validate   → receive {"secret": "..."}, return a short‑lived JWT.
- GET  /api/auth/records    → list all detection records (requires JWT).
- PUT  /api/auth/records/{id} → update confirmation / rework flags (requires JWT).

The JWT is signed with the same secret used for validation (``AUTH_SECRET``).
It expires after 30 minutes and is sent back in the ``Authorization`` header as
``Bearer <token>``.
"""

from __future__ import annotations

import os
import datetime
from typing import Annotated

import jwt  # pyjwt
from fastapi import APIRouter, Depends, HTTPException, status, Header
from pydantic import BaseModel

from backend.config import AUTH_SECRET
from backend.routers.detections import get_db

router = APIRouter(prefix="/api/auth", tags=["auth"])

# ---------------------------------------------------------------------------
# Pydantic models
# ---------------------------------------------------------------------------
class SecretPayload(BaseModel):
    secret: str

class UpdateRecordPayload(BaseModel):
    is_confirmed: bool | None = None
    rework_done: bool | None = None

# ---------------------------------------------------------------------------
# Helper – simple JWT handling (no refresh for now)
# ---------------------------------------------------------------------------
def create_token() -> str:
    payload = {
        "exp": datetime.datetime.utcnow() + datetime.timedelta(minutes=30),
        "iat": datetime.datetime.utcnow(),
        "sub": "admin",
    }
    return jwt.encode(payload, AUTH_SECRET, algorithm="HS256")

def verify_token(token: str) -> None:
    try:
        jwt.decode(token, AUTH_SECRET, algorithms=["HS256"])
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Token expired")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")

# ---------------------------------------------------------------------------
# Dependencies
# ---------------------------------------------------------------------------
def get_current_user(authorization: str | None = Header(None, name="Authorization")) -> None:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Missing Bearer token")
    token = authorization.split(" ", 1)[1]
    verify_token(token)
    # No user object – we only care that the token is valid.
    return None

# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------
@router.post("/validate")
async def validate_secret(payload: SecretPayload) -> dict[str, str]:
    if payload.secret != AUTH_SECRET:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid secret key")
    token = create_token()
    return {"access_token": token, "token_type": "bearer"}

@router.get("/records")
async def list_records(db = Depends(get_db), _: None = Depends(get_current_user)) -> list[dict]:
    # Re‑use the existing DB helper
    return db.get_all_records()

@router.put("/records/{record_id}")
async def update_record(
    record_id: int,
    payload: UpdateRecordPayload,
    db = Depends(get_db),
    _: None = Depends(get_current_user),
) -> dict:
    # Load existing record
    rec = db.get_record_by_id(record_id)
    if not rec:
        raise HTTPException(status_code=404, detail="Record not found")
    # Prepare updated fields – map booleans to integer columns
    updates: dict = {}
    if payload.is_confirmed is not None:
        updates["is_confirmed"] = int(payload.is_confirmed)
    if payload.rework_done is not None:
        updates["rework_done"] = int(payload.rework_done)
    if not updates:
        raise HTTPException(status_code=400, detail="No fields to update")
    # Build a tiny UPDATE statement – we use a raw connection for simplicity
    set_clause = ", ".join([f"{k}=:{k}" for k in updates])
    sql = f"UPDATE pothole_records SET {set_clause} WHERE id=:id"
    with db._get_connection() as conn:  # type: ignore[attr-defined]
        conn.execute(sql, {**updates, "id": record_id})
        conn.commit()
    return {"status": "updated", "id": record_id}
