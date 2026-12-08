// frontend/src/components/TriageAssistant.jsx
// Conversational AI Triage Assistant for querying live Bharat Road Vision metrics & clusters.
import { useState } from 'react';
import { RiRobot2Line, RiSendPlane2Line, RiSparklingLine, RiCloseLine } from 'react-icons/ri';

const QUICK_PROMPTS = [
  'Summarize current road severity',
  'Top priority clusters',
  'Ward health scores',
  'Road deterioration forecast',
  'How many HIGH severity potholes?',
  'Recommended repair actions',
];

function buildReply(query, stats, clusters, wards = [], forecasts = []) {
  const q = query.toLowerCase();
  const total = stats?.total_records ?? 0;
  const high = stats?.severity_breakdown?.HIGH ?? 0;
  const med = stats?.severity_breakdown?.MEDIUM ?? 0;
  const low = stats?.severity_breakdown?.LOW ?? 0;
  const clear = stats?.severity_breakdown?.NO_DETECTIONS ?? 0;
  const clusterList = Array.isArray(clusters) ? clusters : [];

  if (q.includes('high') || q.includes('emergency') || q.includes('critical')) {
    const pct = total > 0 ? ((high / total) * 100).toFixed(1) : '0.0';
    return `There are currently ${high} HIGH-severity potholes (${pct}% of ${total} total records). These occupy >15% of the inspection viewport and require rapid dispatch within 48 hours.`;
  }

  if (q.includes('cluster') || q.includes('hotspot') || q.includes('top')) {
    if (clusterList.length === 0) {
      return 'No geospatial clusters are currently available. Upload geotagged road images to generate DBSCAN hotspot clusters.';
    }
    const sorted = [...clusterList].sort((a, b) => (b.record_count || 0) - (a.record_count || 0)).slice(0, 3);
    const lines = sorted.map((c, i) => {
      const cHigh = c.severity_counts?.HIGH ?? 0;
      const cMed = c.severity_counts?.MEDIUM ?? 0;
      const cLow = c.severity_counts?.LOW ?? 0;
      return `${i + 1}. Cluster #${c.cluster_id ?? i}: ${c.record_count ?? 0} defects (H:${cHigh}, M:${cMed}, L:${cLow}) at (${Number(c.centroid_lat || 0).toFixed(4)}, ${Number(c.centroid_lon || 0).toFixed(4)})`;
    });
    return `Top ${sorted.length} geospatial hotspot clusters:\n${lines.join('\n')}`;
  }

  if (q.includes('ward') || q.includes('health') || q.includes('leaderboard')) {
    if (!wards.length) return 'No ward health data is available yet.';
    const top = wards.slice(0, 3).map((w, i) => `${i + 1}. ${w.ward}: ${w.health_score}/100 (${w.completed}/${w.total} resolved)`).join('\n');
    return `Ward & Highway Health Scores:\n${top}`;
  }

  if (q.includes('forecast') || q.includes('risk') || q.includes('resurfac')) {
    if (!forecasts.length) return 'No deterioration forecast data is available yet.';
    const top = forecasts.slice(0, 3).map((f) => `• ${f.corridor}: ${f.risk_level} (${f.growth_rate_pct}% 7d growth) — ${f.recommended_action}`).join('\n');
    return `Road Deterioration Forecast:\n${top}`;
  }

  if (q.includes('repair') || q.includes('action') || q.includes('recommend')) {
    return `Recommended triage plan:\n• Immediate (48h): Dispatch crews to ${high} HIGH-severity emergencies.\n• Short-term (14d): Schedule cold-mix patching for ${med} MEDIUM-severity hazards.\n• Routine: Monitor ${low} LOW-severity surface fissures during cyclical resurfacing.`;
  }

  return `Live Road Vision Summary:\n• Total Records: ${total} (${clear} clear)\n• HIGH: ${high} | MEDIUM: ${med} | LOW: ${low}\n• Active Geospatial Clusters: ${clusterList.length}\nAsk about "high severity", "top clusters", or "repair actions" for details.`;
}

