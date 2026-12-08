# AI-Based Pothole Detection System — Project Status

**Last updated:** 2026-11-13
**Current phase:** Phase 8 — end-to-end system integration and web dashboard
**Status:** Phase 8 completed on 2026-11-13. Reusable GPS extraction, SQLite storage, GeoJSON RFC 7946 export, Haversine clustering, Leaflet map, FastAPI backend with 6 endpoints, React dashboard, and 15 async backend tests implemented and verified. All 94 unit tests pass. Original checkpoints and Phase 5/6/7 results remain unmodified.

## Hardware-aware configuration

- Operating system: Windows 11
- CPU: Intel Core i7-8665U, 4 cores and 8 logical processors
- Memory: 16 GB RAM
- GPU: Intel UHD Graphics 620; no dedicated NVIDIA GPU
- Python: `3.12.10`
- Compute mode: CPU-only PyTorch; CUDA was not installed
- Runtime limits: 4 Torch threads, zero data-loader workers, small initial experiments
- Free disk space reported at project setup: approximately `151.27 GB`

## Phase 1 environment

- Virtual environment: `.venv`
- CPU-only PyTorch: `2.15.0+cpu`
- `torch.version.cuda`: `None`
- CUDA availability: `False`
- Ultralytics: `8.4.198`
- OpenCV: `4.12.0.88`
- NumPy: `2.2.6`
- Pandas: `2.3.3`
- Pillow: `12.0.0`
- PyYAML: `6.0.2`
- Pytest: `8.4.2`

The environment test confirms the CPU-only installation and configured resource limits.
The model setup later selected the official YOLO11 nano checkpoint for the first baseline.

## RDD2022 access issue

The official RDD2022 India download was attempted twice. Both attempts returned HTTP 403
Forbidden. No unofficial mirror was used, no further retry was made, and no RDD2022 archive
was downloaded.

## Dataset decision and download

The Curated RGB Dataset was selected as the laptop-sized alternative because it is small,
already uses YOLO text annotations, and has a clearly stated `CC BY 4.0` license.

- Official Mendeley page: `https://data.mendeley.com/datasets/s3k75x9zf4/2`
- Direct official file endpoint: `https://data.mendeley.com/public-files/datasets/s3k75x9zf4/files/bc81b07a-e503-4785-a1c4-c14675dbacc6/file_downloaded`
- Archive filename: `Road Damage Annotated Data.zip`
- Archive path: `data/raw/curated_rgb/Road Damage Annotated Data.zip`
- Verified size: `80,015,452` bytes
- Verified SHA-256: `327b3240808d094d9e4f57711f2256ce9367f451d7b2726257ab14d5590515bd`
- License recorded by the source: `CC BY 4.0`
- ZIP archive: opened successfully and extracted successfully
- Original archive: preserved; temporary download file removed after verification

No other dataset was downloaded. The YOLO11n checkpoint was approved and downloaded later
as part of Phase 3.

## Extracted source inspection

The extracted source is preserved unchanged at:

```text
data/raw/curated_rgb/extracted/Data Y12 Final/
```

Actual structure:

```text
Data Y12 Final/
â”œâ”€â”€ data.yaml
â”œâ”€â”€ train/
â”‚   â”œâ”€â”€ images/
â”‚   â””â”€â”€ labels/
â”œâ”€â”€ valid/
â”‚   â”œâ”€â”€ images/
â”‚   â””â”€â”€ labels/
â”œâ”€â”€ README.dataset.txt
â””â”€â”€ README.roboflow.txt
```

The actual source YAML contains three classes in this order:

```text
0: Crack
1: Pothole
2: Surface Erosion
```

The verified source Pothole class ID is therefore `1`. The source contains `914` training
images and `161` validation images. The YAML mentions a test path, but the extracted archive
contains no test image directory or test images. This project does not invent a test split.

## Processed one-class dataset

The preparation script reads the class list from the source YAML, locates `Pothole` by name,
filters only that source class, and remaps it to output class ID `0`. The publisher's official
`train` and `valid` split is preserved as project `train` and `val`; it is not randomly
reshuffled. Cross-split duplicate stems and duplicate image content are checked before
conversion.

Processed output:

```text
data/processed/curated_rgb_pothole/
â”œâ”€â”€ images/train/
â”œâ”€â”€ images/val/
â”œâ”€â”€ labels/train/
â”œâ”€â”€ labels/val/
â””â”€â”€ preparation_manifest.json
```

