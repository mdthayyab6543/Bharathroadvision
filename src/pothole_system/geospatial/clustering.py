from __future__ import annotations

from dataclasses import asdict, dataclass, field
import math
from typing import Any, Sequence

EARTH_RADIUS_METERS = 6371000.0


def haversine_distance_meters(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    '''Calculates great-circle distance between two GPS coordinates using the Haversine formula.'''
    if not (math.isfinite(lat1) and math.isfinite(lon1) and math.isfinite(lat2) and math.isfinite(lon2)):
        raise ValueError('coordinates must be finite numbers')

    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    delta_phi = math.radians(lat2 - lat1)
    delta_lambda = math.radians(lon2 - lon1)

    a = (
        math.sin(delta_phi / 2.0) ** 2
        + math.cos(phi1) * math.cos(phi2) * (math.sin(delta_lambda / 2.0) ** 2)
    )
    c = 2.0 * math.atan2(math.sqrt(a), math.sqrt(max(0.0, 1.0 - a)))
    return EARTH_RADIUS_METERS * c


@dataclass
class SpatialCluster:
    cluster_id: str
    center_latitude: float
    center_longitude: float
    total_detections: int
    low_count: int
    medium_count: int
    high_count: int
    record_ids: list[Any] = field(default_factory=list)
    member_points: list[dict[str, Any]] = field(default_factory=list)
    radius_meters: float = 50.0
    disclaimer: str = (
        'Geographic grouping heuristic only. Does not measure traffic volume, '
        'road hierarchy, sub-base failure, or official civil repair urgency.'
    )

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def cluster_potholes(
    records: Sequence[dict[str, Any]],
    radius_meters: float = 50.0,
) -> list[SpatialCluster]:
    '''Groups nearby geolocated pothole records into spatial clusters within radius_meters.'''
    if radius_meters <= 0.0 or not math.isfinite(radius_meters):
        raise ValueError('radius_meters must be a finite positive number')

    valid_points: list[dict[str, Any]] = []
    for rec in records:
        lat = rec.get('latitude')
        lon = rec.get('longitude')
        status = rec.get('gps_status')
        if status == 'VALID' and lat is not None and lon is not None:
            if math.isfinite(float(lat)) and math.isfinite(float(lon)):
                valid_points.append(rec)

    if not valid_points:
        return []

    visited: set[int] = set()
    clusters: list[SpatialCluster] = []

    for i, seed in enumerate(valid_points):
        if i in visited:
            continue

        seed_lat = float(seed['latitude'])
        seed_lon = float(seed['longitude'])
        cluster_members = [seed]
        visited.add(i)

        for j in range(i + 1, len(valid_points)):
            if j in visited:
                continue
            cand = valid_points[j]
            cand_lat = float(cand['latitude'])
            cand_lon = float(cand['longitude'])
            dist = haversine_distance_meters(seed_lat, seed_lon, cand_lat, cand_lon)
            if dist <= radius_meters:
                cluster_members.append(cand)
                visited.add(j)

        lats = [float(m['latitude']) for m in cluster_members]
        lons = [float(m['longitude']) for m in cluster_members]
        center_lat = round(sum(lats) / len(lats), 7)
        center_lon = round(sum(lons) / len(lons), 7)

        low = sum(1 for m in cluster_members if m.get('severity_category') == 'LOW')
        med = sum(1 for m in cluster_members if m.get('severity_category') == 'MEDIUM')
        high = sum(1 for m in cluster_members if m.get('severity_category') == 'HIGH')

        record_ids = [m.get('id') or m.get('detection_id') for m in cluster_members]

        cluster_obj = SpatialCluster(
            cluster_id=f'cluster_{len(clusters) + 1:03d}',
            center_latitude=center_lat,
            center_longitude=center_lon,
            total_detections=len(cluster_members),
            low_count=low,
            medium_count=med,
            high_count=high,
            record_ids=record_ids,
            member_points=[
                {
                    'id': m.get('id'),
                    'image_filename': m.get('image_filename'),
                    'latitude': m.get('latitude'),
                    'longitude': m.get('longitude'),
                    'severity_category': m.get('severity_category'),
                    'severity_score': m.get('severity_score'),
                }
                for m in cluster_members
            ],
            radius_meters=radius_meters,
        )
        clusters.append(cluster_obj)

    return clusters
