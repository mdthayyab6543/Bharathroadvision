from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.pothole_system.geospatial.clustering import cluster_potholes
from src.pothole_system.geospatial.map_visualizer import generate_leaflet_map_html
from src.pothole_system.storage.database import PotholeDatabase


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description='Generate Leaflet.js interactive map HTML.')
    parser.add_argument('--geojson', type=Path, default=None, help='input GeoJSON file')
    parser.add_argument('--db-path', type=Path, default=None, help='input SQLite database path')
    parser.add_argument('--output-html', type=Path, required=True, help='target HTML output file path')
    parser.add_argument('--cluster-radius', type=float, default=50.0, help='clustering radius in meters')
    args = parser.parse_args(argv)

    records: list[dict[str, object]] = []

    if args.geojson and args.geojson.is_file():
        data = json.loads(args.geojson.read_text(encoding='utf-8'))
        for f in data.get('features', []):
            coords = f.get('geometry', {}).get('coordinates', [0, 0])
            props = f.get('properties', {})
            records.append({
                'latitude': coords[1],
                'longitude': coords[0],
                'gps_status': 'VALID',
                'image_filename': props.get('image_filename'),
                'detection_id': props.get('detection_id'),
                'severity_category': props.get('severity_category'),
                'severity_score': props.get('severity_score'),
                'confidence': props.get('confidence'),
                'gps_source': props.get('gps_source'),
                'captured_at': props.get('captured_at'),
            })
    elif args.db_path and args.db_path.is_file():
        db = PotholeDatabase(args.db_path)
        records = db.get_geolocated_records()
    else:
        print('ERROR: either --geojson or --db-path must be provided and exist', file=sys.stderr)
        return 2

    clusters = cluster_potholes(records, radius_meters=args.cluster_radius)
    out_map = generate_leaflet_map_html(records, clusters=clusters, output_html_path=args.output_html)
    print(f'Map visualization generated at: {out_map}')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
