import { Link } from 'react-router-dom';

export default function About() {
  return (
    <div className="page-container">
      <div className="page-header">
        <h1 className="page-title">About Bharat Road Vision</h1>
        <p className="page-subtitle">AI-Powered Road Safety & Infrastructure Monitoring</p>
      </div>

      <div style={{ display: 'flex', flexDirection: 'column', gap: '1.5rem', marginTop: '1.5rem' }}>
        <div style={{ background: 'var(--bg-card)', padding: '1.5rem', borderRadius: '10px', border: '1px solid var(--border)' }}>
          <h2 style={{ fontSize: '1.25rem', marginBottom: '0.5rem', color: 'var(--text-main)' }}>Mission & Vision</h2>
          <p style={{ color: 'var(--text-muted)', lineHeight: '1.6' }}>
            Bharat Road Vision is an academic prototype research project dedicated to automated, reliable, and real-time road hazard assessment.
            Leveraging state-of-the-art computer vision models (Ultralytics YOLO) and geospatial clustering, the platform detects road surface damages
            such as potholes, estimates heuristic severity, and maps maintenance priorities.
          </p>
        </div>

        <div style={{ background: 'var(--bg-card)', padding: '1.5rem', borderRadius: '10px', border: '1px solid var(--border)' }}>
          <h2 style={{ fontSize: '1.25rem', marginBottom: '0.5rem', color: 'var(--text-main)' }}>Technology Stack</h2>
          <ul style={{ color: 'var(--text-muted)', lineHeight: '1.8', paddingLeft: '1.25rem' }}>
            <li><strong>Frontend:</strong> React 19, Vite, React Router 7, Leaflet & React-Leaflet, Recharts</li>
            <li><strong>Backend:</strong> FastAPI, Python 3.12, Uvicorn, SQLite</li>
            <li><strong>AI / Computer Vision:</strong> Fine-tuned YOLO11n neural network for road damage detection</li>
            <li><strong>Geospatial Analysis:</strong> Leaflet MarkerCluster, GPS EXIF metadata extraction</li>
          </ul>
        </div>

        <div style={{ background: 'var(--bg-card)', padding: '1.5rem', borderRadius: '10px', border: '1px solid var(--border)' }}>
          <h2 style={{ fontSize: '1.25rem', marginBottom: '0.5rem', color: 'var(--text-main)' }}>Prototype Disclaimer</h2>
          <p style={{ color: 'var(--text-muted)', lineHeight: '1.6' }}>
            This system is an academic research prototype and is <strong>not</strong> an official Government of India platform.
            Visual severity calculations are heuristic guidelines and do not substitute for engineering-certified road inspections.
          </p>
        </div>
      </div>
    </div>
  );
}
