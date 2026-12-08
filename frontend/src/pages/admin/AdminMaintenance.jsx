// frontend/src/pages/admin/AdminMaintenance.jsx
import { useEffect, useState } from 'react';
import { 
  RiToolsLine, 
  RiRefreshLine, 
  RiEditLine, 
  RiCheckDoubleLine,
  RiTimeLine,
  RiFilter3Line,
  RiDownload2Line,
  RiFileTextLine
} from 'react-icons/ri';
import {
  fetchAdminMaintenance,
  updateAdminMaintenance,
  uploadRepairPhoto,
  fetchAdminDigest,
  sendWebhookAlert,
  bulkAssignMaintenance,
  formatApiError,
} from '../../api/client';
import { exportRecordsToCSV, exportWorkOrderMarkdown } from '../../utils/exportReport';
import SeverityBadge from '../../components/SeverityBadge';
import BeforeAfterSlider from '../../components/BeforeAfterSlider';

function estimateRepair(severityCategory, severityScore) {
  const cat = (severityCategory || 'LOW').toUpperCase();
  const score = Number(severityScore) || 0;
  if (cat === 'HIGH') {
    const kg = Math.round(65 + Math.min(35, score * 0.35));
    const cost = kg * 75;
    return { kg, cost };
  }
  if (cat === 'MEDIUM') {
    const kg = Math.round(30 + Math.min(25, score * 0.25));
    const cost = kg * 70;
    return { kg, cost };
  }
  const kg = Math.round(12 + Math.min(13, score * 0.15));
  const cost = kg * 65;
  return { kg, cost };
}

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
  const [repairUploading, setRepairUploading] = useState(false);
  const [digestData, setDigestData] = useState(null);
  const [webhookUrl, setWebhookUrl] = useState(() => localStorage.getItem('brv-webhook-url') || '');
  const [selectedIds, setSelectedIds] = useState([]);
  const [bulkCrew, setBulkCrew] = useState('');
  const [assignedCrew, setAssignedCrew] = useState('');
  const [wardName, setWardName] = useState('');
  const [updating, setUpdating] = useState(false);

  const loadData = () => {
    setLoading(true);
    setError(null);
    const hasGpsParam = gpsFilter === 'VALID' ? true : gpsFilter === 'MISSING' ? false : null;
    fetchAdminMaintenance(page, 20, statusFilter, severityFilter, hasGpsParam)
      .then((res) => {
        setRecords(res.data.records || []);
        setTotal(res.data.total || 0);
      })
      .catch((err) => setError(formatApiError(err)))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    loadData();
  }, [page, statusFilter, severityFilter, gpsFilter]);

  useEffect(() => {
    const params = new URLSearchParams(window.location.search);
    const recId = params.get('record');
    if (recId && records.length > 0 && !editingRecord) {
      const match = records.find((r) => String(r.id) === recId);
      if (match) handleOpenEdit(match);
    }
  }, [records]);

  const handleOpenEdit = (rec) => {
    setEditingRecord(rec);
    setTargetStatus(rec.maintenance_status || 'IN_PROGRESS');
    setNotes(rec.maintenance_note || '');
    setAssignedCrew(rec.assigned_crew || '');
    setWardName(rec.ward_name || '');
  };

  const handleRepairPhotoUpload = async (e) => {
    const file = e.target.files?.[0];
    if (!file || !editingRecord) return;
    setRepairUploading(true);
    try {
      const fd = new FormData();
      fd.append('file', file);
      const res = await uploadRepairPhoto(editingRecord.id, fd);
      setEditingRecord((prev) => ({ ...prev, repair_photo_filename: res.data.repair_photo_filename }));
      setSuccessMsg(`Post-repair photo uploaded for Pothole #${editingRecord.id}.`);
      loadRecords();
    } catch (err) {
      setError(formatApiError(err));
    } finally {
      setRepairUploading(false);
    }
  };

  const handleSaveStatus = async (e) => {
    e.preventDefault();
    if (!editingRecord) return;

    setUpdating(true);
    try {
      await updateAdminMaintenance(
        editingRecord.id,
        targetStatus,
        notes.trim() || null,
        assignedCrew.trim() || null,
        wardName.trim() || null
      );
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
        return <span className="badge badge-low">Completed</span>;
      case 'IN_PROGRESS':
        return <span className="badge" style={{ background: '#dbeafe', color: '#1d4ed8', border: '1px solid #93c5fd' }}>In Progress</span>;
      default:
        return <span className="badge badge-medium">Pending Work Order</span>;
    }
  };

  const totalPages = Math.ceil(total / 20) || 1;

  return (
    <div className="brv-fade-in">
      <div className="page-header" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', flexWrap: 'wrap', gap: '1rem' }}>
        <div>
          <h1 className="page-title">
            <RiToolsLine /> Road Repair Lifecycle &amp; Maintenance Operations
          </h1>
          <p className="page-subtitle">
            Manage municipal repair tickets, prioritize hazardous potholes, and log asphalt remediation progress ({total} records).
          </p>
        </div>
        <div style={{ display: 'flex', gap: '0.5rem', flexWrap: 'wrap' }}>
          <button
            className="btn btn-outline"
            onClick={() => exportRecordsToCSV(records, 'bharat-road-vision-work-orders.csv')}
            disabled={loading || records.length === 0}
            title="Export visible work orders to CSV"
          >
            <RiDownload2Line /> Export CSV
          </button>
          <button
            className="btn btn-outline"
            onClick={() => exportWorkOrderMarkdown(records, 'Bharat Road Vision — Municipal Work Order Report')}
            disabled={loading || records.length === 0}
            title="Export formatted work order report"
          >
            <RiFileTextLine /> Export Work Order
          </button>
          <button
            type="button"
            className="btn btn-saffron"
            onClick={async () => {
              try {
                const res = await fetchAdminDigest('daily');
                setDigestData(res.data);
              } catch (err) {
                setError(formatApiError(err));
              }
            }}
          >
            Daily Digest
          </button>
          <button className="btn btn-outline" onClick={loadData} disabled={loading}>
            <RiRefreshLine className={loading ? 'animate-spin' : ''} /> Refresh Work Orders
          </button>
        </div>
      </div>

      {successMsg && (
        <div style={{ background: '#dcfce7', border: '1px solid #86efac', color: '#166534', padding: '0.75rem 1rem', borderRadius: 'var(--radius-sm)', marginBottom: '1.25rem', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
          <span>✓ {successMsg}</span>
          <button onClick={() => setSuccessMsg(null)} style={{ background: 'none', border: 'none', color: '#166534', cursor: 'pointer', fontWeight: 'bold' }}>✕</button>
        </div>
      )}

      {error && (
        <div className="state-box state-error" style={{ marginBottom: '1.25rem' }}>
          <strong>Maintenance Retrieval Error:</strong>
          <p style={{ margin: '0.25rem 0 0' }}>{error}</p>
        </div>
      )}

      {/* Filter Bar */}
      <div className="brv-card" style={{ padding: '1rem 1.25rem', marginBottom: '1.25rem' }}>
        <div style={{ display: 'flex', flexWrap: 'wrap', gap: '1.5rem', alignItems: 'center' }}>
          {/* Status Filter */}
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
            <span style={{ fontSize: '0.85rem', fontWeight: 700, color: 'var(--brv-navy)' }}>
              Status:
            </span>
            {['ALL', 'PENDING', 'IN_PROGRESS', 'COMPLETED'].map((st) => (
              <button
                key={st}
                className={`filter-btn ${statusFilter === st ? 'active' : ''}`}
                onClick={() => { setStatusFilter(st); setPage(1); }}
              >
                {st === 'ALL' ? 'All' : st}
              </button>
            ))}
          </div>

          {/* Severity Filter */}
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
            <span style={{ fontSize: '0.85rem', fontWeight: 700, color: 'var(--brv-navy)' }}>
              Severity:
            </span>
            {['ALL', 'LOW', 'MEDIUM', 'HIGH'].map((sv) => (
              <button
                key={sv}
                className={`filter-btn ${severityFilter === sv ? 'active' : ''}`}
                onClick={() => { setSeverityFilter(sv); setPage(1); }}
              >
                {sv}
              </button>
            ))}
          </div>

          {/* GPS Filter */}
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
            <span style={{ fontSize: '0.85rem', fontWeight: 700, color: 'var(--brv-navy)' }}>
              GPS:
            </span>
            {['ALL', 'VALID', 'MISSING'].map((gf) => (
              <button
                key={gf}
                className={`filter-btn ${gpsFilter === gf ? 'active' : ''}`}
                onClick={() => { setGpsFilter(gf); setPage(1); }}
              >
                {gf}
              </button>
            ))}
          </div>
        </div>
      </div>

      {loading && (
        <div className="state-box state-loading">
          <RiRefreshLine className="animate-spin" />
          <span>Polling maintenance work orders from SQLite…</span>
        </div>
      )}

      {!loading && (
        <>
          {selectedIds.length > 0 && (
            <div className="brv-card" style={{ marginBottom: '1rem', padding: '0.75rem 1rem', background: '#eff6ff', borderColor: '#93c5fd', display: 'flex', gap: '0.6rem', alignItems: 'center', flexWrap: 'wrap' }}>
              <strong style={{ fontSize: '0.85rem', color: 'var(--brv-navy)' }}>{selectedIds.length} selected:</strong>
              <input
                type="text"
                value={bulkCrew}
                onChange={(e) => setBulkCrew(e.target.value)}
                placeholder="Crew / Contractor name"
                style={{ padding: '0.35rem 0.6rem', fontSize: '0.82rem', border: '1px solid var(--brv-border-dark)', borderRadius: '4px' }}
              />
              <button
                type="button"
                className="btn btn-primary"
                style={{ padding: '0.35rem 0.75rem', fontSize: '0.8rem' }}
                disabled={!bulkCrew.trim()}
                onClick={async () => {
                  try {
                    await bulkAssignMaintenance(selectedIds, bulkCrew.trim());
                    setSuccessMsg(`Assigned ${selectedIds.length} work orders to ${bulkCrew.trim()}.`);
                    setSelectedIds([]);
                    setBulkCrew('');
                    loadRecords();
                  } catch (err) {
                    setError(formatApiError(err));
                  }
                }}
              >
                Bulk Assign Crew
              </button>
              <button type="button" className="btn btn-outline" style={{ padding: '0.35rem 0.6rem', fontSize: '0.78rem' }} onClick={() => setSelectedIds([])}>
                Clear
              </button>
            </div>
          )}
          <div className="table-responsive">
            <table className="data-table">
              <thead>
                <tr>
                  <th style={{ width: '36px' }}>Sel</th>
                  <th style={{ width: '60px' }}>ID</th>
                  <th>Image Filename</th>
                  <th>Severity</th>
                  <th>Repair Status</th>
                  <th>GPS Coordinates</th>
                  <th>Maintenance Notes</th>
                  <th>Logged Date</th>
                  <th style={{ textAlign: 'center', width: '130px' }}>Action</th>
                </tr>
              </thead>
              <tbody>
                {records.length === 0 ? (
                  <tr>
                    <td colSpan={8} style={{ textAlign: 'center', padding: '3rem 1rem', color: 'var(--brv-text-muted)' }}>
                      No road maintenance records found matching the active filter criteria.
                    </td>
                  </tr>
                ) : (
                  records.map((r) => (
                    <tr key={r.id}>
                      <td>
                        <input
                          type="checkbox"
                          checked={selectedIds.includes(r.id)}
                          onChange={(e) => setSelectedIds((prev) => e.target.checked ? [...prev, r.id] : prev.filter((id) => id !== r.id))}
                        />
                      </td>
                      <td><strong>#{r.id}</strong></td>
                      <td>
                        <span style={{ fontFamily: 'monospace', fontSize: '0.8rem' }} title={r.image_filename}>
                          {r.image_filename.length > 25 ? `${r.image_filename.slice(0, 25)}…` : r.image_filename}
                        </span>
                      </td>
                      <td>
                        <SeverityBadge category={r.severity_category} score={r.severity_score} />
                      </td>
                      <td>
                        <div style={{ display: 'flex', flexDirection: 'column', gap: '0.25rem', alignItems: 'flex-start' }}>
                          {getMaintenanceBadge(r.maintenance_status)}
                          {r.severity_category === 'HIGH' &&
                            r.maintenance_status === 'PENDING' &&
                            r.created_at &&
                            Date.now() - new Date(r.created_at).getTime() > 48 * 3600 * 1000 && (
                              <span className="badge badge-high" style={{ fontSize: '0.68rem' }}>
                                SLA Overdue (&gt;48h)
                              </span>
                            )}
                          {r.assigned_crew && (
                            <span style={{ fontSize: '0.72rem', color: 'var(--brv-navy)', fontWeight: 600 }}>
                              Crew: {r.assigned_crew}
                            </span>
                          )}
                          {r.ward_name && (
                            <span style={{ fontSize: '0.7rem', color: 'var(--brv-text-muted)' }}>
                              Ward: {r.ward_name}
                            </span>
                          )}
                        </div>
                      </td>
                      <td>
                        {r.latitude != null ? (
                          <span style={{ fontSize: '0.8rem', color: 'var(--sev-low)', fontWeight: 600 }}>
                            [{r.latitude.toFixed(4)}, {r.longitude.toFixed(4)}]
                          </span>
                        ) : (
                          <span style={{ fontSize: '0.75rem', color: 'var(--brv-text-muted)' }}>MISSING</span>
                        )}
                      </td>
                      <td style={{ fontSize: '0.8rem', color: 'var(--brv-text-secondary)', maxWidth: '200px', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                        {r.maintenance_note || <span style={{ color: '#94a3b8' }}>—</span>}
                      </td>
                      <td style={{ fontSize: '0.8rem', color: 'var(--brv-text-muted)', whiteSpace: 'nowrap' }}>
                        {r.created_at?.slice(0, 16).replace('T', ' ')}
                      </td>
                      <td style={{ textAlign: 'center', whiteSpace: 'nowrap' }}>
                        <button
                          className="btn btn-outline-primary"
                          style={{ padding: '0.25rem 0.65rem', fontSize: '0.75rem' }}
                          onClick={() => handleOpenEdit(r)}
                        >
                          <RiEditLine /> Update Status
                        </button>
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

      {/* Digest Modal */}
      {digestData && (
        <div className="modal-backdrop" onClick={() => setDigestData(null)}>
          <div className="modal-content brv-fade-in" style={{ maxWidth: '460px' }} onClick={(e) => e.stopPropagation()}>
            <h3 style={{ margin: '0 0 0.75rem', color: 'var(--brv-navy)' }}>
              📊 {digestData.period === 'weekly' ? 'Weekly' : 'Daily'} Maintenance Digest
            </h3>
            <div style={{ display: 'flex', gap: '0.5rem', marginBottom: '1rem' }}>
              <button
                type="button"
                className={`btn ${digestData.period === 'daily' ? 'btn-primary' : 'btn-outline'}`}
                style={{ padding: '0.3rem 0.7rem', fontSize: '0.8rem' }}
                onClick={async () => setDigestData((await fetchAdminDigest('daily')).data)}
              >
                Daily (24h)
              </button>
              <button
                type="button"
                className={`btn ${digestData.period === 'weekly' ? 'btn-primary' : 'btn-outline'}`}
                style={{ padding: '0.3rem 0.7rem', fontSize: '0.8rem' }}
                onClick={async () => setDigestData((await fetchAdminDigest('weekly')).data)}
              >
                Weekly (7d)
              </button>
            </div>
            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '0.75rem', marginBottom: '1rem' }}>
              <div className="stat-card" style={{ padding: '0.75rem' }}>
                <div className="stat-value" style={{ fontSize: '1.4rem' }}>{digestData.new_detections}</div>
                <div className="stat-label">New Detections</div>
              </div>
              <div className="stat-card" style={{ padding: '0.75rem' }}>
                <div className="stat-value" style={{ fontSize: '1.4rem', color: 'var(--brv-green)' }}>{digestData.resolved_tickets}</div>
                <div className="stat-label">Resolved Tickets</div>
              </div>
              <div className="stat-card" style={{ padding: '0.75rem' }}>
                <div className="stat-value" style={{ fontSize: '1.4rem', color: 'var(--sev-med)' }}>{digestData.pending_high}</div>
                <div className="stat-label">Pending HIGH</div>
              </div>
              <div className="stat-card" style={{ padding: '0.75rem' }}>
                <div className="stat-value" style={{ fontSize: '1.4rem', color: 'var(--sev-high)' }}>{digestData.overdue_high_sla}</div>
                <div className="stat-label">Overdue SLA (&gt;48h)</div>
              </div>
            </div>
            <div style={{ marginBottom: '0.85rem' }}>
              <label style={{ display: 'block', fontSize: '0.78rem', fontWeight: 600, color: 'var(--brv-navy)', marginBottom: '0.3rem' }}>
                Discord / Slack Webhook URL (Optional):
              </label>
              <div style={{ display: 'flex', gap: '0.4rem' }}>
                <input
                  type="url"
                  value={webhookUrl}
                  onChange={(e) => {
                    setWebhookUrl(e.target.value);
                    localStorage.setItem('brv-webhook-url', e.target.value);
                  }}
                  placeholder="https://discord.com/api/webhooks/..."
                  style={{ flex: 1, padding: '0.4rem 0.6rem', fontSize: '0.8rem', border: '1px solid var(--brv-border-dark)', borderRadius: '4px' }}
                />
                <button
                  type="button"
                  className="btn btn-saffron"
                  style={{ padding: '0.4rem 0.7rem', fontSize: '0.78rem' }}
                  disabled={!webhookUrl.trim()}
                  onClick={async () => {
                    const msg = `🚨 Bharat Road Vision (${digestData.period.toUpperCase()}): ${digestData.new_detections} new, ${digestData.resolved_tickets} resolved, ${digestData.pending_high} pending HIGH, ${digestData.overdue_high_sla} overdue SLA (>48h).`;
                    try {
                      await sendWebhookAlert(webhookUrl.trim(), msg);
                      setSuccessMsg('Webhook alert sent successfully.');
                    } catch (err) {
                      setError(formatApiError(err));
                    }
                  }}
                >
                  Send Alert
                </button>
              </div>
            </div>

            <div style={{ display: 'flex', justifyContent: 'space-between', gap: '0.5rem' }}>
              <button
                type="button"
                className="btn btn-primary"
                onClick={() => {
                  const text = `*Bharat Road Vision — ${digestData.period === 'weekly' ? 'Weekly' : 'Daily'} Municipal Brief*\n• New Detections: ${digestData.new_detections}\n• Resolved Tickets: ${digestData.resolved_tickets}\n• Pending HIGH: ${digestData.pending_high}\n• Overdue SLA (>48h): ${digestData.overdue_high_sla}`;
                  navigator.clipboard?.writeText(text);
                  setSuccessMsg('Municipal brief copied to clipboard for WhatsApp/Email.');
                }}
              >
                📋 Copy Brief
              </button>
              <button type="button" className="btn btn-outline" onClick={() => setDigestData(null)}>Close</button>
            </div>
          </div>
        </div>
      )}

      {/* Edit Status Modal */}
      {editingRecord && (
        <div className="modal-backdrop" onClick={() => setEditingRecord(null)}>
          <div className="modal-content brv-fade-in" style={{ maxWidth: '480px' }} onClick={(e) => e.stopPropagation()}>
            <h3 style={{ margin: '0 0 1rem', fontSize: '1.2rem', color: 'var(--brv-navy)' }}>
              🔧 Update Maintenance Status — Pothole #{editingRecord.id}
            </h3>

            {(() => {
              const est = estimateRepair(editingRecord.severity_category, editingRecord.severity_score);
              return (
                <div style={{ marginBottom: '1rem', padding: '0.6rem 0.8rem', background: '#f0fdf4', border: '1px solid #bbf7d0', borderRadius: 'var(--radius-sm)', fontSize: '0.82rem', color: '#166534' }}>
                  💰 <strong>Estimated Repair Budget:</strong> ₹{est.cost.toLocaleString('en-IN')} · <strong>Cold-Mix Asphalt:</strong> ~{est.kg} kg
                </div>
              );
            })()}

            <form onSubmit={handleSaveStatus}>
              <div style={{ marginBottom: '1rem' }}>
                <label style={{ display: 'block', fontSize: '0.85rem', fontWeight: 600, color: 'var(--brv-navy)', marginBottom: '0.4rem' }}>
                  Target Repair Status:
                </label>
                <select
                  value={targetStatus}
                  onChange={(e) => setTargetStatus(e.target.value)}
                  style={{ width: '100%', padding: '0.55rem', fontSize: '0.9rem', border: '1px solid var(--brv-border-dark)', borderRadius: 'var(--radius-sm)' }}
                >
                  <option value="PENDING">PENDING (Awaiting Crew Dispatch)</option>
                  <option value="IN_PROGRESS">IN_PROGRESS (Remediation Underway)</option>
                  <option value="COMPLETED">COMPLETED (Patching Finalized)</option>
                </select>
              </div>

              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '0.75rem', marginBottom: '1rem' }}>
                <div>
                  <label style={{ display: 'block', fontSize: '0.85rem', fontWeight: 600, color: 'var(--brv-navy)', marginBottom: '0.4rem' }}>
                    Assigned Crew / Contractor:
                  </label>
                  <input
                    type="text"
                    value={assignedCrew}
                    onChange={(e) => setAssignedCrew(e.target.value)}
                    placeholder="e.g. Ward-4 Alpha Crew"
                    style={{ width: '100%', padding: '0.5rem', fontSize: '0.85rem', border: '1px solid var(--brv-border-dark)', borderRadius: 'var(--radius-sm)' }}
                  />
                </div>
                <div>
                  <label style={{ display: 'block', fontSize: '0.85rem', fontWeight: 600, color: 'var(--brv-navy)', marginBottom: '0.4rem' }}>
                    Ward / Highway Corridor:
                  </label>
                  <input
                    type="text"
                    value={wardName}
                    onChange={(e) => setWardName(e.target.value)}
                    placeholder="e.g. NH-44 / MG Road"
                    style={{ width: '100%', padding: '0.5rem', fontSize: '0.85rem', border: '1px solid var(--brv-border-dark)', borderRadius: 'var(--radius-sm)' }}
                  />
                </div>
              </div>

              <div style={{ marginBottom: '1.25rem' }}>
                <label style={{ display: 'block', fontSize: '0.85rem', fontWeight: 600, color: 'var(--brv-navy)', marginBottom: '0.4rem' }}>
                  Remediation Work Notes:
                </label>
                <textarea
                  value={notes}
                  onChange={(e) => setNotes(e.target.value)}
                  placeholder="e.g. Dispatched cold-mix asphalt team on Nov 16; surface level restored."
                  rows={3}
                  style={{ width: '100%', padding: '0.55rem', fontSize: '0.85rem', border: '1px solid var(--brv-border-dark)', borderRadius: 'var(--radius-sm)' }}
                />
              </div>

              <div style={{ marginBottom: '1.25rem' }}>
                <label style={{ display: 'block', fontSize: '0.85rem', fontWeight: 600, color: 'var(--brv-navy)', marginBottom: '0.4rem' }}>
                  Post-Repair Verification Photo:
                </label>
                {editingRecord.repair_photo_filename && (
                  <div style={{ marginBottom: '0.6rem' }}>
                    <BeforeAfterSlider
                      beforeUrl={`/api/detections/${editingRecord.id}/image`}
                      afterUrl={`/api/admin/maintenance/${editingRecord.id}/repair-photo?t=${editingRecord.repair_photo_filename}`}
                    />
                  </div>
                )}
                <input
                  type="file"
                  accept="image/*"
                  onChange={handleRepairPhotoUpload}
                  disabled={repairUploading}
                  style={{ fontSize: '0.8rem' }}
                />
                {repairUploading && <span style={{ fontSize: '0.78rem', color: 'var(--brv-text-muted)', marginLeft: '0.5rem' }}>Uploading…</span>}
              </div>

              <div style={{ marginBottom: '1.25rem', display: 'flex', alignItems: 'center', gap: '1rem', padding: '0.75rem', background: '#f8fafc', borderRadius: 'var(--radius-sm)', border: '1px solid var(--brv-border)' }}>
                <img
                  src={`https://api.qrserver.com/v1/create-qr-code/?size=96x96&data=${encodeURIComponent(`${window.location.origin}/admin/maintenance?record=${editingRecord.id}`)}`}
                  alt={`QR Code for Work Order #${editingRecord.id}`}
                  width={96}
                  height={96}
                  style={{ borderRadius: '4px', background: '#fff', padding: '4px', border: '1px solid var(--brv-border)' }}
                />
                <div style={{ fontSize: '0.8rem', color: 'var(--brv-text-secondary)' }}>
                  <strong style={{ color: 'var(--brv-navy)', display: 'block', marginBottom: '0.2rem' }}>
                    Field Crew QR Sign-Off
                  </strong>
                  Scan on-site to jump directly to Work Order #{editingRecord.id} and upload the post-repair photo.
                </div>
              </div>

              <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '0.5rem' }}>
                <button type="button" className="btn btn-outline" onClick={() => setEditingRecord(null)}>
                  Cancel
                </button>
                <button type="submit" className="btn btn-primary" disabled={updating}>
                  {updating ? 'Saving Work Order…' : 'Save Status'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
