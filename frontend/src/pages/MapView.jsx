// frontend/src/pages/MapView.jsx
import { useEffect, useState } from 'react';
import { MapContainer, TileLayer, CircleMarker, Circle, Popup, Polyline, Polygon, useMapEvents } from 'react-leaflet';
import 'leaflet/dist/leaflet.css';
import { 
  RiRoadMapLine, 
  RiRefreshLine, 
  RiFilter3Line, 
  RiInformationLine, 
  RiFocus3Line 
} from 'react-icons/ri';
import { fetchGeoJSON, fetchClusters, formatApiError } from '../api/client';
import SeverityBadge from '../components/SeverityBadge';
import Disclaimer from '../components/Disclaimer';

const SEVERITY_COLOUR = {
  LOW: '#16a34a',
  MEDIUM: '#d97706',
  HIGH: '#dc2626',
};

function colourFor(cat) {
  return SEVERITY_COLOUR[cat?.toUpperCase()] || '#2563eb';
}

function pointToSegmentMeters(pLat, pLon, aLat, aLon, bLat, bLon) {
  const cosLat = Math.cos(((aLat + bLat) / 2) * (Math.PI / 180));
  const mPerDegLat = 111320;
  const mPerDegLon = 111320 * cosLat;
  const px = (pLon - aLon) * mPerDegLon;
  const py = (pLat - aLat) * mPerDegLat;
  const bx = (bLon - aLon) * mPerDegLon;
  const by = (bLat - aLat) * mPerDegLat;
  const lenSq = bx * bx + by * by;
  if (lenSq === 0) return Math.hypot(px, py);
  const t = Math.max(0, Math.min(1, (px * bx + py * by) / lenSq));
  return Math.hypot(px - t * bx, py - t * by);
}

function RouteClickHandler({ enabled, onAddPoint }) {
  useMapEvents({
    click(e) {
      if (enabled) {
        onAddPoint([e.latlng.lat, e.latlng.lng]);
      }
    },
  });
  return null;
}

