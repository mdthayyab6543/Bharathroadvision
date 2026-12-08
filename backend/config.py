"""
backend/config.py
-----------------
Centralised configuration for the Phase 8 FastAPI backend.
Reads project paths relative to the repository root so the backend
works regardless of the shell's current working directory.
"""
from __future__ import annotations

from pathlib import Path
import os
from dotenv import load_dotenv

# ---------------------------------------------------------------------------
# Project root — two levels above this file (backend/config.py)
# ---------------------------------------------------------------------------
PROJECT_ROOT = Path(__file__).resolve().parent.parent

# Load .env from project root
load_dotenv(PROJECT_ROOT / ".env")
load_dotenv(PROJECT_ROOT / "backend" / ".env")

# ---------------------------------------------------------------------------
# Model
# ---------------------------------------------------------------------------
MODEL_PATH: Path = PROJECT_ROOT / "outputs" / "training" / "github_50ep" / "weights" / "best.pt"
MODEL_IMGSZ: int = 512
MODEL_CONF: float = 0.25
MODEL_DEVICE: str = "cpu"
MODEL_CLASS_NAMES: dict[int, str] = {0: "pothole"}

# ---------------------------------------------------------------------------
# Database
# ---------------------------------------------------------------------------
DB_PATH: Path = PROJECT_ROOT / "data" / "pothole_geospatial.db"

# ---------------------------------------------------------------------------
# Uploads directory
# ---------------------------------------------------------------------------
UPLOAD_DIR: Path = PROJECT_ROOT / "data" / "uploads"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

# ---------------------------------------------------------------------------
# Severity configuration
# ---------------------------------------------------------------------------
SEVERITY_CONFIG_PATH: Path = PROJECT_ROOT / "configs" / "severity.yaml"

# ---------------------------------------------------------------------------
# Geospatial configuration
# ---------------------------------------------------------------------------
GEOSPATIAL_CONFIG_PATH: Path = PROJECT_ROOT / "configs" / "geospatial.yaml"

# ---------------------------------------------------------------------------
# CORS — React Vite dev server default port
# ---------------------------------------------------------------------------
AUTH_SECRET: str = os.getenv('AUTH_SECRET', 'AIT@123')

CORS_ORIGINS: list[str] = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    "http://localhost:3000",
    "http://127.0.0.1:3000",
]

# ---------------------------------------------------------------------------
# Upload limits
# ---------------------------------------------------------------------------
MAX_UPLOAD_SIZE_BYTES: int = 10 * 1024 * 1024  # 10 MB
ALLOWED_EXTENSIONS: set[str] = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}

# ---------------------------------------------------------------------------
# Clustering (defaults — overridden by geospatial.yaml if present)
# ---------------------------------------------------------------------------
CLUSTER_RADIUS_METERS: float = 50.0

# ---------------------------------------------------------------------------
# Administrator & Session Security Configuration
# ---------------------------------------------------------------------------
ADMIN_SECRET_KEY: str = os.getenv("ADMIN_SECRET_KEY", "")
ADMIN_SESSION_SECRET: str = os.getenv("ADMIN_SESSION_SECRET", "")
ADMIN_SESSION_EXPIRE_MINUTES: int = int(os.getenv("ADMIN_SESSION_EXPIRE_MINUTES", "60"))
ENVIRONMENT: str = os.getenv("ENVIRONMENT", "development").lower()
ALLOW_PUBLIC_UPLOADS: bool = os.getenv("ALLOW_PUBLIC_UPLOADS", "false").lower() == "true"
