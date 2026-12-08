// frontend/src/pages/Upload.jsx
// Interactive road imagery upload with visual bounding-box overlays,
// visual severity assessment, and optional manual GPS tagging.

import { useRef, useState } from 'react';
import { uploadImage, formatApiError } from '../api/client';
import Disclaimer from '../components/Disclaimer';
import SeverityBadge from '../components/SeverityBadge';

const SEVERITY_COLORS = {
  LOW: '#16a34a',
  MEDIUM: '#d97706',
  HIGH: '#dc2626',
};

export default function Upload() {
  const [preview, setPreview] = useState(null);
  const [file, setFile] = useState(null);
  const [latitude, setLatitude] = useState('');
  const [longitude, setLongitude] = useState('');
  const [showGpsInputs, setShowGpsInputs] = useState(false);
  const [geoLocating, setGeoLocating] = useState(false);
  const [result, setResult] = useState(null);
  const [error, setError] = useState(null);
  const [loading, setLoading] = useState(false);
  const [dragOver, setDragOver] = useState(false);
  const fileRef = useRef(null);

  function processSelectedFile(f) {
    if (!f) return;
    setFile(f);
    setResult(null);
    setError(null);
    const reader = new FileReader();
    reader.onloadend = () => setPreview(reader.result);
    reader.readAsDataURL(f);
  }

  function handleFileChange(e) {
    processSelectedFile(e.target.files[0]);
  }

  function handleDrop(e) {
    e.preventDefault();
    setDragOver(false);
    if (e.dataTransfer.files && e.dataTransfer.files.length > 0) {
      processSelectedFile(e.dataTransfer.files[0]);
    }
  }

  function handleGetLocation() {
    if (!navigator.geolocation) {
      alert('Geolocation is not supported by your browser.');
      return;
    }
    setGeoLocating(true);
    navigator.geolocation.getCurrentPosition(
      (pos) => {
        setLatitude(pos.coords.latitude.toFixed(6));
        setLongitude(pos.coords.longitude.toFixed(6));
        setShowGpsInputs(true);
        setGeoLocating(false);
      },
      (err) => {
        alert(`Location access denied or unavailable: ${err.message}`);
        setGeoLocating(false);
      },
      { timeout: 10000 }
    );
  }

  async function handleUpload() {
    if (!file) return;
    setLoading(true);
    setError(null);
    setResult(null);

    const fd = new FormData();
    fd.append('file', file);
    if (latitude && longitude) {
      fd.append('latitude', latitude);
      fd.append('longitude', longitude);
    }

    try {
      const resp = await uploadImage(fd);
      setResult(resp.data);
    } catch (e) {
      setError(formatApiError(e));
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="page-container">
      <div className="page-header">
        <h1 className="page-title">Pothole Inference & Upload</h1>
        <p className="page-subtitle">
          Submit road inspection imagery to execute CPU-based YOLO11n detection, calculate visual severity, and geolocate potholes.
        </p>
      </div>

      <Disclaimer />

      <div className="upload-card">
        {/* Drag and Drop Zone */}
        <div
          onDragOver={(e) => { e.preventDefault(); setDragOver(true); }}
          onDragLeave={() => setDragOver(false)}
          onDrop={handleDrop}
          onClick={() => fileRef.current?.click()}
          style={{
            border: `2px dashed ${dragOver ? 'var(--primary)' : '#cbd5e1'}`,
            borderRadius: '10px',
            padding: '2rem 1rem',
            textAlign: 'center',
            backgroundColor: dragOver ? 'rgba(37, 99, 235, 0.05)' : '#f8fafc',
            cursor: 'pointer',
            transition: 'all 0.15s ease-in-out',
            marginBottom: '1rem',
          }}
        >
          <input
            ref={fileRef}
            type="file"
            accept=".jpg,.jpeg,.png,.webp,.bmp"
            onChange={handleFileChange}
            style={{ display: 'none' }}
          />
          <div style={{ fontSize: '2.2rem', marginBottom: '0.4rem' }}>📷</div>
          <p style={{ fontWeight: 600, margin: '0 0 0.25rem', color: '#1e293b' }}>
            {file ? file.name : 'Click to select or drag & drop a road image'}
          </p>
          <span style={{ fontSize: '0.8rem', color: '#64748b' }}>
            JPG, PNG, WEBP, BMP — Maximum 10 MB
          </span>
        </div>

        {/* Optional Manual GPS Collapsible Section */}
        <div style={{ margin: '1rem 0', padding: '0.85rem 1rem', background: '#f1f5f9', borderRadius: '8px' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
            <span style={{ fontWeight: 600, fontSize: '0.85rem', color: '#334155' }}>
              📍 Optional GPS Coordinates (For Images Lacking EXIF Tags)
            </span>
            <div style={{ display: 'flex', gap: '0.5rem' }}>
              <button
                type="button"
                className="filter-btn"
                onClick={handleGetLocation}
                disabled={geoLocating}
                style={{ fontSize: '0.78rem', padding: '0.25rem 0.65rem' }}
              >
                {geoLocating ? 'Detecting…' : 'Use My Location'}
              </button>
              <button
                type="button"
                className="filter-btn"
                onClick={() => setShowGpsInputs(!showGpsInputs)}
                style={{ fontSize: '0.78rem', padding: '0.25rem 0.65rem' }}
              >
                {showGpsInputs ? 'Hide' : 'Manual Coordinates'}
              </button>
            </div>
          </div>

          {showGpsInputs && (
            <div style={{ display: 'flex', gap: '1rem', marginTop: '0.75rem', flexWrap: 'wrap' }}>
              <div style={{ flex: '1 1 200px' }}>
                <label style={{ display: 'block', fontSize: '0.75rem', fontWeight: 600, color: '#475569', marginBottom: '0.25rem' }}>
                  Latitude (e.g., 12.971598)
                </label>
                <input
                  type="number"
                  step="any"
                  placeholder="12.971598"
                  value={latitude}
                  onChange={(e) => setLatitude(e.target.value)}
                  style={{ width: '100%', padding: '0.4rem 0.6rem', border: '1px solid #cbd5e1', borderRadius: '4px', fontSize: '0.85rem' }}
                />
              </div>
              <div style={{ flex: '1 1 200px' }}>
                <label style={{ display: 'block', fontSize: '0.75rem', fontWeight: 600, color: '#475569', marginBottom: '0.25rem' }}>
                  Longitude (e.g., 77.594563)
                </label>
                <input
                  type="number"
                  step="any"
                  placeholder="77.594563"
                  value={longitude}
                  onChange={(e) => setLongitude(e.target.value)}
                  style={{ width: '100%', padding: '0.4rem 0.6rem', border: '1px solid #cbd5e1', borderRadius: '4px', fontSize: '0.85rem' }}
                />
              </div>
            </div>
          )}
        </div>

        {/* Action Button */}
        <button
          onClick={handleUpload}
          disabled={!file || loading}
          className="btn btn-primary"
          style={{ width: '100%', marginTop: '0.5rem' }}
        >
          {loading ? 'Running CPU YOLO11n Inference (2–10 s)…' : 'Analyze Road Image'}
        </button>
      </div>

      {error && (
        <div className="state-box state-error" style={{ marginTop: '1.25rem' }}>
          <strong>Upload / Inference Failed:</strong>
          <p style={{ margin: '0.25rem 0' }}>{error}</p>
        </div>
      )}

      {/* Visual Result Inspection with Bounding Box Overlay */}
      {result && (
        <div style={{ marginTop: '2rem' }}>
          <h2 className="section-heading">Visual Inference Results</h2>

          {/* Image Canvas with SVG Bounding Box Overlays */}
          {preview && (
            <div style={{ marginBottom: '1.5rem', textAlign: 'center' }}>
              <div
                style={{
                  position: 'relative',
                  display: 'inline-block',
                  maxWidth: '100%',
                  borderRadius: '8px',
                  overflow: 'hidden',
                  boxShadow: '0 4px 6px -1px rgba(0, 0, 0, 0.1)',
                  backgroundColor: '#0f172a',
                }}
              >
                <img
                  src={preview}
                  alt="Inspected road output"
                  style={{ display: 'block', maxWidth: '100%', maxHeight: '480px', height: 'auto' }}
                />
                {result.detections && result.detections.length > 0 && (
                  <svg
                    viewBox={`0 0 ${result.image_width} ${result.image_height}`}
                    style={{
                      position: 'absolute',
                      top: 0,
                      left: 0,
                      width: '100%',
                      height: '100%',
                      pointerEvents: 'none',
                    }}
                  >
                    {result.detections.map((d) => {
                      const [x1, y1, x2, y2] = d.bbox_xyxy;
                      const w = x2 - x1;
                      const h = y2 - y1;
                      const col = SEVERITY_COLORS[d.severity_category] || '#2563eb';
                      const strokeWidth = Math.max(3, Math.round(result.image_width / 200));
                      const fontSize = Math.max(14, Math.round(result.image_width / 40));

                      return (
                        <g key={d.detection_index}>
                          {/* Bounding box rectangle */}
                          <rect
                            x={x1}
                            y={y1}
                            width={w}
                            height={h}
                            fill={col}
                            fillOpacity="0.18"
                            stroke={col}
                            strokeWidth={strokeWidth}
                          />
                          {/* Label background badge */}
                          <rect
                            x={x1}
                            y={Math.max(0, y1 - fontSize - 6)}
                            width={Math.min(w, fontSize * 9)}
                            height={fontSize + 6}
                            fill={col}
                            rx="3"
                          />
                          {/* Label text */}
                          <text
                            x={x1 + 4}
                            y={Math.max(fontSize, y1 - 4)}
                            fill="#ffffff"
                            fontSize={fontSize}
                            fontWeight="bold"
                            fontFamily="sans-serif"
                          >
                            #{d.detection_index + 1} {d.severity_category} ({(d.confidence * 100).toFixed(0)}%)
                          </text>
                        </g>
                      );
                    })}
                  </svg>
                )}
              </div>
            </div>
          )}

          {/* Metadata Summary Table */}
          <div className="table-container" style={{ marginBottom: '1.5rem' }}>
            <table className="data-table">
              <tbody>
                <tr>
                  <th style={{ width: '220px' }}>Image Tracking ID</th>
                  <td><code>{result.image_id}</code></td>
                </tr>
                <tr>
                  <th>Resolution</th>
                  <td>{result.image_width} × {result.image_height} px</td>
                </tr>
                <tr>
                  <th>Detection Status</th>
                  <td>
                    <strong>{result.detection_status}</strong> ({result.detection_count} instance{result.detection_count !== 1 ? 's' : ''})
                  </td>
                </tr>
                <tr>
                  <th>GPS Geolocation</th>
                  <td>
                    <span className={`badge ${result.gps_status === 'VALID' ? 'badge-low' : 'badge-neutral'}`}>
                      {result.gps_status}
                    </span>
                    {result.latitude != null && result.longitude != null ? (
                      <span style={{ marginLeft: '0.6rem', fontSize: '0.85rem', color: '#166534', fontWeight: 600 }}>
                        [{result.latitude.toFixed(6)}, {result.longitude.toFixed(6)}]
                      </span>
                    ) : (
                      <span style={{ marginLeft: '0.6rem', fontSize: '0.8rem', color: '#64748b' }}>
                        (No coordinates recorded; will not appear on map)
                      </span>
                    )}
                  </td>
                </tr>
                <tr>
                  <th>Database Storage</th>
                  <td>{result.records_stored} record(s) persisted in SQLite</td>
                </tr>
              </tbody>
            </table>
          </div>

          {/* Detections List */}
          {result.detections.length > 0 ? (
            <>
              <h3 style={{ fontSize: '1.1rem', fontWeight: 600, margin: '1rem 0 0.5rem' }}>
                Detected Potholes & Severity Heuristics
              </h3>
              <div className="table-container">
                <table className="data-table">
                  <thead>
                    <tr>
                      <th>#</th>
                      <th>Class</th>
                      <th>Confidence</th>
                      <th>Visual Severity</th>
                      <th>Score (0–100)</th>
                      <th>Normalized Area</th>
                      <th>Bounding Box [x1, y1, x2, y2]</th>
                    </tr>
                  </thead>
                  <tbody>
                    {result.detections.map((d) => (
                      <tr key={d.detection_index}>
                        <td><strong>#{d.detection_index + 1}</strong></td>
                        <td>{d.class_name}</td>
                        <td>{(d.confidence * 100).toFixed(1)}%</td>
                        <td>
                          <SeverityBadge category={d.severity_category} />
                        </td>
                        <td><strong>{d.severity_score.toFixed(1)}</strong></td>
                        <td>{(d.normalized_area * 100).toFixed(2)}%</td>
                        <td>
                          <code style={{ fontSize: '0.8rem' }}>
                            [{d.bbox_xyxy.map((v) => Math.round(v)).join(', ')}]
                          </code>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </>
          ) : (
            <div className="state-box state-empty">
              <div className="empty-icon">🔍</div>
              <h3 style={{ margin: '0 0 0.5rem', color: '#334155' }}>No Potholes Detected Above Confidence 25%</h3>
              <p style={{ margin: 0, fontSize: '0.875rem' }}>
                Because the pilot model was trained for 5 epochs on CPU, validation recall is approx 26.4%.
                Try an image with higher contrast or clear, visible road damage.
              </p>
            </div>
          )}

          <p style={{ marginTop: '1.25rem', fontSize: '0.8rem', color: '#64748b', textAlign: 'center' }}>
            {result.disclaimer}
          </p>
        </div>
      )}
    </div>
  );
}