export default function TriageAssistant({ stats, clusters, wards = [], forecasts = [] }) {
  const [open, setOpen] = useState(false);
  const [input, setInput] = useState('');
  const [messages, setMessages] = useState([
    {
      role: 'assistant',
      text: 'Namaste! I am the Bharat Road Vision Triage Assistant. Ask me about live severity counts, hotspot clusters, or repair priorities.',
    },
  ]);

  function handleSend(textOverride) {
    const query = (textOverride ?? input).trim();
    if (!query) return;

    const reply = buildReply(query, stats, clusters, wards, forecasts);
    setMessages((prev) => [
      ...prev,
      { role: 'user', text: query },
      { role: 'assistant', text: reply },
    ]);
    if (!textOverride) setInput('');
  }

  if (!open) {
    return (
      <button
        type="button"
        onClick={() => setOpen(true)}
        className="btn btn-saffron"
        style={{
          position: 'fixed',
          bottom: '1.5rem',
          right: '1.5rem',
          zIndex: 1000,
          borderRadius: '9999px',
          padding: '0.75rem 1.25rem',
          boxShadow: '0 8px 24px rgba(11, 37, 69, 0.28)',
        }}
      >
        <RiRobot2Line style={{ fontSize: '1.15rem' }} /> AI Triage Assistant
      </button>
    );
  }

  return (
    <div
      className="brv-card"
      style={{
        position: 'fixed',
        bottom: '1.5rem',
        right: '1.5rem',
        width: '360px',
        maxWidth: 'calc(100vw - 2rem)',
        zIndex: 1000,
        padding: 0,
        overflow: 'hidden',
        boxShadow: '0 16px 40px rgba(11, 37, 69, 0.28)',
        border: '1px solid var(--brv-border-dark)',
      }}
    >
      <div
        style={{
          background: 'var(--brv-navy)',
          color: '#fff',
          padding: '0.85rem 1rem',
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
        }}
      >
        <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', fontWeight: 700, fontSize: '0.9rem' }}>
          <RiSparklingLine style={{ color: 'var(--brv-saffron)' }} /> AI Triage Assistant
        </div>
        <button
          type="button"
          onClick={() => setOpen(false)}
          style={{ background: 'none', border: 'none', color: '#cbd5e1', cursor: 'pointer', fontSize: '1.1rem' }}
          aria-label="Close Triage Assistant"
        >
          <RiCloseLine />
        </button>
      </div>

      <div style={{ padding: '0.85rem', maxHeight: '260px', overflowY: 'auto', display: 'flex', flexDirection: 'column', gap: '0.65rem', background: '#f8fafc' }}>
        {messages.map((m, idx) => (
          <div
            key={idx}
            style={{
              alignSelf: m.role === 'user' ? 'flex-end' : 'flex-start',
              background: m.role === 'user' ? 'var(--brv-navy)' : '#fff',
              color: m.role === 'user' ? '#fff' : 'var(--brv-text)',
              border: m.role === 'user' ? 'none' : '1px solid var(--brv-border)',
              padding: '0.6rem 0.8rem',
              borderRadius: '10px',
              fontSize: '0.8rem',
              lineHeight: 1.45,
              maxWidth: '88%',
              whiteSpace: 'pre-line',
            }}
          >
            {m.text}
          </div>
        ))}
      </div>

      <div style={{ padding: '0.5rem 0.75rem', display: 'flex', gap: '0.35rem', flexWrap: 'wrap', borderTop: '1px solid var(--brv-border)', background: '#fff' }}>
        {QUICK_PROMPTS.map((p) => (
          <button
            key={p}
            type="button"
            onClick={() => handleSend(p)}
            style={{
              fontSize: '0.7rem',
              padding: '0.2rem 0.5rem',
              borderRadius: '9999px',
              border: '1px solid var(--brv-border-dark)',
              background: '#f1f5f9',
              color: 'var(--brv-navy)',
              cursor: 'pointer',
            }}
          >
            {p}
          </button>
        ))}
      </div>

      <form
        onSubmit={(e) => {
          e.preventDefault();
          handleSend();
        }}
        style={{ display: 'flex', gap: '0.4rem', padding: '0.65rem 0.75rem', borderTop: '1px solid var(--brv-border)', background: '#fff' }}
      >
        <input
          type="text"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="Ask about severity, clusters..."
          style={{ flex: 1, padding: '0.45rem 0.6rem', fontSize: '0.8rem', border: '1px solid var(--brv-border-dark)', borderRadius: '6px' }}
        />
        <button type="submit" className="btn btn-primary" style={{ padding: '0.45rem 0.75rem', fontSize: '0.8rem' }}>
          <RiSendPlane2Line />
        </button>
      </form>
    </div>
  );
}
