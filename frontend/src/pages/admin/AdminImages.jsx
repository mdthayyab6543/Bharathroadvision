// frontend/src/pages/admin/AdminImages.jsx
import { useEffect, useState } from 'react';
import { 
  RiImageEditLine, 
  RiSearchLine, 
  RiCheckLine, 
  RiCloseLine, 
  RiDeleteBinLine,
  RiEyeLine,
  RiRefreshLine
} from 'react-icons/ri';
import {
  fetchAdminImages,
  fetchAdminImageDetails,
  approveAdminImage,
  rejectAdminImage,
  deleteAdminImage,
  formatApiError,
} from '../../api/client';
import SeverityBadge from '../../components/SeverityBadge';
import BeforeAfterSlider from '../../components/BeforeAfterSlider';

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
        setImages(res.data?.images || []);
        setTotal(res.data?.total || 0);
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
      setActionSuccess(`Image #${imgId} has been successfully APPROVED.`);
      if (selectedImage && selectedImage.image?.id === imgId) {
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
      alert('Please specify a valid rejection reason.');
      return;
    }
    const imgId = selectedImage?.image?.id;
    if (!imgId) return;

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
      setError(formatApiError(err));
    } finally {
      setSubmitting(false);
    }
  };

  const handleDelete = async (imgId) => {
    const confirmDelete = window.confirm(
      `Are you sure you want to soft-delete Image #${imgId}?\nIt will be hidden from the public registry.`
    );
    if (!confirmDelete) return;

    setSubmitting(true);
    try {
      await deleteAdminImage(imgId);
      setActionSuccess(`Image #${imgId} was soft-deleted.`);
      if (selectedImage && selectedImage.image?.id === imgId) {
        setSelectedImage(null);
      }
      loadImages();
    } catch (err) {
      setError(formatApiError(err));
    } finally {
      setSubmitting(false);
    }
  };

  const totalPages = Math.ceil(total / 15) || 1;

  const getStatusBadge = (st) => {
    switch (st) {
      case 'APPROVED':
        return <span className="badge badge-low">Approved</span>;
      case 'REJECTED':
        return <span className="badge badge-high">Rejected</span>;
      case 'PENDING_REVIEW':
      case 'PENDING':
        return <span className="badge badge-medium">Pending Review</span>;
      default:
        return <span className="badge badge-neutral">{st || 'Unknown'}</span>;
    }
  };

  return (
    <div className="brv-fade-in">
      <div className="page-header" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', flexWrap: 'wrap', gap: '1rem' }}>
        <div>
          <h1 className="page-title">
            <RiImageEditLine /> Image Moderation &amp; Verification Queue
          </h1>
          <p className="page-subtitle">
            Inspect uploaded road surface footage, verify YOLO bounding boxes, and approve or reject submissions ({total} total items).
          </p>
        </div>
        <button className="btn btn-outline" onClick={loadImages} disabled={loading}>
          <RiRefreshLine className={loading ? 'animate-spin' : ''} /> Refresh Moderation Queue
        </button>
      </div>

      {actionSuccess && (
        <div style={{ background: '#dcfce7', border: '1px solid #86efac', color: '#166534', padding: '0.75rem 1rem', borderRadius: 'var(--radius-sm)', marginBottom: '1.25rem', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
          <span>✓ {actionSuccess}</span>
          <button onClick={() => setActionSuccess(null)} style={{ background: 'none', border: 'none', color: '#166534', cursor: 'pointer', fontWeight: 'bold' }}>✕</button>
        </div>
      )}

      {error && (
        <div className="state-box state-error" style={{ marginBottom: '1.25rem' }}>
          <strong>Moderation Error:</strong>
          <p style={{ margin: '0.25rem 0 0' }}>{error}</p>
        </div>
      )}

      {/* Filter and Search Bar */}
      <div className="brv-card" style={{ padding: '1rem 1.25rem', marginBottom: '1.25rem' }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '1rem' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', flexWrap: 'wrap' }}>
            <span style={{ fontSize: '0.85rem', fontWeight: 700, color: 'var(--brv-navy)' }}>
              Status Filter:
            </span>
            {[
              { label: 'All Images', value: 'ALL' },
              { label: 'Pending Review', value: 'PENDING_REVIEW' },
              { label: 'Approved', value: 'APPROVED' },
              { label: 'Rejected', value: 'REJECTED' },
            ].map(({ label, value }) => (
              <button
                key={value}
                className={`filter-btn ${statusFilter === value ? 'active' : ''}`}
                onClick={() => { setStatusFilter(value); setPage(1); }}
              >
                {label}
              </button>
            ))}
          </div>

          <form onSubmit={handleSearchSubmit} style={{ display: 'flex', gap: '0.5rem' }}>
            <input
              type="text"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search filename…"
              style={{ padding: '0.4rem 0.75rem', fontSize: '0.85rem', border: '1px solid var(--brv-border-dark)', borderRadius: 'var(--radius-sm)', width: '200px' }}
            />
            <button type="submit" className="btn btn-outline" style={{ padding: '0.4rem 0.75rem' }}>
              <RiSearchLine />
            </button>
          </form>

          <label style={{ fontSize: '0.8rem', color: 'var(--brv-text-secondary)', display: 'flex', alignItems: 'center', gap: '0.35rem', cursor: 'pointer' }}>
            <input 
              type="checkbox" 
              checked={includeDeleted} 
              onChange={(e) => { setIncludeDeleted(e.target.checked); setPage(1); }} 
            />
            Show Soft-Deleted Images
          </label>
        </div>
      </div>

      {loading && (
        <div className="state-box state-loading">
          <RiRefreshLine className="animate-spin" />
          <span>Loading image moderation queue from SQLite…</span>
        </div>
      )}

      {!loading && (
        <>
          <div className="table-responsive">
            <table className="data-table">
              <thead>
                <tr>
                  <th style={{ width: '60px' }}>ID</th>
                  <th>Image Filename</th>
                  <th>Review Status</th>
                  <th>Defect Count</th>
                  <th>Severities</th>
                  <th>GPS Presence</th>
                  <th>Uploaded Date</th>
                  <th style={{ textAlign: 'center', width: '220px' }}>Moderation Actions</th>
                </tr>
              </thead>
              <tbody>
                {images.length === 0 ? (
                  <tr>
                    <td colSpan={8} style={{ textAlign: 'center', padding: '3rem 1rem', color: 'var(--brv-text-muted)' }}>
                      No image records matched the selected moderation criteria.
                    </td>
                  </tr>
                ) : (
                  images.map((img) => {
                    const filename = img.image_filename || img.filename || `Image #${img.id}`;
                    const uploadTime = img.uploaded_at || img.created_at || '';
                    const severitiesList = Array.isArray(img.severities) 
                      ? img.severities 
                      : (img.max_severity ? [img.max_severity] : []);

                    return (
                      <tr key={img.id}>
                        <td><strong>#{img.id}</strong></td>
                        <td>
                          <span style={{ fontFamily: 'monospace', fontSize: '0.8rem' }} title={filename}>
                            {filename.length > 25 ? `${filename.slice(0, 25)}…` : filename}
                          </span>
                          {img.is_deleted && (
                            <span style={{ marginLeft: '0.5rem', fontSize: '0.7rem', color: '#dc2626', fontWeight: 'bold' }}>
                              [DELETED]
                            </span>
                          )}
                        </td>
                        <td>{getStatusBadge(img.review_status)}</td>
                        <td><strong>{img.detection_count ?? 0}</strong></td>
                        <td>
                          {severitiesList.length > 0 ? (
                            <div style={{ display: 'flex', gap: '0.25rem', flexWrap: 'wrap' }}>
                              {severitiesList.map((s, idx) => (
                                <SeverityBadge key={idx} category={s} />
                              ))}
                            </div>
                          ) : (
                            <span style={{ color: 'var(--brv-text-muted)', fontSize: '0.8rem' }}>None</span>
                          )}
                        </td>
                        <td>
                          <span className={`badge ${img.has_gps ? 'badge-low' : 'badge-neutral'}`}>
                            {img.has_gps ? 'VALID' : 'MISSING'}
                          </span>
                        </td>
                        <td style={{ fontSize: '0.8rem', color: 'var(--brv-text-muted)', whiteSpace: 'nowrap' }}>
                          {uploadTime ? uploadTime.slice(0, 16).replace('T', ' ') : '—'}
                        </td>
                        <td style={{ textAlign: 'center', whiteSpace: 'nowrap' }}>
                          <div style={{ display: 'inline-flex', gap: '0.35rem' }}>
                            <button
                              className="btn btn-outline-primary"
                              style={{ padding: '0.25rem 0.5rem', fontSize: '0.75rem' }}
                              onClick={() => handleInspect(img.id)}
                              disabled={inspectLoading}
                              title="Inspect image &amp; detections"
                            >
                              <RiEyeLine /> Review
                            </button>
                            {img.review_status !== 'APPROVED' && (
                              <button
                                className="btn btn-green"
                                style={{ padding: '0.25rem 0.5rem', fontSize: '0.75rem' }}
                                onClick={() => handleApprove(img.id)}
                                disabled={submitting}
                                title="Approve image"
                              >
                                <RiCheckLine /> Approve
                              </button>
                            )}
                            {!img.is_deleted && (
                              <button
                                className="btn btn-outline-danger"
                                style={{ padding: '0.25rem 0.5rem', fontSize: '0.75rem' }}
                                onClick={() => handleDelete(img.id)}
                                disabled={submitting}
                                title="Soft delete"
                              >
                                <RiDeleteBinLine />
                              </button>
                            )}
                          </div>
                        </td>
                      </tr>
                    );
                  })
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
            <span style={{ fontSize: '0.85rem', color: 'var(--brv-text-secondary)', fontWeight: 600 }}>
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

      {/* Moderation Inspection Modal */}
      {selectedImage && selectedImage.image && (
        <div className="modal-backdrop" onClick={() => setSelectedImage(null)}>
          <div className="modal-content brv-fade-in" style={{ maxWidth: '720px' }} onClick={(e) => e.stopPropagation()}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1rem', borderBottom: '1px solid var(--brv-border)', paddingBottom: '0.75rem' }}>
              <h3 style={{ margin: 0, fontSize: '1.2rem', color: 'var(--brv-navy)' }}>
                🔍 Image Moderation Inspection — #{selectedImage.image.id}
              </h3>
              <button
                onClick={() => setSelectedImage(null)}
                style={{ background: 'none', border: 'none', fontSize: '1.25rem', cursor: 'pointer', color: 'var(--brv-text-muted)' }}
              >
                <RiCloseLine />
              </button>
            </div>

            {/* Image Preview Container */}
            <div style={{ textAlign: 'center', backgroundColor: '#0b2545', borderRadius: 'var(--radius-sm)', padding: '0.75rem', marginBottom: '1.25rem' }}>
              {(() => {
                const repairedDet = (selectedImage.detections || []).find((d) => d.repair_photo_filename);
                if (repairedDet) {
                  return (
                    <div style={{ display: 'flex', justifyContent: 'center' }}>
                      <BeforeAfterSlider
                        beforeUrl={selectedImage.file_url || selectedImage.image.image_url}
                        afterUrl={`/api/admin/maintenance/${repairedDet.id}/repair-photo`}
                      />
                    </div>
                  );
                }
                return (
                  <img
                    src={selectedImage.file_url || selectedImage.image.image_url}
                    alt={selectedImage.image.image_filename || selectedImage.image.filename}
                    style={{ maxWidth: '100%', maxHeight: '380px', objectFit: 'contain', display: 'block', margin: '0 auto' }}
                    onError={(e) => {
                      e.target.onerror = null;
                      e.target.style.display = 'none';
                      e.target.parentNode.innerHTML = '<div style="color: #94a3b8; padding: 2rem;">⚠️ Image file not found on disk.</div>';
                    }}
                  />
                );
              })()}
            </div>

            {/* Image Properties */}
            <div style={{ background: '#f8fafc', padding: '0.85rem', borderRadius: 'var(--radius-sm)', border: '1px solid var(--brv-border)', marginBottom: '1rem', fontSize: '0.85rem' }}>
              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '0.5rem' }}>
                <div>Filename: <code>{selectedImage.image.image_filename || selectedImage.image.filename}</code></div>
                <div>Status: {getStatusBadge(selectedImage.image.review_status)}</div>
                <div>Total Detections: <strong>{selectedImage.detections?.length || selectedImage.detection_count || 0}</strong></div>
                <div>
                  GPS: {selectedImage.image.latitude != null ? `[${selectedImage.image.latitude.toFixed(5)}, ${selectedImage.image.longitude.toFixed(5)}]` : 'MISSING'}
                </div>
              </div>
              {selectedImage.image.rejection_reason && (
                <div style={{ marginTop: '0.5rem', color: '#dc2626', borderTop: '1px solid #e2e8f0', paddingTop: '0.4rem' }}>
                  <strong>Rejection Note:</strong> {selectedImage.image.rejection_reason}
                </div>
              )}
            </div>

            {/* Rejection Form Box */}
            {rejecting && (
              <form onSubmit={handleRejectSubmit} style={{ background: '#fff5f5', border: '1px solid #fecaca', padding: '0.85rem', borderRadius: 'var(--radius-sm)', marginBottom: '1rem' }}>
                <label style={{ display: 'block', fontSize: '0.85rem', fontWeight: 700, color: '#991b1b', marginBottom: '0.35rem' }}>
                  Specify Rejection Reason (Required):
                </label>
                <input
                  type="text"
                  value={rejectionReason}
                  onChange={(e) => setRejectionReason(e.target.value)}
                  placeholder="e.g. Non-road footage, blurry lens, duplicate submission"
                  required
                  style={{ width: '100%', padding: '0.45rem', fontSize: '0.85rem', border: '1px solid #fca5a5', borderRadius: '4px', marginBottom: '0.5rem' }}
                />
                <div style={{ display: 'flex', gap: '0.5rem' }}>
                  <button type="submit" className="btn btn-danger" style={{ padding: '0.35rem 0.75rem', fontSize: '0.8rem' }} disabled={submitting}>
                    Confirm Rejection
                  </button>
                  <button type="button" className="btn btn-outline" style={{ padding: '0.35rem 0.75rem', fontSize: '0.8rem' }} onClick={() => setRejecting(false)}>
                    Cancel
                  </button>
                </div>
              </form>
            )}

            {/* Modal Actions */}
            <div style={{ display: 'flex', justifyContent: 'space-between', borderTop: '1px solid var(--brv-border)', paddingTop: '1rem' }}>
              <div style={{ display: 'flex', gap: '0.5rem' }}>
                {selectedImage.image.review_status !== 'APPROVED' && (
                  <button className="btn btn-green" onClick={() => handleApprove(selectedImage.image.id)} disabled={submitting}>
                    <RiCheckLine /> Approve Image
                  </button>
                )}
                {selectedImage.image.review_status !== 'REJECTED' && !rejecting && (
                  <button className="btn btn-danger" onClick={() => setRejecting(true)} disabled={submitting}>
                    <RiCloseLine /> Reject Image…
                  </button>
                )}
              </div>
              <button className="btn btn-outline" onClick={() => setSelectedImage(null)}>
                Close
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