Observed preparation counts:

| Split | Images | Images with Pothole | Negative images | Pothole instances |
|---|---:|---:|---:|---:|
| Train | 914 | 277 | 637 | 768 |
| Validation | 161 | 51 | 110 | 159 |

Negative images are retained with empty label files. Crack and Surface Erosion boxes are not
copied into the processed labels. `official_test_images_found` is `0` in the manifest.

The active Ultralytics dataset configuration is `configs/dataset.yaml`:

```yaml
path: data/processed/curated_rgb_pothole
train: images/train
val: images/val
names:
  0: pothole
```

## Phase 3 model setup

The selected stable baseline is the official Ultralytics YOLO11 nano detection checkpoint.
The runtime configuration now points to `yolo11n.pt` and keeps model auto-download disabled.

- Official source URL: `https://github.com/ultralytics/assets/releases/download/v8.3.0/yolo11n.pt`
- Local path: `models/pretrained/yolo11n.pt`
- Verified size: `5,613,764` bytes
- SHA-256: `0ebbc80d4a7680d14987a577cd21342b65ecfd94632bd9a8da63ae6417644ee1`
- Checkpoint type: valid PyTorch checkpoint dictionary
- Ultralytics task: `detect`
- Load device: `cpu`
- CUDA build: `None`
- CUDA available: `False`

The checkpoint is the generic COCO-pretrained YOLO11n model, so its class names are the
80 COCO classes rather than `{0: pothole}`. The new inference script refuses to relabel
COCO class `0` as Pothole. A one-class fine-tuned checkpoint will be required before this
project can produce valid pothole detections.

The CPU-only inference scaffold is `scripts/infer.py`. It accepts an image or directory,
uses CPU explicitly, checks the model/dataset class mapping, writes annotated images, and
records JSON detections, confidences, box coordinates, and per-image inference time.
Inference has not been run yet.

Proposed first inference command, for approval only:

```powershell
Set-Location 'C:\Users\Mohammed_Thayyab\Desktop\CraftMen'
$Python = '.\.venv\Scripts\python.exe'
& $Python scripts\infer.py `
  --model models\pretrained\yolo11n.pt `
  --input data\processed\curated_rgb_pothole\images\val `
  --dataset configs\dataset.yaml `
  --output-dir outputs\inference\yolo11n_validation_preview `
  --results-json outputs\inference\yolo11n_validation_preview\detections.json `
  --conf 0.25 `
  --imgsz 512 `
  --limit 3 `
  --torch-threads 4
```

This command is intentionally not executed yet. With the current generic checkpoint, the
script will stop at the class-mapping guard rather than produce misleading pothole labels.

## Phase 4 training preparation

The processed dataset was checked before training preparation:

- Train: `914` images, `768` Pothole instances, `637` empty negative labels.
- Validation: `161` images, `159` Pothole instances, `110` empty negative labels.
- Total: `1,075` images, `927` Pothole instances, and `1,075` matching label files.
- Corrupt images: `0`.
- Missing or orphan labels: `0`.
- Invalid class IDs or bounding boxes: `0`.
- Cross-split duplicate image content: `0`.
- Mapping: exactly `{0: pothole}`.

The guarded training implementation is `scripts/train.py`. It uses the local
`models/pretrained/yolo11n.pt` checkpoint and enforces the CPU pilot configuration:

```text
device=cpu, workers=0, batch=2, imgsz=512, cache=False,
amp=False, torch_threads=4, epochs=5
```

The command requires `--confirm`, so merely opening help or running it without approval does
not start training. New runs write configuration, Ultralytics logs, `results.csv`, plots,
checkpoints, and a JSON summary under `outputs/training/`. The `--resume` option uses a saved
`weights/last.pt` checkpoint.

Planning estimate for the five-epoch pilot: approximately `30 minutes to 2 hours` on this
CPU, with several gigabytes of active RAM and roughly `0.5-2 GB` of run artifacts. These are
estimates, not measured performance results. The pilot can establish CPU feasibility,
checkpoint saving, and rough runtime; it cannot establish reliable accuracy or mAP.

To stop safely, press `Ctrl+C` once in the training PowerShell window. Preserve any
`weights/last.pt` file so the run can be resumed later. The beginner procedure and exact
commands are in `docs/training.md`.

Approved pilot command (executed on November 4, 2026):

```powershell
Set-Location 'C:\Users\Mohammed_Thayyab\Desktop\CraftMen'
$Python = '.\.venv\Scripts\python.exe'
& $Python scripts\train.py `
  --model models\pretrained\yolo11n.pt `
  --data configs\dataset.yaml `
  --run-dir outputs\training\cpu_pilot_5ep `
  --epochs 5 `
  --batch 2 `
  --imgsz 512 `
  --workers 0 `
  --torch-threads 4 `
  --confirm
```

