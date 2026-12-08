from __future__ import annotations

import csv
import json
from pathlib import Path

from PIL import ExifTags, Image
import pytest

from src.pothole_system.geospatial.clustering import (
    SpatialCluster,
    cluster_potholes,
    haversine_distance_meters,
)
from src.pothole_system.geospatial.extractor import (
    GPSCoordinate,
    GPSExtractor,
    GPSStatus,
    convert_dms_to_dd,
)
from src.pothole_system.geospatial.geojson_exporter import (
    export_geojson,
    export_missing_gps_report,
)
from src.pothole_system.geospatial.map_visualizer import generate_leaflet_map_html
from src.pothole_system.storage.database import PotholeDatabase, PotholeRecord

# ==============================================================================
# 1. GPS EXTRACTION & CONVERSION TESTS
# ==============================================================================


def test_convert_dms_to_dd_north_and_east() -> None:
    # 12 deg 58 min 17.75 sec North -> 12 + 58/60 + 17.75/3600 = 12.9715972
    lat = convert_dms_to_dd([(12, 1), (58, 1), (1775, 100)], 'N')
    assert round(lat, 4) == 12.9716

    # 77 deg 35 min 40.56 sec East -> 77.5946
    lon = convert_dms_to_dd([(77, 1), (35, 1), (4056, 100)], 'E')
    assert round(lon, 4) == 77.5946


def test_convert_dms_to_dd_south_and_west() -> None:
    # 33 deg 51 min 0 sec South -> -33.85
    lat = convert_dms_to_dd([(33, 1), (51, 1), (0, 1)], 'S')
    assert lat < 0.0
    assert round(lat, 2) == -33.85

    # 118 deg 15 min 0 sec West -> -118.25
    lon = convert_dms_to_dd([(118, 1), (15, 1), (0, 1)], 'W')
    assert lon < 0.0
    assert round(lon, 2) == -118.25


def test_convert_dms_to_dd_invalid_inputs() -> None:
    with pytest.raises(ValueError, match='exactly 3 components'):
        convert_dms_to_dd([(10, 1), (20, 1)], 'N')

    with pytest.raises(ValueError, match='invalid GPS direction'):
        convert_dms_to_dd([(10, 1), (20, 1), (30, 1)], 'Z')


def test_extract_from_image_without_exif(tmp_path: Path) -> None:
    img_path = tmp_path / 'no_exif.jpg'
    img = Image.new('RGB', (100, 100), (255, 255, 255))
    img.save(img_path)

    coord = GPSExtractor.extract_from_image(img_path)
    assert coord.status == GPSStatus.MISSING
    assert coord.latitude is None
    assert coord.longitude is None
    assert coord.source == 'none'


def test_extract_from_image_with_valid_exif(tmp_path: Path) -> None:
    img_path = tmp_path / 'with_exif.jpg'
    img = Image.new('RGB', (100, 100), (128, 128, 128))
    exif = img.getexif()
    gps_ifd = exif.get_ifd(ExifTags.IFD.GPSInfo)
    gps_ifd[1] = 'N'
    gps_ifd[2] = (12.0, 58.0, 17.75)
    gps_ifd[3] = 'E'
    gps_ifd[4] = (77.0, 35.0, 40.56)
    gps_ifd[5] = 0
    gps_ifd[6] = 920.5
    img.save(img_path, exif=exif)

    coord = GPSExtractor.extract_from_image(img_path)
    assert coord.status == GPSStatus.VALID
    assert coord.source == 'exif'
    assert round(coord.latitude, 4) == 12.9716
    assert round(coord.longitude, 4) == 77.5946
    assert coord.altitude == 920.5


