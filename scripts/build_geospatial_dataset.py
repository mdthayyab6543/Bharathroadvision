from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import sys
from typing import Any

import yaml

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.pothole_system.geospatial.clustering import cluster_potholes
from src.pothole_system.geospatial.extractor import (
    GPSCoordinate,
    GPSExtractor,
    GPSStatus,
)
from src.pothole_system.geospatial.geojson_exporter import (
    export_geojson,
    export_missing_gps_report,
)
from src.pothole_system.geospatial.map_visualizer import generate_leaflet_map_html
from src.pothole_system.storage.database import PotholeDatabase, PotholeRecord

DEFAULT_CONFIG_PATH = PROJECT_ROOT / 'configs' / 'geospatial.yaml'
DEFAULT_SEVERITY_JSON = (
    PROJECT_ROOT
    / 'outputs'
    / 'severity'
    / 'phase6_assessment_20261113_verified'
    / 'severity_results.json'
)


def run_geospatial_pipeline(
    severity_json: Path,
    manual_gps_csv: Path | None = None,
    output_dir: Path | None = None,
    db_path: Path | None = None,
    config_yaml: Path = DEFAULT_CONFIG_PATH,
    cluster_radius: float = 50.0,
    source_type: str = 'model_prediction',
    overwrite: bool = False,
) -> dict[str, Any]:
    if not severity_json.is_file():
        raise FileNotFoundError(f'severity JSON does not exist: {severity_json}')

    config: dict[str, Any] = {}
    if config_yaml.is_file():
        config = yaml.safe_load(config_yaml.read_text(encoding='utf-8')) or {}

    if output_dir is None:
        timestamp = datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')
        output_dir = PROJECT_ROOT / 'outputs' / 'geospatial' / f'run_{timestamp}'

    output_dir = output_dir.resolve()
    if output_dir.exists() and not overwrite:
        raise FileExistsError(f'output directory already exists: {output_dir}. Choose a new directory.')
    output_dir.mkdir(parents=True, exist_ok=True)

    if db_path is None:
        configured_db = config.get('database', {}).get('default_db_path', 'data/pothole_geospatial.db')
        db_path = PROJECT_ROOT / configured_db
    db_path = db_path.resolve()

    # Manual GPS lookup
    manual_lookup: dict[str, GPSCoordinate] = {}
    if manual_gps_csv is not None and manual_gps_csv.is_file():
        manual_lookup = GPSExtractor.parse_manual_csv(manual_gps_csv)

    severity_data = json.loads(severity_json.read_text(encoding='utf-8'))
    image_results = severity_data.get('results', [])

    db = PotholeDatabase(db_path)
    records_to_insert: list[PotholeRecord] = []

    total_images = len(image_results)
    images_with_valid_gps = 0
    images_with_missing_gps = 0

    for item in image_results:
        image_str = str(item.get('image_id', 'unknown'))
        image_path = Path(image_str)
        if not image_path.is_absolute():
            candidate = PROJECT_ROOT / image_path
            if candidate.is_file():
                image_path = candidate

        coord = GPSExtractor.resolve_gps(image_path, manual_lookup=manual_lookup)

        if coord.status == GPSStatus.VALID:
            images_with_valid_gps += 1
        else:
            images_with_missing_gps += 1

        detections = item.get('detections', [])
        # If there are no detections in this image, we can optionally record an image-level entry if needed,
        # but pothole_records table stores detected pothole instances.
        for det in detections:
            bbox = det.get('bbox_xyxy', [0, 0, 0, 0])
            record = PotholeRecord(
                image_filename=Path(image_str).name,
                image_path=image_str,
                detection_id=int(det.get('detection_index', 0)),
                source_type=source_type,
                bbox_x1=float(bbox[0]) if len(bbox) > 0 else None,
                bbox_y1=float(bbox[1]) if len(bbox) > 1 else None,
                bbox_x2=float(bbox[2]) if len(bbox) > 2 else None,
                bbox_y2=float(bbox[3]) if len(bbox) > 3 else None,
                confidence=float(det['confidence']) if det.get('confidence') is not None else None,
                severity_score=float(det['severity_score']) if det.get('severity_score') is not None else None,
                severity_category=det.get('severity_category'),
                latitude=coord.latitude,
                longitude=coord.longitude,
                altitude=coord.altitude,
                gps_source=coord.source,
                gps_status=coord.status.value,
                captured_at=coord.captured_at,
            )
            records_to_insert.append(record)

    inserted_count = db.insert_batch(records_to_insert)

    # Get records relevant to this run (or all in DB)
    all_records = db.get_all_records()
    geolocated_records = [r for r in records_to_insert if r.gps_status == 'VALID' and r.latitude is not None]
    missing_records = [r for r in records_to_insert if r.gps_status != 'VALID' or r.latitude is None]

    # Convert to dict for exporters
    geo_dicts = [r.to_dict() for r in geolocated_records]
    missing_dicts = [r.to_dict() for r in missing_records]

    # Export GeoJSON
    geojson_path = output_dir / 'potholes.geojson'
    export_geojson(geo_dicts, geojson_path)

    # Export Missing GPS Report
    missing_report_path = output_dir / 'missing_gps_report.json'
    export_missing_gps_report(missing_dicts, missing_report_path)

    # Spatial clustering on geolocated records
    clusters = cluster_potholes(geo_dicts, radius_meters=cluster_radius)
    clusters_path = output_dir / 'spatial_clusters.json'
    clusters_payload = {
        'total_clusters': len(clusters),
        'radius_meters': cluster_radius,
        'clusters': [c.to_dict() for c in clusters],
    }
    clusters_path.write_text(json.dumps(clusters_payload, indent=2), encoding='utf-8')

    # Generate Map
    map_path = output_dir / 'pothole_map.html'
    generate_leaflet_map_html(geo_dicts, clusters=clusters, output_html_path=map_path)

    summary = {
        'generated_at_utc': datetime.now(timezone.utc).isoformat(),
        'source_severity_json': severity_json.as_posix(),
        'manual_gps_csv': manual_gps_csv.as_posix() if manual_gps_csv else None,
        'database_path': db_path.as_posix(),
        'total_images_evaluated': total_images,
        'images_with_valid_gps': images_with_valid_gps,
        'images_with_missing_gps': images_with_missing_gps,
        'total_detections_processed': len(records_to_insert),
        'geolocated_records_count': len(geolocated_records),
        'missing_gps_records_count': len(missing_records),
        'total_clusters_formed': len(clusters),
        'cluster_radius_meters': cluster_radius,
        'outputs': {
            'database': db_path.as_posix(),
            'geojson': geojson_path.as_posix(),
            'missing_report': missing_report_path.as_posix(),
            'clusters': clusters_path.as_posix(),
            'map_html': map_path.as_posix(),
        },
        'limitations': {
            'depth_measured': False,
            'traffic_volume_measured': False,
            'repair_urgency_certified': False,
            'statement': (
                'Geo-spatial clusters and maintenance indicators are visual spatial grouping heuristics. '
                'They do not constitute an official municipal civil engineering inspection or repair order.'
            ),
        },
    }

    summary_path = output_dir / 'geospatial_summary.json'
    summary_path.write_text(json.dumps(summary, indent=2), encoding='utf-8')

    return summary


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description='Build Geo-Spatial Road Maintenance dataset, SQLite DB, GeoJSON, and Leaflet Map.'
    )
    parser.add_argument(
        '--severity-json',
        type=Path,
        default=DEFAULT_SEVERITY_JSON,
        help='path to Phase 6 severity_results.json',
    )
    parser.add_argument(
        '--manual-gps-csv',
        type=Path,
        default=None,
        help='optional CSV containing verified manual GPS coordinates',
    )
    parser.add_argument(
        '--output-dir',
        type=Path,
        default=None,
        help='directory to save geospatial outputs',
    )
    parser.add_argument(
        '--db-path',
        type=Path,
        default=None,
        help='SQLite database path (default from configs/geospatial.yaml)',
    )
    parser.add_argument(
        '--config',
        type=Path,
        default=DEFAULT_CONFIG_PATH,
        help='path to geospatial configuration YAML',
    )
    parser.add_argument(
        '--cluster-radius',
        type=float,
        default=50.0,
        help='spatial clustering radius in meters (default 50.0m)',
    )
    parser.add_argument(
        '--source-type',
        type=str,
        default='model_prediction',
        choices=('model_prediction', 'ground_truth_annotation', 'manual_entry'),
        help='provenance source type for detection records',
    )
    parser.add_argument(
        '--overwrite',
        action='store_true',
        help='allow overwriting existing output directory',
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)
    try:
        summary = run_geospatial_pipeline(
            severity_json=args.severity_json,
            manual_gps_csv=args.manual_gps_csv,
            output_dir=args.output_dir,
            db_path=args.db_path,
            config_yaml=args.config,
            cluster_radius=args.cluster_radius,
            source_type=args.source_type,
            overwrite=args.overwrite,
        )
        print('Geo-Spatial Pipeline Completed.')
        print(f"Total Detections:  {summary['total_detections_processed']}")
        print(f"Geolocated Valid:  {summary['geolocated_records_count']}")
        print(f"Missing GPS:       {summary['missing_gps_records_count']}")
        print(f"Clusters Formed:   {summary['total_clusters_formed']}")
        print(f"GeoJSON:           {summary['outputs']['geojson']}")
        print(f"Map Visualization: {summary['outputs']['map_html']}")
        return 0
    except Exception as exc:
        print(f'ERROR: {type(exc).__name__}: {exc}', file=sys.stderr)
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
