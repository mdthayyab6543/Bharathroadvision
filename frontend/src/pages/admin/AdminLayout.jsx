// frontend/src/pages/admin/AdminLayout.jsx
import { NavLink, Outlet, useNavigate } from 'react-router-dom';
import { 
  RiDashboard3Line, 
  RiImageEditLine, 
  RiToolsLine, 
  RiHistoryLine, 
  RiLogoutBoxRLine,
  RiShieldCheckLine
} from 'react-icons/ri';
import { useAuth } from '../../context/AuthContext';

export default function AdminLayout() {
  const { adminUser, logout } = useAuth();
  const navigate = useNavigate();

  const handleLogout = async () => {
    await logout();
    navigate('/admin/login');
  };

  return (
    <div className="admin-container brv-fade-in" style={{ margin: '-2rem -1.5rem 0' }}>
      {/* Top Admin Security Status Bar */}
      <div
        style={{
          background: 'var(--brv-navy-dark)',
          color: '#f8fafc',
          padding: '0.65rem 1.5rem',
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
          borderBottom: '1px solid rgba(255, 255, 255, 0.1)',
          fontSize: '0.85rem',
        }}
      >
        <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem' }}>
          <span style={{ fontWeight: 800, color: 'var(--brv-saffron)', display: 'flex', alignItems: 'center', gap: '0.4rem', letterSpacing: '0.04em' }}>
            <RiShieldCheckLine /> ADMIN COMMAND CONSOLE
          </span>
          <span style={{ color: '#475569' }}>|</span>
          <span style={{ color: '#cbd5e1' }}>
            Role: <strong>{adminUser?.role || 'System Administrator'}</strong>
          </span>
        </div>
        <div style={{ display: 'flex', alignItems: 'center', gap: '1.25rem' }}>
          <span style={{ color: '#94a3b8', fontSize: '0.75rem' }}>
            ● HttpOnly Session Active
          </span>
          <button
            onClick={handleLogout}
            className="btn btn-outline-danger"
            style={{ padding: '0.2rem 0.6rem', fontSize: '0.75rem', borderColor: 'rgba(239, 68, 68, 0.5)' }}
          >
            <RiLogoutBoxRLine /> Sign Out
          </button>
        </div>
      </div>

      {/* Admin Tab Navigation Strip */}
      <div
        style={{
          background: '#ffffff',
          borderBottom: '1px solid var(--brv-border)',
          padding: '0 1.5rem',
          display: 'flex',
          gap: '1.5rem',
          overflowX: 'auto',
        }}
      >
        <NavLink
          to="/admin/overview"
          className={({ isActive }) => `brv-nav-item ${isActive ? 'active' : ''}`}
          style={{ padding: '0.85rem 0.5rem', borderRadius: 0, borderBottom: '3px solid transparent', color: 'var(--brv-navy)' }}
        >
          <RiDashboard3Line /> Metrics Overview
        </NavLink>
        <NavLink
          to="/admin/images"
          className={({ isActive }) => `brv-nav-item ${isActive ? 'active' : ''}`}
          style={{ padding: '0.85rem 0.5rem', borderRadius: 0, borderBottom: '3px solid transparent', color: 'var(--brv-navy)' }}
        >
          <RiImageEditLine /> Image Moderation Queue
        </NavLink>
        <NavLink
          to="/admin/maintenance"
          className={({ isActive }) => `brv-nav-item ${isActive ? 'active' : ''}`}
          style={{ padding: '0.85rem 0.5rem', borderRadius: 0, borderBottom: '3px solid transparent', color: 'var(--brv-navy)' }}
        >
          <RiToolsLine /> Road Maintenance &amp; Work Orders
        </NavLink>
        {adminUser?.role !== 'field_contractor' && (
          <>
            <NavLink
              to="/admin/records"
              className={({ isActive }) => `admin-nav-link ${isActive ? 'active' : ''}`}
              style={({ isActive }) => ({
                display: 'flex',
                alignItems: 'center',
                gap: '0.6rem',
                padding: '0.65rem 0.85rem',
                borderRadius: '6px',
                textDecoration: 'none',
                fontSize: '0.88rem',
                fontWeight: 600,
                color: isActive ? '#fff' : '#fca5a5',
                background: isActive ? 'rgba(255,255,255,0.14)' : 'transparent',
              })}
            >
              📋 Detections Registry (Delete)
            </NavLink>
            <NavLink
              to="/admin/audit-logs"
              className={({ isActive }) => `brv-nav-item ${isActive ? 'active' : ''}`}
              style={{ padding: '0.85rem 0.5rem', borderRadius: 0, borderBottom: '3px solid transparent', color: 'var(--brv-navy)' }}
            >
              <RiHistoryLine /> System Audit History
            </NavLink>
          </>
        )}
      </div>

      {/* Sub-view Content Body */}
      <div style={{ padding: '1.5rem 1.5rem 2rem' }}>
        <Outlet />
      </div>
    </div>
  );
}
