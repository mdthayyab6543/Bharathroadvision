from __future__ import annotations

import csv
from dataclasses import asdict, dataclass, field
from enum import Enum
import math
from pathlib import Path
from typing import Any, Sequence

from PIL import ExifTags, Image


class GPSStatus(str, Enum):
    VALID = 'VALID'
    MISSING = 'MISSING'
    INVALID = 'INVALID'


@dataclass
class GPSCoordinate:
    latitude: float | None = None
    longitude: float | None = None
    altitude: float | None = None
    source: str = 'none'  # 'exif', 'manual_verified', 'none'
    status: GPSStatus = GPSStatus.MISSING
    captured_at: str | None = None
    error_message: str | None = None
    details: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data['status'] = self.status.value
        return data


def _to_float(value: Any) -> float:
    if value is None:
        raise ValueError('value cannot be None')
    if hasattr(value, 'numerator') and hasattr(value, 'denominator'):
        if value.denominator == 0:
            raise ZeroDivisionError('denominator is zero')
        return float(value.numerator) / float(value.denominator)
    if isinstance(value, (int, float)):
        return float(value)
    if isinstance(value, tuple) and len(value) == 2:
        return float(value[0]) / float(value[1])
    return float(value)


def convert_dms_to_dd(dms: Sequence[Any], ref: str) -> float:
    if not isinstance(dms, (list, tuple)) or len(dms) != 3:
        raise ValueError(f'DMS must contain exactly 3 components (deg, min, sec), got {dms}')
    if not isinstance(ref, str) or ref.upper() not in ('N', 'S', 'E', 'W'):
        raise ValueError(f'invalid GPS direction reference: {ref}')

    deg = _to_float(dms[0])
    minute = _to_float(dms[1])
    sec = _to_float(dms[2])

    if not (math.isfinite(deg) and math.isfinite(minute) and math.isfinite(sec)):
        raise ValueError('DMS components must be finite numbers')

    dd = deg + (minute / 60.0) + (sec / 3600.0)
    if ref.upper() in ('S', 'W'):
        dd = -dd

    return round(dd, 7)


