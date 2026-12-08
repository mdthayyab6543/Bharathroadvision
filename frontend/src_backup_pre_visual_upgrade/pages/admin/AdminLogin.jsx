import { useState } from 'react';
import { useNavigate, useLocation } from 'react-router-dom';
import { adminLogin, formatApiError } from '../../api/client';
import { useAuth } from '../../context/AuthContext';

export default function AdminLogin() {
  const [secret, setSecret] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const navigate = useNavigate();
  const location = useLocation();
  const { setAdminUser } = useAuth();

  const handleLogin = async (e) => {
    e.preventDefault();
    if (!secret.trim()) return;

    setLoading(true);
    setError(null);

    try {
      const res = await adminLogin(secret.trim());
      setAdminUser(res.data);
      const target = location.state?.from || '/admin/overview';
      navigate(target, { replace: true });
    } catch (err) {
      setError(formatApiError(err));
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="page-container" style={{ maxWidth: '440px', marginTop: '3rem' }}>
      <div className="state-box" style={{ background: '#ffffff', border: '1px solid var(--border)', borderRadius: '12px', padding: '2rem', boxShadow: '0 4px 6px -1px rgba(0, 0, 0, 0.05)' }}>
        <div style={{ textAlign: 'center', marginBottom: '1.5rem' }}>
          <div style={{ fontSize: '2.5rem', marginBottom: '0.5rem' }}>🔐</div>
          <h1 style={{ fontSize: '1.5rem', color: '#0f172a', margin: '0 0 0.5rem' }}>Administrator Portal</h1>
          <p style={{ fontSize: '0.875rem', color: '#64748b', margin: 0 }}>
            Enter your configured administrator secret key to authorize your browser session.
          </p>
        </div>

        {error && (
          <div className="state-box state-error" style={{ marginBottom: '1.25rem', padding: '0.75rem 1rem' }}>
            <strong>Authentication Failed:</strong>
            <p style={{ margin: '0.25rem 0 0' }}>{error}</p>
          </div>
        )}

        <form onSubmit={handleLogin}>
          <div style={{ marginBottom: '1.25rem' }}>
            <label style={{ display: 'block', fontSize: '0.875rem', fontWeight: 600, color: '#334155', marginBottom: '0.4rem' }}>
              Secret Key
            </label>
            <input
              type="password"
              value={secret}
              onChange={(e) => setSecret(e.target.value)}
              placeholder="Enter ADMIN_SECRET_KEY"
              autoComplete="current-password"
              required
              disabled={loading}
              style={{
                width: '100%',
                padding: '0.65rem 0.85rem',
                border: '1px solid #cbd5e1',
                borderRadius: '6px',
                fontSize: '0.95rem',
                boxSizing: 'border-box',
              }}
            />
            <span style={{ fontSize: '0.75rem', color: '#94a3b8', display: 'block', marginTop: '0.35rem' }}>
              Credentials are validated with constant-time comparison and never stored in localStorage.
            </span>
          </div>

          <button
            type="submit"
            className="btn btn-primary"
            disabled={loading || !secret.trim()}
            style={{ width: '100%', padding: '0.7rem' }}
          >
            {loading ? 'Authenticating Session…' : 'Access Administrator Dashboard'}
          </button>
        </form>

        <div style={{ borderTop: '1px solid #f1f5f9', marginTop: '1.5rem', paddingTop: '1rem', textAlign: 'center' }}>
          <a href="/" style={{ color: '#2563eb', fontSize: '0.85rem', textDecoration: 'none' }}>
            ← Return to Public Dashboard
          </a>
        </div>
      </div>
    </div>
  );
}
