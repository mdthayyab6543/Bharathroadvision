from __future__ import annotations

import argparse
from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.pothole_system.geospatial.geojson_exporter import (
    export_geojson,
    export_missing_gps_report,
)
from src.pothole_system.storage.database import PotholeDatabase


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description='Export pothole records from SQLite DB to GeoJSON.')
    parser.add_argument(
        '--db-path',
        type=Path,
        default=PROJECT_ROOT / 'data' / 'pothole_geospatial.db',
        help='SQLite database path',
    )
    parser.add_argument('--output-geojson', type=Path, required=True, help='target GeoJSON output path')
    parser.add_argument('--missing-report', type=Path, default=None, help='optional missing GPS report JSON path')
    args = parser.parse_args(argv)

    if not args.db_path.is_file():
        print(f'ERROR: database does not exist: {args.db_path}', file=sys.stderr)
        return 2

    db = PotholeDatabase(args.db_path)
    geolocated = db.get_geolocated_records()
    missing = db.get_missing_gps_records()

    export_geojson(geolocated, args.output_geojson)
    print(f'Exported {len(geolocated)} geolocated features to: {args.output_geojson}')

    if args.missing_report:
        export_missing_gps_report(missing, args.missing_report)
        print(f'Exported missing GPS report ({len(missing)} records) to: {args.missing_report}')

    return 0


if __name__ == '__main__':
    raise SystemExit(main())
