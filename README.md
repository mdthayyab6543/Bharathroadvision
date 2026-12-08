# AI-Based Pothole Detection, Severity Assessment and Geo-Spatial Road Maintenance Mapping System

An end-to-end, locally deployed computer-vision and geospatial system designed for college mini-project demonstration. The application connects deep-learning road damage detection, bounding-box visual severity heuristics, EXIF GPS extraction, parameterised SQLite storage, and interactive spatial mapping into a unified FastAPI backend and React web dashboard.

---

## 1. Project Overview & Architecture

The system coordinates five core capabilities on a standard Windows 11 CPU laptop:
1. **Pothole Detection**: Fine-tuned Ultralytics YOLO11n object detector executing on CPU.
2. **Visual Severity Assessment**: 2D bounding-box area ratio heuristic classifying candidate damage into `LOW`, `MEDIUM`, or `HIGH` maintenance priority.
3. **Geo-Spatial Ingestion & Extraction**: EXIF metadata parsing for camera GPS coordinates, with fallback to verified manual CSV coordinates.
4. **Data Persistence & Hotspot Clustering**: Parameterised SQLite database with Great-Circle Haversine spatial proximity clustering.
5. **Interactive Local Web Application**: FastAPI asynchronous REST API serving JSON/GeoJSON with a responsive React (Vite + React-Leaflet) dashboard.

### Architecture Diagram

```
┌─────────────────────────────────────────────────────────────┐
│                    Browser (localhost:5173)                 │
│  React (Vite SPA)                                           │
│  Pages: Dashboard | Upload & Infer | Records | Map View     │
│  Admin: Overview  | Image Review   | Maintenance | Logs     │
└───────────────────────┬─────────────────────────────────────┘
                        │ HTTP / JSON  (Vite Proxy -> :8000)
                        ▼
┌─────────────────────────────────────────────────────────────┐
│                FastAPI Backend (localhost:8000)             │
│  backend/main.py     ← YOLO11n loaded once during lifespan  │
│  Routers:                                                   │
│    /api/health               - Service & model liveness     │
│    /api/upload               - Inference & pipeline ingress │
│    /api/detections           - Paginated record retrieval   │
│    /api/detections/{id}/image- Secure image streaming       │
│    /api/geospatial/geojson   - RFC 7946 geolocated points   │
│    /api/clusters             - Haversine proximity clusters │
│    /api/dashboard/stats      - Aggregate database metrics   │
│    /api/admin/login          - Secret-key session login     │
│    /api/admin/overview       - Moderation & repair metrics  │
│    /api/admin/images         - Unique image review & stream │
│    /api/admin/maintenance    - Work order status tracking   │
│    /api/admin/audit-logs     - Immutable audit history      │
└───────────────────────┬─────────────────────────────────────┘
                        │ Python Calls
                        ▼
┌─────────────────────────────────────────────────────────────┐
│          src/pothole_system/   (Core Engine Modules)        │
│  severity/calculator.py    — SeverityCalculator             │
│  geospatial/extractor.py   — GPSExtractor & DMS converter   │
│  geospatial/clustering.py  — Haversine cluster_potholes     │
│  geospatial/geojson_exporter.py — RFC 7946 GeoJSON export   │
│  storage/database.py       — PotholeDatabase (SQLite)       │
└───────────────────────┬─────────────────────────────────────┘
                        │
                        ▼
┌─────────────────────────────────────────────────────────────┐
│          Local Persistent Storage & Checkpoints             │
│  data/pothole_geospatial.db                            │
│  data/uploads/               (tracked user uploads)         │
│  outputs/training/cpu_pilot_5ep/weights/best.pt             │
└─────────────────────────────────────────────────────────────┘
```

---

## 2. Technologies Used