def test_extract_from_image_missing_altitude(tmp_path: Path) -> None:
    img_path = tmp_path / 'no_alt.jpg'
    img = Image.new('RGB', (100, 100), (128, 128, 128))
    exif = img.getexif()
    gps_ifd = exif.get_ifd(ExifTags.IFD.GPSInfo)
    gps_ifd[1] = 'N'
    gps_ifd[2] = (10.0, 0.0, 0.0)
    gps_ifd[3] = 'E'
    gps_ifd[4] = (20.0, 0.0, 0.0)
    img.save(img_path, exif=exif)

    coord = GPSExtractor.extract_from_image(img_path)
    assert coord.status == GPSStatus.VALID
    assert coord.latitude == 10.0
    assert coord.longitude == 20.0
    assert coord.altitude is None


def test_validate_coordinates_range() -> None:
    # Valid
    lat, lon = GPSExtractor.validate_coordinates(45.0, 90.0)
    assert lat == 45.0 and lon == 90.0

    # Invalid latitude
    with pytest.raises(ValueError, match='latitude must be between'):
        GPSExtractor.validate_coordinates(95.0, 50.0)

    # Invalid longitude
    with pytest.raises(ValueError, match='longitude must be between'):
        GPSExtractor.validate_coordinates(50.0, -185.0)

    # NaN / Inf
    with pytest.raises(ValueError, match='finite'):
        GPSExtractor.validate_coordinates(float('nan'), 50.0)


# ==============================================================================
# 2. MANUAL COORDINATE INPUT TESTS
# ==============================================================================


def test_parse_manual_csv_valid_and_verified(tmp_path: Path) -> None:
    csv_file = tmp_path / 'manual.csv'
    csv_file.write_text(
        'image_filename,latitude,longitude,altitude,captured_at,coordinate_source,verified\n'
        'img1.jpg,12.9716,77.5946,920.0,2026-11-04 10:00:00,survey_car,true\n',
        encoding='utf-8',
    )
    lookup = GPSExtractor.parse_manual_csv(csv_file)
    assert 'img1.jpg' in lookup
    coord = lookup['img1.jpg']
    assert coord.status == GPSStatus.VALID
    assert coord.source == 'manual_verified'
    assert coord.latitude == 12.9716
    assert coord.longitude == 77.5946
    assert coord.altitude == 920.0


def test_parse_manual_csv_unverified_is_marked_invalid(tmp_path: Path) -> None:
    csv_file = tmp_path / 'unverified.csv'
    csv_file.write_text(
        'image_filename,latitude,longitude,altitude,captured_at,coordinate_source,verified\n'
        'img2.jpg,12.9716,77.5946,920.0,2026-11-04 10:00:00,survey_car,false\n',
        encoding='utf-8',
    )
    lookup = GPSExtractor.parse_manual_csv(csv_file)
    assert 'img2.jpg' in lookup
    assert lookup['img2.jpg'].status == GPSStatus.INVALID


def test_parse_manual_csv_invalid_coordinates(tmp_path: Path) -> None:
    csv_file = tmp_path / 'invalid_coords.csv'
    csv_file.write_text(
        'image_filename,latitude,longitude,altitude,captured_at,coordinate_source,verified\n'
        'img3.jpg,120.0,77.5946,920.0,2026-11-04,survey_car,true\n',
        encoding='utf-8',
    )
    lookup = GPSExtractor.parse_manual_csv(csv_file)
    assert lookup['img3.jpg'].status == GPSStatus.INVALID


def test_parse_manual_csv_missing_required_columns(tmp_path: Path) -> None:
    csv_file = tmp_path / 'bad_cols.csv'
    csv_file.write_text('image_filename,latitude\nimg.jpg,12.0\n', encoding='utf-8')
    with pytest.raises(ValueError, match='manual GPS CSV must contain columns'):
        GPSExtractor.parse_manual_csv(csv_file)


# ==============================================================================
# 3. SQLITE DATABASE TESTS
# ==============================================================================


