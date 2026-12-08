// frontend/src/pages/MapView.jsx
// Leaflet map showing geolocated pothole records and spatial proximity clusters.
// Uses OpenStreetMap tiles (requires internet connection).
// Shows a clear empty state when no GPS records are available.

import { useEffect, useState } from 'react';
import { MapContainer, TileLayer, CircleMarker, Circle, Popup } from 'react-leaflet';
import 'leaflet/dist/leaflet.css';
import { fetchGeoJSON, fetchClusters, formatApiError } from '../api/client';
import SeverityBadge from '../components/SeverityBadge';

const SEVERITY_COLOUR = {
  LOW: '#16a34a',
  MEDIUM: '#d97706',
  HIGH: '#dc2626',
};

function colourFor(cat) {
  return SEVERITY_COLOUR[cat] || '#2563eb';
}

export default function MapView() {
  const [features, setFeatures] = useState(null);
  const [clusters, setClusters] = useState([]);
  const [showClusters, setShowClusters] = useState(false);
  const [error, setError] = useState(null);
  const [loading, setLoading] = useState(true);

  const loadMapData = () => {
    setLoading(true);
    setError(null);
    Promise.all([fetchGeoJSON(), fetchClusters()])
      .then(([geoResp, clusterResp]) => {
        setFeatures(geoResp.data.features || []);
        setClusters(clusterResp.data.clusters || []);
      })
      .catch((e) => setError(formatApiError(e)))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    loadMapData();
  }, []);

  return (
    <div className="page-container">
      <div className="page-header">
        <h1 className="page-title">Geo-Spatial Road Maintenance Map</h1>
        <p className="page-subtitle">
          Interactive visualization of geolocated pothole damage points from valid GPS records.
        </p>
      </div>

      <div className="disclaimer-box">
        <span className="disclaimer-icon">🌐</span>
        <div>
          <strong>Tile Service Requirement:</strong> Map background tiles stream live from OpenStreetMap (requires internet).
          Missing GPS coordinates are logged as <code>MISSING</code> and are never fabricated as (0, 0) markers.
        </div>
      </div>

      {loading && (
        <div className="state-box state-loading">
          <p>Loading GeoJSON and spatial cluster collections…</p>
        </div>
      )}

      {error && (
        <div className="state-box state-error">
          <strong>GeoJSON Retrieval Failed:</strong>
          <p style={{ margin: '0.35rem 0' }}>{error}</p>
          <button className="btn btn-primary" onClick={loadMapData} style={{ marginTop: '0.5rem' }}>
            Retry
          </button>
        </div>
      )}

      {!loading && !error && features && features.length === 0 && (
        <div className="state-box state-empty">
          <div className="empty-icon">📍</div>
          <h2 style={{ margin: '0 0 0.5rem', fontSize: '1.25rem', color: '#1e293b' }}>
            No Geolocated Potholes Available
          </h2>
          <p style={{ maxWidth: '480px', margin: '0 auto', fontSize: '0.9rem', color: '#64748b' }}>
            The uploaded image records in the database currently lack valid EXIF GPS metadata.
            To see markers on this map, upload an image and provide manual GPS coordinates on the <strong>Upload</strong> page.
          </p>
        </div>
      )}

      {!loading && !error && features && features.length > 0 && (
        <>
          {/* Controls Bar */}
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '0.75rem', flexWrap: 'wrap', gap: '0.5rem' }}>
            <div style={{ display: 'flex', gap: '1.25rem', fontSize: '0.85rem', alignItems: 'center' }}>
              <span style={{ fontWeight: 600 }}>Damage Points ({features.length}):</span>
              {Object.entries(SEVERITY_COLOUR).map(([cat, col]) => (
                <span key={cat} style={{ display: 'inline-flex', alignItems: 'center', gap: '0.35rem' }}>
                  <span
                    style={{
                      display: 'inline-block',
                      width: '10px',
                      height: '10px',
                      borderRadius: '50%',
                      backgroundColor: col,
                    }}
                  />
                  {cat}
                </span>
              ))}
            </div>

            <button
              onClick={() => setShowClusters(!showClusters)}
              className={`filter-btn ${showClusters ? 'active' : ''}`}
              style={{ fontSize: '0.8rem', padding: '0.3rem 0.8rem' }}
            >
              {showClusters ? '✓ Hotspot Clusters Active' : 'Show Spatial Clusters (50m Radius)'}
            </button>
          </div>

          <div style={{ background: '#fff', borderRadius: '8px', border: '1px solid var(--border)', overflow: 'hidden' }}>
            <MapContainer
              center={[
                features.map((f) => f.geometry.coordinates[1]).reduce((a, b) => a + b, 0) / features.length,
                features.map((f) => f.geometry.coordinates[0]).reduce((a, b) => a + b, 0) / features.length,
              ]}
              zoom={15}
              style={{ height: '540px', width: '100%' }}
            >
              <TileLayer
                attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
                url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
              />

              {/* Spatial Proximity Cluster Overlays */}
              {showClusters &&
                clusters.map((c) => (
                  <Circle
                    key={`cluster-${c.cluster_id}`}
                    center={[c.centroid_lat, c.centroid_lon]}
                    radius={c.radius_meters || 50}
                    pathOptions={{
                      color: '#4f46e5',
                      fillColor: '#6366f1',
                      fillOpacity: 0.15,
                      dashArray: '6, 6',
                      weight: 2,
                    }}
                  >
                    <Popup>
                      <div style={{ fontSize: '0.85rem' }}>
                        <strong>Spatial Cluster #{c.cluster_id + 1}</strong>
                        <br />
                        Total Potholes: <strong>{c.record_count}</strong>
                        <br />
                        Radius: {c.radius_meters}m
                        <br />
                        Breakdown: {c.severity_counts?.LOW || 0} LOW, {c.severity_counts?.MEDIUM || 0} MED, {c.severity_counts?.HIGH || 0} HIGH
                      </div>
                    </Popup>
                  </Circle>
                ))}

              {/* Geolocated Pothole Point Markers */}
              {features.map((f, i) => {
                const [lon, lat] = f.geometry.coordinates;
                const p = f.properties;
                const col = colourFor(p.severity_category);
                return (
                  <CircleMarker
                    key={`marker-${i}`}
                    center={[lat, lon]}
                    radius={9}
                    pathOptions={{ color: col, fillColor: col, fillOpacity: 0.85 }}
                  >
                    <Popup>
                      <div style={{ fontSize: '0.85rem', lineHeight: 1.5 }}>
                        <strong>Pothole Record #{p.id}</strong>
                        <br />
                        File: <code>{p.image_filename}</code>
                        <br />
                        Severity: <SeverityBadge category={p.severity_category} />
                        <br />
                        Score: <strong>{p.severity_score != null ? p.severity_score.toFixed(1) : 'N/A'}</strong>
                        <br />
                        Coordinates: [{lat.toFixed(6)}, {lon.toFixed(6)}]
                        {p.confidence != null && (
                          <>
                            <br />
                            Confidence: {(p.confidence * 100).toFixed(1)}%
                          </>
                        )}
                      </div>
                    </Popup>
                  </CircleMarker>
                );
              })}
            </MapContainer>
          </div>
        </>
      )}
    </div>
  );
}
