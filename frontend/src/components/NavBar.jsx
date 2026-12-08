// frontend/src/components/NavBar.jsx
import { useState, useEffect } from 'react';
import { NavLink, Link, useNavigate } from 'react-router-dom';
import { RiMoonLine, RiSunLine, RiMicLine } from 'react-icons/ri';
import { 
  RiDashboardLine, 
  RiRoadMapLine, 
  RiScan2Line, 
  RiDatabase2Line, 
  RiInformationLine, 
  RiShieldCheckLine,
  RiMenuLine,
  RiCloseLine
} from 'react-icons/ri';
import './NavBar.css';

export default function NavBar() {
  const navigate = useNavigate();
  const [mobileOpen, setMobileOpen] = useState(false);
  const [darkMode, setDarkMode] = useState(() => localStorage.getItem('brv-theme') === 'dark');
  const [voiceActive, setVoiceActive] = useState(false);

  const startVoiceNav = () => {
    const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!SR) return alert('Voice navigation requires Chrome or Edge.');
    const rec = new SR();
    rec.lang = 'en-IN';
    rec.onstart = () => setVoiceActive(true);
    rec.onend = () => setVoiceActive(false);
    rec.onresult = (e) => {
      const cmd = e.results[0][0].transcript.toLowerCase();
      if (cmd.includes('dashboard')) navigate('/dashboard');
      else if (cmd.includes('upload') || cmd.includes('detect')) navigate('/upload');
      else if (cmd.includes('map')) navigate('/map');
      else if (cmd.includes('record')) navigate('/records');
      else if (cmd.includes('about')) navigate('/about');
      else if (cmd.includes('admin')) navigate('/admin/overview');
      else if (cmd.includes('dark')) setDarkMode(true);
      else if (cmd.includes('light')) setDarkMode(false);
    };
    rec.start();
  };

  useEffect(() => {
    document.documentElement.setAttribute('data-theme', darkMode ? 'dark' : 'light');
    localStorage.setItem('brv-theme', darkMode ? 'dark' : 'light');
  }, [darkMode]);

  const closeMenu = () => setMobileOpen(false);

  return (
    <nav className="brv-navbar">
      <Link to="/" className="brv-nav-brand" onClick={closeMenu}>
        <span className="brv-brand-icon">🛣️</span>
        <div className="brv-brand-text">
          <span className="brv-brand-name">BHARAT ROAD VISION</span>
          <span className="brv-brand-sub">Smarter Roads • Safer Journeys</span>
        </div>
      </Link>

      <button 
        className="brv-mobile-toggle" 
        onClick={() => setMobileOpen(!mobileOpen)}
        aria-label="Toggle navigation menu"
      >
        {mobileOpen ? <RiCloseLine /> : <RiMenuLine />}
      </button>

      <div className={`brv-nav-links ${mobileOpen ? 'open' : ''}`}>
        <NavLink 
          to="/dashboard" 
          className={({ isActive }) => `brv-nav-item ${isActive ? 'active' : ''}`}
          onClick={closeMenu}
        >
          <RiDashboardLine /> Dashboard
        </NavLink>
        <NavLink 
          to="/upload" 
          className={({ isActive }) => `brv-nav-item ${isActive ? 'active' : ''}`}
          onClick={closeMenu}
        >
          <RiScan2Line /> AI Detection
        </NavLink>
        <NavLink 
          to="/map" 
          className={({ isActive }) => `brv-nav-item ${isActive ? 'active' : ''}`}
          onClick={closeMenu}
        >
          <RiRoadMapLine /> Road Map
        </NavLink>
        <NavLink 
          to="/records" 
          className={({ isActive }) => `brv-nav-item ${isActive ? 'active' : ''}`}
          onClick={closeMenu}
        >
          <RiDatabase2Line /> Records
        </NavLink>
        <NavLink 
          to="/track" 
          className={({ isActive }) => `brv-nav-item ${isActive ? 'active' : ''}`}
          onClick={closeMenu}
        >
          Track Repair
        </NavLink>
        <NavLink 
          to="/about" 
          className={({ isActive }) => `brv-nav-item ${isActive ? 'active' : ''}`}
          onClick={closeMenu}
        >
          <RiInformationLine /> About
        </NavLink>
        <NavLink 
          to="/admin/login" 
          className="brv-nav-item admin-portal"
          onClick={closeMenu}
        >
          <RiShieldCheckLine /> Admin Command
        </NavLink>
        <button
          type="button"
          onClick={startVoiceNav}
          className="brv-nav-item"
          style={{ background: voiceActive ? '#dc2626' : 'rgba(255,255,255,0.1)', border: '1px solid rgba(255,255,255,0.2)', cursor: 'pointer', borderRadius: '6px' }}
          title="Voice-Activated Hands-Free Navigation"
          aria-label="Voice Navigation"
        >
          <RiMicLine />
        </button>
        <button
          type="button"
          onClick={() => setDarkMode((prev) => !prev)}
          className="brv-nav-item"
          style={{ background: 'rgba(255,255,255,0.1)', border: '1px solid rgba(255,255,255,0.2)', cursor: 'pointer', borderRadius: '6px' }}
          title={darkMode ? 'Switch to Light Mode' : 'Switch to High-Contrast Field Dark Mode'}
          aria-label="Toggle Dark Mode"
        >
          {darkMode ? <RiSunLine /> : <RiMoonLine />}
        </button>
      </div>
    </nav>
  );
}
