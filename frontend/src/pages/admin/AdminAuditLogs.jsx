// frontend/src/pages/admin/AdminAuditLogs.jsx
import { useEffect, useState } from 'react';
import { 
  RiHistoryLine, 
  RiRefreshLine, 
  RiFilter3Line 
} from 'react-icons/ri';
import { fetchAdminAuditLogs, formatApiError } from '../../api/client';

export default function AdminAuditLogs() {
  const [logs, setLogs] = useState([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [actionFilter, setActionFilter] = useState('ALL');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  const loadLogs = () => {
    setLoading(true);
    setError(null);
    fetchAdminAuditLogs(page, 25, actionFilter)
      .then((res) => {
        setLogs(res.data.logs || []);
        setTotal(res.data.total || 0);
      })
      .catch((err) => setError(formatApiError(err)))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    loadLogs();
  }, [page, actionFilter]);

  const getActionBadge = (action) => {
    const act = (action || '').toUpperCase();
    switch (act) {
      case 'LOGIN':
        return <span className="badge" style={{ background: '#dbeafe', color: '#1d4ed8', border: '1px solid #93c5fd' }}>LOGIN</span>;
      case 'APPROVE_IMAGE':
        return <span className="badge badge-low">APPROVE IMAGE</span>;
      case 'REJECT_IMAGE':
        return <span className="badge badge-high">REJECT IMAGE</span>;
      case 'SOFT_DELETE_IMAGE':
        return <span className="badge" style={{ background: '#f3e8ff', color: '#7e22ce', border: '1px solid #d8b4fe' }}>DELETE IMAGE</span>;
      case 'UPDATE_MAINTENANCE':
        return <span className="badge badge-medium">UPDATE MAINTENANCE</span>;
      default:
        return <span className="badge badge-neutral">{act}</span>;
    }
  };

  const totalPages = Math.ceil(total / 25) || 1;

  return (
    <div className="brv-fade-in">
      <div className="page-header" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', flexWrap: 'wrap', gap: '1rem' }}>
        <div>
          <h1 className="page-title">
            <RiHistoryLine /> Immutable Security &amp; Administrative Audit Trail
          </h1>
          <p className="page-subtitle">
            Cryptographically authenticated log recording moderation verdicts, maintenance updates, and administrative authentication ({total} entries).
          </p>
        </div>
        <button className="btn btn-outline" onClick={loadLogs} disabled={loading}>
          <RiRefreshLine className={loading ? 'animate-spin' : ''} /> Refresh Audit Trail
        </button>
      </div>

      {error && (
        <div className="state-box state-error" style={{ marginBottom: '1.25rem' }}>
          <strong>Audit Log Query Failed:</strong>
          <p style={{ margin: '0.25rem 0 0' }}>{error}</p>
        </div>
      )}

      {/* Filter Bar */}
      <div className="brv-card" style={{ padding: '0.85rem 1.25rem', marginBottom: '1.25rem' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '1rem', flexWrap: 'wrap' }}>
          <label style={{ fontSize: '0.85rem', color: 'var(--brv-navy)', fontWeight: 700, display: 'flex', alignItems: 'center', gap: '0.35rem' }}>
            <RiFilter3Line /> Filter Action Type:
          </label>
          <select
            value={actionFilter}
            onChange={(e) => { setActionFilter(e.target.value); setPage(1); }}
            style={{ padding: '0.45rem 0.85rem', border: '1px solid var(--brv-border-dark)', borderRadius: 'var(--radius-sm)', fontSize: '0.85rem', background: '#fff' }}
          >
            <option value="ALL">All Recorded Actions</option>
            <option value="LOGIN">LOGIN</option>
            <option value="LOGOUT">LOGOUT</option>
            <option value="APPROVE_IMAGE">APPROVE_IMAGE</option>
            <option value="REJECT_IMAGE">REJECT_IMAGE</option>
            <option value="SOFT_DELETE_IMAGE">SOFT_DELETE_IMAGE</option>
            <option value="UPDATE_MAINTENANCE">UPDATE_MAINTENANCE</option>
          </select>
        </div>
      </div>

      {loading && (
        <div className="state-box state-loading">
          <RiRefreshLine className="animate-spin" />
          <span>Streaming cryptographically logged administrative history…</span>
        </div>
      )}

      {!loading && (
        <>
          <div className="table-responsive">
            <table className="data-table">
              <thead>
                <tr>
                  <th style={{ width: '70px' }}>Log ID</th>
                  <th style={{ width: '180px' }}>Action Type</th>
                  <th style={{ width: '140px' }}>Target Entity</th>
                  <th style={{ width: '180px' }}>UTC Timestamp</th>
                  <th>Action Details / Audit Metadata</th>
                </tr>
              </thead>
              <tbody>
                {logs.length === 0 ? (
                  <tr>
                    <td colSpan={5} style={{ textAlign: 'center', padding: '3rem 1rem', color: 'var(--brv-text-muted)' }}>
                      No administrative audit records found matching the active filter.
                    </td>
                  </tr>
                ) : (
                  logs.map((l) => {
                    const actionName = l.admin_action || l.action || 'UNKNOWN';
                    const entityStr = l.entity_id != null ? `${l.entity_type || 'Entity'} #${l.entity_id}` : (l.entity_type || '—');
                    const timeStr = l.performed_at || l.timestamp || '';
                    return (
                      <tr key={l.id}>
                        <td><strong>#{l.id}</strong></td>
                        <td>{getActionBadge(actionName)}</td>
                        <td>
                          <span style={{ fontFamily: 'monospace', fontSize: '0.85rem' }}>
                            {entityStr}
                          </span>
                        </td>
                        <td style={{ fontSize: '0.8rem', color: 'var(--brv-text-muted)', whiteSpace: 'nowrap' }}>
                          {timeStr?.slice(0, 19).replace('T', ' ')}
                        </td>
                        <td style={{ fontSize: '0.85rem', color: 'var(--brv-text-secondary)' }}>
                          {l.details || '—'}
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
    </div>
  );
}
