// frontend/src/components/Footer.jsx
import { Link } from 'react-router-dom';
import './Footer.css';

export default function Footer() {
  return (
    <footer className="brv-footer">
      <div className="brv-footer-inner">
        <div className="brv-footer-top">
          <div className="brv-footer-brand">
            <span style={{ fontSize: '1.5rem' }}>🛣️</span>
            <div>
              <div className="brv-footer-logo-title">BHARAT ROAD VISION</div>
              <div style={{ fontSize: '0.75rem', color: '#94a3b8' }}>
                AI-Powered Road Safety & Infrastructure Monitoring
              </div>
            </div>
          </div>
          <div className="brv-footer-links">
            <Link to="/">Home</Link>
            <Link to="/dashboard">Dashboard</Link>
            <Link to="/upload">AI Detection</Link>
            <Link to="/map">Road Map</Link>
            <Link to="/records">Records</Link>
            <Link to="/about">About & Methodology</Link>
            <Link to="/admin/login">Admin Portal</Link>
          </div>
        </div>
        <div className="brv-footer-bottom">
          <p className="brv-disclaimer-notice">
            Academic Project Prototype | Not an Official Government of India Platform.
          </p>
        </div>
      </div>
    </footer>
  );
}
