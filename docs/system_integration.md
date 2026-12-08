# System Integration — Phase 8

**Last updated:** 2026-11-13  
**Phase:** 8 — End-to-End System Integration and Web Dashboard

> [!IMPORTANT]
> **Prototype limitation:** This system estimates visual pothole severity from bounding-box area only. It does not measure pothole depth, physical dimensions, or volume, and does not provide engineering-certified road assessments.

---

## Architecture overview

```
┌─────────────────────────────────────────────────────────────┐
│                    Browser (localhost:5173)                  │
│  React + Vite                                               │
│  Pages: Dashboard | Upload | Records | Map                  │
└───────────────────────┬─────────────────────────────────────┘
                        │ HTTP / JSON  (CORS allowed)
                        ▼
┌─────────────────────────────────────────────────────────────┐
│                FastAPI backend (localhost:8000)              │
│  backend/main.py     ← lifespan loads YOLO11n once          │
│  Routers:                                                    │
│    /api/health                                              │
│    /api/upload                                              │
│    /api/detections   /api/detections/{id}                   │
│    /api/geospatial/geojson                                  │
│    /api/clusters                                            │
│    /api/dashboard/stats                                     │
└───────────────────────┬─────────────────────────────────────┘
                        │ Python imports
                        ▼
┌─────────────────────────────────────────────────────────────┐
│          src/pothole_system/   (Phases 5–7 modules)          │
│  severity/calculator.py    — SeverityCalculator             │
│  geospatial/extractor.py   — GPSExtractor                   │
│  geospatial/clustering.py  — cluster_potholes               │
│  geospatial/geojson_exporter.py — export_geojson (file I/O) │
│  storage/database.py       — PotholeDatabase (SQLite)       │
└───────────────────────┬─────────────────────────────────────┘
                        │
                        ▼
┌─────────────────────────────────────────────────────────────┐
│          data/pothole_geospatial.db  (SQLite)                │
│          data/uploads/               (uploaded images)       │
│          outputs/training/cpu_pilot_5ep/weights/best.pt      │
└─────────────────────────────────────────────────────────────┘
```

---

## Directory layout (Phase 8 additions)

```
craftmen/
├── backend/
│   ├── __init__.py
│   ├── main.py          ← FastAPI app + lifespan (model load)
│   ├── config.py        ← Paths, limits, CORS origins
│   ├── dependencies.py  ← get_db(), get_model() injectors
│   ├── models.py        ← Pydantic response schemas
│   └── routers/
│       ├── __init__.py
│       ├── health.py    ← GET /api/health
│       ├── upload.py    ← POST /api/upload
│       ├── detections.py← GET /api/detections, /api/detections/{id}
│       ├── geospatial.py← GET /api/geospatial/geojson, /api/clusters
│       └── dashboard.py ← GET /api/dashboard/stats
├── frontend/
│   ├── src/
│   │   ├── api/client.js           ← axios API layer
│   │   ├── components/
│   │   │   ├── SeverityBadge.jsx
│   │   │   └── Disclaimer.jsx
│   │   ├── pages/
│   │   │   ├── Dashboard.jsx
│   │   │   ├── Upload.jsx
│   │   │   ├── Detections.jsx
│   │   │   └── MapView.jsx
│   │   ├── App.jsx                 ← React Router
│   │   ├── main.jsx
│   │   └── index.css
│   └── package.json
├── scripts/
│   ├── start_backend.ps1
│   └── start_frontend.ps1
├── tests/
│   └── test_backend.py   ← 15 async backend tests
├── pytest.ini             ← asyncio_mode = auto
└── requirements/cpu.txt   ← updated with Phase 8 deps
```

---

## API reference

### GET /api/health

Returns server status and whether the YOLO model is loaded.

```json
{
  "status": "ok",
  "model_loaded": true,
  "model_path": "...outputs/training/cpu_pilot_5ep/weights/best.pt",
  "db_path": "...data/pothole_geospatial.db",
  "message": "All systems operational."
}
```

---

### POST /api/upload

Upload a road image. Runs the full pipeline: validate → detect → severity → GPS → store → respond.

**Request:** `multipart/form-data` with field `file` (JPG, PNG, WEBP, BMP — max 10 MB).

**Response:**

