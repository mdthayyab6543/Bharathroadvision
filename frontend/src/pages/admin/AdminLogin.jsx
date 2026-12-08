// frontend/src/pages/admin/AdminLogin.jsx
import { useState } from 'react';
import { useNavigate, useLocation, Link } from 'react-router-dom';
import { 
  RiShieldKeyholeLine, 
  RiLockPasswordLine, 
  RiEyeLine, 
  RiEyeOffLine, 
  RiArrowLeftLine 
} from 'react-icons/ri';
import { adminLogin, formatApiError } from '../../api/client';
import { useAuth } from '../../context/AuthContext';

export default function AdminLogin() {
  const [role, setRole] = useState('commissioner');
  const [secret, setSecret] = useState('');
  const [showPassword, setShowPassword] = useState(false);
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
      const res = await adminLogin(secret.trim(), role);
      setAdminUser({ ...res.data, role });
      const target = location.state?.from || '/admin/overview';
      navigate(target, { replace: true });
    } catch (err) {
      setError(formatApiError(err));
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="page-container brv-fade-in" style={{ maxWidth: '440px', marginTop: '3.5rem' }}>
      <div className="brv-card" style={{ padding: '2.5rem 2rem', borderTop: '4px solid var(--brv-saffron)' }}>
        <div style={{ textAlign: 'center', marginBottom: '1.75rem' }}>
          <div 
            style={{ 
              width: '56px', 
              height: '56px', 
              background: '#0b2545', 
              color: 'var(--brv-saffron)', 
              borderRadius: '50%', 
              display: 'flex', 
              alignItems: 'center', 
              justifyContent: 'center', 
              fontSize: '1.75rem', 
              margin: '0 auto 1rem',
              boxShadow: 'var(--shadow-md)'
            }}
          >
            <RiShieldKeyholeLine />
          </div>
          <h1 style={{ fontSize: '1.45rem', color: 'var(--brv-navy)', margin: '0 0 0.4rem', fontWeight: 800 }}>
            Admin Command Access
          </h1>
          <p style={{ fontSize: '0.85rem', color: 'var(--brv-text-muted)', margin: 0 }}>
            Enter your configured administrator secret key to authorize an HttpOnly session.
          </p>
        </div>

        {error && (
          <div className="state-box state-error" style={{ marginBottom: '1.25rem', padding: '0.75rem 1rem', fontSize: '0.85rem' }}>
            <strong>Authentication Failed:</strong>
            <p style={{ margin: '0.25rem 0 0' }}>{error}</p>
          </div>
        )}

        <form onSubmit={handleLogin}>
          <div style={{ marginBottom: '1rem' }}>
            <label style={{ display: 'block', fontSize: '0.85rem', fontWeight: 600, color: 'var(--brv-navy)', marginBottom: '0.4rem' }}>
              Select Role:
            </label>
            <select
              value={role}
              onChange={(e) => setRole(e.target.value)}
              style={{ width: '100%', padding: '0.55rem', fontSize: '0.9rem', border: '1px solid var(--brv-border-dark)', borderRadius: 'var(--radius-sm)' }}
            >
              <option value="commissioner">Municipal Commissioner (Full Access)</option>
              <option value="ward_engineer">Ward Engineer (Triage &amp; Maintenance)</option>
              <option value="field_contractor">Field Contractor (Repair Sign-Off)</option>
            </select>
          </div>
          <div style={{ marginBottom: '1.25rem' }}>
            <label style={{ display: 'block', fontSize: '0.85rem', fontWeight: 600, color: 'var(--brv-navy)', marginBottom: '0.4rem' }}>
              Administrator Secret Key
            </label>
            <div style={{ position: 'relative' }}>
              <input
                type={showPassword ? 'text' : 'password'}
                value={secret}
                onChange={(e) => setSecret(e.target.value)}
                placeholder="Enter ADMIN_SECRET_KEY"
                autoComplete="current-password"
                required
                disabled={loading}
                style={{
                  width: '100%',
                  padding: '0.65rem 2.5rem 0.65rem 0.85rem',
                  border: '1px solid var(--brv-border-dark)',
                  borderRadius: 'var(--radius-sm)',
                  fontSize: '0.95rem',
                  boxSizing: 'border-box',
                }}
              />
              <button
                type="button"
                onClick={() => setShowPassword(!showPassword)}
                style={{
                  position: 'absolute',
                  right: '0.75rem',
                  top: '50%',
                  transform: 'translateY(-50%)',
                  background: 'none',
                  border: 'none',
                  cursor: 'pointer',
                  color: 'var(--brv-text-muted)',
                  fontSize: '1.1rem',
                }}
              >
                {showPassword ? <RiEyeOffLine /> : <RiEyeLine />}
              </button>
            </div>
            <span style={{ fontSize: '0.725rem', color: 'var(--brv-text-muted)', display: 'block', marginTop: '0.35rem' }}>
              Credentials verified with constant-time cryptographic comparison and never stored in localStorage.
            </span>
          </div>

          <button
            type="submit"
            className="btn btn-primary"
            disabled={loading || !secret.trim()}
            style={{ width: '100%', padding: '0.75rem' }}
          >
            {loading ? 'Authenticating Session…' : 'Authorize Session'}
          </button>
        </form>

        <div style={{ borderTop: '1px solid var(--brv-border)', marginTop: '1.5rem', paddingTop: '1rem', textAlign: 'center' }}>
          <Link to="/" style={{ color: 'var(--brv-navy)', fontSize: '0.85rem', textDecoration: 'none', display: 'inline-flex', alignItems: 'center', gap: '0.35rem', fontWeight: 600 }}>
            <RiArrowLeftLine /> Return to Public Portal
          </Link>
        </div>
      </div>
    </div>
  );
}
