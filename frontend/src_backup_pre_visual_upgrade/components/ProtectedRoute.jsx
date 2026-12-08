import { Navigate, Outlet } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';

export default function ProtectedRoute() {
  const { adminUser, loading } = useAuth();

  if (loading) {
    return (
      <div className="page-container" style={{ textAlign: 'center', padding: '4rem 1rem' }}>
        <div className="state-box state-loading">
          <p>Verifying administrator session credentials…</p>
        </div>
      </div>
    );
  }

  if (!adminUser || !adminUser.authenticated) {
    return <Navigate to="/admin/login" replace />;
  }

  return <Outlet />;
}