```json
{
  "image_id": "uuid4-string",
  "original_filename": "road.jpg",
  "image_width": 640,
  "image_height": 480,
  "detection_count": 2,
  "detection_status": "DETECTIONS_FOUND",
  "detections": [
    {
      "detection_index": 0,
      "class_id": 0,
      "class_name": "pothole",
      "confidence": 0.73,
      "bbox_xyxy": [120.0, 200.0, 350.0, 420.0],
      "severity_score": 32.5,
      "severity_category": "MEDIUM",
      "normalized_area": 0.0325
    }
  ],
  "gps_status": "MISSING",
  "latitude": null,
  "longitude": null,
  "records_stored": 2,
  "disclaimer": "..."
}
```

**Error codes:**

| Code | Reason |
|------|--------|
| 422  | Unsupported file type, file too large, corrupt image, empty file |
| 503  | Model not loaded (server still starting up) |
| 500  | Unexpected inference error |

---

### GET /api/detections

Paginated list of all stored records.

**Query params:** `page` (default 1), `page_size` (default 50, max 200), `severity` (optional: `LOW`, `MEDIUM`, `HIGH`).

---

### GET /api/detections/{id}

Single record by primary-key ID. Returns 404 if not found.

---

### GET /api/geospatial/geojson

RFC 7946 FeatureCollection containing only records with `gps_status = VALID`.

```json
{
  "type": "FeatureCollection",
  "features": [
    {
      "type": "Feature",
      "geometry": { "type": "Point", "coordinates": [lon, lat] },
      "properties": { "id": 1, "severity_category": "HIGH", ... }
    }
  ],
  "metadata": { "total_features": 1, ... }
}
```

> **Note:** Most road images in the dataset have no GPS EXIF metadata. The features array will be empty unless images with GPS EXIF are uploaded.

---

### GET /api/clusters

Spatial proximity clusters (Haversine, radius from `configs/geospatial.yaml`).

```json
{
  "cluster_count": 2,
  "clusters": [
    {
      "cluster_id": 0,
      "centroid_lat": 12.9716,
      "centroid_lon": 77.5946,
      "record_count": 3,
      "severity_counts": { "LOW": 1, "MEDIUM": 2, "HIGH": 0 },
      "radius_meters": 50.0
    }
  ]
}
```

---

### GET /api/dashboard/stats

Summary statistics for the dashboard page.

```json
{
  "total_records": 6,
  "geolocated_valid": 6,
  "missing_gps": 0,
  "severity_breakdown": { "LOW": 2, "MEDIUM": 3, "HIGH": 1 },
  "model_prediction_count": 0,
  "ground_truth_count": 6,
  "disclaimer": "..."
}
```

---

## Startup guide

### Prerequisites

- Python 3.12 virtual environment `.venv` with all packages installed.
- Node.js 18+ with npm installed.
- Fine-tuned checkpoint: `outputs/training/cpu_pilot_5ep/weights/best.pt`.

### Step 1 — Start the backend (PowerShell window 1)

```powershell
Set-Location 'C:\Users\Mohammed_Thayyab\Desktop\craftmen'
PowerShell -ExecutionPolicy Bypass -File scripts\start_backend.ps1
```

Wait for the message: `Model loaded and warmed up.`

Swagger UI is at: http://localhost:8000/docs

### Step 2 — Start the frontend (PowerShell window 2)

```powershell
Set-Location 'C:\Users\Mohammed_Thayyab\Desktop\craftmen'
PowerShell -ExecutionPolicy Bypass -File scripts\start_frontend.ps1
```

Open: http://localhost:5173

---

## Known limitations

| Limitation | Detail |
|-----------|--------|
| CPU-only inference | YOLO predict takes 2–10 s per image on Intel i7-8665U. |
| 5-epoch pilot model | Low recall (0.264). Many potholes will not be detected. |
| No EXIF GPS in dataset | All Curated RGB images have 0 EXIF keys. The Map page shows the empty state for these. |
| Map tiles require internet | OpenStreetMap CDN — no offline fallback. |
| SQLite single-writer | Concurrent uploads may queue briefly but will not corrupt data. |
| No authentication | The API is intended for local development only. Do not expose publicly. |

---

## Troubleshooting

| Symptom | Fix |
|---------|-----|
| `ModuleNotFoundError: fastapi` | Run `.\.venv\Scripts\python.exe -m pip install fastapi uvicorn[standard] python-multipart` |
| Upload returns 503 | Backend is still loading the model. Wait for the startup log message. |
| Map is blank / no markers | No images with GPS EXIF have been uploaded. The empty-state message explains this. |
| CORS error in browser | Ensure the backend CORS_ORIGINS in `backend/config.py` includes `http://localhost:5173`. |
| `npm.cmd: command not found` | Use `npm.cmd` (Windows) instead of `npm`. Ensure Node.js is on PATH. |
