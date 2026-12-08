import { useEffect, useState } from 'react';
import {
  fetchAdminMaintenance,
  updateAdminMaintenance,
  formatApiError,
} from '../../api/client';
import SeverityBadge from '../../components/SeverityBadge';

export default function AdminMaintenance() {
  const [records, setRecords] = useState([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [statusFilter, setStatusFilter] = useState('ALL');
  const [severityFilter, setSeverityFilter] = useState('ALL');
  const [gpsFilter, setGpsFilter] = useState('ALL');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [successMsg, setSuccessMsg] = useState(null);

  // Edit status modal
  const [editingRecord, setEditingRecord] = useState(null);
  const [targetStatus, setTargetStatus] = useState('IN_PROGRESS');
  const [notes, setNotes] = useState('');
  const [updating, setUpdating] = useState(false);

  const loadData = () => {
    setLoading(true);
    setError(null);
    const hasGpsParam = gpsFilter === 'VALID' ? true : gpsFilter === 'MISSING' ? false : null;
    fetchAdminMaintenance(page, 20, statusFilter, severityFilter, hasGpsParam)
      .then((res) => {
        setRecords(res.data.records);
        setTotal(res.data.total);
      })
      .catch((err) => setError(formatApiError(err)))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    loadData();
  }, [page, statusFilter, severityFilter, gpsFilter]);

  const handleOpenEdit = (rec) => {
    setEditingRecord(rec);
    setTargetStatus(rec.maintenance_status || 'IN_PROGRESS');
    setNotes(rec.maintenance_note || '');
  };

  const handleSaveStatus = async (e) => {
    e.preventDefault();
    if (!editingRecord) return;

    setUpdating(true);
    try {
      await updateAdminMaintenance(editingRecord.id, targetStatus, notes.trim() || null);
      setSuccessMsg(`Pothole #${editingRecord.id} maintenance status updated to ${targetStatus}.`);
      setEditingRecord(null);
      loadData();
    } catch (err) {
      alert(`Update failed: ${formatApiError(err)}`);
    } finally {
      setUpdating(false);
    }
  };

  const getMaintenanceBadge = (st) => {
    switch (st) {
      case 'COMPLETED':
        return { color: '#16a34a', bg: '#dcfce7', label: 'COMPLETED' };
      case 'IN_PROGRESS':
        return { color: '#2563eb', bg: '#dbeafe', label: 'IN PROGRESS' };
      default:
        return { color: '#d97706', bg: '#fef3c7', label: 'PENDING' };
    }
  };

  return (
    <div className="page-container">
      <div className="page-header">
        <h1 className="page-title">Road Repair & Maintenance Management</h1>
        <p className="page-subtitle">
          Track work orders and progress across detected road damage: PENDING, IN_PROGRESS, and COMPLETED repairs.
        </p>
      </div>

      {successMsg && (
        <div style={{ background: '#dcfce7', border: '1px solid #86efac', color: '#166534', padding: '0.75rem 1rem', borderRadius: '6px', marginBottom: '1rem', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
          <span>✓ {successMsg}</span>
          <button onClick={() => setSuccessMsg(null)} style={{ background: 'none', border: 'none', cursor: 'pointer', color: '#166534' }}>✕</button>
        </div>
      )}

      {error && (
        <div className="state-box state-error" style={{ marginBottom: '1rem' }}>
          <strong>Error:</strong> {error}
        </div>
      )}

      {/* Filters */}
      <div className="filter-bar" style={{ display: 'flex', flexWrap: 'wrap', gap: '1rem', alignItems: 'center', marginBottom: '1.25rem' }}>
        <div>
          <label style={{ fontSize: '0.85rem', color: '#475569', fontWeight: 600, marginRight: '0.4rem' }}>
            Work Order Status:
          </label>
          <select
            value={statusFilter}
            onChange={(e) => { setStatusFilter(e.target.value); setPage(1); }}
            style={{ padding: '0.45rem 0.6rem', border: '1px solid #cbd5e1', borderRadius: '4px', fontSize: '0.85rem' }}
          >
            <option value="ALL">All Statuses</option>
            <option value="PENDING">PENDING</option>
            <option value="IN_PROGRESS">IN_PROGRESS</option>
            <option value="COMPLETED">COMPLETED</option>
          </select>
        </div>

        <div>
          <label style={{ fontSize: '0.85rem', color: '#475569', fontWeight: 600, marginRight: '0.4rem' }}>
            Severity:
          </label>
          <select
            value={severityFilter}
            onChange={(e) => { setSeverityFilter(e.target.value); setPage(1); }}
            style={{ padding: '0.45rem 0.6rem', border: '1px solid #cbd5e1', borderRadius: '4px', fontSize: '0.85rem' }}
          >
            <option value="ALL">All Severities</option>
            <option value="HIGH">HIGH Priority</option>
            <option value="MEDIUM">MEDIUM Priority</option>
            <option value="LOW">LOW Priority</option>
          </select>
        </div>

        <div>
          <label style={{ fontSize: '0.85rem', color: '#475569', fontWeight: 600, marginRight: '0.4rem' }}>
            GPS Status:
          </label>
          <select
            value={gpsFilter}
            onChange={(e) => { setGpsFilter(e.target.value); setPage(1); }}
            style={{ padding: '0.45rem 0.6rem', border: '1px solid #cbd5e1', borderRadius: '4px', fontSize: '0.85rem' }}
          >
            <option value="ALL">All Records</option>
            <option value="VALID">Valid GPS Only</option>
            <option value="MISSING">Missing GPS</option>
          </select>
        </div>
      </div>

      {loading && (
        <div className="state-box state-loading">
          <p>Loading maintenance records…</p>
        </div>
      )}

      {!loading && (
        <>
          <div className="table-responsive">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Record ID</th>
                  <th>Image File</th>
                  <th>Severity</th>
                  <th>GPS Location</th>
                  <th>Maintenance Status</th>
                  <th>Maintenance Notes</th>
                  <th>Last Updated</th>
                  <th style={{ textAlign: 'center' }}>Update</th>
                </tr>
              </thead>
              <tbody>
                {records.length === 0 ? (
                  <tr>
                    <td colSpan={8} style={{ textAlign: 'center', padding: '2rem', color: '#64748b' }}>
                      No pothole maintenance records matched the filter.
                    </td>
                  </tr>
                ) : (
                  records.map((r) => {
                    const badge = getMaintenanceBadge(r.maintenance_status);
                    return (
                      <tr key={r.id}>
                        <td><strong>#{r.id}</strong></td>
                        <td>
                          <span style={{ fontFamily: 'monospace', fontSize: '0.8rem' }} title={r.image_filename}>
                            {r.image_filename}
                          </span>
                        </td>
                        <td><SeverityBadge category={r.severity_category} /></td>
                        <td style={{ fontSize: '0.8rem' }}>
                          {r.latitude != null && r.longitude != null ? (
                            <span style={{ color: '#166534', fontWeight: 500 }}>
                              [{r.latitude.toFixed(5)}, {r.longitude.toFixed(5)}]
                            </span>
                          ) : (
                            <span style={{ color: '#94a3b8' }}>MISSING</span>
                          )}
                        </td>
                        <td>
                          <span
                            style={{
                              display: 'inline-block',
                              padding: '0.2rem 0.6rem',
                              borderRadius: '12px',
                              fontSize: '0.75rem',
                              fontWeight: 700,
                              color: badge.color,
                              background: badge.bg,
                            }}
                          >
                            {badge.label}
                          </span>
                        </td>
                        <td style={{ fontSize: '0.8rem', color: '#334155', maxWidth: '220px' }}>
                          {r.maintenance_note ? (
                            <span>{r.maintenance_note}</span>
                          ) : (
                            <span style={{ color: '#94a3b8', fontStyle: 'italic' }}>None</span>
                          )}
                        </td>
                        <td style={{ fontSize: '0.75rem', color: '#64748b' }}>
                          {r.maintenance_updated_at?.slice(0, 16).replace('T', ' ') || r.created_at?.slice(0, 16).replace('T', ' ')}
                        </td>
                        <td style={{ textAlign: 'center' }}>
                          <button
                            className="btn-outline-primary"
                            onClick={() => handleOpenEdit(r)}
                            style={{ padding: '0.25rem 0.6rem', fontSize: '0.75rem' }}
                          >
                            ✎ Update
                          </button>
                        </td>
                      </tr>
                    );
                  })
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
              Page {page} of {Math.ceil(total / 20) || 1} ({total} total)
            </span>
            <button
              onClick={() => setPage((p) => Math.min(Math.ceil(total / 20) || 1, p + 1))}
              disabled={page >= Math.ceil(total / 20)}
              className="pagination-btn"
            >
              Next →
            </button>
          </div>
        </>
      )}

      {/* Edit Status Modal */}
      {editingRecord && (
        <div className="modal-backdrop" onClick={() => setEditingRecord(null)}>
          <div className="modal-content" onClick={(e) => e.stopPropagation()} style={{ maxWidth: '520px' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1rem', borderBottom: '1px solid #e2e8f0', paddingBottom: '0.75rem' }}>
              <h3 style={{ margin: 0, fontSize: '1.2rem', color: '#0f172a' }}>
                Update Repair Status — Record #{editingRecord.id}
              </h3>
              <button
                onClick={() => setEditingRecord(null)}
                style={{ background: 'none', border: 'none', fontSize: '1.25rem', cursor: 'pointer', color: '#64748b' }}
              >
                ✕
              </button>
            </div>

            <form onSubmit={handleSaveStatus}>
              <div style={{ marginBottom: '1rem' }}>
                <label style={{ display: 'block', fontSize: '0.85rem', fontWeight: 600, color: '#334155', marginBottom: '0.4rem' }}>
                  Target Maintenance Status:
                </label>
                <select
                  value={targetStatus}
                  onChange={(e) => setTargetStatus(e.target.value)}
                  style={{ width: '100%', padding: '0.6rem', border: '1px solid #cbd5e1', borderRadius: '4px', fontSize: '0.9rem' }}
                >
                  <option value="PENDING">PENDING — Repair scheduled/pending dispatch</option>
                  <option value="IN_PROGRESS">IN_PROGRESS — Crew on site / repair underway</option>
                  <option value="COMPLETED">COMPLETED — Road surface asphalt patch applied & verified</option>
                </select>
              </div>

              <div style={{ marginBottom: '1.25rem' }}>
                <label style={{ display: 'block', fontSize: '0.85rem', fontWeight: 600, color: '#334155', marginBottom: '0.4rem' }}>
                  Maintenance & Inspection Notes:
                </label>
                <textarea
                  rows={3}
                  value={notes}
                  onChange={(e) => setNotes(e.target.value)}
                  placeholder="e.g. Work order #402 dispatched. Cold mix asphalt applied by South Zone road crew. Surface re-leveled."
                  style={{ width: '100%', padding: '0.5rem', border: '1px solid #cbd5e1', borderRadius: '4px', fontSize: '0.85rem', boxSizing: 'border-box' }}
                />
              </div>

              <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '0.5rem', borderTop: '1px solid #e2e8f0', paddingTop: '1rem' }}>
                <button type="button" className="btn-outline-primary" onClick={() => setEditingRecord(null)}>
                  Cancel
                </button>
                <button type="submit" className="btn btn-primary" disabled={updating}>
                  {updating ? 'Saving Status…' : 'Save Status Update'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
