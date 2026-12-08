from __future__ import annotations

from datetime import datetime, timezone
import json
from pathlib import Path
from typing import Any, Sequence


def export_geojson(
    records: Sequence[dict[str, Any]],
    output_path: Path | str,
) -> Path:
    '''Exports valid geolocated records to a standard GeoJSON FeatureCollection.'''
    path = Path(output_path).resolve()
    path.parent.mkdir(parents=True, exist_ok=True)

    features: list[dict[str, Any]] = []

    for rec in records:
        lat = rec.get('latitude')
        lon = rec.get('longitude')
        status = rec.get('gps_status')

        # Only export valid points
        if status != 'VALID' or lat is None or lon is None:
            continue

        feature = {
            'type': 'Feature',
            'geometry': {
                'type': 'Point',
                # GeoJSON coordinates MUST be [longitude, latitude]
                'coordinates': [float(lon), float(lat)],
            },
            'properties': {
                'id': rec.get('id'),
                'image_filename': rec.get('image_filename'),
                'detection_id': rec.get('detection_id'),
                'source_type': rec.get('source_type', 'model_prediction'),
                'confidence': rec.get('confidence'),
                'severity_score': rec.get('severity_score'),
                'severity_category': rec.get('severity_category'),
                'altitude': rec.get('altitude'),
                'gps_source': rec.get('gps_source'),
                'captured_at': rec.get('captured_at'),
            },
        }
        features.append(feature)

    feature_collection = {
        'type': 'FeatureCollection',
        'metadata': {
            'generated_at_utc': datetime.now(timezone.utc).isoformat(),
            'total_features': len(features),
            'coordinate_format': 'WGS84 [longitude, latitude]',
            'disclaimer': (
                'Prototype visual severity coordinates. Does not replace certified '
                'engineering road maintenance assessments.'
            ),
        },
        'features': features,
    }

    path.write_text(json.dumps(feature_collection, indent=2), encoding='utf-8')
    return path


def export_missing_gps_report(
    records: Sequence[dict[str, Any]],
    output_path: Path | str,
) -> Path:
    '''Exports a separate JSON audit report for records lacking valid coordinates.'''
    path = Path(output_path).resolve()
    path.parent.mkdir(parents=True, exist_ok=True)

    missing_items: list[dict[str, Any]] = []
    for rec in records:
        lat = rec.get('latitude')
        lon = rec.get('longitude')
        status = rec.get('gps_status')

        if status != 'VALID' or lat is None or lon is None:
            missing_items.append({
                'id': rec.get('id'),
                'image_filename': rec.get('image_filename'),
                'detection_id': rec.get('detection_id'),
                'source_type': rec.get('source_type'),
                'severity_category': rec.get('severity_category'),
                'gps_status': status or 'MISSING',
                'gps_source': rec.get('gps_source', 'none'),
                'reason': 'EXIF GPS tags missing or unverified manual coordinate',
            })

    report = {
        'generated_at_utc': datetime.now(timezone.utc).isoformat(),
        'total_missing_records': len(missing_items),
        'statement': (
            'In accordance with project integrity requirements, missing GPS coordinates '
            'are recorded as MISSING and never fabricated.'
        ),
        'missing_records': missing_items,
    }

    path.write_text(json.dumps(report, indent=2), encoding='utf-8')
    return path
