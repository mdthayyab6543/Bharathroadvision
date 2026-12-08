// frontend/src/pages/Home.jsx
import { Link } from 'react-router-dom';
import { 
  RiUploadCloud2Line, 
  RiCpuLine, 
  RiScales3Line, 
  RiRoadMapLine, 
  RiToolsLine,
  RiDashboardLine,
  RiCompass3Line,
  RiShieldCheckLine
} from 'react-icons/ri';
import sirMvPortrait from '../assets/sir_mv_clean_portrait.png';
import Disclaimer from '../components/Disclaimer';
import './Home.css';

export default function Home() {
  return (
    <div className="brv-home brv-fade-in">
      {/* 
        Hero Banner:
        - Left: 100% pure React-rendered typography, pill, description, and exactly 3 horizontal buttons.
        - Right: Clean highway and Sir M. Visvesvaraya imagery with NO ghosted text or duplicate buttons.
      */}
      <section className="hero-banner">
        <div className="hero-grid">
          {/* Left Column: Heading, Tagline, Description & Exactly 3 Actions */}
          <div>
            <div className="hero-pill">
              <span className="hero-pill-icon">🛣️</span>
              <span>National Smart Infrastructure Research</span>
            </div>

            <h1 className="hero-title">
              BHARAT <span className="title-highlight">ROAD VISION</span>
            </h1>

            <div className="hero-tagline">
              Smarter Roads. Safer Journeys. Stronger Bharat.
            </div>

            <p className="hero-desc">
              Harnessing Artificial Intelligence (Ultralytics YOLO) and geospatial clustering 
              to identify road surface hazards, compute automated severity indices, and streamline 
              municipal road maintenance planning.
            </p>

            {/* Exactly Three Buttons — Aligned horizontally */}
            <div className="hero-actions">
              <Link to="/dashboard" className="btn btn-hero-explore">
                <RiDashboardLine /> Explore Dashboard
              </Link>
              <Link to="/upload" className="btn btn-hero-outline">
                <RiUploadCloud2Line /> Detect Road Damage
              </Link>
              <Link to="/map" className="btn btn-hero-outline">
                <RiCompass3Line /> Geospatial Map
              </Link>
            </div>
          </div>

          {/* Mobile/Tablet Adaptive Tribute Card */}
          <div className="hero-mobile-tribute">
            <img 
              src={sirMvPortrait} 
              alt="Sir M. Visvesvaraya (1861–1962)" 
              className="hero-mobile-portrait"
            />
            <div className="hero-mobile-nameplate-title">Sir M. Visvesvaraya</div>
            <div className="hero-mobile-nameplate-sub">Indian Engineer, Statesman and Visionary</div>
            <div className="hero-mobile-nameplate-dates">(1861 – 1962)</div>
          </div>
        </div>
      </section>

      {/* Academic Prototype Disclaimer */}
      <Disclaimer text="This system is an academic research demonstration platform developed for educational and research evaluation. It is not an official Government of India portal." />

      {/* Architectural Pipeline Section */}
      <section>
        <div className="home-section-header">
          <div className="hero-pill" style={{ margin: '0 auto 0.75rem' }}>Architectural Pipeline</div>
          <h2 className="home-section-title">How Bharat Road Vision Operates</h2>
          <p className="home-section-desc">
            A comprehensive, multi-stage automated workflow transforming raw inspection footage into actionable road infrastructure intelligence.
          </p>
        </div>

        <div className="workflow-grid">
          <div className="workflow-card">
            <div className="workflow-step-num">1</div>
            <RiUploadCloud2Line className="workflow-icon" />
            <h3>Imagery Ingestion</h3>
            <p>Upload road-surface photographs with optional EXIF or manual GPS coordinate metadata.</p>
          </div>

          <div className="workflow-card">
            <div className="workflow-step-num">2</div>
            <RiCpuLine className="workflow-icon" />
            <h3>YOLO Neural Inference</h3>
            <p>Fine-tuned YOLO11n computer vision model predicts exact bounding-box coordinates and confidence.</p>
          </div>

          <div className="workflow-card">
            <div className="workflow-step-num">3</div>
            <RiScales3Line className="workflow-icon" />
            <h3>Severity Heuristic</h3>
            <p>Calculates relative visual area impact, classifying hazards into LOW, MEDIUM, or HIGH priority.</p>
          </div>

          <div className="workflow-card">
            <div className="workflow-step-num">4</div>
            <RiRoadMapLine className="workflow-icon" />
            <h3>Geospatial Clustering</h3>
            <p>Maps damage coordinates onto interactive GIS layers and groups nearby defects using spatial DBSCAN.</p>
          </div>

          <div className="workflow-card">
            <div className="workflow-step-num">5</div>
            <RiToolsLine className="workflow-icon" />
            <h3>Repair Work Orders</h3>
            <p>Municipal administrators review detections, track repair lifecycles, and maintain audit integrity.</p>
          </div>
        </div>
      </section>

      {/* Severity Classification Framework */}
      <section>
        <div className="home-section-header">
          <div className="hero-pill" style={{ margin: '0 auto 0.75rem' }}>Standardized Triage</div>
          <h2 className="home-section-title">Visual Severity Heuristic Framework</h2>
          <p className="home-section-desc">
            Categorizing road hazards according to surface degradation heuristics to optimize repair budget allocation.
          </p>
        </div>

        <div className="severity-grid">
          <div className="severity-card low">
            <div className="severity-card-header">
              <h3>LOW Priority Defect</h3>
              <span className="badge badge-low">LOW</span>
            </div>
            <p>
              Minor surface fissures, superficial weathering, or small potholes occupying under 5% of the inspection viewport. Monitored for progression.
            </p>
            <div style={{ fontSize: '0.8rem', color: '#64748b', marginTop: '1rem', borderTop: '1px solid #f1f5f9', paddingTop: '0.75rem' }}>
              Action: Scheduled cyclical resurfacing review.
            </div>
          </div>

          <div className="severity-card medium">
            <div className="severity-card-header">
              <h3>MEDIUM Priority Hazard</h3>
              <span className="badge badge-medium">MEDIUM</span>
            </div>
            <p>
              Intermediate potholes and extensive localized cracking occupying 5%–15% of the frame. Potential hazard for two-wheelers and alignment degradation.
            </p>
            <div style={{ fontSize: '0.8rem', color: '#64748b', marginTop: '1rem', borderTop: '1px solid #f1f5f9', paddingTop: '0.75rem' }}>
              Action: Recommended localized cold-mix patching within 14 days.
            </div>
          </div>

          <div className="severity-card high">
            <div className="severity-card-header">
              <h3>HIGH Priority Emergency</h3>
              <span className="badge badge-high">HIGH</span>
            </div>
            <p>
              Critical deep potholes or extensive structural collapse occupying over 15% of the image frame. Immediate vehicular danger and high risk of accidents.
            </p>
            <div style={{ fontSize: '0.8rem', color: '#64748b', marginTop: '1rem', borderTop: '1px solid #f1f5f9', paddingTop: '0.75rem' }}>
              Action: Rapid intervention dispatch required within 48 hours.
            </div>
          </div>
        </div>
      </section>

      {/* CTA Footer Banner */}
      <section className="brv-card" style={{ background: 'linear-gradient(135deg, var(--brv-navy) 0%, var(--brv-navy-light) 100%)', color: '#fff', textAlign: 'center', padding: '3rem 2rem' }}>
        <h2 style={{ fontSize: '1.85rem', margin: '0 0 0.75rem', color: '#fff' }}>
          Explore the Full Bharat Road Vision System
        </h2>
        <p style={{ maxWidth: '640px', margin: '0 auto 1.75rem', color: '#cbd5e1', fontSize: '0.95rem' }}>
          Analyze live road records, query spatial proximity clusters on the map, or log in to the administrator command centre.
        </p>
        <div style={{ display: 'flex', gap: '1rem', justifyContent: 'center', flexWrap: 'wrap' }}>
          <Link to="/dashboard" className="btn btn-hero-explore">
            <RiDashboardLine /> View Live Analytics
          </Link>
          <Link to="/map" className="btn btn-hero-outline">
            <RiCompass3Line /> Open Road Map
          </Link>
          <Link to="/admin/login" className="btn btn-green">
            <RiShieldCheckLine /> Admin Command Portal
          </Link>
        </div>
      </section>
    </div>
  );
}
