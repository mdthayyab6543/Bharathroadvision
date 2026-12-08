// frontend/src/pages/admin/AdminOverview.jsx
import { useEffect, useState } from 'react';
import { 
  RiDashboard3Line, 
  RiRefreshLine, 
  RiImageLine, 
  RiAlertLine, 
  RiToolsLine,
  RiMapPinLine
} from 'react-icons/ri';
import { fetchAdminOverview, fetchContractorScorecard, formatApiError } from '../../api/client';

export default function AdminOverview() {
  const [stats, setStats] = useState(null);
  const [crews, setCrews] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  const loadData = () => {
    setLoading(true);
    setError(null);
    Promise.all([
      fetchAdminOverview(),
      fetchContractorScorecard().catch(() => ({ data: { crews: [] } })),
    ])
      .then(([res, scRes]) => {
        setStats(res.data);
        setCrews(scRes.data?.crews || []);
      })
      .catch((err) => setError(formatApiError(err)))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    loadData();
  }, []);

  return (
    <div className="brv-fade-in">
      <div className="page-header" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', flexWrap: 'wrap', gap: '1rem' }}>
        <div>
          <h1 className="page-title">
            <RiDashboard3Line /> System Telemetry &amp; Operational Overview
          </h1>
          <p className="page-subtitle">
            Consolidated metrics on uploaded imagery moderation states, hazard severities, and repair maintenance progression.
          </p>
        </div>
        <button className="btn btn-outline" onClick={loadData} disabled={loading}>
          <RiRefreshLine className={loading ? 'animate-spin' : ''} /> Refresh Overview
        </button>
      </div>

      {loading && (
        <div className="state-box state-loading">
          <RiRefreshLine className="animate-spin" />
          <span>Polling administrator data from SQLite registry…</span>
        </div>
      )}

      {error && (
        <div className="state-box state-error">
          <strong>Metrics Aggregation Error:</strong>
          <p style={{ margin: '0.35rem 0' }}>{error}</p>
          <button className="btn btn-primary" onClick={loadData} style={{ marginTop: '0.5rem' }}>
            Retry Query
          </button>
        </div>
      )}

      {!loading && stats && (
        <>
          {/* Moderation Metrics */}
          <h2 className="section-heading">
            <RiImageLine /> Image Moderation Status Breakdown
          </h2>
          <div className="card-grid">
            <div className="stat-card" style={{ borderTop: '4px solid var(--brv-navy)' }}>
              <div className="stat-value" style={{ color: 'var(--brv-navy)' }}>
                {stats.total_images}
              </div>
              <div className="stat-label">Total Unique Images</div>
              <div className="stat-subtitle">Excluding soft-deleted files</div>
            </div>

            <div className="stat-card" style={{ borderTop: '4px solid var(--sev-med)' }}>
              <div className="stat-value" style={{ color: 'var(--sev-med)' }}>
                {stats.pending_review_images}
              </div>
              <div className="stat-label">Pending Moderation</div>
              <div className="stat-subtitle">Awaiting administrator action</div>
            </div>

            <div className="stat-card" style={{ borderTop: '4px solid var(--sev-low)' }}>
              <div className="stat-value" style={{ color: 'var(--sev-low)' }}>
                {stats.approved_images}
              </div>
              <div className="stat-label">Approved Imagery</div>
              <div className="stat-subtitle">Confirmed genuine road hazards</div>
            </div>

            <div className="stat-card" style={{ borderTop: '4px solid var(--sev-high)' }}>
              <div className="stat-value" style={{ color: 'var(--sev-high)' }}>
                {stats.rejected_images}
              </div>
              <div className="stat-label">Rejected Submissions</div>
              <div className="stat-subtitle">Spam or corrupted footage</div>
            </div>

            <div className="stat-card" style={{ borderTop: '4px solid #64748b' }}>
              <div className="stat-value" style={{ color: '#64748b' }}>
                {stats.deleted_images}
              </div>
              <div className="stat-label">Soft-Deleted Images</div>
              <div className="stat-subtitle">Archived / hidden records</div>
            </div>
          </div>

          {/* Severity & Maintenance Progression */}
          <h2 className="section-heading">
            <RiToolsLine /> Pothole Severity &amp; Maintenance Work Orders
          </h2>
          <div className="card-grid">
            <div className="stat-card" style={{ borderTop: '4px solid var(--brv-navy)' }}>
              <div className="stat-value" style={{ color: 'var(--brv-navy)' }}>
                {stats.total_detections}
              </div>
              <div className="stat-label">Total Bounding Boxes</div>
              <div className="stat-subtitle">All localized surface defects</div>
            </div>

            <div className="stat-card" style={{ borderTop: '4px solid var(--sev-high)' }}>
              <div className="stat-value" style={{ color: 'var(--sev-high)' }}>
                {stats.severity_breakdown?.HIGH || 0}
              </div>
              <div className="stat-label">Critical High Severity</div>
              <div className="stat-subtitle">Hazardous impact areas</div>
            </div>

            <div className="stat-card" style={{ borderTop: '4px solid var(--sev-med)' }}>
              <div className="stat-value" style={{ color: 'var(--sev-med)' }}>
                {stats.maintenance_breakdown?.PENDING || 0}
              </div>
              <div className="stat-label">Repairs Pending</div>
              <div className="stat-subtitle">Work orders awaiting dispatch</div>
            </div>

            <div className="stat-card" style={{ borderTop: '4px solid #3b82f6' }}>
              <div className="stat-value" style={{ color: '#3b82f6' }}>
                {stats.maintenance_breakdown?.IN_PROGRESS || 0}
              </div>
              <div className="stat-label">Repairs In Progress</div>
              <div className="stat-subtitle">Maintenance crews deployed</div>
            </div>

            <div className="stat-card" style={{ borderTop: '4px solid var(--sev-low)' }}>
              <div className="stat-value" style={{ color: 'var(--sev-low)' }}>
                {stats.maintenance_breakdown?.COMPLETED || 0}
              </div>
              <div className="stat-label">Repairs Completed</div>
              <div className="stat-subtitle">Road surface restored</div>
            </div>
          </div>

          {/* Geolocation Coverage Card */}
          <div className="brv-card" style={{ marginTop: '1.5rem', background: '#f8fafc' }}>
            <h3 style={{ margin: '0 0 0.75rem', fontSize: '1.05rem', color: 'var(--brv-navy)', display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
              <RiMapPinLine /> Coordinate Telemetry Precision
            </h3>
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(240px, 1fr))', gap: '1rem', fontSize: '0.9rem' }}>
              <div>
                <span style={{ color: 'var(--brv-text-muted)' }}>Verified GPS Detections:</span>{' '}
                <strong style={{ color: 'var(--sev-low)' }}>{stats.geolocated_valid} records</strong>
              </div>
              <div>
                <span style={{ color: 'var(--brv-text-muted)' }}>Missing EXIF Coordinates:</span>{' '}
                <strong style={{ color: 'var(--sev-med)' }}>{stats.missing_gps} records</strong>
              </div>
            </div>
          </div>

          {crews.length > 0 && (
            <div className="brv-card" style={{ marginTop: '1.5rem' }}>
              <h3 style={{ margin: '0 0 0.75rem', fontSize: '1.05rem', color: 'var(--brv-navy)' }}>
                👷 Contractor &amp; Crew SLA Scorecard
              </h3>
              <div style={{ overflowX: 'auto' }}>
                <table className="brv-table">
                  <thead>
                    <tr>
                      <th>Assigned Crew / Contractor</th>
                      <th>Total Assigned</th>
                      <th>Completed</th>
                      <th>SLA Compliance</th>
                    </tr>
                  </thead>
                  <tbody>
                    {crews.map((c) => (
                      <tr key={c.crew}>
                        <td><strong>{c.crew}</strong></td>
                        <td>{c.total}</td>
                        <td style={{ color: 'var(--brv-green)', fontWeight: 600 }}>{c.completed}</td>
                        <td><strong>{c.sla_compliance_pct}%</strong></td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}
        </>
      )}
    </div>
  );
}