- **Operating System**: Windows 11 (Intel Core i7-8665U, 16 GB RAM, Intel UHD Graphics 620, CPU only, no CUDA).
- **Backend**: Python 3.12.10, FastAPI 0.115.6, Uvicorn 0.32.1, Pydantic 2.50.4, SQLite3.
- **Deep Learning / Vision**: PyTorch 2.15.0+cpu, Ultralytics 8.4.198 (YOLO11n), Pillow 12.0.0, OpenCV 4.12.0.88.
- **Frontend**: Node.js 26.x, React 19, Vite 8, React Router v7, Axios, Leaflet 1.9, React-Leaflet 5.
- **Testing**: Pytest 8.4.2, Pytest-Asyncio 0.24.0, HTTPX 0.28.1 (94 passing unit and integration tests).

---

## 3. Existing Phase 1–8 Progress

- **Phase 1 (Environment Setup)**: Pinned CPU-only Python 3.12 virtual environment (`.venv`), verified zero CUDA presence, configured Torch CPU thread bounds (4 threads).
- **Phase 2 (Dataset Curation)**: Official Mendeley Curated RGB Road Damage archive downloaded (`data/raw/curated_rgb/`, CC BY 4.0). Remapped source Pothole class ID `1` to project class ID `0`. Formatted 914 training and 161 validation images without inventing test splits.
- **Phase 3 (Model Inception)**: Preserved official baseline `models/pretrained/yolo11n.pt` (SHA-256 `0ebbc80d...`). Established class-mapping guards refusing to relabel 80-class COCO predictions.
- **Phase 4 (Pilot Training)**: Executed guarded 5-epoch CPU pilot (`batch=2`, `imgsz=512`, `workers=0`) producing checkpoint `outputs/training/cpu_pilot_5ep/weights/best.pt`.
- **Phase 5 (Model Evaluation)**: Validated on 161 images (Precision: 0.3470, Recall: 0.2642, mAP50: 0.2338, mAP50-95: 0.0773). Conducted visual ground-truth comparison sample audits.
- **Phase 6 (Severity Assessment)**: Engineered `SeverityCalculator` using normalized bounding-box area ratios into `LOW` (<25), `MEDIUM` (25–60), and `HIGH` (≥60) categories.
- **Phase 7 (Geo-Spatial Mapping)**: Implemented EXIF GPS parsing, manual CSV coordinate ingestion, SQLite schema with spatial indexes, RFC 7946 GeoJSON export, and Leaflet map rendering.
- **Phase 8 (System Integration & Web Dashboard)**: Connected all components into an asynchronous FastAPI backend and responsive React single-page dashboard with 15 async integration tests.

---

## 4. Installation & Setup Instructions

### Prerequisites
- Windows 11 with PowerShell
- Python 3.12.10 installed
- Node.js (v18+ recommended) and npm installed

### Step 1: Virtual Environment Activation
Open PowerShell in the project directory:

```powershell
Set-Location 'C:\Users\Mohammed_Thayyab\Desktop\CraftMen'

# Activate existing Python virtual environment
.\.venv\Scripts\Activate.ps1
```

*(Optional: if dependencies need re-installation)*:
```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements\cpu.txt
```

### Step 2: Frontend Dependency Installation
If not already installed in `frontend/`:

```powershell
Set-Location 'C:\Users\Mohammed_Thayyab\Desktop\CraftMen\frontend'
npm.cmd install
Set-Location 'C:\Users\Mohammed_Thayyab\Desktop\CraftMen'
```

---

## 5. Running the Application

To run the full integrated system, start the backend and frontend in two separate PowerShell windows.

### Terminal 1: Start Backend (FastAPI)

```powershell
Set-Location 'C:\Users\Mohammed_Thayyab\Desktop\CraftMen'
PowerShell -ExecutionPolicy Bypass -File scripts\start_backend.ps1
```

*What happens:*
- Uvicorn launches on `http://localhost:8000`.
- The fine-tuned YOLO11n checkpoint is loaded into memory once and warmed up.
- Wait until you see: `[startup] Model loaded and warmed up.`

### Terminal 2: Start Frontend (React + Vite)

```powershell
Set-Location 'C:\Users\Mohammed_Thayyab\Desktop\CraftMen'
PowerShell -ExecutionPolicy Bypass -File scripts\start_frontend.ps1
```