def test_database_creation_and_insertion(tmp_path: Path) -> None:
    db_file = tmp_path / 'test.db'
    db = PotholeDatabase(db_file)

    rec = PotholeRecord(
        image_filename='pothole_01.jpg',
        detection_id=0,
        source_type='model_prediction',
        bbox_x1=10.0,
        bbox_y1=20.0,
        bbox_x2=100.0,
        bbox_y2=120.0,
        confidence=0.88,
        severity_score=45.0,
        severity_category='MEDIUM',
        latitude=12.9716,
        longitude=77.5946,
        gps_source='manual_verified',
        gps_status='VALID',
    )
    row_id = db.insert_record(rec)
    assert row_id is not None

    all_recs = db.get_all_records()
    assert len(all_recs) == 1
    assert all_recs[0]['image_filename'] == 'pothole_01.jpg'
    assert all_recs[0]['severity_category'] == 'MEDIUM'
    assert all_recs[0]['latitude'] == 12.9716


def test_database_handles_missing_gps_records(tmp_path: Path) -> None:
    db_file = tmp_path / 'test_missing.db'
    db = PotholeDatabase(db_file)

    rec = PotholeRecord(
        image_filename='no_gps.jpg',
        detection_id=0,
        source_type='model_prediction',
        confidence=0.9,
        severity_score=15.0,
        severity_category='LOW',
        gps_status='MISSING',
    )
    db.insert_record(rec)

    geo = db.get_geolocated_records()
    assert len(geo) == 0

    missing = db.get_missing_gps_records()
    assert len(missing) == 1
    assert missing[0]['gps_status'] == 'MISSING'
    assert missing[0]['latitude'] is None


def test_database_duplicate_upsert_prevention(tmp_path: Path) -> None:
    db_file = tmp_path / 'test_dup.db'
    db = PotholeDatabase(db_file)

    rec1 = PotholeRecord(
        image_filename='pothole.jpg',
        detection_id=0,
        source_type='model_prediction',
        confidence=0.75,
        severity_score=30.0,
    )
    rec2 = PotholeRecord(
        image_filename='pothole.jpg',
        detection_id=0,
        source_type='model_prediction',
        confidence=0.95,  # Updated confidence
        severity_score=50.0,
    )
    db.insert_record(rec1)
    db.insert_record(rec2)

    all_recs = db.get_all_records()
    assert len(all_recs) == 1
    assert all_recs[0]['confidence'] == 0.95
    assert all_recs[0]['severity_score'] == 50.0


# ==============================================================================
# 4. GEOJSON EXPORT TESTS
# ==============================================================================


def test_export_geojson_point_order_and_properties(tmp_path: Path) -> None:
    out_file = tmp_path / 'potholes.geojson'
    records = [
        {
            'id': 1,
            'image_filename': 'pothole1.jpg',
            'detection_id': 0,
            'source_type': 'model_prediction',
            'latitude': 12.9716,
            'longitude': 77.5946,
            'confidence': 0.85,
            'severity_score': 65.0,
            'severity_category': 'HIGH',
            'gps_status': 'VALID',
            'gps_source': 'manual_verified',
        },
        {
            'id': 2,
            'image_filename': 'no_gps.jpg',
            'detection_id': 0,
            'gps_status': 'MISSING',
            'latitude': None,
            'longitude': None,
        },
    ]
    export_geojson(records, out_file)

    assert out_file.is_file()
    data = json.loads(out_file.read_text(encoding='utf-8'))
    assert data['type'] == 'FeatureCollection'
    assert len(data['features']) == 1  # Record without GPS is excluded!

    feat = data['features'][0]
    assert feat['geometry']['type'] == 'Point'
    # GeoJSON MUST be [longitude, latitude]
    assert feat['geometry']['coordinates'] == [77.5946, 12.9716]
    assert feat['properties']['severity_category'] == 'HIGH'
    assert feat['properties']['image_filename'] == 'pothole1.jpg'


def test_export_missing_gps_report(tmp_path: Path) -> None:
    out_file = tmp_path / 'missing.json'
    records = [
        {'id': 1, 'image_filename': 'img1.jpg', 'gps_status': 'VALID', 'latitude': 10.0, 'longitude': 20.0},
        {'id': 2, 'image_filename': 'img2.jpg', 'gps_status': 'MISSING', 'latitude': None, 'longitude': None},
    ]
    export_missing_gps_report(records, out_file)
    data = json.loads(out_file.read_text(encoding='utf-8'))
    assert data['total_missing_records'] == 1
    assert data['missing_records'][0]['image_filename'] == 'img2.jpg'


