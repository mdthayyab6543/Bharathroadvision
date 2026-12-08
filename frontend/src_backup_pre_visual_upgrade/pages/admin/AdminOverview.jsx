import { useEffect, useState } from 'react';
import { fetchAdminOverview, formatApiError } from '../../api/client';
import { Link } from 'react-router-dom';

function StatCard({ title, value, color, subtitle }) {
  return (
    <div className="stat-card" style={{ borderTop: `4px solid ${color}` }}>
      <div className="stat-value" style={{ color: color }}>
        {value ?? 0}
      </div>
      <div className="stat-label">{title}</div>
      {subtitle && <div style={{ fontSize: '0.75rem', color: '#94a3b8', marginTop: '0.25rem' }}>{subtitle}</div>}
    </div>
  );
}

export default function AdminOverview() {
  const [stats, setStats] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  const loadData = () => {
    setLoading(true);
    setError(null);
    fetchAdminOverview()
      .then((res) => setStats(res.data))
      .catch((err) => setError(formatApiError(err)))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    loadData();
  }, []);

  return (
    <div className="page-container">
      <div className="page-header">
        <h1 className="page-title">Administrator System Metrics</h1>
        <p className="page-subtitle">
          Real-time database statistics, unique image moderation state, and repair priority progress.
        </p>
      </div>

      {loading && (
        <div className="state-box state-loading">
          <p>Compiling administrator metrics from SQLite…</p>
        </div>
      )}

      {error && (
        <div className="state-box state-error">
          <strong>Metrics Retrieval Failed:</strong>
          <p style={{ margin: '0.35rem 0' }}>{error}</p>
          <button className="btn btn-primary" onClick={loadData} style={{ marginTop: '0.5rem' }}>
            Retry
          </button>
        </div>
      )}

      {!loading && stats && (
        <>
          <h2 className="section-heading">Unique Uploaded Images (Moderation)</h2>
          <div className="card-grid">
            <StatCard title="Total Images" value={stats.total_images} color="#2563eb" subtitle="Excluding soft-deleted" />
            <StatCard title="Pending Review" value={stats.pending_review_images} color="#d97706" subtitle="Awaiting admin action" />
            <StatCard title="Approved" value={stats.approved_images} color="#16a34a" subtitle="Verified valid road imagery" />
            <StatCard title="Rejected" value={stats.rejected_images} color="#dc2626" subtitle="Defective / rejected" />
            <StatCard title="Soft Deleted" value={stats.deleted_images} color="#64748b" subtitle="Archived / hidden" />
          </div>

          <h2 className="section-heading">Pothole Detections & Repairs</h2>
          <div className="card-grid">
            <StatCard title="Total Detections" value={stats.total_detections} color="#0f172a" subtitle="All bounding boxes" />
            <StatCard title="HIGH Severity" value={stats.severity_breakdown?.HIGH || 0} color="#dc2626" subtitle="Critical hazards" />
            <StatCard title="MEDIUM Severity" value={stats.severity_breakdown?.MEDIUM || 0} color="#d97706" subtitle="Moderate degradation" />
            <StatCard title="LOW Severity" value={stats.severity_breakdown?.LOW || 0} color="#16a34a" subtitle="Surface defects" />
            <StatCard title="Maintenance Pending" value={stats.maintenance_breakdown?.PENDING || 0} color="#f59e0b" subtitle="Repairs needed" />
            <StatCard title="In Progress" value={stats.maintenance_breakdown?.IN_PROGRESS || 0} color="#3b82f6" subtitle="Work orders dispatched" />
            <StatCard title="Repairs Completed" value={stats.maintenance_breakdown?.COMPLETED || 0} color="#10b981" subtitle="Fixed roads" />
          </div>

          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(320px, 1fr))', gap: '1.5rem', marginTop: '2rem' }}>
            {/* GPS Summary Card */}
            <div style={{ background: '#fff', border: '1px solid var(--border)', borderRadius: '8px', padding: '1.25rem' }}>
              <h3 style={{ margin: '0 0 1rem', fontSize: '1.1rem', color: '#1e293b' }}>📍 Geo-Spatial Coordinate Coverage</h3>
              <div style={{ display: 'flex', flexDirection: 'column', gap: '0.75rem', fontSize: '0.9rem' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                  <span style={{ color: '#475569' }}>Valid GPS Coordinates:</span>
                  <strong style={{ color: '#16a34a' }}>{stats.geolocated_valid} detections</strong>
                </div>
                <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                  <span style={{ color: '#475569' }}>Missing GPS (EXIF None):</span>
                  <strong style={{ color: '#d97706' }}>{stats.missing_gps} detections</strong>
                </div>
                <div style={{ fontSize: '0.8rem', color: '#94a3b8', marginTop: '0.5rem', borderTop: '1px solid #f1f5f9', paddingTop: '0.5rem' }}>
                  GPS validity is extracted strictly from EXIF or verified manual tagging. Never fabricated.
                </div>
              </div>
            </div>

            {/* Quick Actions Card */}
            <div style={{ background: '#fff', border: '1px solid var(--border)', borderRadius: '8px', padding: '1.25rem' }}>
              <h3 style={{ margin: '0 0 1rem', fontSize: '1.1rem', color: '#1e293b' }}>⚡ Administrative Quick Actions</h3>
              <div style={{ display: 'flex', flexDirection: 'column', gap: '0.75rem' }}>
                <Link to="/admin/images" className="btn btn-primary" style={{ textAlign: 'center', textDecoration: 'none' }}>
                  Moderate Pending Images ({stats.pending_review_images})
                </Link>
                <Link to="/admin/maintenance" className="btn btn-secondary" style={{ textAlign: 'center', textDecoration: 'none' }}>
                  Manage Road Maintenance Orders
                </Link>
                <Link to="/admin/audit-logs" className="btn-outline-primary" style={{ textAlign: 'center', textDecoration: 'none', padding: '0.5rem' }}>
                  Inspect Administrative Audit Trail
                </Link>
              </div>
            </div>
          </div>

          {/* Recent Audit Log Preview */}
          <h2 className="section-heading" style={{ marginTop: '2.5rem' }}>Recent Administrative Logs</h2>
          <div className="table-responsive">
            <table className="data-table">
              <thead>
                <tr>
                  <th>ID</th>
                  <th>Action</th>
                  <th>Entity</th>
                  <th>Timestamp (UTC)</th>
                  <th>Details</th>
                </tr>
              </thead>
              <tbody>
                {stats.recent_activities?.length === 0 ? (
                  <tr>
                    <td colSpan={5} style={{ textAlign: 'center', padding: '1.5rem', color: '#64748b' }}>
                      No recent activity recorded.
                    </td>
                  </tr>
                ) : (
                  stats.recent_activities.map((a) => (
                    <tr key={a.id}>
                      <td>#{a.id}</td>
                      <td>
                        <span className="badge badge-neutral" style={{ fontWeight: 600 }}>
                          {a.admin_action}
                        </span>
                      </td>
                      <td>{a.entity_type} {a.entity_id ? `#${a.entity_id}` : ''}</td>
                      <td style={{ fontSize: '0.8rem', color: '#64748b' }}>
                        {a.performed_at?.slice(0, 19).replace('T', ' ')}
                      </td>
                      <td style={{ fontSize: '0.85rem', color: '#334155' }}>{a.details}</td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        </>
      )}
    </div>
  );
}
