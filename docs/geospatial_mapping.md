# Phase 7: Geo-Spatial Road Maintenance Mapping

This document details the architecture, implementation, and verification of **Phase 7: Geo-Spatial Road Maintenance Mapping System**.

---

## 1. Overview and Objectives

Phase 7 connects computer vision detections (Phase 5) and visual severity scores (Phase 6) to real-world geographic coordinates. It provides a full spatial pipeline:
1. **GPS Extraction**: Extracting EXIF geolocation metadata from road survey images when available.
2. **Verified Manual Ingestion**: Supporting verified manual GPS CSV files with audit trails.
3. **Relational Database Storage**: Persisting detections, severities, coordinates, and metadata in SQLite.
4. **GeoJSON Export**: Formatting geolocated potholes into standardized GeoJSON FeatureCollections for GIS analysis.
5. **Spatial Hotspot Clustering**: Grouping nearby defects into maintenance clusters using the Haversine formula.
6. **Interactive Map Visualization**: Generating standalone Leaflet.js HTML maps with severity color-coded markers and cluster overlays.

---

## 2. GPS Metadata Extraction & Coordinate Conversion

### 2.1 EXIF Metadata Ingestion
The extraction module [extractor.py](file:///C:/Users/Mohammed_Thayyab/Desktop/craftmen/src/pothole_system/geospatial/extractor.py) inspects image EXIF IFD tags (`GPSInfo`):
- `GPSLatitude` (degrees, minutes, seconds)
- `GPSLatitudeRef` (`N` or `S`)
- `GPSLongitude` (degrees, minutes, seconds)
- `GPSLongitudeRef` (`E` or `W`)
- `GPSAltitude` & `GPSAltitudeRef` (height relative to sea level)
- `GPSDateStamp` & `GPSTimeStamp` (UTC capture time)

### 2.2 Degrees, Minutes, Seconds (DMS) to Decimal Degrees (DD)
Coordinates stored as DMS rationals are converted using:
$$\text{Decimal Degrees} = \text{Degrees} + \frac{\text{Minutes}}{60.0} + \frac{\text{Seconds}}{3600.0}$$

If the direction reference is South (`S`) or West (`W`), the coordinate is negated:
$$\text{DD} = -\text{DD} \quad \text{if reference} \in \{\text{'S'}, \text{'W'}\}$$

### 2.3 Coordinate Validation & Range Checking
Extracted coordinates must satisfy standard WGS84 geographic limits:
$$-90.0 \le \text{Latitude} \le 90.0$$
$$-180.0 \le \text{Longitude} \le 180.0$$

Any coordinate outside this range, containing NaN/$\infty$, or missing direction references is rejected and cataloged as `INVALID`.

### 2.4 Handling Missing GPS
If an image lacks EXIF data or GPS tags, the system **never** guesses coordinates or defaults to `(0, 0)`. It explicitly assigns:
$$\text{gps\_status} = \text{MISSING}$$
$$\text{latitude} = \text{None}, \quad \text{longitude} = \text{None}$$

---

## 3. Verified Manual GPS Input

When images have stripped EXIF (such as public web datasets or compressed dashcam footage), coordinates can be provided via a verified manual CSV file (e.g. [sample_manual_gps.csv](file:///C:/Users/Mohammed_Thayyab/Desktop/craftmen/data/sample_manual_gps.csv)).

### CSV Schema
```csv
image_filename,latitude,longitude,altitude,captured_at,coordinate_source,verified
Pothole_119_jpg.rf.e18fc01e9be43ac7c774c2e98688a7bf.jpg,12.971850,77.594720,921.2,2026-11-04 10:16:30 UTC,field_survey_team_alpha,true
```

### Ingestion Rules
1. `verified` must be explicitly `true`, `1`, or `yes`. Unverified rows are rejected.
2. `coordinate_source` must identify the surveying team or GPS logger.
3. Coordinates are tagged as `gps_source = manual_verified` to maintain complete audit provenance.

---

## 4. SQLite Storage

The SQLite database [pothole_geospatial.db](file:///C:/Users/Mohammed_Thayyab/Desktop/craftmen/data/pothole_geospatial.db) stores records with parameterized queries and protective constraints.

### Schema: `pothole_records`
```sql
CREATE TABLE IF NOT EXISTS pothole_records (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    image_filename TEXT NOT NULL,
    image_path TEXT,
    detection_id INTEGER NOT NULL DEFAULT 0,
    source_type TEXT NOT NULL DEFAULT 'model_prediction',
    bbox_x1 REAL,
    bbox_y1 REAL,
    bbox_x2 REAL,
    bbox_y2 REAL,
    confidence REAL,
    severity_score REAL,
    severity_category TEXT,
    latitude REAL,
    longitude REAL,
    altitude REAL,
    gps_source TEXT NOT NULL DEFAULT 'none',
    gps_status TEXT NOT NULL DEFAULT 'MISSING',
    captured_at TEXT,
    created_at TEXT NOT NULL,
    UNIQUE(image_filename, detection_id, source_type)
);

CREATE INDEX IF NOT EXISTS idx_pothole_geo ON pothole_records (latitude, longitude) WHERE latitude IS NOT NULL;
CREATE INDEX IF NOT EXISTS idx_pothole_severity ON pothole_records (severity_category);
CREATE INDEX IF NOT EXISTS idx_pothole_image ON pothole_records (image_filename);
```

---

## 5. GeoJSON Export Standard

Exported GeoJSON files strictly adhere to the RFC 7946 standard:
- Geometry type: `Point`.
- Coordinate ordering: `[longitude, latitude]` (NOT `[lat, lon]`).
- Only records with `gps_status == 'VALID'` are exported as map features.
- Records with missing or invalid GPS are excluded and written to a separate `missing_gps_report.json` audit file.

---

## 6. Spatial Hotspot Clustering

Nearby potholes are aggregated into maintenance clusters using great-circle distances computed via the Haversine formula:
$$d = 2 R \arcsin\left(\sqrt{\sin^2\left(\frac{\Delta \phi}{2}\right) + \cos(\phi_1)\cos(\phi_2)\sin^2\left(\frac{\Delta \lambda}{2}\right)}\right)$$
where $R = 6,371,000 \text{ meters}$.

### Cluster Attributes
- `cluster_id`: e.g. `cluster_001`
- `center_latitude` & `center_longitude`: Centroid of cluster points
- `total_detections`: Total potholes within the cluster
- `low_count`, `medium_count`, `high_count`: Breakdown by severity
- `radius_meters`: Configurable grouping radius (default 50.0 m)

> **Important Limitation**: Clustering is a geographic grouping heuristic. It does not measure road hierarchy, traffic volume, or structural sub-base damage.

---

## 7. Leaflet Interactive Map Visualization

The map generator [map_visualizer.py](file:///C:/Users/Mohammed_Thayyab/Desktop/craftmen/src/pothole_system/geospatial/map_visualizer.py) produces a standalone HTML file (`pothole_map.html`) utilizing Leaflet.js:
- **Marker Color Coding**:
  - `HIGH`: Red (`#dc2525`)
  - `MEDIUM`: Amber / Yellow (`#d97706`)
  - `LOW`: Green (`#28a745`)
- **Interactive Popups**: Show image filename, severity category, severity score, confidence, GPS source, and timestamp.
- **Cluster Overlays**: Renders semi-transparent dashed circle boundaries around grouped hotspots.
- **Empty-State Guard**: If 0 geolocated records exist, displays a clean alert card informing the user that GPS metadata was absent and no fake coordinates were generated.

---

## 8. Command-Line Instructions

Run from PowerShell in the project directory:

```powershell
Set-Location 'C:\Users\Mohammed_Thayyab\Desktop\CraftMen'
$Python = '.\.venv\Scripts\python.exe'

# 1. Run complete Geo-Spatial Pipeline on Phase 6 model detections (verifies empty EXIF handling):
& $Python scripts\build_geospatial_dataset.py `
  --severity-json outputs\severity\phase6_assessment_20261113_verified\severity_results.json `
  --output-dir outputs\geospatial\phase7_verified_model_run `
  --db-path data\pothole_geospatial.db

# 2. Run Geo-Spatial Pipeline on ground-truth samples with verified manual GPS coordinates:
& $Python scripts\build_geospatial_dataset.py `
  --severity-json outputs\severity\ground_truth_demonstration\severity_results.json `
  --manual-gps-csv data\sample_manual_gps.csv `
  --source-type ground_truth_annotation `
  --output-dir outputs\geospatial\phase7_ground_truth_demonstration `
  --db-path data\pothole_geospatial.db `
  --cluster-radius 50.0

# 3. Extract GPS metadata standalone from an image or folder:
& $Python scripts\extract_gps.py --input data\processed\curated_rgb_pothole\images\val

# 4. Export GeoJSON from SQLite database:
& $Python scripts\export_geojson.py `
  --db-path data\pothole_geospatial.db `
  --output-geojson outputs\geospatial\exported_potholes.geojson

# 5. Generate interactive Leaflet map standalone from GeoJSON:
& $Python scripts\generate_map.py `
  --geojson outputs\geospatial\phase7_ground_truth_demonstration\potholes.geojson `
  --output-html outputs\geospatial\phase7_ground_truth_demonstration\pothole_map.html
```

---

## 9. Verification and Test Results

The test suite in [tests/test_geospatial.py](file:///C:/Users/Mohammed_Thayyab/Desktop/craftmen/tests/test_geospatial.py) verifies:
- EXIF extraction, DMS-to-DD conversion, North/South/East/West signs.
- Missing and corrupted EXIF metadata handling.
- Manual CSV parsing, verification gates, and range validation.
- SQLite database creation, duplicate prevention, and parameterized querying.
- GeoJSON coordinate ordering (`[lon, lat]`) and missing point exclusions.
- Haversine distance and spatial clustering radius grouping.
- Leaflet map empty-state and active marker generation.

Test command:
```powershell
& $Python -m pytest -q
```
Result: **77 passed in 5.63s** (0 failures).
