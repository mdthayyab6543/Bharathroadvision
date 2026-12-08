// frontend/src/pages/About.jsx
import { 
  RiInformationLine, 
  RiCpuLine, 
  RiScales3Line, 
  RiRoadMapLine, 
  RiShieldCheckLine,
  RiCodeSSlashLine,
  RiAlertLine
} from 'react-icons/ri';
import Disclaimer from '../components/Disclaimer';

export default function About() {
  return (
    <div className="page-container brv-fade-in" style={{ maxWidth: '960px' }}>
      <div className="page-header">
        <h1 className="page-title">
          <RiInformationLine /> About Bharat Road Vision
        </h1>
        <p className="page-subtitle">
          AI-Powered Road Safety &amp; Autonomous Infrastructure Monitoring Prototype.
        </p>
      </div>

      <Disclaimer text="Bharat Road Vision is an academic research prototype. It is not an official Government of India system, nor does it replace certified municipal structural engineering road inspections." />

      <div style={{ display: 'flex', flexDirection: 'column', gap: '1.75rem', marginTop: '1.5rem' }}>
        {/* Mission & Problem Statement */}
        <div className="brv-card">
          <h2 style={{ fontSize: '1.25rem', color: 'var(--brv-navy)', margin: '0 0 0.75rem', display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
            <span>🎯</span> Research Motivation &amp; Problem Statement
          </h2>
          <p style={{ color: 'var(--brv-text-secondary)', lineHeight: '1.7', margin: 0 }}>
            India’s roadway network is among the largest in the world, yet seasonal monsoon precipitation, 
            rapid vehicular overload, and delayed pavement maintenance lead to widespread pothole formation, 
            resulting in thousands of road traffic fatalities annually. Traditional manual road inspection is 
            slow, costly, subjective, and hazardous for survey crews. 
            <strong> Bharat Road Vision</strong> prototypes an automated, computer-vision driven approach 
            to rapidly detect, catalog, and prioritize pavement hazards using edge-capable neural networks.
          </p>
        </div>

        {/* Methodology & Heuristic Breakdown */}
        <div className="brv-card">
          <h2 style={{ fontSize: '1.25rem', color: 'var(--brv-navy)', margin: '0 0 0.75rem', display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
            <RiScales3Line /> Severity Assessment Methodology &amp; Honesty Notice
          </h2>
          <p style={{ color: 'var(--brv-text-secondary)', lineHeight: '1.7', marginBottom: '1rem' }}>
            Visual severity is calculated via an automated bounding-box relative surface area heuristic. 
            The system classifies detected anomalies into three actionable tiers:
          </p>
          <ul style={{ color: 'var(--brv-text-secondary)', lineHeight: '1.8', paddingLeft: '1.25rem', margin: '0 0 1rem' }}>
            <li><strong>LOW Priority:</strong> Surface anomalies occupying under 5% of the inspection frame.</li>
            <li><strong>MEDIUM Priority:</strong> Moderate degradation and fissures occupying between 5% and 15%.</li>
            <li><strong>HIGH Priority:</strong> Severe structural collapses occupying &gt;15% of the inspection viewport.</li>
          </ul>
          <div style={{ background: '#f8fafc', borderLeft: '3px solid var(--brv-navy)', padding: '0.75rem 1rem', fontSize: '0.85rem', color: 'var(--brv-text-muted)' }}>
            <strong>Limitations Disclosure:</strong> The bounding-box heuristic reflects visual surface prominence in a 2D camera image. It does not measure physical volumetric cavity depth, asphalt thickness, or sub-base drainage condition.
          </div>
        </div>

        {/* Technology Stack */}
        <div className="brv-card">
          <h2 style={{ fontSize: '1.25rem', color: 'var(--brv-navy)', margin: '0 0 0.75rem', display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
            <RiCodeSSlashLine /> Comprehensive Technology Stack
          </h2>
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(260px, 1fr))', gap: '1rem' }}>
            <div style={{ background: '#f8fafc', padding: '1rem', borderRadius: 'var(--radius-sm)', border: '1px solid var(--brv-border)' }}>
              <strong style={{ color: 'var(--brv-navy)', display: 'block', marginBottom: '0.35rem' }}>Frontend Application</strong>
              <div style={{ fontSize: '0.85rem', color: 'var(--brv-text-secondary)', lineHeight: '1.6' }}>
                React 19, Vite 8, React Router 7, Leaflet &amp; React-Leaflet GIS, Recharts Data Visualization, React-Icons.
              </div>
            </div>

            <div style={{ background: '#f8fafc', padding: '1rem', borderRadius: 'var(--radius-sm)', border: '1px solid var(--brv-border)' }}>
              <strong style={{ color: 'var(--brv-navy)', display: 'block', marginBottom: '0.35rem' }}>Neural Computer Vision</strong>
              <div style={{ fontSize: '0.85rem', color: 'var(--brv-text-secondary)', lineHeight: '1.6' }}>
                Ultralytics YOLO11n fine-tuned on curated road surface datasets for localized bounding-box inference.
              </div>
            </div>

            <div style={{ background: '#f8fafc', padding: '1rem', borderRadius: 'var(--radius-sm)', border: '1px solid var(--brv-border)' }}>
              <strong style={{ color: 'var(--brv-navy)', display: 'block', marginBottom: '0.35rem' }}>Backend API Architecture</strong>
              <div style={{ fontSize: '0.85rem', color: 'var(--brv-text-secondary)', lineHeight: '1.6' }}>
                FastAPI, Python 3.12, Uvicorn ASGI Server, SQLite relational data engine, constant-time authentication.
              </div>
            </div>

            <div style={{ background: '#f8fafc', padding: '1rem', borderRadius: 'var(--radius-sm)', border: '1px solid var(--brv-border)' }}>
              <strong style={{ color: 'var(--brv-navy)', display: 'block', marginBottom: '0.35rem' }}>Geospatial Analysis</strong>
              <div style={{ fontSize: '0.85rem', color: 'var(--brv-text-secondary)', lineHeight: '1.6' }}>
                GeoJSON FeatureCollection standards, OpenStreetMap tiles, and spatial DBSCAN proximity clustering.
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
