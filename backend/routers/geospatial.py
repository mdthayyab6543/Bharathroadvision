"""
backend/routers/geospatial.py
------------------------------
GET /api/geospatial/geojson   — RFC 7946 FeatureCollection of valid GPS records
GET /api/clusters             — spatial proximity clusters

Note: export_geojson() writes to a file and returns a Path.
      We build GeoJSON in-memory here to avoid disk writes on every request.
"""
from __future__ import annotations

import json
import tempfile
from datetime import datetime, timezone
from pathlib import Path

import yaml
from fastapi import APIRouter, Depends

from backend.config import CLUSTER_RADIUS_METERS, GEOSPATIAL_CONFIG_PATH
from backend.dependencies import get_db
from backend.models import ClusterItem, ClustersResponse, GeoJSONResponse
from src.pothole_system.geospatial.clustering import cluster_potholes
from src.pothole_system.storage.database import PotholeDatabase

router = APIRouter(prefix="/api", tags=["geospatial"])


def _load_cluster_radius() -> float:
    """Read clustering radius from geospatial.yaml, fall back to default."""
    if GEOSPATIAL_CONFIG_PATH.is_file():
        try:
            cfg = yaml.safe_load(GEOSPATIAL_CONFIG_PATH.read_text(encoding="utf-8"))
            return float(cfg.get("clustering", {}).get("radius_meters", CLUSTER_RADIUS_METERS))
        except Exception:
            pass
    return CLUSTER_RADIUS_METERS


def _build_geojson_dict(records: list[dict]) -> dict:
    """Build a GeoJSON FeatureCollection dict in-memory from geolocated records."""
    features = []
    for rec in records:
        lat = rec.get("latitude")
        lon = rec.get("longitude")
        status = rec.get("gps_status")
        if status != "VALID" or lat is None or lon is None:
            continue
        features.append(
            {
                "type": "Feature",
                "geometry": {
                    "type": "Point",
                    "coordinates": [float(lon), float(lat)],  # RFC 7946: [lon, lat]
                },
                "properties": {
                    "id": rec.get("id"),
                    "image_id": rec.get("image_id"),
                    "image_filename": rec.get("image_filename"),
                    "image_url": f"/api/detections/{rec.get('id')}/image",
                    "detection_id": rec.get("detection_id"),
                    "source_type": rec.get("source_type", "model_prediction"),
                    "confidence": rec.get("confidence"),
                    "severity_score": rec.get("severity_score"),
                    "severity_category": rec.get("severity_category"),
                    "maintenance_status": rec.get("maintenance_status", "PENDING"),
                    "altitude": rec.get("altitude"),
                    "gps_source": rec.get("gps_source"),
                    "captured_at": rec.get("captured_at"),
                },
            }
        )
    return {
        "type": "FeatureCollection",
        "features": features,
        "metadata": {
            "generated_at_utc": datetime.now(timezone.utc).isoformat(),
            "total_features": len(features),
            "coordinate_format": "WGS84 [longitude, latitude]",
            "disclaimer": (
                "Prototype visual severity coordinates. Does not replace certified "
                "engineering road maintenance assessments."
            ),
        },
    }


@router.get("/geospatial/geojson", response_model=GeoJSONResponse)
def get_geojson(db: PotholeDatabase = Depends(get_db)) -> GeoJSONResponse:
    records = db.get_geolocated_records()
    fc = _build_geojson_dict(records)
    return GeoJSONResponse(
        type=fc["type"],
        features=fc["features"],
        metadata=fc["metadata"],
    )


@router.get("/clusters", response_model=ClustersResponse)
def get_clusters(db: PotholeDatabase = Depends(get_db)) -> ClustersResponse:
    records = db.get_geolocated_records()
    radius = _load_cluster_radius()
    clusters = cluster_potholes(records, radius_meters=radius)

    items: list[ClusterItem] = []
    for cl in clusters:
        # SpatialCluster fields: center_latitude, center_longitude,
        # total_detections, low_count, medium_count, high_count, member_points
        severity_counts = {
            "LOW": cl.low_count,
            "MEDIUM": cl.medium_count,
            "HIGH": cl.high_count,
        }
        items.append(
            ClusterItem(
                cluster_id=len(items),
                centroid_lat=cl.center_latitude,
                centroid_lon=cl.center_longitude,
                record_count=cl.total_detections,
                severity_counts=severity_counts,
                radius_meters=radius,
            )
        )

    return ClustersResponse(cluster_count=len(items), clusters=items)
