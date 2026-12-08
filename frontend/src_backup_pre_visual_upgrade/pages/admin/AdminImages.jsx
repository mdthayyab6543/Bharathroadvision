import { useEffect, useState } from 'react';
import {
  fetchAdminImages,
  fetchAdminImageDetails,
  approveAdminImage,
  rejectAdminImage,
  deleteAdminImage,
  formatApiError,
} from '../../api/client';
import SeverityBadge from '../../components/SeverityBadge';

export default function AdminImages() {
  const [images, setImages] = useState([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [statusFilter, setStatusFilter] = useState('ALL');
  const [search, setSearch] = useState('');
  const [includeDeleted, setIncludeDeleted] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [actionSuccess, setActionSuccess] = useState(null);

  // Inspection Modal state
  const [selectedImage, setSelectedImage] = useState(null);
  const [inspectLoading, setInspectLoading] = useState(false);
  const [rejecting, setRejecting] = useState(false);
  const [rejectionReason, setRejectionReason] = useState('');
  const [submitting, setSubmitting] = useState(false);

  const loadImages = () => {
    setLoading(true);
    setError(null);
    fetchAdminImages(page, 15, statusFilter, search, includeDeleted)
      .then((res) => {
        setImages(res.data.images);
        setTotal(res.data.total);
      })
      .catch((err) => setError(formatApiError(err)))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    loadImages();
  }, [page, statusFilter, includeDeleted]);

  const handleSearchSubmit = (e) => {
    e.preventDefault();
    setPage(1);
    loadImages();
  };

  const handleInspect = async (imgId) => {
    setInspectLoading(true);
    setRejecting(false);
    setRejectionReason('');
    try {
      const res = await fetchAdminImageDetails(imgId);
      setSelectedImage(res.data);
    } catch (err) {
      alert(`Could not load image details: ${formatApiError(err)}`);
    } finally {
      setInspectLoading(false);
    }
  };

  const handleApprove = async (imgId) => {
    setSubmitting(true);
    setError(null);
    setActionSuccess(null);
    try {
      await approveAdminImage(imgId);
      setActionSuccess(`Image #${imgId} has been APPROVED.`);
      if (selectedImage && selectedImage.image.id === imgId) {
        setSelectedImage((prev) => ({
          ...prev,
          image: { ...prev.image, review_status: 'APPROVED', rejection_reason: null },
        }));
      }
      loadImages();
    } catch (err) {
      setError(formatApiError(err));
    } finally {
      setSubmitting(false);
    }
  };

  const handleRejectSubmit = async (e) => {
    e.preventDefault();
    if (!rejectionReason.trim()) {
      alert('Please provide a specific rejection reason.');
      return;
    }
    const imgId = selectedImage.image.id;
    setSubmitting(true);
    try {
      await rejectAdminImage(imgId, rejectionReason.trim());
      setActionSuccess(`Image #${imgId} has been REJECTED.`);
      setSelectedImage((prev) => ({
        ...prev,
        image: { ...prev.image, review_status: 'REJECTED', rejection_reason: rejectionReason.trim() },
      }));
      setRejecting(false);
      loadImages();
    } catch (err) {
      alert(`Rejection failed: ${formatApiError(err)}`);
    } finally {
      setSubmitting(false);
    }
  };

  const handleDelete = async (img) => {
    const confirm = window.confirm(
      `Are you sure you want to soft-delete Image #${img.id} (${img.image_filename})?\nThe image file will remain securely stored but will be blocked from public/admin views.`
    );
    if (!confirm) return;

    setSubmitting(true);
    try {
      await deleteAdminImage(img.id);
      setActionSuccess(`Image #${img.id} marked as soft-deleted.`);
      if (selectedImage && selectedImage.image.id === img.id) {
        setSelectedImage(null);
      }
      loadImages();
    } catch (err) {
      setError(formatApiError(err));
    } finally {
      setSubmitting(false);
    }
  };

  const getStatusBadgeClass = (st) => {
    switch (st) {
      case 'APPROVED':
        return 'badge-low';
      case 'REJECTED':
        return 'badge-high';
      default:
        return 'badge-med';
    }
  };

  return (
    <div className="page-container">
      <div className="page-header">
        <h1 className="page-title">Uploaded Imagery Moderation</h1>
        <p className="page-subtitle">
          Inspect uploaded road surfaces, full-size previews, approve quality, reject defective images, or soft-delete.
        </p>
      </div>

      {actionSuccess && (
        <div style={{ background: '#dcfce7', border: '1px solid #86efac', color: '#166534', padding: '0.75rem 1rem', borderRadius: '6px', marginBottom: '1rem', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
          <span>✓ {actionSuccess}</span>
          <button onClick={() => setActionSuccess(null)} style={{ background: 'none', border: 'none', cursor: 'pointer', color: '#166534' }}>✕</button>
        </div>
      )}

      {error && (
        <div className="state-box state-error" style={{ marginBottom: '1rem' }}>
          <strong>Error:</strong> {error}
        </div>
      )}

      {/* Filter and Search Bar */}
      <div className="filter-bar" style={{ display: 'flex', flexWrap: 'wrap', gap: '0.75rem', alignItems: 'center', marginBottom: '1.25rem' }}>
        <form onSubmit={handleSearchSubmit} style={{ display: 'flex', gap: '0.5rem', flex: 1, minWidth: '240px' }}>
          <input
            type="text"
            placeholder="Search by image filename…"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            style={{ flex: 1, padding: '0.45rem 0.75rem', border: '1px solid #cbd5e1', borderRadius: '4px', fontSize: '0.85rem' }}
          />
          <button type="submit" className="btn btn-primary" style={{ padding: '0.45rem 0.9rem' }}>Search</button>
        </form>

        <div style={{ display: 'flex', gap: '0.5rem', alignItems: 'center' }}>
          <label style={{ fontSize: '0.85rem', color: '#475569', fontWeight: 600 }}>Review Status:</label>
          <select
            value={statusFilter}
            onChange={(e) => { setStatusFilter(e.target.value); setPage(1); }}
            style={{ padding: '0.45rem 0.6rem', border: '1px solid #cbd5e1', borderRadius: '4px', fontSize: '0.85rem' }}
          >
            <option value="ALL">All Statuses</option>
            <option value="PENDING_REVIEW">Pending Review</option>
            <option value="APPROVED">Approved</option>
            <option value="REJECTED">Rejected</option>
          </select>

          <label style={{ fontSize: '0.85rem', color: '#475569', marginLeft: '0.5rem', display: 'flex', alignItems: 'center', gap: '0.3rem' }}>
            <input
              type="checkbox"
              checked={includeDeleted}
              onChange={(e) => { setIncludeDeleted(e.target.checked); setPage(1); }}
            />
            Show Deleted
          </label>
        </div>
      </div>

      {loading && (
        <div className="state-box state-loading">
          <p>Loading uploaded imagery records…</p>
        </div>
      )}

      {!loading && (
        <>
          <div className="table-responsive">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Image ID</th>
                  <th>Filename</th>
                  <th>Status</th>
                  <th>Detections</th>
                  <th>Severities</th>
                  <th>GPS</th>
                  <th>Uploaded Date</th>
                  <th style={{ textAlign: 'center' }}>Actions</th>
                </tr>
              </thead>
              <tbody>
                {images.length === 0 ? (
                  <tr>
                    <td colSpan={8} style={{ textAlign: 'center', padding: '2rem', color: '#64748b' }}>
                      No image records matched your filter criteria.
                    </td>
                  </tr>
                ) : (
                  images.map((img) => (
                    <tr key={img.id}>
                      <td><strong>#{img.id}</strong></td>
                      <td>
                        <span style={{ fontFamily: 'monospace', fontSize: '0.8rem' }} title={img.image_filename}>
                          {img.image_filename}
                        </span>
                      </td>
                      <td>
                        <span className={`badge ${getStatusBadgeClass(img.review_status)}`}>
                          {img.review_status}
                        </span>
                      </td>
                      <td>{img.detection_count}</td>
                      <td>
                        {img.severities.length > 0 ? (
                          <div style={{ display: 'flex', gap: '0.25rem' }}>
                            {img.severities.map((s, idx) => (
                              <SeverityBadge key={idx} category={s} />
                            ))}
                          </div>
                        ) : (
                          <span style={{ color: '#94a3b8', fontSize: '0.75rem' }}>None</span>
                        )}
                      </td>
                      <td>
                        <span className={`badge ${img.has_gps ? 'badge-low' : 'badge-neutral'}`}>
                          {img.has_gps ? 'VALID' : 'MISSING'}
                        </span>
                      </td>
                      <td style={{ fontSize: '0.8rem', color: '#64748b' }}>
                        {img.uploaded_at?.slice(0, 16).replace('T', ' ')}
                      </td>
                      <td style={{ textAlign: 'center' }}>
                        <div style={{ display: 'inline-flex', gap: '0.35rem' }}>
                          <button
                            className="btn-outline-primary"
                            onClick={() => handleInspect(img.id)}
                            style={{ padding: '0.3rem 0.55rem', fontSize: '0.75rem' }}
                          >
                            👁 Inspect
                          </button>
                          <button
                            className="btn btn-primary"
                            onClick={() => handleApprove(img.id)}
                            disabled={submitting || img.review_status === 'APPROVED'}
                            style={{ padding: '0.3rem 0.55rem', fontSize: '0.75rem', background: '#16a34a', borderColor: '#16a34a' }}
                          >
                            ✓
                          </button>
                          <button
                            className="btn-outline-danger"
                            onClick={() => handleDelete(img)}
                            disabled={submitting}
                            style={{ padding: '0.3rem 0.55rem', fontSize: '0.75rem' }}
                            title="Soft delete"
                          >
                            🗑
                          </button>
                        </div>
                      </td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>

          <div className="pagination" style={{ marginTop: '1rem' }}>
            <button
              onClick={() => setPage((p) => Math.max(1, p - 1))}
              disabled={page === 1}
              className="pagination-btn"
            >
              ← Previous
            </button>
            <span style={{ fontSize: '0.85rem', color: '#475569', fontWeight: 500 }}>
              Page {page} of {Math.ceil(total / 15) || 1} ({total} total)
            </span>
            <button
              onClick={() => setPage((p) => Math.min(Math.ceil(total / 15) || 1, p + 1))}
              disabled={page >= Math.ceil(total / 15)}
              className="pagination-btn"
            >
              Next →
            </button>
          </div>
        </>
      )}

      {/* Full-Size Image Inspection & Review Modal */}
      {selectedImage && (
        <div className="modal-backdrop" onClick={() => setSelectedImage(null)}>
          <div className="modal-content" onClick={(e) => e.stopPropagation()} style={{ maxWidth: '800px', width: '92%' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1rem', borderBottom: '1px solid #e2e8f0', paddingBottom: '0.75rem' }}>
              <h3 style={{ margin: 0, fontSize: '1.25rem', color: '#0f172a' }}>
                Image Inspection — Image #{selectedImage.image.id}
              </h3>
              <button
                onClick={() => setSelectedImage(null)}
                style={{ background: 'none', border: 'none', fontSize: '1.25rem', cursor: 'pointer', color: '#64748b' }}
              >
                ✕
              </button>
            </div>

            {/* Authenticated Full-size Image Stream */}
            <div style={{ textAlign: 'center', backgroundColor: '#020617', borderRadius: '8px', padding: '0.75rem', marginBottom: '1rem' }}>
              <img
                src={selectedImage.file_url}
                alt={selectedImage.image.image_filename}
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
                  e.target.parentNode.innerHTML = '<div style="color: #ef4444; padding: 2rem;">⚠️ Unable to stream image file (Access Denied or Missing).</div>';
                }}
              />
            </div>

            {/* Review Controls Bar */}
            <div style={{ background: '#f8fafc', border: '1px solid #e2e8f0', borderRadius: '6px', padding: '1rem', marginBottom: '1.25rem' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '0.75rem' }}>
                <div>
                  <span style={{ fontSize: '0.85rem', color: '#64748b' }}>Current Status: </span>
                  <span className={`badge ${getStatusBadgeClass(selectedImage.image.review_status)}`}>
                    {selectedImage.image.review_status}
                  </span>
                  {selectedImage.image.rejection_reason && (
                    <div style={{ fontSize: '0.8rem', color: '#b91c1c', marginTop: '0.25rem' }}>
                      <strong>Reason:</strong> {selectedImage.image.rejection_reason}
                    </div>
                  )}
                </div>

                <div style={{ display: 'flex', gap: '0.5rem' }}>
                  <button
                    className="btn btn-primary"
                    onClick={() => handleApprove(selectedImage.image.id)}
                    disabled={submitting || selectedImage.image.review_status === 'APPROVED'}
                    style={{ background: '#16a34a', borderColor: '#16a34a' }}
                  >
                    ✓ Approve Image
                  </button>
                  <button
                    className="btn btn-danger"
                    onClick={() => setRejecting((v) => !v)}
                    disabled={submitting}
                  >
                    ✕ Reject…
                  </button>
                </div>
              </div>

              {/* Rejection input area */}
              {rejecting && (
                <form onSubmit={handleRejectSubmit} style={{ marginTop: '1rem', borderTop: '1px solid #cbd5e1', paddingTop: '0.75rem' }}>
                  <label style={{ display: 'block', fontSize: '0.85rem', fontWeight: 600, color: '#334155', marginBottom: '0.35rem' }}>
                    Reason for Rejection (Required):
                  </label>
                  <textarea
                    rows={3}
                    value={rejectionReason}
                    onChange={(e) => setRejectionReason(e.target.value)}
                    placeholder="e.g. Image blurry, extreme glare, vehicle dashboard obstructing road surface, non-road photograph…"
                    required
                    style={{ width: '100%', padding: '0.5rem', border: '1px solid #cbd5e1', borderRadius: '4px', fontSize: '0.85rem', boxSizing: 'border-box' }}
                  />
                  <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '0.5rem', marginTop: '0.5rem' }}>
                    <button type="button" className="btn-outline-primary" onClick={() => setRejecting(false)}>
                      Cancel
                    </button>
                    <button type="submit" className="btn btn-danger" disabled={submitting || !rejectionReason.trim()}>
                      {submitting ? 'Rejecting…' : 'Confirm Rejection'}
                    </button>
                  </div>
                </form>
              )}
            </div>

            {/* Linked Pothole Detections List */}
            <h4 style={{ margin: '0 0 0.5rem', color: '#1e293b' }}>
              Linked Pothole Detections ({selectedImage.detection_count})
            </h4>
            <div style={{ maxHeight: '200px', overflowY: 'auto', border: '1px solid #e2e8f0', borderRadius: '4px' }}>
              <table className="data-table" style={{ fontSize: '0.8rem', margin: 0 }}>
                <thead>
                  <tr>
                    <th>Det ID</th>
                    <th>Severity</th>
                    <th>Score</th>
                    <th>Confidence</th>
                    <th>Bounding Box</th>
                    <th>Maintenance</th>
                  </tr>
                </thead>
                <tbody>
                  {selectedImage.detections.length === 0 ? (
                    <tr>
                      <td colSpan={6} style={{ textAlign: 'center', color: '#64748b' }}>No detections recorded on this image.</td>
                    </tr>
                  ) : (
                    selectedImage.detections.map((d) => (
                      <tr key={d.id}>
                        <td>#{d.detection_id}</td>
                        <td><SeverityBadge category={d.severity_category} /></td>
                        <td>{d.severity_score?.toFixed(1) || '—'}</td>
                        <td>{d.confidence != null ? `${(d.confidence * 100).toFixed(1)}%` : '—'}</td>
                        <td>
                          {d.bbox_x1 != null ? `[${Math.round(d.bbox_x1)}, ${Math.round(d.bbox_y1)}, ${Math.round(d.bbox_x2)}, ${Math.round(d.bbox_y2)}]` : '—'}
                        </td>
                        <td>
                          <span className="badge badge-neutral">
                            {d.maintenance_status || 'PENDING'}
                          </span>
                        </td>
                      </tr>
                    ))
                  )}
                </tbody>
              </table>
            </div>

            {/* Modal Footer */}
            <div style={{ display: 'flex', justifyContent: 'space-between', marginTop: '1.25rem', paddingTop: '0.75rem', borderTop: '1px solid #e2e8f0' }}>
              <button
                className="btn btn-danger"
                onClick={() => handleDelete(selectedImage.image)}
                disabled={submitting}
              >
                🗑 Soft-Delete Image
              </button>
              <button className="btn btn-primary" onClick={() => setSelectedImage(null)}>
                Close
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
