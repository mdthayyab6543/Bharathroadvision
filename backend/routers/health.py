"""
backend/routers/health.py
-------------------------
GET /api/health — simple liveness check that also reports whether the
YOLO model and SQLite database are reachable.
"""
from __future__ import annotations

from fastapi import APIRouter, Depends, Request

from backend.config import MODEL_PATH
from backend.dependencies import get_db
from backend.models import HealthResponse
from src.pothole_system.storage.database import PotholeDatabase

router = APIRouter(prefix="/api", tags=["health"])


@router.get("/health", response_model=HealthResponse)
def health_check(
    request: Request,
    db: PotholeDatabase = Depends(get_db),
) -> HealthResponse:
    model_loaded = getattr(request.app.state, "model", None) is not None
    db_ok = db.db_path.exists()
    return HealthResponse(
        status="ok" if (model_loaded and db_ok) else "degraded",
        model_loaded=model_loaded,
        model_path=str(MODEL_PATH),
        db_path=str(db.db_path),
        message=(
            "All systems operational."
            if (model_loaded and db_ok)
            else "One or more components unavailable — check logs."
        ),
    )
