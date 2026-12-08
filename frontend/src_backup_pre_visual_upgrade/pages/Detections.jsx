// frontend/src/pages/Detections.jsx
// Paginated table of stored detection records with image inspection modal and deletion option.

import { useEffect, useState } from 'react';
import { fetchDetections, deleteDetection, formatApiError } from '../api/client';
import SeverityBadge from '../components/SeverityBadge';

const PAGE_SIZE = 25;

const SEVERITY_COLORS = {
  LOW: '#16a34a',
  MEDIUM: '#d97706',
  HIGH: '#dc2626',
};

export default function Detections() {
  const [records, setRecords] = useState([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [severity, setSeverity] = useState('');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [successMsg, setSuccessMsg] = useState(null);
  const [selectedRecord, setSelectedRecord] = useState(null);
  const [deletingId, setDeletingId] = useState(null);

  const loadRecords = () => {
    setLoading(true);
    setError(null);
    fetchDetections(page, PAGE_SIZE, severity || null)
      .then((r) => {
        setRecords(r.data.records);
        setTotal(r.data.total);
      })
      .catch((e) => setError(formatApiError(e)))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    loadRecords();
  }, [page, severity]);

  const handleDelete = async (record) => {
    const confirmDelete = window.confirm(
      `Are you sure you want to delete Pothole Record #${record.id} (${record.image_filename})?\nThis action cannot be undone.`
    );
    if (!confirmDelete) return;

    setDeletingId(record.id);
    setError(null);
    setSuccessMsg(null);
    try {
      await deleteDetection(record.id);
      setSuccessMsg(`Record #${record.id} was deleted successfully.`);
      if (selectedRecord && selectedRecord.id === record.id) {
        setSelectedRecord(null);
      }
      loadRecords();
    } catch (err) {
      setError(formatApiError(err));
    } finally {
      setDeletingId(null);
    }
  };

  const totalPages = Math.ceil(total / PAGE_SIZE) || 1;

  return (
    <div className="page-container">
      <div className="page-header">
        <h1 className="page-title">Pothole Records Catalog</h1>
        <p className="page-subtitle">
          Stored detections, severity evaluations, and GPS associations from SQLite ({total} total record{total !== 1 ? 's' : ''}).
        </p>
      </div>

      {successMsg && (
        <div
          style={{
            background: '#dcfce7',
            border: '1px solid #86efac',
            color: '#166534',
            padding: '0.75rem 1rem',
            borderRadius: '8px',
            marginBottom: '1rem',
            display: 'flex',
            justifyContent: 'space-between',
            alignItems: 'center',
          }}
        >
          <span>✓ {successMsg}</span>
          <button
            onClick={() => setSuccessMsg(null)}
            style={{ background: 'none', border: 'none', color: '#166534', cursor: 'pointer', fontWeight: 'bold' }}
          >
            ✕
          </button>
        </div>
      )}

      {/* Filter Toolbar */}
      <div className="filter-group">
        <span style={{ fontWeight: 600, fontSize: '0.875rem', marginRight: '0.25rem' }}>
          Filter by Severity:
        </span>
        {['', 'LOW', 'MEDIUM', 'HIGH'].map((s) => (
          <button
            key={s}
            onClick={() => {
              setSeverity(s);
              setPage(1);
            }}
            className={`filter-btn ${severity === s ? 'active' : ''}`}
          >
            {s ? `${s} Priority` : 'All Severities'}
          </button>
        ))}
      </div>

      {loading && (
        <div className="state-box state-loading">
          <p>Retrieving database records…</p>
        </div>
      )}

      {error && (
        <div className="state-box state-error">
          <strong>Operation Failed:</strong>
          <p style={{ margin: '0.35rem 0' }}>{error}</p>
          <button className="btn btn-primary" onClick={loadRecords} style={{ marginTop: '0.5rem' }}>
            Retry
          </button>
        </div>
      )}

      {!loading && !error && (
        <>
          <div className="table-container">
            <table className="data-table">
              <thead>
                <tr>
                  <th>ID</th>
                  <th>Image Filename</th>
                  <th>Det #</th>
                  <th>Source</th>
                  <th>Confidence</th>
                  <th>Severity</th>
                  <th>Score</th>
                  <th>GPS</th>
                  <th>Created At</th>
                  <th style={{ textAlign: 'center' }}>Actions</th>
                </tr>
              </thead>
              <tbody>
                {records.length === 0 ? (
                  <tr>
                    <td colSpan={10} style={{ textAlign: 'center', padding: '2rem', color: '#64748b' }}>
                      No records matched the current filter.
                    </td>
                  </tr>
                ) : (
                  records.map((r) => (
                    <tr key={r.id}>
                      <td><strong>#{r.id}</strong></td>
                      <td>
                        <span
                          style={{
                            fontFamily: 'monospace',
                            fontSize: '0.8rem',
                            display: 'inline-block',
                            maxWidth: '160px',
                            overflow: 'hidden',
                            textOverflow: 'ellipsis',
                            whiteSpace: 'nowrap',
                          }}
                          title={r.image_filename}
                        >
                          {r.image_filename}
                        </span>
                      </td>
                      <td>{r.detection_id}</td>
                      <td>
                        <span style={{ fontSize: '0.75rem', color: '#475569' }}>
                          {r.source_type === 'model_prediction' ? 'YOLO Model' : 'Ground Truth'}
                        </span>
                      </td>
                      <td>
                        {r.confidence != null ? `${(r.confidence * 100).toFixed(1)}%` : '—'}
                      </td>
                      <td>
                        <SeverityBadge category={r.severity_category} />
                      </td>
                      <td>
                        {r.severity_score != null ? <strong>{r.severity_score.toFixed(1)}</strong> : '—'}
                      </td>
                      <td>
                        <span className={`badge ${r.gps_status === 'VALID' ? 'badge-low' : 'badge-neutral'}`}>
                          {r.gps_status}
                        </span>
                      </td>
                      <td style={{ fontSize: '0.75rem', color: '#64748b', whiteSpace: 'nowrap' }}>
                        {r.created_at?.slice(0, 16).replace('T', ' ')}
                      </td>
                      <td style={{ textAlign: 'center', whiteSpace: 'nowrap' }}>
                        <div style={{ display: 'inline-flex', gap: '0.4rem' }}>
                          <button
                            className="btn-outline-primary"
                            onClick={() => setSelectedRecord(r)}
                            title="Inspect image and details"
                          >
                            👁 View
                          </button>
                          <button
                            className="btn-outline-danger"
                            onClick={() => handleDelete(r)}
                            disabled={deletingId === r.id}
                            title="Delete this record"
                          >
                            {deletingId === r.id ? '…' : '🗑 Delete'}
                          </button>
                        </div>
                      </td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>

          <div className="pagination">
            <button
              onClick={() => setPage((p) => Math.max(1, p - 1))}
              disabled={page === 1}
              className="pagination-btn"
            >
              ← Previous
            </button>
            <span style={{ fontSize: '0.85rem', color: '#475569', fontWeight: 500 }}>
              Page {page} of {totalPages}
            </span>
            <button
              onClick={() => setPage((p) => Math.min(totalPages, p + 1))}
              disabled={page === totalPages}
              className="pagination-btn"
            >
              Next →
            </button>
          </div>
        </>
      )}

      {/* Record Inspection Modal */}
      {selectedRecord && (
        <div className="modal-backdrop" onClick={() => setSelectedRecord(null)}>
          <div className="modal-content" onClick={(e) => e.stopPropagation()}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1rem', borderBottom: '1px solid #e2e8f0', paddingBottom: '0.75rem' }}>
              <h3 style={{ margin: 0, fontSize: '1.25rem', color: '#1e293b' }}>
                Inspection Details — Record #{selectedRecord.id}
              </h3>
              <button
                onClick={() => setSelectedRecord(null)}
                style={{ background: 'none', border: 'none', fontSize: '1.25rem', cursor: 'pointer', color: '#64748b' }}
              >
                ✕
              </button>
            </div>

            {/* Image Preview Container */}
            <div style={{ textAlign: 'center', backgroundColor: '#0f172a', borderRadius: '8px', padding: '0.75rem', marginBottom: '1.25rem' }}>
              <img
                src={selectedRecord.image_url}
                alt={selectedRecord.image_filename}
                style={{
                  maxWidth: '100%',
                  maxHeight: '380px',
                  borderRadius: '4px',
                  display: 'block',
                  margin: '0 auto',
                  objectFit: 'contain',
                }}
                onError={(e) => {
                  e.target.onerror = null;
                  e.target.style.display = 'none';
                  e.target.parentNode.innerHTML = '<div style="color: #94a3b8; padding: 2rem;">⚠️ Image file not found on server disk.</div>';
                }}
              />
            </div>

            {/* Detailed Properties Table */}
            <table className="data-table" style={{ fontSize: '0.85rem' }}>
              <tbody>
                <tr>
                  <th style={{ width: '180px' }}>Filename</th>
                  <td><code>{selectedRecord.image_filename}</code></td>
                </tr>
                <tr>
                  <th>Detection ID</th>
                  <td>#{selectedRecord.detection_id}</td>
                </tr>
                <tr>
                  <th>Provenance Type</th>
                  <td>{selectedRecord.source_type}</td>
                </tr>
                <tr>
                  <th>Visual Severity</th>
                  <td>
                    <SeverityBadge category={selectedRecord.severity_category} />
                    {selectedRecord.severity_score != null && (
                      <span style={{ marginLeft: '0.6rem', fontWeight: 600 }}>
                        Score: {selectedRecord.severity_score.toFixed(1)} / 100
                      </span>
                    )}
                  </td>
                </tr>
                <tr>
                  <th>Model Confidence</th>
                  <td>
                    {selectedRecord.confidence != null ? `${(selectedRecord.confidence * 100).toFixed(1)}%` : 'N/A (Ground Truth)'}
                  </td>
                </tr>
                {selectedRecord.bbox_x1 != null && (
                  <tr>
                    <th>Bounding Box [x1, y1, x2, y2]</th>
                    <td>
                      <code>
                        [{Math.round(selectedRecord.bbox_x1)}, {Math.round(selectedRecord.bbox_y1)}, {Math.round(selectedRecord.bbox_x2)}, {Math.round(selectedRecord.bbox_y2)}]
                      </code>
                    </td>
                  </tr>
                )}
                <tr>
                  <th>GPS Coordinates</th>
                  <td>
                    {selectedRecord.latitude != null && selectedRecord.longitude != null ? (
                      <span style={{ color: '#166534', fontWeight: 600 }}>
                        [{selectedRecord.latitude.toFixed(6)}, {selectedRecord.longitude.toFixed(6)}] (Status: {selectedRecord.gps_status})
                      </span>
                    ) : (
                      <span style={{ color: '#94a3b8' }}>None recorded (MISSING)</span>
                    )}
                  </td>
                </tr>
                <tr>
                  <th>Logged Date</th>
                  <td>{selectedRecord.created_at || '—'}</td>
                </tr>
              </tbody>
            </table>

            {/* Modal Action Buttons */}
            <div style={{ display: 'flex', justifyContent: 'space-between', marginTop: '1.5rem', paddingTop: '1rem', borderTop: '1px solid #e2e8f0' }}>
              <button
                className="btn btn-danger"
                onClick={() => handleDelete(selectedRecord)}
                disabled={deletingId === selectedRecord.id}
              >
                {deletingId === selectedRecord.id ? 'Deleting…' : '🗑 Delete Record'}
              </button>
              <div style={{ display: 'flex', gap: '0.5rem' }}>
                <a
                  href={selectedRecord.image_url}
                  target="_blank"
                  rel="noreferrer"
                  className="btn btn-secondary"
                  style={{ textDecoration: 'none', display: 'inline-flex', alignItems: 'center' }}
                >
                  Open Full Image ↗
                </a>
                <button className="btn btn-primary" onClick={() => setSelectedRecord(null)}>
                  Close
                </button>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