class GPSExtractor:
    '''Extracts and validates GPS metadata from image EXIF or verified manual CSV.'''

    @staticmethod
    def validate_coordinates(lat: float | None, lon: float | None) -> tuple[float, float]:
        if lat is None or lon is None:
            raise ValueError('latitude and longitude cannot be None')
        try:
            f_lat = float(lat)
            f_lon = float(lon)
        except (TypeError, ValueError) as exc:
            raise ValueError(f'coordinates must be numeric: lat={lat}, lon={lon}') from exc

        if not math.isfinite(f_lat) or not math.isfinite(f_lon):
            raise ValueError(f'coordinates must be finite: lat={lat}, lon={lon}')
        if not (-90.0 <= f_lat <= 90.0):
            raise ValueError(f'latitude must be between -90.0 and 90.0, got: {f_lat}')
        if not (-180.0 <= f_lon <= 180.0):
            raise ValueError(f'longitude must be between -180.0 and 180.0, got: {f_lon}')

        return round(f_lat, 7), round(f_lon, 7)

    @classmethod
    def extract_from_image(cls, image_path: Path | str) -> GPSCoordinate:
        path = Path(image_path)
        if not path.is_file():
            return GPSCoordinate(
                status=GPSStatus.MISSING,
                source='none',
                error_message=f'image file not found: {path}',
            )

        try:
            with Image.open(path) as img:
                exif = img.getexif()
                if not exif:
                    return GPSCoordinate(status=GPSStatus.MISSING, source='none')

                gps_info: dict[int, Any] | None = None
                if hasattr(ExifTags, 'IFD') and hasattr(ExifTags.IFD, 'GPSInfo'):
                    try:
                        gps_info = exif.get_ifd(ExifTags.IFD.GPSInfo)
                    except Exception:
                        gps_info = None

                if not gps_info:
                    for k, v in exif.items():
                        if ExifTags.TAGS.get(k) == 'GPSInfo' and isinstance(v, dict):
                            gps_info = v
                            break

                if not gps_info:
                    return GPSCoordinate(status=GPSStatus.MISSING, source='none')

                lat_dms = gps_info.get(2)  # GPSLatitude
                lat_ref = gps_info.get(1)  # GPSLatitudeRef
                lon_dms = gps_info.get(4)  # GPSLongitude
                lon_ref = gps_info.get(3)  # GPSLongitudeRef

                if not lat_dms or not lat_ref or not lon_dms or not lon_ref:
                    return GPSCoordinate(
                        status=GPSStatus.MISSING,
                        source='exif',
                        error_message='incomplete GPS EXIF tags',
                    )

                lat = convert_dms_to_dd(lat_dms, str(lat_ref))
                lon = convert_dms_to_dd(lon_dms, str(lon_ref))
                valid_lat, valid_lon = cls.validate_coordinates(lat, lon)

                alt_val = gps_info.get(6)  # GPSAltitude
                alt_ref = gps_info.get(5, 0)  # GPSAltitudeRef
                altitude: float | None = None
                if alt_val is not None:
                    try:
                        alt_float = _to_float(alt_val)
                        altitude = -alt_float if alt_ref == 1 else alt_float
                        altitude = round(altitude, 2)
                    except Exception:
                        altitude = None

                timestamp_val: str | None = None
                date_stamp = gps_info.get(29)  # GPSDateStamp
                time_stamp = gps_info.get(7)   # GPSTimeStamp
                if date_stamp and time_stamp:
                    try:
                        h = int(_to_float(time_stamp[0]))
                        m = int(_to_float(time_stamp[1]))
                        s = int(_to_float(time_stamp[2]))
                        timestamp_val = f'{date_stamp} {h:02d}:{m:02d}:{s:02d} UTC'
                    except Exception:
                        timestamp_val = str(date_stamp)

                return GPSCoordinate(
                    latitude=valid_lat,
                    longitude=valid_lon,
                    altitude=altitude,
                    source='exif',
                    status=GPSStatus.VALID,
                    captured_at=timestamp_val,
                )

        except Exception as exc:
            return GPSCoordinate(
                status=GPSStatus.INVALID,
                source='exif',
                error_message=str(exc),
            )

    @classmethod
    def parse_manual_csv(cls, csv_path: Path | str) -> dict[str, GPSCoordinate]:
        path = Path(csv_path)
        if not path.is_file():
            raise FileNotFoundError(f'manual GPS CSV file not found: {path}')

        results: dict[str, GPSCoordinate] = {}
        with path.open('r', encoding='utf-8', newline='') as handle:
            reader = csv.DictReader(handle)
            required_cols = {'image_filename', 'latitude', 'longitude', 'coordinate_source', 'verified'}
            if not reader.fieldnames or not required_cols.issubset(set(reader.fieldnames)):
                raise ValueError(
                    f'manual GPS CSV must contain columns: {sorted(required_cols)}, got: {reader.fieldnames}'
                )

            for row_idx, row in enumerate(reader, start=2):
                filename = row.get('image_filename', '').strip()
                if not filename:
                    continue

                source = row.get('coordinate_source', '').strip()
                verified_raw = row.get('verified', '').strip().lower()
                is_verified = verified_raw in ('true', '1', 'yes', 'verified')

                if not source or not is_verified:
                    results[filename.lower()] = GPSCoordinate(
                        status=GPSStatus.INVALID,
                        source='manual_unverified',
                        error_message=f'coordinate at row {row_idx} is not marked verified or missing source',
                    )
                    continue

                try:
                    lat_val = float(row['latitude'])
                    lon_val = float(row['longitude'])
                    valid_lat, valid_lon = cls.validate_coordinates(lat_val, lon_val)
                    alt_val: float | None = None
                    if row.get('altitude') and row['altitude'].strip():
                        alt_val = round(float(row['altitude'].strip()), 2)

                    captured_at = row.get('captured_at', '').strip() or None

                    results[filename.lower()] = GPSCoordinate(
                        latitude=valid_lat,
                        longitude=valid_lon,
                        altitude=alt_val,
                        source='manual_verified',
                        status=GPSStatus.VALID,
                        captured_at=captured_at,
                        details={'original_source': source},
                    )
                except Exception as exc:
                    results[filename.lower()] = GPSCoordinate(
                        status=GPSStatus.INVALID,
                        source='manual_invalid',
                        error_message=f'row {row_idx} error: {exc}',
                    )

        return results

    @classmethod
    def resolve_gps(
        cls,
        image_path: Path | str,
        manual_lookup: dict[str, GPSCoordinate] | None = None,
        override_exif_with_manual: bool = False,
    ) -> GPSCoordinate:
        path = Path(image_path)
        filename_key = path.name.lower()

        if override_exif_with_manual and manual_lookup and filename_key in manual_lookup:
            coord = manual_lookup[filename_key]
            if coord.status == GPSStatus.VALID:
                return coord

        # Try EXIF extraction first
        exif_coord = cls.extract_from_image(path)
        if exif_coord.status == GPSStatus.VALID:
            return exif_coord

        # Fallback to verified manual lookup
        if manual_lookup and filename_key in manual_lookup:
            return manual_lookup[filename_key]

        return exif_coord
