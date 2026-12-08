"""
backend/models.py
-----------------
Pydantic response schemas for all API endpoints.
These are *output* shapes only — they do not validate internal data.
"""
from __future__ import annotations

from typing import Any, Optional
from pydantic import BaseModel, Field


# ---------------------------------------------------------------------------
# Health
# ---------------------------------------------------------------------------
class HealthResponse(BaseModel):
    status: str
    model_loaded: bool
    model_path: str
    db_path: str
    message: str


# ---------------------------------------------------------------------------
# Detection
# ---------------------------------------------------------------------------
class BBoxDetection(BaseModel):
    detection_index: int
    class_id: int
    class_name: str
    confidence: float
    bbox_xyxy: list[float]
    severity_score: float
    severity_category: str  # LOW | MEDIUM | HIGH
    normalized_area: float


class UploadResponse(BaseModel):
    image_id: str           # UUID used to store the file
    original_filename: str
    image_url: Optional[str] = None
    image_width: int
    image_height: int
    detection_count: int
    detection_status: str   # DETECTIONS_FOUND | NO_DETECTIONS
    detections: list[BBoxDetection]
    gps_status: str         # VALID | MISSING | INVALID
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    records_stored: int
    disclaimer: str = (
        "This system estimates visual pothole severity from bounding-box area. "
        "It does not measure pothole depth or provide engineering-certified road assessments."
    )


# ---------------------------------------------------------------------------
# Detections list
# ---------------------------------------------------------------------------
class DetectionRecord(BaseModel):
    id: int
    image_filename: str
    image_url: Optional[str] = None
    detection_id: int
    source_type: str
    bbox_x1: Optional[float] = None
    bbox_y1: Optional[float] = None
    bbox_x2: Optional[float] = None
    bbox_y2: Optional[float] = None
    confidence: Optional[float] = None
    severity_score: Optional[float] = None
    severity_category: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    gps_status: str
    created_at: str


class DetectionsListResponse(BaseModel):
    total: int
    page: int
    page_size: int
    records: list[DetectionRecord]


# ---------------------------------------------------------------------------
# GeoJSON (pass-through)
# ---------------------------------------------------------------------------
class GeoJSONResponse(BaseModel):
    type: str = "FeatureCollection"
    features: list[dict[str, Any]]
    metadata: dict[str, Any] = Field(default_factory=dict)


# ---------------------------------------------------------------------------
# Clusters
# ---------------------------------------------------------------------------
class ClusterItem(BaseModel):
    cluster_id: int
    centroid_lat: float
    centroid_lon: float
    record_count: int
    severity_counts: dict[str, int]
    radius_meters: float


class ClustersResponse(BaseModel):
    cluster_count: int
    clusters: list[ClusterItem]


# ---------------------------------------------------------------------------
# Dashboard stats
# ---------------------------------------------------------------------------
class SeverityBreakdown(BaseModel):
    LOW: int = 0
    MEDIUM: int = 0
    HIGH: int = 0
    NO_DETECTIONS: int = 0


class DashboardStats(BaseModel):
    total_records: int
    geolocated_valid: int
    missing_gps: int
    invalid_gps: int
    severity_breakdown: SeverityBreakdown
    model_prediction_count: int
    ground_truth_count: int
    disclaimer: str = (
        "Visual severity heuristic only. "
        "Does not represent engineering-grade road assessment."
    )
