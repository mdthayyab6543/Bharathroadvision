"""
backend/main.py
---------------
FastAPI application entry point for the Pothole Detection System.

Lifespan:
  - On startup  : loads the fine-tuned YOLO11n model from
    outputs/training/cpu_pilot_5ep/weights/best.pt and stores it
    in app.state.model.  If the checkpoint is missing the server
    still starts but the /api/upload endpoint will return 503.
  - On shutdown : nothing to clean up (model is in-process).

CORS:
  Allows requests from the React Vite dev server (localhost:5173)
  and localhost:3000 — see backend/config.py for the full list.

Auto-docs:
  - Swagger UI : http://localhost:8000/docs
  - ReDoc      : http://localhost:8000/redoc
"""
from __future__ import annotations

import sys
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

# Ensure the project root is on sys.path so that
# `from src.pothole_system...` works when uvicorn is started
# from any working directory.
_PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

from backend.config import ALLOW_PUBLIC_UPLOADS, CORS_ORIGINS, MODEL_PATH, UPLOAD_DIR
from backend.routers import (
    admin_audit,
    admin_auth,
    admin_images,
    admin_maintenance,
    admin_overview,
    auth,
    dashboard,
    detections,
    geospatial,
    health,
    upload,
)


# ---------------------------------------------------------------------------
# Lifespan — model loading
# ---------------------------------------------------------------------------
@asynccontextmanager
async def lifespan(app: FastAPI):
    """Load the YOLO model on startup; release on shutdown."""
    app.state.model = None
    if MODEL_PATH.is_file():
        try:
            # Import here to keep startup import time fast.
            from ultralytics import YOLO

            print(f"[startup] Loading model from {MODEL_PATH} …", flush=True)
            app.state.model = YOLO(str(MODEL_PATH))
            # Warm-up: single dummy predict to initialise internal buffers
            import numpy as np
            dummy = np.zeros((512, 512, 3), dtype=np.uint8)
            app.state.model.predict(source=dummy, device="cpu", imgsz=512, verbose=False, save=False)
            print("[startup] Model loaded and warmed up.", flush=True)
        except Exception as exc:
            print(f"[startup] WARNING: could not load model — {exc}", flush=True)
    else:
        print(f"[startup] WARNING: model checkpoint not found at {MODEL_PATH}", flush=True)

    yield  # <-- application runs here

    # Shutdown
    app.state.model = None
    print("[shutdown] Model released.", flush=True)


# ---------------------------------------------------------------------------
# App
# ---------------------------------------------------------------------------
app = FastAPI(
    title="Pothole Detection System API",
    description=(
        "AI-Based Pothole Detection, Severity Assessment and "
        "Geo-Spatial Road Maintenance Mapping System — Phase 8 backend.\n\n"
        "**Limitation:** Visual severity heuristic only. "
        "Does not measure pothole depth or provide engineering-certified road assessments."
    ),
    version="8.0.0",
    lifespan=lifespan,
)

# ---------------------------------------------------------------------------
# CORS middleware
# ---------------------------------------------------------------------------
app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---------------------------------------------------------------------------
# Routers & Static Mounts
# ---------------------------------------------------------------------------
app.include_router(health.router)
app.include_router(upload.router)
app.include_router(detections.router)
app.include_router(auth.router)
app.include_router(geospatial.router)
app.include_router(dashboard.router)

# Phase 9 Administrator Routers
app.include_router(admin_auth.router)
app.include_router(admin_overview.router)
app.include_router(admin_images.router)
app.include_router(admin_maintenance.router)
app.include_router(admin_audit.router)

# Only mount public /uploads if explicitly enabled in environment (default is false)
if ALLOW_PUBLIC_UPLOADS and UPLOAD_DIR.is_dir():
    app.mount("/uploads", StaticFiles(directory=str(UPLOAD_DIR)), name="uploads")


# ---------------------------------------------------------------------------
# Root redirect
# ---------------------------------------------------------------------------
@app.get("/", include_in_schema=False)
def root():
    return {
        "message": "Pothole Detection System API is running.",
        "docs": "/docs",
        "health": "/api/health",
    }
