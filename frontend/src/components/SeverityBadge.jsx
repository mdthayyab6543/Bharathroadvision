// frontend/src/components/SeverityBadge.jsx
export default function SeverityBadge({ category, score = null }) {
  const cat = (category || 'UNKNOWN').toUpperCase();

  let badgeClass = 'badge-neutral';
  let dotColor = '#64748b';

  if (cat === 'LOW') {
    badgeClass = 'badge-low';
    dotColor = '#16a34a';
  } else if (cat === 'MEDIUM') {
    badgeClass = 'badge-medium';
    dotColor = '#d97706';
  } else if (cat === 'HIGH') {
    badgeClass = 'badge-high';
    dotColor = '#dc2626';
  }

  return (
    <span className={`badge ${badgeClass}`}>
      <span
        style={{
          width: '6px',
          height: '6px',
          borderRadius: '50%',
          backgroundColor: dotColor,
          display: 'inline-block',
        }}
      />
      {cat}
      {score != null && (
        <span style={{ opacity: 0.85, fontWeight: 500, marginLeft: '0.2rem' }}>
          ({score.toFixed(1)})
        </span>
      )}
    </span>
  );
}
