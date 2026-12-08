// frontend/src/pages/Dashboard.jsx
// Summary statistics cards fetched from GET /api/dashboard/stats.

import { useEffect, useState } from 'react';
import { fetchDashboardStats, formatApiError } from '../api/client';
import Disclaimer from '../components/Disclaimer';

function StatCard({ title, value, colour }) {
  return (
    <div className="stat-card" style={{ borderTop: `4px solid ${colour}` }}>
      <div className="stat-value" style={{ color: colour }}>
        {value ?? 0}
      </div>
      <div className="stat-label">{title}</div>
    </div>
  );
}

export default function Dashboard() {
  const [stats, setStats] = useState(null);
  const [error, setError] = useState(null);
  const [loading, setLoading] = useState(true);

  const loadData = () => {
    setLoading(true);
    setError(null);
    fetchDashboardStats()
      .then((r) => setStats(r.data))
      .catch((e) => setError(formatApiError(e)))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    loadData();
  }, []);

  return (
    <div className="page-container">
      <div className="page-header">
        <h1 className="page-title">Road Maintenance Dashboard</h1>
        <p className="page-subtitle">
          Live overview of pothole detections, severity heuristics, and geo-spatial records.
        </p>
      </div>

      <Disclaimer />

      {loading && (
        <div className="state-box state-loading">
          <p>Loading dashboard metrics from backend…</p>
        </div>
      )}

      {error && (
        <div className="state-box state-error">
          <strong>Backend Unavailable or Error:</strong>
          <p style={{ margin: '0.35rem 0' }}>{error}</p>
          <button className="btn btn-primary" onClick={loadData} style={{ marginTop: '0.5rem' }}>
            Retry Connection
          </button>
        </div>
      )}

      {!loading && stats && (
        <>
          <h2 className="section-heading">Database Overview</h2>
          <div className="card-grid">
            <StatCard title="Total Records" value={stats.total_records} colour="#2563eb" />
            <StatCard title="Geolocated (Valid GPS)" value={stats.geolocated_valid} colour="#16a34a" />
            <StatCard title="Missing GPS" value={stats.missing_gps} colour="#d97706" />
            <StatCard title="Model Predictions" value={stats.model_prediction_count} colour="#7c3aed" />
            <StatCard title="Ground Truth Annotations" value={stats.ground_truth_count} colour="#334155" />
          </div>

          <h2 className="section-heading">Severity Breakdown (Visual Area Heuristic)</h2>
          <div className="card-grid">
            <StatCard title="LOW Priority" value={stats.severity_breakdown?.LOW} colour="#16a34a" />
            <StatCard title="MEDIUM Priority" value={stats.severity_breakdown?.MEDIUM} colour="#d97706" />
            <StatCard title="HIGH Priority" value={stats.severity_breakdown?.HIGH} colour="#dc2626" />
            <StatCard title="Clear (No Damage)" value={stats.severity_breakdown?.NO_DETECTIONS} colour="#64748b" />
          </div>

          <p style={{ marginTop: '2rem', fontSize: '0.8rem', color: '#64748b', textAlign: 'center' }}>
            {stats.disclaimer}
          </p>
        </>
      )}
    </div>
  );
}
