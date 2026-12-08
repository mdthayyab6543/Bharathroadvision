import { NavLink, Link } from 'react-router-dom';
import './NavBar.css';

const NavBar = () => {
  return (
    <nav className="brv-navbar">
      <Link to="/" className="brv-nav-brand">
        <span className="brv-brand-icon">🛣️</span>
        <span className="brv-brand-name">BHARAT ROAD VISION</span>
      </Link>
      <div className="brv-nav-links">
        <NavLink to="/dashboard" className={({ isActive }) => isActive ? 'brv-nav-item active' : 'brv-nav-item'}>Dashboard</NavLink>
        <NavLink to="/upload" className={({ isActive }) => isActive ? 'brv-nav-item active' : 'brv-nav-item'}>AI Detection</NavLink>
        <NavLink to="/map" className={({ isActive }) => isActive ? 'brv-nav-item active' : 'brv-nav-item'}>Road Map</NavLink>
        <NavLink to="/records" className={({ isActive }) => isActive ? 'brv-nav-item active' : 'brv-nav-item'}>Records</NavLink>
        <NavLink to="/about" className={({ isActive }) => isActive ? 'brv-nav-item active' : 'brv-nav-item'}>About</NavLink>
        <NavLink to="/admin/login" className="brv-nav-item admin-login">Admin Portal</NavLink>
      </div>
    </nav>
  );
};

export default NavBar;