*What happens:*
- Vite development server starts on `http://localhost:5173`.
- Internal proxy routes all `/api/*` calls directly to `http://localhost:8000`.

### Key Application URLs
- **Web Dashboard**: [http://localhost:5173](http://localhost:5173)
- **FastAPI Interactive Docs (Swagger UI)**: [http://localhost:8000/docs](http://localhost:8000/docs)
- **FastAPI ReDoc**: [http://localhost:8000/redoc](http://localhost:8000/redoc)
- **Backend Health Check**: [http://localhost:8000/api/health](http://localhost:8000/api/health)

---

## 6. Image Upload & Detection Workflow

1. Navigate to the **Upload** page in your browser (`http://localhost:5173/upload`).
2. Choose an image file (`.jpg`, `.jpeg`, `.png`, `.webp`, `.bmp` — up to 10 MB).
3. Click **Analyze Image**.
4. The backend performs the following steps:
   - Validates file type, size, and header integrity.
   - Generates a UUID filename and stores the image safely in `data/uploads/`.
   - Runs CPU-based YOLO11n inference (`conf=0.25`, `imgsz=512`).
   - For every detection, computes pixel area, normalized area, severity score (0–100), and categorical priority (`LOW`, `MEDIUM`, or `HIGH`).
   - Extracts EXIF GPS metadata if present. If missing, assigns `MISSING` (coordinates remain `null`).
   - Saves records into SQLite `pothole_records` table under `source_type='model_prediction'`.
   - Returns structured JSON to display visual bounding boxes, scores, and status.

---

## 7. Testing & Verification

Run the complete 94-test test suite across all 8 project phases:

```powershell
Set-Location 'C:\Users\Mohammed_Thayyab\Desktop\CraftMen'
.\.venv\Scripts\python.exe -m pytest -q
```

Expected output:
```text
94 passed in ~8-12s
```

### Test Suite Breakdown
| Test Module | Coverage Area | Status |
|---|---|:---:|
| `tests/test_environment.py` | CPU limits, PyTorch threads, CUDA absence | 1 Passed |
| `tests/test_dataset_validation.py` | YOLO annotations, split consistency, class mapping | 17 Passed |
| `tests/test_training.py` | CPU pilot configuration, training parameters | 6 Passed |
| `tests/test_evaluation.py` | Validation metrics, IoU matching, data format | 11 Passed |
| `tests/test_inference.py` | Bounding box formatting, class guardrails | 11 Passed |
| `tests/test_severity.py` | Area formulas, score capping, edge cases, NaN/Inf guards | 18 Passed |
| `tests/test_geospatial.py` | EXIF parsing, DMS conversions, SQLite WAL, Haversine | 17 Passed |
| `tests/test_backend.py` | FastAPI endpoints, upload validations, test DB isolation | 17 Passed |

To build the React production bundle:

```powershell
Set-Location 'C:\Users\Mohammed_Thayyab\Desktop\CraftMen\frontend'
npm.cmd run build
```

---

## 8. Explicit Limitations & Engineering Reality

- **Visual Heuristic Only**: Bounding-box area is an optical proxy. It does not measure physical depth, cavity volume, sub-base degradation, or engineering-grade distress.
- **Pilot Model Recall**: The detector checkpoint was fine-tuned for only 5 epochs on CPU. It achieved a validation recall of ~26.4%. Consequently, many real-world potholes will not produce a detection at confidence ≥ 0.25 (`NO_DETECTIONS`).
- **EXIF GPS Absence**: Standard online datasets (including Mendeley Curated RGB) and social messaging images strip EXIF GPS metadata. Such images correctly display `gps_status = MISSING`.
- **No Fabricated Data**: Missing GPS coordinates remain `null` and are excluded from the Leaflet map; the system never invents fake (0, 0) coordinates.
- **Network Dependency for Map Tiles**: Map background tiles stream from OpenStreetMap CDN and require active internet connectivity.
- **Local Development Scope**: The server is designed for single-user localhost deployment and does not include user authentication or TLS termination.