# ==============================================================================
# 5. SPATIAL CLUSTERING TESTS
# ==============================================================================


def test_haversine_distance_calculation() -> None:
    # Distance between two points in Bangalore:
    # Point A: 12.9716, 77.5946
    # Point B: 12.9718, 77.5948 (~30 meters)
    dist = haversine_distance_meters(12.9716, 77.5946, 12.9718, 77.5948)
    assert 25.0 < dist < 35.0


def test_clustering_groups_nearby_and_separates_distant() -> None:
    records = [
        # Cluster 1: 2 points ~25m apart
        {'id': 1, 'latitude': 12.9716, 'longitude': 77.5946, 'severity_category': 'HIGH', 'gps_status': 'VALID'},
        {'id': 2, 'latitude': 12.9717, 'longitude': 77.5947, 'severity_category': 'LOW', 'gps_status': 'VALID'},
        # Distant point: ~1.5 km away
        {'id': 3, 'latitude': 12.9850, 'longitude': 77.6050, 'severity_category': 'MEDIUM', 'gps_status': 'VALID'},
    ]
    clusters = cluster_potholes(records, radius_meters=50.0)
    assert len(clusters) == 2

    # Find the cluster with 2 points
    c1 = next(c for c in clusters if c.total_detections == 2)
    assert c1.high_count == 1
    assert c1.low_count == 1
    assert set(c1.record_ids) == {1, 2}

    # Find the cluster with 1 point
    c2 = next(c for c in clusters if c.total_detections == 1)
    assert c2.medium_count == 1
    assert c2.record_ids == [3]


def test_clustering_handles_empty_and_missing_gps() -> None:
    assert cluster_potholes([], radius_meters=50.0) == []

    records = [
        {'id': 1, 'latitude': None, 'longitude': None, 'gps_status': 'MISSING'},
    ]
    assert cluster_potholes(records, radius_meters=50.0) == []


# ==============================================================================
# 6. LEAFLET MAP VISUALIZATION TESTS
# ==============================================================================


def test_generate_map_empty_state(tmp_path: Path) -> None:
    map_file = tmp_path / 'empty_map.html'
    out = generate_leaflet_map_html([], clusters=[], output_html_path=map_file)
    assert out.is_file()
    content = out.read_text(encoding='utf-8')
    assert 'No Geolocated Potholes Found' in content
    assert '0 images with valid GPS coordinates' in content


def test_generate_map_with_geolocated_points(tmp_path: Path) -> None:
    map_file = tmp_path / 'map.html'
    records = [
        {
            'latitude': 12.9716,
            'longitude': 77.5946,
            'image_filename': 'pothole_a.jpg',
            'detection_id': 0,
            'severity_category': 'HIGH',
            'severity_score': 75.0,
            'confidence': 0.92,
            'gps_source': 'manual_verified',
            'gps_status': 'VALID',
        },
        {
            'latitude': 12.9718,
            'longitude': 77.5948,
            'image_filename': 'pothole_b.jpg',
            'detection_id': 1,
            'severity_category': 'LOW',
            'severity_score': 12.5,
            'confidence': 0.81,
            'gps_source': 'manual_verified',
            'gps_status': 'VALID',
        },
    ]
    clusters = [
        SpatialCluster(
            cluster_id='cluster_001',
            center_latitude=12.9717,
            center_longitude=77.5947,
            total_detections=2,
            low_count=1,
            medium_count=0,
            high_count=1,
        )
    ]
    out = generate_leaflet_map_html(records, clusters=clusters, output_html_path=map_file)
    assert out.is_file()
    content = out.read_text(encoding='utf-8')
    assert 'pothole_a.jpg' in content
    assert 'pothole_b.jpg' in content
    assert '#dc2525' in content  # Red color for HIGH
    assert '#28a745' in content  # Green color for LOW
    assert 'cluster_001' in content
