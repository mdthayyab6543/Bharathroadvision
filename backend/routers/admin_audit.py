"""
backend/routers/admin_audit.py
------------------------------
Protected endpoint for Administrator Activity & Audit Trail:
- GET /api/admin/audit-logs — Paginated audit records with filtering
"""
from __future__ import annotations

from typing import Any
from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel

from backend.dependencies import admin_required, get_db
from src.pothole_system.storage.database import PotholeDatabase

router = APIRouter(prefix="/api/admin/audit-logs", tags=["admin-audit"])


class AuditLogItem(BaseModel):
    id: int
    admin_action: str
    entity_type: str
    entity_id: int | None
    performed_at: str
    details: str | None


class AuditLogResponse(BaseModel):
    total: int
    page: int
    page_size: int
    logs: list[AuditLogItem]


@router.get("", response_model=AuditLogResponse)
def get_audit_logs(
    page: int = Query(1, ge=1),
    page_size: int = Query(25, ge=1, le=100),
    action: str | None = Query(None, description="Filter by action name e.g. LOGIN, APPROVE_IMAGE"),
    db: PotholeDatabase = Depends(get_db),
    admin_user: dict[str, Any] = Depends(admin_required),
) -> AuditLogResponse:
    with db._get_connection() as conn:
        conditions = []
        params = []

        if action:
            conditions.append("admin_action = ?")
            params.append(action.strip().upper())

        where_clause = f"WHERE {' AND '.join(conditions)}" if conditions else ""

        try:
            total = conn.execute(f"SELECT COUNT(*) FROM admin_activity_logs {where_clause};", params).fetchone()[0]
            offset = (page - 1) * page_size
            rows = conn.execute(
                f"""
                SELECT id, admin_action, entity_type, entity_id, performed_at, details
                FROM admin_activity_logs
                {where_clause}
                ORDER BY id DESC
                LIMIT ? OFFSET ?;
                """,
                params + [page_size, offset],
            ).fetchall()
            logs = [AuditLogItem(**dict(r)) for r in rows]
        except Exception:
            total = 0
            logs = []

    return AuditLogResponse(
        total=total,
        page=page,
        page_size=page_size,
        logs=logs,
    )
