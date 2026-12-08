// frontend/src/pages/Detections.jsx
import { useEffect, useState } from 'react';
import { 
  RiDatabase2Line, 
  RiEyeLine, 
  RiDeleteBin6Line, 
  RiRefreshLine,
  RiFilter3Line,
  RiCloseLine,
  RiDownload2Line,
  RiFileTextLine
} from 'react-icons/ri';
import { fetchDetections, deleteDetection, upvoteDetection, formatApiError } from '../api/client';
import { useAuth } from '../context/AuthContext';
import { exportRecordsToCSV, exportWorkOrderMarkdown } from '../utils/exportReport';
import SeverityBadge from '../components/SeverityBadge';
import BeforeAfterSlider from '../components/BeforeAfterSlider';
import Disclaimer from '../components/Disclaimer';

const PAGE_SIZE = 25;

export default function Detections() {
  const { isAdmin } = useAuth();
  const canDelete = isAdmin || window.location.pathname.startsWith('/admin');
  const [records, setRecords] = useState([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [severity, setSeverity] = useState('');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [successMsg, setSuccessMsg] = useState(null);
  const [selectedRecord, setSelectedRecord] = useState(null);
  const [showBbox, setShowBbox] = useState(true);
  const [imgSize, setImgSize] = useState({ w: 0, h: 0 });
  const [deletingId, setDeletingId] = useState(null);
  const [minConfidence, setMinConfidence] = useState(0);

  const loadRecords = () => {
    setLoading(true);
    setError(null);
    fetchDetections(page, PAGE_SIZE, severity || null)
      .then((r) => {
        setRecords(r.data.records || []);
        setTotal(r.data.total || 0);
      })
      .catch((e) => setError(formatApiError(e)))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    loadRecords();
  }, [page, severity]);

  const handleDelete = async (record) => {
    const confirmDelete = window.confirm(
      `Are you sure you want to delete Pothole Record #${record.id} (${record.image_filename})?\nThis action permanently removes the record from SQLite.`
    );
    if (!confirmDelete) return;

    setDeletingId(record.id);
    setError(null);
    setSuccessMsg(null);
    try {
      await deleteDetection(record.id);
      setSuccessMsg(`Pothole Record #${record.id} was successfully deleted.`);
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
    <div className="page-container brv-fade-in">
      <div className="page-header" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', flexWrap: 'wrap', gap: '1rem' }}>
        <div>
          <h1 className="page-title">
            <RiDatabase2Line /> Pothole Detections Registry
          </h1>
          <p className="page-subtitle">
            Comprehensive catalog of localized road hazards, bounding box parameters, and verified coordinate records ({total} total entries).
          </p>
        </div>
        <div style={{ display: 'flex', gap: '0.5rem', flexWrap: 'wrap' }}>
          <button
            className="btn btn-outline"
            onClick={() => exportRecordsToCSV(records)}
            disabled={loading || records.length === 0}
            title="Export visible records to CSV"
          >
            <RiDownload2Line /> Export CSV
          </button>
          <button
            className="btn btn-outline"
            onClick={() => exportWorkOrderMarkdown(records, 'Bharat Road Vision — Public Detection Registry')}
            disabled={loading || records.length === 0}
            title="Export formatted inspection report"
          >
            <RiFileTextLine /> Export Report
          </button>
          <button className="btn btn-outline" onClick={loadRecords} disabled={loading}>
            <RiRefreshLine className={loading ? 'animate-spin' : ''} /> Refresh Catalog
          </button>
        </div>
      </div>

      <Disclaimer text="Records represent AI inference outputs and curated baseline dataset ground-truth entries stored inside the relational SQLite database." />

      {successMsg && (
        <div style={{ background: '#dcfce7', border: '1px solid #86efac', color: '#166534', padding: '0.75rem 1rem', borderRadius: 'var(--radius-sm)', marginBottom: '1.25rem', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
          <span>✓ {successMsg}</span>
          <button onClick={() => setSuccessMsg(null)} style={{ background: 'none', border: 'none', color: '#166534', cursor: 'pointer', fontWeight: 'bold' }}>✕</button>
        </div>
      )}

      {/* Filter Bar */}
      <div className="filter-group">
        <span style={{ fontWeight: 700, fontSize: '0.85rem', color: 'var(--brv-navy)', display: 'flex', alignItems: 'center', gap: '0.35rem' }}>
          <RiFilter3Line /> Filter Severity:
        </span>
        {['', 'LOW', 'MEDIUM', 'HIGH'].map((s) => (
          <button
            key={s}
            onClick={() => { setSeverity(s); setPage(1); }}
            className={`filter-btn ${severity === s ? 'active' : ''}`}
          >
            {s ? `${s} Priority` : 'All Severities'}
          </button>
        ))}

        <div style={{ marginLeft: 'auto', display: 'flex', alignItems: 'center', gap: '0.6rem', fontSize: '0.8rem', color: 'var(--brv-navy)', fontWeight: 600 }}>
          <span>Min Confidence: {Math.round(minConfidence * 100)}%</span>
          <input
            type="range"
            min="0"
            max="0.95"
            step="0.05"
            value={minConfidence}
            onChange={(e) => setMinConfidence(parseFloat(e.target.value))}
            style={{ width: '110px', accentColor: 'var(--brv-saffron)' }}
          />
        </div>
      </div>

      {loading && (
        <div className="state-box state-loading">
          <RiRefreshLine className="animate-spin" />
          <span>Querying paginated detection records from SQLite database…</span>
        </div>
      )}

      {error && (
        <div className="state-box state-error">
          <strong>Database Query Failed:</strong>
          <p style={{ margin: '0.35rem 0' }}>{error}</p>
          <button className="btn btn-primary" onClick={loadRecords} style={{ marginTop: '0.5rem' }}>
            Retry Query
          </button>
        </div>
      )}

      {!loading && !error && (
        <>
          <div className="table-responsive" style={{ overflowX: 'auto', width: '100%' }}>
            <table className="data-table" style={{ width: '100%' }}>
              <thead>
                <tr>
                  <th style={{ width: '70px' }}>ID</th>
                  <th>Image Filename</th>
                  <th style={{ width: '70px' }}>Det #</th>
                  <th>Source Provenance</th>
                  <th>Confidence</th>
                  <th>Severity Category</th>
                  <th>Score</th>
                  <th>GPS Status</th>
                  <th>Logged Date</th>
                  <th style={{ textAlign: 'center', width: '150px' }}>Actions</th>
                </tr>
              </thead>
              <tbody>
                {records.length === 0 ? (
                  <tr>
                    <td colSpan={10} style={{ textAlign: 'center', padding: '3rem 1rem', color: 'var(--brv-text-muted)' }}>
                      No pothole detection records matched the selected severity filter.
                    </td>
                  </tr>
                ) : (
                  records.filter((r) => (r.confidence ?? 1) >= minConfidence).map((r) => (
                    <tr key={r.id}>
                      <td><strong>#{r.id}</strong></td>
                      <td>
                        <span 
                          style={{ fontFamily: 'monospace', fontSize: '0.8rem', display: 'inline-block', maxWidth: '180px', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}
                          title={r.image_filename}
                        >
                          {r.image_filename}
                        </span>
                      </td>
                      <td>#{r.detection_id}</td>
                      <td>
                        <span style={{ fontSize: '0.8rem', color: 'var(--brv-text-secondary)' }}>
                          {r.source_type === 'model_prediction' ? 'YOLO Model' : 'Ground Truth'}
                        </span>
                      </td>
                      <td>{r.confidence != null ? `${(r.confidence * 100).toFixed(1)}%` : '—'}</td>
                      <td>
                        <SeverityBadge category={r.severity_category} />
                      </td>
                      <td>
                        <strong>{r.severity_score != null ? r.severity_score.toFixed(1) : '—'}</strong>
                      </td>
                      <td>
                        <span className={`badge ${r.gps_status === 'VALID' ? 'badge-low' : 'badge-neutral'}`}>
                          {r.gps_status}
                        </span>
                      </td>
                      <td style={{ fontSize: '0.8rem', color: 'var(--brv-text-muted)', whiteSpace: 'nowrap' }}>
                        {r.created_at?.slice(0, 16).replace('T', ' ')}
                      </td>
                      <td style={{ textAlign: 'center', whiteSpace: 'nowrap' }}>
                        <div style={{ display: 'inline-flex', gap: '0.4rem' }}>
                          <button
                            className="btn-outline-primary btn"
                            style={{ padding: '0.25rem 0.55rem', fontSize: '0.75rem' }}
                            onClick={() => setSelectedRecord(r)}
                            title="Inspect image and details"
                          >
                            <RiEyeLine /> Inspect
                          </button>
                          <button
                            className="btn-outline btn"
                            style={{ padding: '0.25rem 0.5rem', fontSize: '0.75rem' }}
                            onClick={async () => {
                              try {
                                const res = await upvoteDetection(r.id);
                                setRecords((prev) => prev.map((item) => item.id === r.id ? { ...item, upvotes: res.data.upvotes } : item));
                              } catch {}
                            }}
                            title="Confirm this hazard (Citizen Upvote)"
                          >
                            👍 {r.upvotes ?? 0}
                          </button>
                          {canDelete && (
                            <button
                              className="btn-outline-danger btn"
                              style={{ padding: '0.25rem 0.55rem', fontSize: '0.75rem' }}
                              onClick={() => handleDelete(r)}
                              disabled={deletingId === r.id}
                              title="Delete this record (Admin)"
                            >
                              <RiDeleteBin6Line /> {deletingId === r.id ? '…' : 'Delete'}
                            </button>
                          )}
                        </div>
                      </td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>

          {/* Pagination Controls */}
          <div className="pagination">
            <button
              onClick={() => setPage((p) => Math.max(1, p - 1))}
              disabled={page === 1}
              className="pagination-btn"
            >
              ← Previous Page
            </button>
            <span style={{ fontSize: '0.875rem', color: 'var(--brv-text-secondary)', fontWeight: 600 }}>
              Page {page} of {totalPages} ({total} items)
            </span>
            <button
              onClick={() => setPage((p) => Math.min(totalPages, p + 1))}
              disabled={page === totalPages}
              className="pagination-btn"
            >
              Next Page →
            </button>
          </div>
        </>
      )}

      {/* Record Inspection Modal */}
      {selectedRecord && (
        <div className="modal-backdrop" onClick={() => setSelectedRecord(null)}>
          <div className="modal-content brv-fade-in" onClick={(e) => e.stopPropagation()}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1.25rem', borderBottom: '1px solid var(--brv-border)', paddingBottom: '0.75rem' }}>
              <h3 style={{ margin: 0, fontSize: '1.25rem', color: 'var(--brv-navy)' }}>
                🔍 Detailed Inspection — Record #{selectedRecord.id}
              </h3>
              <button
                onClick={() => setSelectedRecord(null)}
                style={{ background: 'none', border: 'none', fontSize: '1.25rem', cursor: 'pointer', color: 'var(--brv-text-muted)' }}
              >
                <RiCloseLine />
              </button>
            </div>

            {/* Image Preview Container */}
            <div style={{ textAlign: 'center', backgroundColor: '#0b2545', borderRadius: 'var(--radius-sm)', padding: '0.75rem', marginBottom: '1.25rem' }}>
              {selectedRecord.bbox_x1 != null && !selectedRecord.repair_photo_filename && (
                <div style={{ display: 'flex', justifyContent: 'flex-end', marginBottom: '0.45rem' }}>
                  <label style={{ fontSize: '0.78rem', color: '#e2e8f0', display: 'inline-flex', alignItems: 'center', gap: '0.35rem', cursor: 'pointer' }}>
                    <input type="checkbox" checked={showBbox} onChange={(e) => setShowBbox(e.target.checked)} />
                    Show Bounding Box
                  </label>
                </div>
              )}
              {selectedRecord.repair_photo_filename ? (
                <div style={{ display: 'flex', justifyContent: 'center' }}>
                  <BeforeAfterSlider
                    beforeUrl={selectedRecord.image_url}
                    afterUrl={`/api/admin/maintenance/${selectedRecord.id}/repair-photo`}
                  />
                </div>
              ) : (
                <div style={{ position: 'relative', display: 'inline-block', maxWidth: '100%' }}>
                  <img
                    src={selectedRecord.image_url}
                    alt={selectedRecord.image_filename}
                    onLoad={(e) => setImgSize({ w: e.currentTarget.naturalWidth, h: e.currentTarget.naturalHeight })}
                    style={{
                      maxWidth: '100%',
                      maxHeight: '340px',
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
                  {showBbox && selectedRecord.bbox_x1 != null && imgSize.w > 0 && imgSize.h > 0 && (() => {
                    let boxes = [];
                    if (selectedRecord.all_detections_json) {
                      try { boxes = JSON.parse(selectedRecord.all_detections_json); } catch {}
                    }
                    if (!boxes.length) {
                      boxes = [{
                        bbox_xyxy: [selectedRecord.bbox_x1, selectedRecord.bbox_y1, selectedRecord.bbox_x2, selectedRecord.bbox_y2],
                        confidence: selectedRecord.confidence,
                        severity_category: selectedRecord.severity_category,
                      }];
                    }
                    return boxes.map((b, idx) => {
                      const [x1, y1, x2, y2] = b.bbox_xyxy;
                      const left = (x1 / imgSize.w) * 100;
                      const top = (y1 / imgSize.h) * 100;
                      const width = ((x2 - x1) / imgSize.w) * 100;
                      const height = ((y2 - y1) / imgSize.h) * 100;
                      const sev = (b.severity_category || 'LOW').toUpperCase();
                      const color = sev === 'HIGH' ? '#ef4444' : sev === 'MEDIUM' ? '#f59e0b' : '#22c55e';
                      const conf = b.confidence != null ? `${Math.round(b.confidence * 100)}%` : 'GT';
                      return (
                        <div
                          key={idx}
                          style={{
                            position: 'absolute',
                            left: `${left}%`,
                            top: `${top}%`,
                            width: `${width}%`,
                            height: `${height}%`,
                            border: `2.5px solid ${color}`,
                            boxShadow: '0 0 0 1px rgba(0,0,0,0.45)',
                            pointerEvents: 'none',
                            borderRadius: '2px',
                          }}
                        >
                          <span
                            style={{
                              position: 'absolute',
                              top: '-20px',
                              left: '-2px',
                              background: color,
                              color: '#fff',
                              fontSize: '0.68rem',
                              fontWeight: 700,
                              padding: '1px 6px',
                              borderRadius: '3px',
                              whiteSpace: 'nowrap',
                            }}
                          >
                            #{idx + 1} · {conf} · {sev}
                          </span>
                        </div>
                      );
                    });
                  })()}
                </div>
              )}
            </div>

            {/* Detailed Properties Table */}
            <table className="data-table" style={{ fontSize: '0.85rem', marginBottom: '1.5rem' }}>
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
                    <SeverityBadge category={selectedRecord.severity_category} score={selectedRecord.severity_score} />
                  </td>
                </tr>
                <tr>
                  <th>Model Confidence</th>
                  <td>
                    {selectedRecord.confidence != null ? `${(selectedRecord.confidence * 100).toFixed(1)}%` : 'Ground Truth'}
                  </td>
                </tr>
                {selectedRecord.bbox_x1 != null && (
                  <tr>
                    <th>Bounding Box</th>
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
                      <span style={{ color: 'var(--sev-low)', fontWeight: 600 }}>
                        [{selectedRecord.latitude.toFixed(6)}, {selectedRecord.longitude.toFixed(6)}] (Status: {selectedRecord.gps_status})
                      </span>
                    ) : (
                      <span style={{ color: 'var(--brv-text-muted)' }}>None recorded (MISSING)</span>
                    )}
                  </td>
                </tr>
                <tr>
                  <th>Timestamp</th>
                  <td>{selectedRecord.created_at || '—'}</td>
                </tr>
              </tbody>
            </table>

            {/* Modal Actions */}
            <div style={{ display: 'flex', justifyContent: canDelete ? 'space-between' : 'flex-end', borderTop: '1px solid var(--brv-border)', paddingTop: '1rem' }}>
              {canDelete && (
                <button
                  className="btn btn-danger"
                  onClick={() => handleDelete(selectedRecord)}
                  disabled={deletingId === selectedRecord.id}
                >
                  <RiDeleteBin6Line /> Delete Record
                </button>
              )}
              <button className="btn btn-outline" onClick={() => setSelectedRecord(null)}>
                Close Inspector
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
