from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.pothole_system.geospatial.extractor import GPSExtractor


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description='Extract EXIF GPS metadata from an image or directory.')
    parser.add_argument('--input', type=Path, required=True, help='image file or directory of images')
    parser.add_argument('--manual-csv', type=Path, default=None, help='optional verified manual GPS CSV')
    parser.add_argument('--output-json', type=Path, default=None, help='save extraction report to JSON')
    args = parser.parse_args(argv)

    manual_lookup = None
    if args.manual_csv and args.manual_csv.is_file():
        manual_lookup = GPSExtractor.parse_manual_csv(args.manual_csv)

    images: list[Path] = []
    if args.input.is_file():
        images = [args.input]
    elif args.input.is_dir():
        images = sorted([p for p in args.input.rglob('*') if p.suffix.lower() in ('.jpg', '.jpeg', '.png')])
    else:
        print(f'ERROR: input path does not exist: {args.input}', file=sys.stderr)
        return 2

    results: list[dict[str, object]] = []
    for img_p in images:
        coord = GPSExtractor.resolve_gps(img_p, manual_lookup=manual_lookup)
        rec = {
            'image': img_p.as_posix(),
            'filename': img_p.name,
            'status': coord.status.value,
            'source': coord.source,
            'latitude': coord.latitude,
            'longitude': coord.longitude,
            'altitude': coord.altitude,
            'captured_at': coord.captured_at,
            'error': coord.error_message,
        }
        results.append(rec)
        print(f"{img_p.name}: Status={coord.status.value}, Lat={coord.latitude}, Lon={coord.longitude}, Source={coord.source}")

    if args.output_json:
        args.output_json.parent.mkdir(parents=True, exist_ok=True)
        args.output_json.write_text(json.dumps({'results': results}, indent=2), encoding='utf-8')
        print(f'Report written to: {args.output_json}')

    return 0


if __name__ == '__main__':
    raise SystemExit(main())