This command was approved and completed. No additional training run was started.

## Phase 4 pilot result

The approved CPU-only pilot completed all `5/5` epochs with the requested configuration:

```text
device=cpu, batch=2, imgsz=512, workers=0, cache=False,
amp=False, torch_threads=4, epochs=5, seed=42
```

- Preflight confirmed that the processed dataset and `models/pretrained/yolo11n.pt` existed,
  the requested output directory was empty, and CUDA was unavailable.
- The console showed one automatic Ultralytics asset download of approximately `755.1 KB`
  during plotting setup; no additional model weights or dataset were downloaded.
- `results.csv` contains exactly five epoch rows. Its final cumulative training time is
  `2,202.79 seconds` (`36 minutes 42.79 seconds`). This is the recorded Ultralytics epoch
  time; the measured artifact wall-clock interval was `2,304.41 seconds` (`38 minutes
  24.41 seconds`), including startup and final summary writing.
- Final validation values recorded by Ultralytics were precision `0.34627`, recall `0.26415`,
  mAP50 `0.23390`, and mAP50-95 `0.07730`. These are measurements from this five-epoch pilot,
  not a claim of production accuracy or generalization.
- Final training losses recorded were box `1.22460`, class `1.72984`, and DFL `1.29600`.
- The saved `best.pt` and `last.pt` checkpoints both load on CPU and expose `{0: pothole}`.
  Their SHA-256 hashes are respectively
  `E0D2E7DD2DCEA3478470D2540BE1965994D4CE6B0FAEDF9B69367B5BFA603258` and
  `9C4C831B8C7E2C69DFA00F09656F4372A4CEF93667BDD9F5292B0A278990E24C`.
- The original pretrained checkpoint remains unchanged with SHA-256
  `0EBBC80D4A7680D14987A577CD21342B65ECFD94632BD9A8DA63AE6417644EE1`.
- No peak RAM or CPU-utilization measurement was captured. The console reported `GPU_mem=0G`
  because this run used CPU only; final validation speed was `2.3 ms` preprocessing,
  `132.1 ms` inference, and `2.1 ms` postprocessing per image.
- Ultralytics initially resolved the relative project path below its `runs/detect` directory.
  The artifacts were copied, not moved, into the requested `outputs/training/cpu_pilot_5ep`
  directory, and the original generated directory remains preserved. `scripts/train.py` now
  resolves the run directory and project path absolutely for future runs.

## Phase 5 evaluation and sample inference

The Phase 5 preflight passed before evaluation. The checkpoint, dataset configuration, and
validation labels were checked without modifying the checkpoint or original dataset:

- Checkpoint: `outputs/training/cpu_pilot_5ep/weights/best.pt`
- Checkpoint SHA-256: `E0D2E7DD2DCEA3478470D2540BE1965994D4CE6B0FAEDF9B69367B5BFA603258`
- CPU load: passed; model device was `cpu` and CUDA was unavailable
- Class mapping: exactly `{0: pothole}` in both the checkpoint and `configs/dataset.yaml`
- Validation split: `161` images and `161` label files under
  `data/processed/curated_rgb_pothole/`; no missing or orphan labels
- Dataset preflight report: `outputs/reports/phase5_preflight_final_20261104.json`

### Validation evaluation

Evaluation used the existing validation split only. It did not evaluate the training split,
and the project has no independent test image directory. The exact command was:

```powershell
Set-Location 'C:\Users\Mohammed_Thayyab\Desktop\craftmen'
$Python = '.\.venv\Scripts\python.exe'
& $Python scripts\evaluate.py `
  --model outputs\training\cpu_pilot_5ep\weights\best.pt `
  --data configs\dataset.yaml `
  --split val `
  --output-dir outputs\evaluation\phase5_validation_20261104_final `
  --device cpu `
  --batch 2 `
  --imgsz 512 `
  --workers 0 `
  --torch-threads 4
