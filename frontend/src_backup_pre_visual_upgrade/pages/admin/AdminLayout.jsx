import { Link, NavLink, Outlet, useNavigate } from 'react-router-dom';
import { useAuth } from '../../context/AuthContext';

export default function AdminLayout() {
  const { adminUser, logout } = useAuth();
  const navigate = useNavigate();

  const handleLogout = async () => {
    await logout();
    navigate('/admin/login');
  };

  return (
    <div className="admin-container">
      {/* Top Admin Subnav */}
      <div
        style={{
          background: '#0f172a',
          color: '#f8fafc',
          padding: '0.6rem 1.5rem',
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
          borderBottom: '1px solid #334155',
          fontSize: '0.85rem',
        }}
      >
        <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem' }}>
          <span style={{ fontWeight: 700, color: '#38bdf8', letterSpacing: '0.05em' }}>🛡 ADMIN CONSOLE</span>
          <span style={{ color: '#64748b' }}>|</span>
          <span style={{ color: '#cbd5e1' }}>Role: <strong>{adminUser?.role || 'Administrator'}</strong></span>
        </div>
        <div style={{ display: 'flex', alignItems: 'center', gap: '1rem' }}>
          <span style={{ color: '#94a3b8', fontSize: '0.8rem' }}>HttpOnly Session Active</span>
          <button
            onClick={handleLogout}
            className="btn-outline-danger"
            style={{ padding: '0.25rem 0.6rem', fontSize: '0.75rem', borderColor: '#ef4444', color: '#fca5a5' }}
          >
            Sign Out
          </button>
        </div>
      </div>

      {/* Admin Tab Navigation */}
      <div
        style={{
          background: '#ffffff',
          borderBottom: '1px solid var(--border)',
          padding: '0 1.5rem',
          display: 'flex',
          gap: '1.5rem',
          overflowX: 'auto',
        }}
      >
        <NavLink
          to="/admin/overview"
          className={({ isActive }) => `nav-item ${isActive ? 'active' : ''}`}
          style={{ padding: '0.85rem 0.2rem', textDecoration: 'none', color: '#475569', fontWeight: 500 }}
        >
          📊 System Overview
        </NavLink>
        <NavLink
          to="/admin/images"
          className={({ isActive }) => `nav-item ${isActive ? 'active' : ''}`}
          style={{ padding: '0.85rem 0.2rem', textDecoration: 'none', color: '#475569', fontWeight: 500 }}
        >
          🖼 Image Moderation
        </NavLink>
        <NavLink
          to="/admin/maintenance"
          className={({ isActive }) => `nav-item ${isActive ? 'active' : ''}`}
          style={{ padding: '0.85rem 0.2rem', textDecoration: 'none', color: '#475569', fontWeight: 500 }}
        >
          🔧 Road Maintenance
        </NavLink>
        <NavLink
          to="/admin/audit-logs"
          className={({ isActive }) => `nav-item ${isActive ? 'active' : ''}`}
          style={{ padding: '0.85rem 0.2rem', textDecoration: 'none', color: '#475569', fontWeight: 500 }}
        >
          📜 Audit History
        </NavLink>
      </div>

      {/* Child Admin Views */}
      <div style={{ padding: '1rem 0' }}>
        <Outlet />
      </div>
    </div>
  );
}
