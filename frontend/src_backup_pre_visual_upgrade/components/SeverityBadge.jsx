// frontend/src/components/SeverityBadge.jsx
// Coloured badge showing LOW / MEDIUM / HIGH severity.

export default function SeverityBadge({ category }) {
  const cat = String(category || '').toUpperCase();
  let badgeClass = 'badge badge-neutral';
  if (cat === 'LOW') badgeClass = 'badge badge-low';
  else if (cat === 'MEDIUM') badgeClass = 'badge badge-med';
  else if (cat === 'HIGH') badgeClass = 'badge badge-high';

  return <span className={badgeClass}>{category || 'N/A'}</span>;
}