```

Configured settings were `device=cpu`, `torch_threads=4`, `torch_interop_threads=1`,
`batch=2`, `imgsz=512`, `workers=0`, `cache=False`, `amp=False`, and `plots=True`.
The measured validation results were:

| Metric | Measured value |
|---|---:|
| Precision (Box) | `0.3470135631` |
| Recall (Box) | `0.2641509434` |
| mAP50 (Box) | `0.2337638550` |
| mAP50-95 (Box) | `0.0772798236` |

The evaluation took `30.174` seconds. These are validation metrics on the existing project
validation split, not independent test-set performance or a production-accuracy estimate.
The summary and plots are in `outputs/evaluation/phase5_validation_20261104_final/`, with
the measured values recorded in `evaluation_summary.json`.

### Validation sample inference

Five validation images were selected without changing the dataset: one negative image and
four images with ground-truth pothole boxes. The original files remain in the dataset; copies
used as inference inputs are in `outputs/inference/phase5_validation_samples_20261104_final/selected_inputs/`.

Selected filenames:

- `crack_124_jpg.rf.27316e9cb32311b5e0d1a7ec81c6b166.jpg` â€” `0` ground-truth boxes
- `Pothole_119_jpg.rf.e18fc01e9be43ac7c774c2e98688a7bf.jpg` â€” `1` ground-truth box
- `Pothole_246_jpg.rf.53a616f924d5e16d31d44cbd37289c3c.jpg` â€” `2` ground-truth boxes
- `Pothole_339_jpg.rf.29caaf047720c49bc462b3893981074e.jpg` â€” `1` ground-truth box
- `Surface_208_jpg.rf.2a2058bca92cdfb5d871d01f749e071d.jpg` â€” `2` ground-truth boxes

The exact inference command was:

```powershell
& $Python scripts\infer.py `
  --model outputs\training\cpu_pilot_5ep\weights\best.pt `
  --input outputs\inference\phase5_validation_samples_20261104_final\selected_inputs `
  --dataset configs\dataset.yaml `
  --output-dir outputs\inference\phase5_validation_samples_20261104_final\predictions `
  --results-json outputs\inference\phase5_validation_samples_20261104_final\detections.json `
  --conf 0.25 `
  --imgsz 512 `
  --torch-threads 4
