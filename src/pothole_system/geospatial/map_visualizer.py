from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Sequence

from src.pothole_system.geospatial.clustering import SpatialCluster


def generate_leaflet_map_html(
    geolocated_records: Sequence[dict[str, Any]],
    clusters: Sequence[SpatialCluster] | None = None,
    output_html_path: Path | str = 'pothole_map.html',
    title: str = 'AI-Based Pothole Road Maintenance Map',
) -> Path:
    '''Generates a self-contained Leaflet.js HTML map visualization.'''
    out_path = Path(output_html_path).resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)

    valid_records = [
        r for r in geolocated_records
        if r.get('gps_status') == 'VALID' and r.get('latitude') is not None and r.get('longitude') is not None
    ]

    has_records = len(valid_records) > 0

    if has_records:
        lats = [float(r['latitude']) for r in valid_records]
        lons = [float(r['longitude']) for r in valid_records]
        center_lat = round(sum(lats) / len(lats), 6)
        center_lon = round(sum(lons) / len(lons), 6)
        initial_zoom = 14 if len(valid_records) > 1 else 16
    else:
        # Default center when empty (Bangalore, India as neutral fallback center)
        center_lat = 12.9716
        center_lon = 77.5946
        initial_zoom = 12

    # Prepare JSON serializable points
    points_payload = []
    for r in valid_records:
        points_payload.append({
            'lat': float(r['latitude']),
            'lon': float(r['longitude']),
            'filename': str(r.get('image_filename', 'unknown')),
            'detection_id': r.get('detection_id', 0),
            'severity_category': str(r.get('severity_category', 'UNKNOWN')),
            'severity_score': r.get('severity_score'),
            'confidence': r.get('confidence'),
            'gps_source': str(r.get('gps_source', 'unknown')),
            'captured_at': str(r.get('captured_at') or 'N/A'),
        })

    clusters_payload = []
    if clusters:
        for c in clusters:
            clusters_payload.append({
                'cluster_id': c.cluster_id,
                'lat': c.center_latitude,
                'lon': c.center_longitude,
                'total': c.total_detections,
                'low': c.low_count,
                'medium': c.medium_count,
                'high': c.high_count,
                'radius': c.radius_meters,
            })

    html_content = f'''<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{title}</title>
  <link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css" integrity="sha256-p4NxAoJBhIIN+hmNHrzRCf9tD/miZyoHS5obTRR9BMY=" crossorigin="" />
  <script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js" integrity="sha256-20nQCchB9co0qIjJZRGuk2/Z9VM+kNiyxNV1lvTlZBo=" crossorigin=""></script>
  <style>
    body, html {{ margin: 0; padding: 0; height: 100%; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif; }}
    #map {{ width: 100%; height: 100%; background: #e5e3df; }}
    .header-bar {{
      position: absolute; top: 12px; left: 60px; z-index: 1000;
      background: rgba(255, 255, 255, 0.95); padding: 10px 18px;
      border-radius: 8px; box-shadow: 0 2px 10px rgba(0,0,0,0.15);
    }}
    .header-bar h2 {{ margin: 0 0 4px 0; font-size: 16px; color: #1f2937; }}
    .header-bar p {{ margin: 0; font-size: 12px; color: #4b5563; }}
    .legend {{
      position: absolute; bottom: 24px; right: 24px; z-index: 1000;
      background: white; padding: 12px 16px; border-radius: 8px;
      box-shadow: 0 2px 10px rgba(0,0,0,0.15); font-size: 12px; line-height: 20px;
    }}
    .legend-item {{ display: flex; align-items: center; margin-bottom: 4px; }}
    .legend-color {{ width: 14px; height: 14px; border-radius: 50%; margin-right: 8px; display: inline-block; }}
    .empty-state-overlay {{
      position: absolute; top: 50%; left: 50%; transform: translate(-50%, -50%);
      z-index: 1000; background: white; padding: 32px 40px; border-radius: 12px;
      box-shadow: 0 4px 20px rgba(0,0,0,0.2); text-align: center; max-width: 480px;
    }}
    .empty-state-overlay h3 {{ margin: 0 0 10px 0; color: #b91c1c; font-size: 18px; }}
    .empty-state-overlay p {{ font-size: 13px; color: #4b5563; line-height: 1.5; }}
    .custom-popup {{ font-size: 12px; }}
    .custom-popup h4 {{ margin: 0 0 6px 0; font-size: 13px; }}
    .badge {{ display: inline-block; padding: 2px 6px; border-radius: 4px; color: white; font-weight: 600; font-size: 10px; }}
    .badge-LOW {{ background: #28a745; }}
    .badge-MEDIUM {{ background: #d97706; }}
    .badge-HIGH {{ background: #dc2525; }}
  </style>
</head>
<body>
  <div class="header-bar">
    <h2>{title}</h2>
    <p>Total Geolocated Potholes: <strong>{len(valid_records)}</strong> | Clusters: <strong>{len(clusters_payload)}</strong></p>
  </div>

  <div id="map"></div>

  {"<div class='empty-state-overlay'><h3>No Geolocated Potholes Found</h3><p>The processed dataset contains <strong>0 images with valid GPS coordinates</strong>. EXIF metadata was absent, and no manual verified GPS coordinates were supplied for this run.</p><p style='font-size:11px;color:#6b7280;'>In accordance with project integrity standards, no artificial coordinates were generated.</p></div>" if not has_records else ""}

  <div class="legend">
    <strong>Visual Severity</strong>
    <div class="legend-item"><span class="legend-color" style="background:#dc2525;"></span>HIGH Priority (&ge;60)</div>
    <div class="legend-item"><span class="legend-color" style="background:#d97706;"></span>MEDIUM Priority (25-59)</div>
    <div class="legend-item"><span class="legend-color" style="background:#28a745;"></span>LOW Priority (&lt;25)</div>
    <div class="legend-item"><span class="legend-color" style="background:#6366f1; border: 1px dashed #4338ca;"></span>Spatial Hotspot Cluster</div>
  </div>

  <script>
    const map = L.map('map').setView([{center_lat}, {center_lon}], {initial_zoom});

    L.tileLayer('https://{{s}}.tile.openstreetmap.org/{{z}}/{{x}}/{{y}}.png', {{
      maxZoom: 19,
      attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
    }}).addTo(map);

    const points = {json.dumps(points_payload)};
    const clusters = {json.dumps(clusters_payload)};

    function getColor(category) {{
      if (category === 'HIGH') return '#dc2525';
      if (category === 'MEDIUM') return '#d97706';
      return '#28a745';
    }}

    // Draw cluster circles
    clusters.forEach(c => {{
      L.circle([c.lat, c.lon], {{
        radius: c.radius,
        color: '#6366f1',
        weight: 1.5,
        fillColor: '#818cf8',
        fillOpacity: 0.15,
        dashArray: '4, 4'
      }}).addTo(map).bindPopup(`
        <div class="custom-popup">
          <h4>Hotspot Cluster: ${{c.cluster_id}}</h4>
          <p><strong>Total Detections:</strong> ${{c.total}}</p>
          <p>HIGH: ${{c.high}} | MEDIUM: ${{c.medium}} | LOW: ${{c.low}}</p>
          <p><strong>Cluster Radius:</strong> ${{c.radius}}m</p>
        </div>
      `);
    }});

    // Draw pothole markers
    const markers = [];
    points.forEach(p => {{
      const color = getColor(p.severity_category);
      const marker = L.circleMarker([p.lat, p.lon], {{
        radius: 8,
        fillColor: color,
        color: '#ffffff',
        weight: 2,
        opacity: 1,
        fillOpacity: 0.9
      }}).addTo(map);

      marker.bindPopup(`
        <div class="custom-popup">
          <h4>Pothole Detection #${{p.detection_id}}</h4>
          <p><span class="badge badge-${{p.severity_category}}">${{p.severity_category}} Severity</span></p>
          <p><strong>Severity Score:</strong> ${{p.severity_score !== null ? p.severity_score : 'N/A'}}</p>
          <p><strong>Detection Confidence:</strong> ${{p.confidence !== null ? p.confidence : 'N/A'}}</p>
          <p><strong>Image:</strong> ${{p.filename}}</p>
          <p><strong>GPS Source:</strong> ${{p.gps_source}}</p>
          <p><strong>Captured:</strong> ${{p.captured_at}}</p>
        </div>
      `);
      markers.push(marker);
    }});

    if (markers.length > 1) {{
      const group = new L.featureGroup(markers);
      map.fitBounds(group.getBounds().pad(0.15));
    }}
  </script>
</body>
</html>
'''
    out_path.write_text(html_content, encoding='utf-8')
    return out_path