export default function MapView() {
  const [features, setFeatures] = useState(null);
  const [clusters, setClusters] = useState([]);
  const [showClusters, setShowClusters] = useState(true);
  const [showHeatmap, setShowHeatmap] = useState(false);
  const [showWards, setShowWards] = useState(true);
  const [wardPolygons, setWardPolygons] = useState([]);

  useEffect(() => {
    fetch('/wards.geojson')
      .then((r) => (r.ok ? r.json() : null))
      .then((data) => {
        if (data?.features) {
          setWardPolygons(data.features.map((f) => ({
            name: f.properties?.name || 'Ward',
            color: f.properties?.color || '#2563eb',
            coords: (f.geometry?.coordinates?.[0] || []).map(([lon, lat]) => [lat, lon]),
          })));
        }
      })
      .catch(() => {});
  }, []);
  const [routeMode, setRouteMode] = useState(false);
  const [routePoints, setRoutePoints] = useState([]);
  const [severityFilter, setSeverityFilter] = useState('ALL');
  const [error, setError] = useState(null);
  const [loading, setLoading] = useState(true);

  const loadMapData = () => {
    setLoading(true);
    setError(null);
    Promise.all([fetchGeoJSON(), fetchClusters()])
      .then(([geoResp, clusterResp]) => {
        setFeatures(geoResp.data?.features || []);
        setClusters(clusterResp.data?.clusters || []);
      })
      .catch((e) => setError(formatApiError(e)))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    loadMapData();
  }, []);

  // Filter features based on severity selection
  const filteredFeatures = features ? features.filter(f => {
    if (severityFilter === 'ALL') return true;
    return f.properties?.severity_category?.toUpperCase() === severityFilter;
  }) : [];

  // Determine initial center or fallback
  const defaultCenter = [12.9721, 77.59495]; // Bangalore default coords matching real records
  const mapCenter = (features && features.length > 0 && features[0].geometry?.coordinates)
    ? [features[0].geometry.coordinates[1], features[0].geometry.coordinates[0]]
    : defaultCenter;

  return (
    <div className="page-container brv-fade-in">
      <div className="page-header" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', flexWrap: 'wrap', gap: '1rem' }}>
        <div>
          <h1 className="page-title">
            <RiRoadMapLine /> Geospatial Pavement Intelligence Map
          </h1>
          <p className="page-subtitle">
            Interactive GIS map rendering geolocated surface defects and spatial density clusters from SQLite.
          </p>
        </div>
        <button className="btn btn-outline" onClick={loadMapData} disabled={loading}>
          <RiRefreshLine className={loading ? 'animate-spin' : ''} /> Reload Map Layers
        </button>
      </div>

      <Disclaimer text="Map features are projected exclusively from valid EXIF GPS metadata or verified manual geotags. Records missing GPS are logged as MISSING and never fabricated as arbitrary markers." />

      {/* Map Control Toolbar */}
      <div className="brv-card" style={{ padding: '0.85rem 1.25rem', marginBottom: '1.25rem', display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '1rem' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem', flexWrap: 'wrap' }}>
          <span style={{ fontSize: '0.85rem', fontWeight: 700, color: 'var(--brv-navy)', display: 'flex', alignItems: 'center', gap: '0.35rem' }}>
            <RiFilter3Line /> Filter Severity:
          </span>
          {['ALL', 'LOW', 'MEDIUM', 'HIGH'].map((cat) => (
            <button
              key={cat}
              className={`filter-btn ${severityFilter === cat ? 'active' : ''}`}
              onClick={() => setSeverityFilter(cat)}
            >
              {cat === 'ALL' ? 'All Severities' : `${cat} Priority`}
            </button>
          ))}
        </div>

        <div style={{ display: 'flex', alignItems: 'center', gap: '1.25rem' }}>
          <label style={{ fontSize: '0.85rem', fontWeight: 600, color: 'var(--brv-text-secondary)', display: 'flex', alignItems: 'center', gap: '0.4rem', cursor: 'pointer' }}>
            <input 
              type="checkbox" 
              checked={showClusters} 
              onChange={(e) => setShowClusters(e.target.checked)} 
            />
            Display Proximity Clusters ({clusters.length})
          </label>
          <label style={{ fontSize: '0.85rem', fontWeight: 600, color: 'var(--brv-text-secondary)', display: 'flex', alignItems: 'center', gap: '0.4rem', cursor: 'pointer' }}>
            <input 
              type="checkbox" 
              checked={showHeatmap} 
              onChange={(e) => setShowHeatmap(e.target.checked)} 
            />
            Severity Heatmap
          </label>
          <label style={{ fontSize: '0.85rem', fontWeight: 600, color: 'var(--brv-text-secondary)', display: 'flex', alignItems: 'center', gap: '0.4rem', cursor: 'pointer' }}>
            <input 
              type="checkbox" 
              checked={showWards} 
              onChange={(e) => setShowWards(e.target.checked)} 
            />
            Ward Boundaries
          </label>
          <button
            type="button"
            className={`btn ${routeMode ? 'btn-saffron' : 'btn-outline'}`}
            style={{ padding: '0.35rem 0.75rem', fontSize: '0.8rem' }}
            onClick={() => {
              setRouteMode((prev) => !prev);
              setRoutePoints([]);
            }}
          >
            {routeMode ? 'Exit Route Check' : 'Route Risk Check'}
          </button>
          <button
            type="button"
            className="btn btn-outline"
            style={{ padding: '0.35rem 0.75rem', fontSize: '0.8rem' }}
            disabled={!filteredFeatures || filteredFeatures.length === 0}
            onClick={() => {
              const fc = { type: 'FeatureCollection', features: filteredFeatures };
              const blob = new Blob([JSON.stringify(fc, null, 2)], { type: 'application/geo+json' });
              const a = document.createElement('a');
              a.href = URL.createObjectURL(blob);
              a.download = 'bharat-road-vision-hazards.geojson';
              a.click();
            }}
          >
            Export GeoJSON
          </button>
          <button
            type="button"
            className="btn btn-outline"
            style={{ padding: '0.35rem 0.75rem', fontSize: '0.8rem' }}
            disabled={!filteredFeatures || filteredFeatures.length === 0}
            onClick={() => {
              const placemarks = filteredFeatures.map((f) => {
                const [lon, lat] = f.geometry.coordinates;
                const p = f.properties || {};
                return `<Placemark><name>Record #${p.id || ''} (${p.severity_category || 'LOW'})</name><Point><coordinates>${lon},${lat},0</coordinates></Point></Placemark>`;
              }).join('\n');
              const kml = `<?xml version="1.0" encoding="UTF-8"?>\n<kml xmlns="http://www.opengis.net/kml/2.2"><Document><name>Bharat Road Vision Hazards</name>\n${placemarks}\n</Document></kml>`;
              const blob = new Blob([kml], { type: 'application/vnd.google-earth.kml+xml' });
              const a = document.createElement('a');
              a.href = URL.createObjectURL(blob);
              a.download = 'bharat-road-vision-hazards.kml';
              a.click();
            }}
          >
            Export KML
          </button>
        </div>
      </div>

      {routeMode && (
        <div className="brv-card" style={{ marginBottom: '1rem', padding: '0.75rem 1rem', background: '#fffbeb', borderColor: '#fcd34d' }}>
          {routePoints.length < 2 ? (
            <span style={{ fontSize: '0.85rem', color: '#92400e', fontWeight: 600 }}>
              🛣️ Route Risk Checker: Click {routePoints.length === 0 ? 'Start Point' : 'End Point'} on the map to evaluate hazards within 50m of the corridor.
            </span>
          ) : (() => {
            const [a, b] = routePoints;
            const nearby = (filteredFeatures || []).filter((f) => {
              const [lon, lat] = f.geometry.coordinates;
              return pointToSegmentMeters(lat, lon, a[0], a[1], b[0], b[1]) <= 50;
            });
            const h = nearby.filter((f) => f.properties?.severity_category === 'HIGH').length;
            const m = nearby.filter((f) => f.properties?.severity_category === 'MEDIUM').length;
            const l = nearby.filter((f) => f.properties?.severity_category === 'LOW').length;
            return (
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '0.5rem', fontSize: '0.85rem' }}>
                <span style={{ color: '#92400e', fontWeight: 600 }}>
                  🛣️ Corridor Risk (50m buffer): <strong>{h} HIGH</strong>, <strong>{m} MEDIUM</strong>, <strong>{l} LOW</strong> severity potholes ({nearby.length} total).
                </span>
                <button type="button" className="btn btn-outline" style={{ padding: '0.25rem 0.6rem', fontSize: '0.75rem' }} onClick={() => setRoutePoints([])}>
                  Reset Route
                </button>
              </div>
            );
          })()}
        </div>
      )}

      {loading && (
        <div className="state-box state-loading">
          <RiRefreshLine className="animate-spin" />
          <span>Streaming spatial GeoJSON features and proximity clusters…</span>
        </div>
      )}

      {error && (
        <div className="state-box state-error">
          <strong>Geospatial Retrieval Error:</strong>
          <p style={{ margin: '0.35rem 0' }}>{error}</p>
          <button className="btn btn-primary" onClick={loadMapData} style={{ marginTop: '0.5rem' }}>
            Retry Query
          </button>
        </div>
      )}

      {!loading && !error && features && features.length === 0 && (
        <div className="state-box state-empty">
          <div className="empty-icon">📍</div>
          <h2 style={{ margin: '0 0 0.5rem', fontSize: '1.25rem', color: 'var(--brv-navy)' }}>
            No Geolocated Potholes Currently Available
          </h2>
          <p style={{ maxWidth: '520px', margin: '0 auto', fontSize: '0.9rem', color: 'var(--brv-text-muted)' }}>
            The current database records lack valid EXIF GPS coordinates. 
            To view markers on this map, submit inspection imagery with browser or manual GPS on the <strong>AI Detection</strong> page.
          </p>
        </div>
      )}

      {!loading && !error && features && features.length > 0 && (
        <>
          {clusters.filter((c) => (c.record_count || 0) >= 3).length > 0 && (
            <div className="brv-card" style={{ marginBottom: '1rem', padding: '0.75rem 1rem', background: '#fef2f2', borderColor: '#fca5a5', color: '#991b1b', fontSize: '0.85rem' }}>
              🔁 <strong>Repeat-Offender Hotspot Alert:</strong> {clusters.filter((c) => (c.record_count || 0) >= 3).length} road segment(s) have 3+ recurring detections in close proximity — inspect for sub-base or drainage failure.
            </div>
          )}
          <div className="brv-card" style={{ padding: '0.5rem', overflow: 'hidden' }}>
          <div style={{ height: '560px', width: '100%', borderRadius: 'var(--radius-sm)', overflow: 'hidden' }}>
            <MapContainer
              center={mapCenter}
              zoom={15}
              style={{ height: '100%', width: '100%' }}
              scrollWheelZoom={true}
            >
              <TileLayer
                attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
                url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
              />
              <RouteClickHandler
                enabled={routeMode}
                onAddPoint={(pt) => setRoutePoints((prev) => (prev.length >= 2 ? [pt] : [...prev, pt]))}
              />
              {routePoints.length === 2 && (
                <Polyline positions={routePoints} pathOptions={{ color: '#0b2545', weight: 4, dashArray: '8, 6' }} />
              )}

              {showWards && wardPolygons.map((ward) => (
                <Polygon
                  key={ward.name}
                  positions={ward.coords}
                  pathOptions={{ color: ward.color, weight: 1.5, dashArray: '6, 6', fillOpacity: 0.05 }}
                >
                  <Popup>
                    <strong>Municipal Boundary:</strong> {ward.name}
                  </Popup>
                </Polygon>
              ))}

              {/* Spatial Proximity Cluster Overlays */}
              {showHeatmap && filteredFeatures.map((f, idx) => {
                const coords = f.geometry?.coordinates;
                if (!coords || coords.length < 2) return null;
                const sev = f.properties?.severity_category?.toUpperCase();
                const radius = sev === 'HIGH' ? 180 : sev === 'MEDIUM' ? 120 : 80;
                const color = colourFor(sev);
                return (
                  <Circle
                    key={`heat-${idx}`}
                    center={[coords[1], coords[0]]}
                    radius={radius}
                    pathOptions={{ color: 'transparent', fillColor: color, fillOpacity: 0.22 }}
                  />
                );
              })}

              {showClusters && clusters.map((c) => (
                <Circle
                  key={`cluster-${c.cluster_id}`}
                  center={[c.centroid_lat, c.centroid_lon]}
                  radius={c.radius_meters || 50}
                  pathOptions={{
                    color: '#ff9800',
                    fillColor: '#ff9800',
                    fillOpacity: 0.18,
                    weight: 2,
                    dashArray: '4, 4',
                  }}
                >
                  <Popup>
                    <div style={{ padding: '0.25rem', fontSize: '0.85rem' }}>
                      <strong style={{ color: 'var(--brv-navy)', display: 'block', marginBottom: '0.25rem' }}>
                        📍 Spatial Cluster #{c.cluster_id + 1}
                      </strong>
                      <div>Defect Density: <strong>{c.record_count} potholes</strong></div>
                      <div>Radius: {c.radius_meters}m</div>
                      <div style={{ fontSize: '0.75rem', color: '#64748b', marginTop: '0.25rem' }}>
                        High: {c.severity_counts?.HIGH || 0} | Med: {c.severity_counts?.MEDIUM || 0} | Low: {c.severity_counts?.LOW || 0}
                      </div>
                    </div>
                  </Popup>
                </Circle>
              ))}

              {/* Individual Damage Point Markers */}
              {filteredFeatures.map((f) => {
                const [lon, lat] = f.geometry.coordinates;
                const prop = f.properties || {};
                const cat = prop.severity_category || 'LOW';

                return (
                  <CircleMarker
                    key={`point-${prop.id || Math.random()}`}
                    center={[lat, lon]}
                    radius={cat === 'HIGH' ? 10 : cat === 'MEDIUM' ? 8 : 6}
                    pathOptions={{
                      color: '#ffffff',
                      fillColor: colourFor(cat),
                      fillOpacity: 0.9,
                      weight: 2,
                    }}
                  >
                    <Popup>
                      <div style={{ padding: '0.25rem', minWidth: '180px' }}>
                        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '0.5rem' }}>
                          <strong style={{ color: 'var(--brv-navy)' }}>Pothole #{prop.id}</strong>
                          <SeverityBadge category={cat} score={prop.severity_score} />
                        </div>
                        <div style={{ fontSize: '0.8rem', color: '#475569', marginBottom: '0.25rem' }}>
                          File: <code>{prop.image_filename}</code>
                        </div>
                        <div style={{ fontSize: '0.8rem', color: '#475569', marginBottom: '0.25rem' }}>
                          Status: <strong>{prop.maintenance_status || 'PENDING'}</strong>
                        </div>
                        <div style={{ fontSize: '0.75rem', color: '#64748b', borderTop: '1px solid #e2e8f0', paddingTop: '0.35rem', marginTop: '0.35rem' }}>
                          GPS: [{lat.toFixed(5)}, {lon.toFixed(5)}]
                        </div>
                      </div>
                    </Popup>
                  </CircleMarker>
                );
              })}
            </MapContainer>
          </div>

          {/* Map Footer Legend Strip */}
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', padding: '0.75rem 1rem', background: '#f8fafc', borderTop: '1px solid var(--brv-border)', fontSize: '0.8rem', color: 'var(--brv-text-secondary)', flexWrap: 'wrap', gap: '0.5rem' }}>
            <div style={{ display: 'flex', gap: '1.25rem', alignItems: 'center' }}>
              <span style={{ fontWeight: 700, color: 'var(--brv-navy)' }}>Layer Legend:</span>
              <span style={{ display: 'inline-flex', alignItems: 'center', gap: '0.35rem' }}>
                <span style={{ width: '10px', height: '10px', borderRadius: '50%', background: SEVERITY_COLOUR.HIGH }} /> High Priority
              </span>
              <span style={{ display: 'inline-flex', alignItems: 'center', gap: '0.35rem' }}>
                <span style={{ width: '10px', height: '10px', borderRadius: '50%', background: SEVERITY_COLOUR.MEDIUM }} /> Medium Priority
              </span>
              <span style={{ display: 'inline-flex', alignItems: 'center', gap: '0.35rem' }}>
                <span style={{ width: '10px', height: '10px', borderRadius: '50%', background: SEVERITY_COLOUR.LOW }} /> Low Priority
              </span>
              <span style={{ display: 'inline-flex', alignItems: 'center', gap: '0.35rem' }}>
                <span style={{ width: '12px', height: '12px', border: '1px dashed #ff9800', background: 'rgba(255,152,0,0.2)' }} /> Cluster Zone
              </span>
            </div>
            <div>
              Displaying <strong>{filteredFeatures.length}</strong> of <strong>{features.length}</strong> geolocated road hazards
            </div>
          </div>
        </div>
        </>
      )}
    </div>
  );
}
