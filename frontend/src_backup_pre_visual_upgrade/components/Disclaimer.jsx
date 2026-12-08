// frontend/src/components/Disclaimer.jsx
// Mandatory disclaimer about the prototype's limitations.

export default function Disclaimer() {
  return (
    <div className="disclaimer-box">
      <span className="disclaimer-icon">⚠️</span>
      <div>
        <strong>Prototype Visual Heuristic Only:</strong> This system estimates visual pothole
        severity from 2D bounding-box pixel area. It does <em>not</em> measure pothole depth,
        physical volume, or structural road damage, and does <em>not</em> provide engineering-certified
        road assessments. Results must not be used for municipal repair dispatch.
      </div>
    </div>
  );
}
