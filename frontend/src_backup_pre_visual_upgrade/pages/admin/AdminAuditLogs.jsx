import { useEffect, useState } from 'react';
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
        setLogs(res.data.logs);
        setTotal(res.data.total);
      })
      .catch((err) => setError(formatApiError(err)))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    loadLogs();
  }, [page, actionFilter]);

  const getActionBadgeColor = (action) => {
    switch (action) {
      case 'LOGIN':
        return '#2563eb';
      case 'APPROVE_IMAGE':
        return '#16a34a';
      case 'REJECT_IMAGE':
        return '#dc2626';
      case 'SOFT_DELETE_IMAGE':
        return '#9333ea';
      case 'UPDATE_MAINTENANCE':
        return '#d97706';
      default:
        return '#475569';
    }
  };

  return (
    <div className="page-container">
      <div className="page-header">
        <h1 className="page-title">Administrator Audit Trail</h1>
        <p className="page-subtitle">
          Cryptographically authenticated audit log of all system administrative actions, moderation decisions, and repairs.
        </p>
      </div>

      {error && (
        <div className="state-box state-error" style={{ marginBottom: '1rem' }}>
          <strong>Log Query Failed:</strong> {error}
        </div>
      )}

      {/* Filter Bar */}
      <div className="filter-bar" style={{ display: 'flex', gap: '1rem', alignItems: 'center', marginBottom: '1.25rem' }}>
        <label style={{ fontSize: '0.85rem', color: '#475569', fontWeight: 600 }}>Filter Action:</label>
        <select
          value={actionFilter}
          onChange={(e) => { setActionFilter(e.target.value); setPage(1); }}
          style={{ padding: '0.45rem 0.6rem', border: '1px solid #cbd5e1', borderRadius: '4px', fontSize: '0.85rem' }}
        >
          <option value="ALL">All Actions</option>
          <option value="LOGIN">LOGIN</option>
          <option value="LOGOUT">LOGOUT</option>
          <option value="APPROVE_IMAGE">APPROVE_IMAGE</option>
          <option value="REJECT_IMAGE">REJECT_IMAGE</option>
          <option value="SOFT_DELETE_IMAGE">SOFT_DELETE_IMAGE</option>
          <option value="UPDATE_MAINTENANCE">UPDATE_MAINTENANCE</option>
        </select>
      </div>

      {loading && (
        <div className="state-box state-loading">
          <p>Querying immutable administrative audit logs…</p>
        </div>
      )}

      {!loading && (
        <>
          <div className="table-responsive">
            <table className="data-table">
              <thead>
                <tr>
                  <th style={{ width: '70px' }}>Log ID</th>
                  <th style={{ width: '160px' }}>Action</th>
                  <th style={{ width: '140px' }}>Target Entity</th>
                  <th style={{ width: '170px' }}>Timestamp (UTC)</th>
                  <th>Action Details / Provenance</th>
                </tr>
              </thead>
              <tbody>
                {logs.length === 0 ? (
                  <tr>
                    <td colSpan={5} style={{ textAlign: 'center', padding: '2rem', color: '#64748b' }}>
                      No audit records found matching criteria.
                    </td>
                  </tr>
                ) : (
                  logs.map((l) => (
                    <tr key={l.id}>
                      <td><strong>#{l.id}</strong></td>
                      <td>
                        <span
                          style={{
                            display: 'inline-block',
                            padding: '0.2rem 0.5rem',
                            borderRadius: '4px',
                            fontSize: '0.75rem',
                            fontWeight: 700,
                            color: '#fff',
                            background: getActionBadgeColor(l.admin_action),
                          }}
                        >
                          {l.admin_action}
                        </span>
                      </td>
                      <td style={{ fontSize: '0.85rem' }}>
                        <code>{l.entity_type}</code> {l.entity_id ? `(#${l.entity_id})` : ''}
                      </td>
                      <td style={{ fontSize: '0.8rem', color: '#64748b', whiteSpace: 'nowrap' }}>
                        {l.performed_at?.slice(0, 19).replace('T', ' ')}
                      </td>
                      <td style={{ fontSize: '0.85rem', color: '#334155' }}>
                        {l.details || '—'}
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
              Page {page} of {Math.ceil(total / 25) || 1} ({total} log entries)
            </span>
            <button
              onClick={() => setPage((p) => Math.min(Math.ceil(total / 25) || 1, p + 1))}
              disabled={page >= Math.ceil(total / 25)}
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
