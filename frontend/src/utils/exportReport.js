// frontend/src/utils/exportReport.js
// Utility for one-click Work Order & Inspection Report exports (CSV & Markdown).

function triggerDownload(content, filename, mimeType) {
  const blob = new Blob([content], { type: mimeType });
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  document.body.removeChild(a);
  URL.revokeObjectURL(url);
}

export function exportRecordsToCSV(records, filename = 'bharat-road-vision-records.csv') {
  if (!records || records.length === 0) return;

  const headers = [
    'ID',
    'Image Filename',
    'Severity',
    'Confidence',
    'Area Ratio',
    'Latitude',
    'Longitude',
    'Maintenance Status',
    'Maintenance Note',
    'Created At'
  ];

  const escapeCsv = (val) => {
    if (val === null || val === undefined) return '';
    const str = String(val);
    if (str.includes(',') || str.includes('"') || str.includes('\n')) {
      return `"${str.replace(/"/g, '""')}"`;
    }
    return str;
  };

  const rows = records.map((r) => [
    r.id,
    r.image_filename || r.filename || '',
    r.severity || '',
    r.confidence != null ? (r.confidence * 100).toFixed(1) + '%' : '',
    r.area_ratio != null ? (r.area_ratio * 100).toFixed(2) + '%' : '',
    r.latitude ?? '',
    r.longitude ?? '',
    r.maintenance_status || 'PENDING',
    r.maintenance_note || '',
    r.created_at || ''
  ].map(escapeCsv).join(','));

  const csv = [headers.join(','), ...rows].join('\n');
  triggerDownload(csv, filename, 'text/csv;charset=utf-8;');
}

export function exportWorkOrderMarkdown(records, title = 'Bharat Road Vision — Inspection & Work Order Report') {
  if (!records || records.length === 0) return;

  const now = new Date().toISOString();
  const highCount = records.filter((r) => r.severity === 'HIGH').length;
  const medCount = records.filter((r) => r.severity === 'MEDIUM').length;
  const lowCount = records.filter((r) => r.severity === 'LOW').length;

  const lines = [
    `# ${title}`,
    `**Generated:** ${now}`,
    `**Total Records Included:** ${records.length}`,
    '',
    '## Severity Summary',
    `- **HIGH Priority (Emergency):** ${highCount}`,
    `- **MEDIUM Priority:** ${medCount}`,
    `- **LOW Priority:** ${lowCount}`,
    '',
    '## Detailed Work Order Queue',
    '| ID | Image | Severity | Confidence | GPS Coordinates | Maintenance Status | Notes |',
    '|---:|---|---|---|---|---|---|',
  ];

  records.forEach((r) => {
    const gps = r.latitude != null && r.longitude != null
      ? `${Number(r.latitude).toFixed(5)}, ${Number(r.longitude).toFixed(5)}`
      : 'No GPS';
    const conf = r.confidence != null ? `${(r.confidence * 100).toFixed(1)}%` : 'N/A';
    const note = (r.maintenance_note || '—').replace(/\|/g, '/').replace(/\n/g, ' ');
    lines.push(`| #${r.id} | ${r.image_filename || r.filename || 'N/A'} | ${r.severity || 'N/A'} | ${conf} | ${gps} | ${r.maintenance_status || 'PENDING'} | ${note} |`);
  });

  triggerDownload(lines.join('\n'), 'bharat-road-vision-work-order.md', 'text/markdown;charset=utf-8;');
}
