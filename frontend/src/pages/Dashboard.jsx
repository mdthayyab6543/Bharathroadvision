// frontend/src/pages/Dashboard.jsx
import { useEffect, useState } from 'react';
import { 
  RiDashboardLine, 
  RiRoadMapLine, 
  RiCpuLine, 
  RiDatabase2Line,
  RiCheckDoubleLine,
  RiAlertLine,
  RiRefreshLine
} from 'react-icons/ri';
import { 
  BarChart, 
  Bar, 
  XAxis, 
  YAxis, 
  Tooltip, 
  ResponsiveContainer, 
  PieChart, 
  Pie, 
  Cell,
  Legend
} from 'recharts';
import { fetchDashboardStats, fetchClusters, fetchWardLeaderboard, fetchDeteriorationForecast, formatApiError } from '../api/client';
import Disclaimer from '../components/Disclaimer';
import TriageAssistant from '../components/TriageAssistant';

export default function Dashboard() {
  const [stats, setStats] = useState(null);
  const [clusters, setClusters] = useState([]);
  const [wards, setWards] = useState([]);
  const [forecasts, setForecasts] = useState([]);
  const [error, setError] = useState(null);
  const [loading, setLoading] = useState(true);

  const loadData = () => {
    setLoading(true);
    setError(null);
    Promise.all([
      fetchDashboardStats(),
      fetchClusters().catch(() => ({ data: { clusters: [] } })),
      fetchWardLeaderboard().catch(() => ({ data: { wards: [] } })),
      fetchDeteriorationForecast().catch(() => ({ data: { forecasts: [] } })),
    ])
      .then(([statsRes, clustersRes, wardsRes, forecastRes]) => {
        setStats(statsRes.data);
        setClusters(clustersRes.data?.clusters || clustersRes.data || []);
        setWards(wardsRes.data?.wards || []);
        setForecasts(forecastRes.data?.forecasts || []);
      })
      .catch((e) => setError(formatApiError(e)))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    loadData();
  }, []);

  // Format Recharts data safely from real API stats
  const severityData = stats?.severity_breakdown ? [
    { name: 'Low Priority', value: stats.severity_breakdown.LOW || 0, color: '#16a34a' },
    { name: 'Medium Priority', value: stats.severity_breakdown.MEDIUM || 0, color: '#d97706' },
    { name: 'High Priority', value: stats.severity_breakdown.HIGH || 0, color: '#dc2626' },
    ...(stats.severity_breakdown.NO_DETECTIONS != null ? [{ name: 'Clear Road', value: stats.severity_breakdown.NO_DETECTIONS, color: '#64748b' }] : []),
  ] : [];

  const provenanceData = stats ? [
    { name: 'YOLO Predictions', count: stats.model_prediction_count || 0, fill: '#0b2545' },
    { name: 'Ground Truth', count: stats.ground_truth_count || 0, fill: '#009688' },
  ] : [];

  const gpsData = stats ? [
    { name: 'Valid GPS', value: stats.geolocated_valid || 0, color: '#009688' },
    { name: 'Missing GPS', value: stats.missing_gps || 0, color: '#d97706' },
    ...(stats.invalid_gps ? [{ name: 'Invalid GPS', value: stats.invalid_gps, color: '#dc2626' }] : [])
  ] : [];

  return (
    <div className="page-container brv-fade-in">
      <div className="page-header" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', flexWrap: 'wrap', gap: '1rem' }}>
        <div>
          <h1 className="page-title">
            <RiDashboardLine /> Infrastructure Condition Dashboard
          </h1>
          <p className="page-subtitle">
            Live analytics, surface degradation distribution, and geospatial telemetry from the SQLite registry.
          </p>
        </div>
        <button className="btn btn-outline" onClick={loadData} disabled={loading}>
          <RiRefreshLine className={loading ? 'animate-spin' : ''} /> Refresh Telemetry
        </button>
      </div>

      <Disclaimer text={stats?.disclaimer} />

      {loading && (
        <div className="state-box state-loading">
          <RiRefreshLine className="animate-spin" style={{ fontSize: '1.25rem' }} />
          <span>Polling latest road metrics from FastAPI backend…</span>
        </div>
      )}

      {error && (
        <div className="state-box state-error">
          <strong>Backend Telemetry Unavailable:</strong>
          <p style={{ margin: '0.35rem 0' }}>{error}</p>
          <button className="btn btn-primary" onClick={loadData} style={{ marginTop: '0.5rem' }}>
            Retry Connection
          </button>
        </div>
      )}

      {!loading && stats && (
        <>
          {/* Top KPI Summary Cards */}
          <div className="card-grid">
            <div className="stat-card" style={{ borderTop: '4px solid var(--brv-navy)' }}>
              <div className="stat-value" style={{ color: 'var(--brv-navy)' }}>
                {stats.total_records}
              </div>
              <div className="stat-label">Total Detections Logged</div>
              <div className="stat-subtitle">Database records in SQLite</div>
            </div>

            <div className="stat-card" style={{ borderTop: '4px solid var(--brv-green)' }}>
              <div className="stat-value" style={{ color: 'var(--brv-green)' }}>
                {stats.geolocated_valid}
              </div>
              <div className="stat-label">Valid Geolocations</div>
              <div className="stat-subtitle">Rendered on interactive map</div>
            </div>

            <div className="stat-card" style={{ borderTop: '4px solid var(--sev-med)' }}>
              <div className="stat-value" style={{ color: 'var(--sev-med)' }}>
                {stats.missing_gps}
              </div>
              <div className="stat-label">Missing GPS Coordinates</div>
              <div className="stat-subtitle">Requires manual geotagging</div>
            </div>

            <div className="stat-card" style={{ borderTop: '4px solid var(--sev-high)' }}>
              <div className="stat-value" style={{ color: 'var(--sev-high)' }}>
                {stats.severity_breakdown?.HIGH || 0}
              </div>
              <div className="stat-label">Critical High Priority</div>
              <div className="stat-subtitle">Severe road surface hazards</div>
            </div>
          </div>

          {/* Interactive Recharts Analytics Grid */}
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(360px, 1fr))', gap: '1.5rem', marginBottom: '2rem' }}>
            {/* Chart 1: Severity Priority Distribution */}
            <div className="brv-card">
              <h3 style={{ fontSize: '1.05rem', margin: '0 0 1rem', color: 'var(--brv-navy)', display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                <RiAlertLine /> Severity Priority Breakdown
              </h3>
              <div style={{ width: '100%', height: 260 }}>
                <ResponsiveContainer width="100%" height="100%">
                  <PieChart>
                    <Pie
                      data={severityData}
                      dataKey="value"
                      nameKey="name"
                      cx="50%"
                      cy="50%"
                      outerRadius={80}
                      innerRadius={45}
                      paddingAngle={4}
                      label={({ name, percent }) => `${name} ${(percent * 100).toFixed(0)}%`}
                    >
                      {severityData.map((entry, index) => (
                        <Cell key={`cell-${index}`} fill={entry.color} />
                      ))}
                    </Pie>
                    <Tooltip />
                    <Legend />
                  </PieChart>
                </ResponsiveContainer>
              </div>
              <div style={{ fontSize: '0.75rem', color: 'var(--brv-text-muted)', textAlign: 'center', marginTop: '0.5rem' }}>
                Based on relative bounding-box area heuristic from image viewport.
              </div>
            </div>

            {/* Chart 2: Model Predictions vs Ground Truth */}
            <div className="brv-card">
              <h3 style={{ fontSize: '1.05rem', margin: '0 0 1rem', color: 'var(--brv-navy)', display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                <RiCpuLine /> Dataset Provenance (AI vs Annotation)
              </h3>
              <div style={{ width: '100%', height: 260 }}>
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={provenanceData} margin={{ top: 20, right: 20, left: -10, bottom: 5 }}>
                    <XAxis dataKey="name" stroke="#64748b" fontSize={12} />
                    <YAxis stroke="#64748b" fontSize={12} allowDecimals={false} />
                    <Tooltip />
                    <Bar dataKey="count" radius={[6, 6, 0, 0]}>
                      {provenanceData.map((entry, index) => (
                        <Cell key={`bar-${index}`} fill={entry.fill} />
                      ))}
                    </Bar>
                  </BarChart>
                </ResponsiveContainer>
              </div>
              <div style={{ fontSize: '0.75rem', color: 'var(--brv-text-muted)', textAlign: 'center', marginTop: '0.5rem' }}>
                Separation of live YOLO11n inference from verified evaluation ground truth.
              </div>
            </div>
          </div>

          {/* Secondary Stats Strip */}
          <div className="brv-card" style={{ background: '#f8fafc' }}>
            <h3 style={{ fontSize: '1rem', color: 'var(--brv-navy)', margin: '0 0 1rem' }}>
              📍 Spatial Coordinate Integrity Summary
            </h3>
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))', gap: '1rem', fontSize: '0.9rem' }}>
              <div>
                <span style={{ color: 'var(--brv-text-muted)' }}>Valid Coordinates:</span>{' '}
                <strong style={{ color: 'var(--brv-green)' }}>{stats.geolocated_valid} records</strong>
              </div>
              <div>
                <span style={{ color: 'var(--brv-text-muted)' }}>Missing GPS:</span>{' '}
                <strong style={{ color: 'var(--sev-med)' }}>{stats.missing_gps} records</strong>
              </div>
              <div>
                <span style={{ color: 'var(--brv-text-muted)' }}>GPS Coverage Rate:</span>{' '}
                <strong>
                  {stats.total_records > 0 
                    ? `${((stats.geolocated_valid / stats.total_records) * 100).toFixed(1)}%` 
                    : '0%'}
                </strong>
              </div>
            </div>
          </div>

          {wards.length > 0 && (
            <div className="brv-card" style={{ marginTop: '1.5rem' }}>
              <h3 style={{ fontSize: '1.05rem', color: 'var(--brv-navy)', margin: '0 0 1rem' }}>
                🏆 Ward &amp; Highway Health Leaderboard
              </h3>
              <div style={{ overflowX: 'auto' }}>
                <table className="brv-table">
                  <thead>
                    <tr>
                      <th>Ward / Corridor</th>
                      <th>Total</th>
                      <th>Resolved</th>
                      <th>Pending HIGH</th>
                      <th>Health Score</th>
                    </tr>
                  </thead>
                  <tbody>
                    {wards.map((w) => (
                      <tr key={w.ward}>
                        <td><strong>{w.ward}</strong></td>
                        <td>{w.total}</td>
                        <td style={{ color: 'var(--brv-green)', fontWeight: 600 }}>{w.completed}</td>
                        <td style={{ color: w.high_pending > 0 ? 'var(--sev-high)' : 'var(--brv-text-muted)', fontWeight: 600 }}>{w.high_pending}</td>
                        <td>
                          <span style={{
                            padding: '0.2rem 0.55rem',
                            borderRadius: '9999px',
                            fontSize: '0.78rem',
                            fontWeight: 700,
                            background: w.health_score >= 75 ? '#dcfce7' : w.health_score >= 45 ? '#fef3c7' : '#fee2e2',
                            color: w.health_score >= 75 ? '#166534' : w.health_score >= 45 ? '#92400e' : '#991b1b',
                          }}>
                            {w.health_score} / 100
                          </span>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}

          {forecasts.length > 0 && (
            <div className="brv-card" style={{ marginTop: '1.5rem' }}>
              <h3 style={{ fontSize: '1.05rem', color: 'var(--brv-navy)', margin: '0 0 1rem' }}>
                📈 Road Deterioration Forecast (7-Day Growth &amp; Resurfacing Priority)
              </h3>
              <div style={{ overflowX: 'auto' }}>
                <table className="brv-table">
                  <thead>
                    <tr>
                      <th>Corridor / Ward</th>
                      <th>7-Day New</th>
                      <th>Growth Rate</th>
                      <th>Risk Level</th>
                      <th>Recommended Action</th>
                    </tr>
                  </thead>
                  <tbody>
                    {forecasts.map((f) => (
                      <tr key={f.corridor}>
                        <td><strong>{f.corridor}</strong></td>
                        <td>{f.recent_7d} / {f.total}</td>
                        <td>{f.growth_rate_pct}%</td>
                        <td>
                          <span style={{
                            padding: '0.2rem 0.5rem',
                            borderRadius: '9999px',
                            fontSize: '0.75rem',
                            fontWeight: 700,
                            background: f.risk_level === 'CRITICAL' ? '#fee2e2' : f.risk_level === 'ELEVATED' ? '#fef3c7' : '#dcfce7',
                            color: f.risk_level === 'CRITICAL' ? '#991b1b' : f.risk_level === 'ELEVATED' ? '#92400e' : '#166534',
                          }}>
                            {f.risk_level}
                          </span>
                        </td>
                        <td style={{ fontSize: '0.85rem' }}>{f.recommended_action}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}
        </>
      )}
      <TriageAssistant stats={stats} clusters={clusters} wards={wards} forecasts={forecasts} />
    </div>
  );
}
