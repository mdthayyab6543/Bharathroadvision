// frontend/src/pages/TrackRepair.jsx
import { useState } from 'react';
import { RiSearchLine, RiToolsLine, RiCheckDoubleLine, RiTimeLine } from 'react-icons/ri';
import { fetchDetection, submitRepairFeedback, formatApiError } from '../api/client';
import SeverityBadge from '../components/SeverityBadge';
import BeforeAfterSlider from '../components/BeforeAfterSlider';

export default function TrackRepair() {
  const [recordId, setRecordId] = useState('');
  const [record, setRecord] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [feedbackMsg, setFeedbackMsg] = useState(null);

  const handleSearch = async (e) => {
    e.preventDefault();
    const id = recordId.trim();
    if (!id) return;
    setLoading(true);
    setError(null);
    setRecord(null);
    try {
      const res = await fetchDetection(id);
      setRecord(res.data);
    } catch (err) {
      setError(formatApiError(err));
    } finally {
      setLoading(false);
    }
  };

  const status = (record?.maintenance_status || 'PENDING').toUpperCase();

  return (
    <div className="page-container brv-fade-in">
      <div className="page-header">
        <h1 className="page-title">
          <RiToolsLine /> Citizen Repair Status Tracker
        </h1>
        <p className="page-subtitle">
          Enter a Pothole Record ID to check live municipal repair status, assigned crew, and post-repair verification.
        </p>
      </div>

      <form onSubmit={handleSearch} className="brv-card" style={{ display: 'flex', gap: '0.75rem', flexWrap: 'wrap', marginBottom: '1.5rem' }}>
        <input
          type="number"
          min="1"
          value={recordId}
          onChange={(e) => setRecordId(e.target.value)}
          placeholder="Enter Record ID (e.g. 15)"
          style={{ flex: 1, minWidth: '220px', padding: '0.6rem 0.85rem', borderRadius: 'var(--radius-sm)', border: '1px solid var(--brv-border-dark)', fontSize: '0.95rem' }}
        />
        <button type="submit" className="btn btn-primary" disabled={loading || !recordId.trim()}>
          <RiSearchLine /> {loading ? 'Searching…' : 'Track Status'}
        </button>
      </form>

      {error && (
        <div className="state-box state-error">
          <strong>Record Lookup Failed:</strong> {error}
        </div>
      )}

      {record && (
        <div className="brv-card brv-fade-in">
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '0.75rem', marginBottom: '1rem' }}>
            <h2 style={{ margin: 0, fontSize: '1.2rem', color: 'var(--brv-navy)' }}>
              Work Order #{record.id}
            </h2>
            <div style={{ display: 'flex', gap: '0.5rem', alignItems: 'center' }}>
              <SeverityBadge category={record.severity_category} score={record.severity_score} />
              <span style={{
                padding: '0.25rem 0.65rem',
                borderRadius: '9999px',
                fontSize: '0.78rem',
                fontWeight: 700,
                background: status === 'COMPLETED' ? '#dcfce7' : status === 'IN_PROGRESS' ? '#dbeafe' : '#fef3c7',
                color: status === 'COMPLETED' ? '#166534' : status === 'IN_PROGRESS' ? '#1e40af' : '#92400e',
                display: 'inline-flex',
                alignItems: 'center',
                gap: '0.3rem',
              }}>
                {status === 'COMPLETED' ? <RiCheckDoubleLine /> : <RiTimeLine />} {status}
              </span>
            </div>
          </div>

          {record.repair_photo_filename ? (
            <div style={{ marginBottom: '1rem', display: 'flex', justifyContent: 'center' }}>
              <BeforeAfterSlider
                beforeUrl={record.image_url}
                afterUrl={`/api/admin/maintenance/${record.id}/repair-photo`}
              />
            </div>
          ) : (
            <div style={{ textAlign: 'center', background: '#0b2545', padding: '0.75rem', borderRadius: 'var(--radius-sm)', marginBottom: '1rem' }}>
              <img src={record.image_url} alt={record.image_filename} style={{ maxWidth: '100%', maxHeight: '300px', objectFit: 'contain', borderRadius: '4px' }} />
            </div>
          )}

          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))', gap: '0.75rem', fontSize: '0.88rem' }}>
            <div><strong>Ward / Corridor:</strong> {record.ward_name || 'Unassigned'}</div>
            <div><strong>Assigned Crew:</strong> {record.assigned_crew || 'Pending Dispatch'}</div>
            <div><strong>GPS Status:</strong> {record.gps_status}</div>
            <div><strong>Reported:</strong> {record.created_at || '—'}</div>
          </div>

          {status === 'COMPLETED' && (
            <div style={{ marginTop: '1.25rem', paddingTop: '1rem', borderTop: '1px solid var(--brv-border)' }}>
              <div style={{ fontSize: '0.88rem', fontWeight: 600, color: 'var(--brv-navy)', marginBottom: '0.5rem' }}>
                Rate Repair Quality:
              </div>
              <div style={{ display: 'flex', gap: '0.4rem', flexWrap: 'wrap', alignItems: 'center' }}>
                {[1, 2, 3, 4, 5].map((star) => (
                  <button
                    key={star}
                    type="button"
                    className="btn btn-outline"
                    style={{ padding: '0.3rem 0.6rem', fontSize: '0.82rem' }}
                    onClick={async () => {
                      await submitRepairFeedback(record.id, star, false);
                      setFeedbackMsg(`Thank you! Rated ${star}/5 stars.`);
                    }}
                  >
                    ⭐ {star}
                  </button>
                ))}
                <button
                  type="button"
                  className="btn btn-danger"
                  style={{ padding: '0.3rem 0.7rem', fontSize: '0.82rem' }}
                  onClick={async () => {
                    await submitRepairFeedback(record.id, 1, true);
                    setFeedbackMsg('Flagged as reopened. Municipal team notified.');
                  }}
                >
                  🚩 Flag as Reopened
                </button>
              </div>
              {feedbackMsg && <div style={{ marginTop: '0.5rem', fontSize: '0.82rem', color: 'var(--brv-green)', fontWeight: 600 }}>{feedbackMsg}</div>}
            </div>
          )}
        </div>
      )}
    </div>
  );
}
