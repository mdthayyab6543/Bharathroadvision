import { Link } from 'react-router-dom';
import './Home.css';

const Home = () => (
  <div className="brv-home">
    <section className="brv-hero">
      <div className="brv-hero-content">
        <h1 className="brv-title">BHARAT ROAD VISION</h1>
        <p className="brv-tagline">Smarter Roads. Safer Journeys. Stronger Bharat.</p>
        <p className="brv-subtitle">AI-Powered Road Safety &amp; Infrastructure Monitoring</p>
        <div className="brv-cta">
          <Link to="/dashboard" className="brv-btn brv-primary">Explore Dashboard</Link>
          <Link to="/upload" className="brv-btn brv-secondary">Detect Road Damage</Link>
          <Link to="/map" className="brv-btn brv-secondary">View Road Map</Link>
        </div>
      </div>
    </section>
    <section className="brv-about-section">
      <h2>About the Project</h2>
      <p>This academic prototype showcases an AI‑based pothole detection system that uses computer vision and geospatial mapping to help municipalities monitor road conditions.</p>
    </section>
    <section className="brv-how-it-works">
      <h2>How it Works</h2>
      <ul>
        <li>Upload road‑surface images via the AI Detection page.</li>
        <li>The YOLO model predicts pothole locations, severity, and GPS metadata.</li>
        <li>Results are stored in a SQLite database and visualised on the interactive map.</li>
        <li>Admins can review images, approve/reject, and schedule maintenance.</li>
      </ul>
    </section>
  </div>
);

export default Home;