```

Inference used CPU, `imgsz=512`, confidence threshold `0.25`, and four Torch threads. It
processed all five selected images and wrote annotated images with model confidence scores
and bounding boxes, when present, to
`outputs/inference/phase5_validation_samples_20261104_final/predictions/`. The JSON record
is `outputs/inference/phase5_validation_samples_20261104_final/detections.json`, and the
input manifest is `outputs/inference/phase5_validation_samples_20261104_final/selected_images.txt`.

### Prediction review

The environment supports local image inspection. All five saved prediction images were
inspected, along with the comparison overlays in
`outputs/inference/phase5_validation_samples_20261104_final/review/comparison_contact_sheet.jpg`.
Ground-truth boxes were compared with predictions at IoU `>= 0.5`; the review summary is
`outputs/inference/phase5_validation_samples_20261104_final/review/review_summary.json`.

For this five-image sample, the comparison established:

- Ground-truth boxes: `6`
- Predicted boxes at confidence `>= 0.25`: `0`
- Matched detections at IoU `>= 0.5`: `0`
- Missed ground-truth boxes: `6` across `Pothole_119`, `Pothole_246`, `Pothole_339`, and `Surface_208`
- False-positive predictions: `0`
- Negative sample result: `crack_124...` had no ground-truth box and no prediction

No correct pothole detection was established in this five-image sample, and no false
positive was observed in it. These findings are sample-level observations and do not replace
the full validation metrics. Bounding boxes are detection annotations only; they do not
support conclusions about pothole depth, physical dimensions, or overall road condition.

No additional training, resume operation, extended experiment, or
application development was performed in Phase 5.

## Phase 6 severity assessment

Phase 6 implements a prototype visual severity assessment module for detected potholes.
It estimates visual severity using 2D bounding-box dimensions and image coverage area without
retraining YOLO or modifying model checkpoints.

- **Configuration**: `configs/severity.yaml` specifies provisional demonstration thresholds.
- **Core Module**: `src/pothole_system/severity/calculator.py` implements:
  - Bounding box width, height, and pixel area calculations.
  - Normalized width, height, and normalized area ratios relative to total image resolution.
  - Severity scoring: `severity_score = min(100.0, (normalized_area / 0.10) * 100.0)`.
  - Severity classification: `LOW` (score < 25), `MEDIUM` (25 <= score < 60), `HIGH` (score >= 60).
  - Defensive input validation (bounds, reversed coordinates, NaN/Inf, non-numeric values).
  - Overall visual maintenance indicator derivation (`NO_DETECTIONS`, `LOW`, `MEDIUM`, `HIGH`).
- **Batch Processing CLI**: `scripts/assess_severity.py` processes detection JSON files, reads image
  dimensions, performs validation, and writes `severity_results.json` and `severity_summary.json`.
- **Outputs**:
  - `outputs/severity/phase6_assessment_20261113_verified/` (Phase 5 detection run).
  - `outputs/severity/ground_truth_demonstration/` (validation ground-truth demonstration).
- **Documentation**: `docs/severity_assessment.md`.
- **Explicit Limitations**: Bounding-box area is a 2D camera-frame heuristic only. It does not
  measure pothole depth, volume, true physical dimensions, or structural road pavement distress.

## Phase 7 geo-spatial road maintenance mapping

Phase 7 implements the geo-spatial data pipeline, persistence, spatial clustering, and interactive mapping.
It operates without fabricating GPS coordinates and preserves audit provenance for all records.

- **Configuration**: `configs/geospatial.yaml` specifies clustering radius, database path, and bounds.
- **Core Modules**:
  - `src/pothole_system/geospatial/extractor.py`: EXIF GPS extraction with DMS-to-DD conversion, coordinate range validation, and manual verified CSV ingestion (`GPSExtractor`, `GPSCoordinate`).
  - `src/pothole_system/geospatial/clustering.py`: Great-circle spatial clustering using the Haversine formula (`cluster_potholes`, `SpatialCluster`).
  - `src/pothole_system/geospatial/geojson_exporter.py`: RFC 7946 GeoJSON FeatureCollection export (`[lon, lat]` Point geometry) and separate `missing_gps_report.json`.
  - `src/pothole_system/geospatial/map_visualizer.py`: Standalone Leaflet.js HTML map with color-coded severity markers (Red/Amber/Green), popups, cluster overlays, and empty-state handling.
  - `src/pothole_system/storage/database.py`: Parameterized SQLite storage with unique constraints and geographic indexes (`PotholeDatabase`, `PotholeRecord`).
- **CLI Scripts**:
  - `scripts/build_geospatial_dataset.py`: Primary orchestrator combining detections, severities, GPS, DB, GeoJSON, clustering, and map.
  - `scripts/extract_gps.py`: Standalone EXIF/manual GPS inspector.
  - `scripts/export_geojson.py`: SQLite-to-GeoJSON export utility.
  - `scripts/generate_map.py`: Standalone Leaflet map generation tool.
- **Outputs**:
  - `outputs/geospatial/phase7_verified_model_run/` (Verified model run with honest empty-state handling).
  - `outputs/geospatial/phase7_ground_truth_demonstration/` (Demonstration run with verified manual GPS coordinates).
  - `data/pothole_geospatial.db` (SQLite database).
- **Documentation**: `docs/geospatial_mapping.md`.
- **Explicit Limitations**: Geographic clustering is a spatial proximity grouping heuristic. It does
  not measure traffic density, road hierarchy, or municipal repair schedules.

## Validation and tests

- `scripts/prepare_dataset.py` validates image readability, matching labels, orphan labels,
  YOLO class IDs, normalized boxes, duplicate stems, and duplicate image content across splits.
- `tests/test_dataset_validation.py` covers valid data, invalid boxes/classes, missing and
  orphan labels, duplicate image content, Pascal VOC conversion, and Curated RGB class
  filtering.
- The artifact test now allows only the approved `yolo11n.pt` checkpoint and rejects
  additional pretrained model files.
- `tests/test_training.py` covers CPU pilot configuration, dataset YAML checks, training
  configuration JSON, resume path handling, and training summary files.
- `tests/test_evaluation.py` covers evaluation configuration, CPU validation, input verification, and IoU matching.
- `tests/test_inference.py` covers output formatting, input resolution, model class mapping guards, and argument bounds.
- `tests/test_severity.py` covers small/medium/large boxes, normalized area, score boundaries, LOW/MEDIUM/HIGH classification, multiple detections, empty detections, reversed/out-of-bounds/NaN/Inf coordinates, confidence validation, and batch JSON exports.
- `tests/test_geospatial.py` covers EXIF GPS extraction, DMS-to-DD conversion, manual CSV parsing, SQLite storage, GeoJSON RFC 7946 compliance, Haversine clustering, and Leaflet map generation.
- Final dataset validator result: `DATASET VALIDATION: PASS` with `914` train images, `161`
  validation images, and no test images.
- Independent verification run (2026-11-13): `outputs/evaluation/phase5_validation_20261113_verified/`
  and sample review `outputs/inference/phase5_validation_samples_20261113_verified/` via `scripts/review_samples.py`.
- Final project test result after Phase 7: `77 passed in 5.63s`.
- Environment verification result: `ENVIRONMENT CHECK: PASS`.
- Phase 5 dataset validator report: `outputs/reports/phase5_final_dataset_validation_20261104.json` (re-verified clean).

## Attribution requirement

The source is distributed under `CC BY 4.0`. Future academic reports should credit the
dataset authors and Mendeley record `10.17632/s3k75x9zf4.2`, link the `CC BY 4.0` license, and
state that this project retained only `Pothole` and remapped source class ID `1` to project
class ID `0`. CC BY 4.0 requires attribution but does not impose ShareAlike.

## Beginner commands

Run from PowerShell in the project folder:

```powershell
Set-Location 'C:\Users\Mohammed_Thayyab\Desktop\CraftMen'
$Python = '.\.venv\Scripts\python.exe'

