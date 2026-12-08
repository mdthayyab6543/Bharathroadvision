// frontend/src/components/BeforeAfterSlider.jsx
// Interactive before/after comparison slider for pothole repair verification.
import { useState } from 'react';

export default function BeforeAfterSlider({ beforeUrl, afterUrl, beforeLabel = 'Before (Detected)', afterLabel = 'After (Repaired)' }) {
  const [position, setPosition] = useState(50);

  return (
    <div style={{ position: 'relative', width: '100%', maxWidth: '520px', aspectRatio: '16 / 10', overflow: 'hidden', borderRadius: '8px', border: '1px solid var(--brv-border-dark)', userSelect: 'none', background: '#0f172a' }}>
      {/* After image (full width base) */}
      <img
        src={afterUrl}
        alt={afterLabel}
        style={{ position: 'absolute', inset: 0, width: '100%', height: '100%', objectFit: 'cover' }}
      />

      {/* Before image (clipped by slider position) */}
      <div style={{ position: 'absolute', inset: 0, clipPath: `inset(0 ${100 - position}% 0 0)` }}>
        <img
          src={beforeUrl}
          alt={beforeLabel}
          style={{ width: '100%', height: '100%', objectFit: 'cover' }}
        />
      </div>

      {/* Divider line */}
      <div
        style={{
          position: 'absolute',
          top: 0,
          bottom: 0,
          left: `${position}%`,
          width: '2px',
          background: '#fff',
          boxShadow: '0 0 6px rgba(0,0,0,0.6)',
          pointerEvents: 'none',
        }}
      />

      {/* Labels */}
      <span style={{ position: 'absolute', top: '8px', left: '8px', background: 'rgba(11,37,69,0.8)', color: '#fff', fontSize: '0.7rem', padding: '2px 7px', borderRadius: '4px', fontWeight: 600 }}>
        {beforeLabel}
      </span>
      <span style={{ position: 'absolute', top: '8px', right: '8px', background: 'rgba(22,163,74,0.85)', color: '#fff', fontSize: '0.7rem', padding: '2px 7px', borderRadius: '4px', fontWeight: 600 }}>
        {afterLabel}
      </span>

      {/* Range input overlay */}
      <input
        type="range"
        min="0"
        max="100"
        value={position}
        onChange={(e) => setPosition(Number(e.target.value))}
        aria-label="Before and after repair comparison slider"
        style={{
          position: 'absolute',
          inset: 0,
          width: '100%',
          height: '100%',
          opacity: 0,
          cursor: 'ew-resize',
          margin: 0,
        }}
      />
      <button
        type="button"
        onClick={async (e) => {
          e.stopPropagation();
          const loadImg = (src) => new Promise((res, rej) => {
            const img = new Image();
            img.crossOrigin = 'anonymous';
            img.onload = () => res(img);
            img.onerror = rej;
            img.src = src;
          });
          try {
            const [bImg, aImg] = await Promise.all([loadImg(beforeUrl), loadImg(afterUrl)]);
            const w = 600;
            const h = 380;
            const canvas = document.createElement('canvas');
            canvas.width = w * 2;
            canvas.height = h;
            const ctx = canvas.getContext('2d');
            ctx.drawImage(bImg, 0, 0, w, h);
            ctx.drawImage(aImg, w, 0, w, h);
            const a = document.createElement('a');
            a.href = canvas.toDataURL('image/png');
            a.download = 'before-after-repair-comparison.png';
            a.click();
          } catch {}
        }}
        style={{ position: 'absolute', bottom: '8px', right: '8px', zIndex: 5, background: 'rgba(11,37,69,0.85)', color: '#fff', border: '1px solid rgba(255,255,255,0.3)', borderRadius: '4px', fontSize: '0.7rem', padding: '3px 8px', cursor: 'pointer' }}
      >
        ⬇ Download Comparison
      </button>
    </div>
  );
}