& $Python scripts\prepare_dataset.py validate `
  --root data\processed\curated_rgb_pothole `
  --class-count 1 `
  --allow-missing-labels-for test `
  --allow-missing-splits test `
  --json-report outputs\reports\curated_rgb_pothole_validation.json

& $Python -m pytest -q
```

Do not start additional training or extended experiments without approval. Do not modify or
delete the original dataset or pretrained checkpoint.

## Phase 8 end-to-end system integration

Phase 8 was completed on 2026-11-13.

### What was built

- **FastAPI backend** (`backend/`): 6 API endpoints with Pydantic schemas, CORS middleware, lifespan-based model loading, and parameterised SQLite queries. No stack traces exposed to callers.
- **POST /api/upload**: Full pipeline — validate file, run YOLO11n inference on CPU, calculate severity, extract GPS, store record, return structured response with mandatory disclaimer.
- **GET endpoints**: health, paginated detections with severity filter, single detection by ID, GeoJSON FeatureCollection (GPS-valid records only), spatial clusters, dashboard statistics.
- **React frontend** (`frontend/`): Vite + React SPA with 4 pages (Dashboard, Upload, Records, Map) and reusable SeverityBadge and Disclaimer components.
- **Leaflet map**: Shows empty-state message when no GPS records exist — never shows fabricated coordinates.
- **15 async backend tests** (`tests/test_backend.py`) using httpx.AsyncClient + pytest-asyncio with clean dependency injection overrides.
- **pytest.ini**: asyncio_mode = auto.
- **Startup scripts**: `scripts/start_backend.ps1`, `scripts/start_frontend.ps1`.
- **Documentation**: `docs/system_integration.md`.

### Test result

Final test count: **94 passed** (77 Phases 1-7 + 15 Phase 8 backend).

### Checkpoint verification

- `models/pretrained/yolo11n.pt`: SHA-256 `0ebbc80d4a7680d14987a577cd21342b65ecfd94632bd9a8da63ae6417644ee1` — unchanged.
- `outputs/training/cpu_pilot_5ep/weights/best.pt`: SHA-256 `e0d2e7dd2dcea3478470d2540be1965994d4ce6b0faedf9b69367b5bfa603258` — unchanged.

### Known limitations documented

- CPU-only inference: 2–10 s per image on Intel i7-8665U.
- 5-epoch pilot model: Precision 0.347, Recall 0.264, mAP50 0.234.
- Dataset images have 0 EXIF GPS keys — Map page shows empty state for these.
- OpenStreetMap tiles require internet connection.
- API intended for local development only (no authentication).