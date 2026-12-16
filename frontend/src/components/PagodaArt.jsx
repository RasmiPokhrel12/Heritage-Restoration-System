import { useId } from 'react';

/** Hand-drawn pagoda used in the hero. `damaged` adds missing chunks, cracks and staining. */
export default function PagodaArt({ damaged = false, preserveAspectRatio }) {
  const id = useId().replace(/:/g, '');
  const roofs = [{ y: 290, w: 230 }, { y: 225, w: 190 }, { y: 160, w: 150 }, { y: 100, w: 110 }];
  const sky = `url(#sky${id})`;
  return (
    <svg viewBox="0 0 600 420" preserveAspectRatio={preserveAspectRatio} role="img" aria-label={damaged ? 'Damaged pagoda illustration' : 'Restored pagoda illustration'}
         style={damaged ? { filter: 'saturate(.55) contrast(.95)' } : undefined}>
      <defs>
        <linearGradient id={`sky${id}`} gradientUnits="userSpaceOnUse" x1="0" y1="0" x2="0" y2="420">
          <stop offset="0" stopColor="#40504f" /><stop offset="1" stopColor="#c9bd96" />
        </linearGradient>
      </defs>
      <rect width="600" height="420" fill={sky} />
      <rect y="384" width="600" height="36" fill="#56604a" />
      {/* plinth */}
      <rect x="70" y="372" width="460" height="14" fill="#6a6256" />
      <rect x="100" y="354" width="400" height="18" fill="#7b7264" />
      {roofs.map((r, i) => (
        <g key={i}>
          <rect x={300 - r.w * 0.62} y={r.y + 46} width={r.w * 1.24} height="19" fill="#ddd6c6" />
          {[-0.4, 0, 0.4].map((k) => <rect key={k} x={300 + r.w * k * 1.1 - 4} y={r.y + 46} width="8" height="19" fill="#8c3d27" />)}
          <path d={`M${300 - r.w} ${r.y + 46} Q${300 - r.w + 12} ${r.y + 38} ${300 - r.w * 0.72} ${r.y} L${300 + r.w * 0.72} ${r.y} Q${300 + r.w - 12} ${r.y + 38} ${300 + r.w} ${r.y + 46} Z`} fill="#2d3430" />
          <path d={`M${300 - r.w * 0.9} ${r.y + 40} L${300 + r.w * 0.9} ${r.y + 40}`} stroke="#e3a21a" strokeWidth="3" />
        </g>
      ))}
      <rect x="276" y="318" width="48" height="36" fill="#2a1f19" />
      <rect x="296" y="52" width="8" height="50" fill="#b98a14" />
      <polygon points="300,28 286,56 314,56" fill="#e3a21a" />
      {damaged && (
        <g>
          <polygon points="388,218 436,218 458,262 420,270 398,246" fill={sky} />
          <polygon points="146,198 206,198 194,158 166,172" fill={sky} />
          <polygon points="118,318 150,326 140,340 112,334" fill={sky} />
          <rect x="332" y="340" width="52" height="14" fill="#6a6256" />
          <g stroke="#161b19" strokeWidth="2.4" fill="none" strokeLinecap="round" strokeLinejoin="round">
            <path d="M226 356 l10 -14 l-6 -10 l15 -12 l-4 -9" />
            <path d="M372 286 l-8 14 l9 8 l-6 12" />
            <path d="M262 222 l9 12 l-7 9 l12 10" />
            <path d="M470 372 l-14 -10 l8 -9 l-10 -9" />
          </g>
          <rect x="60" y="300" width="90" height="70" fill="#3b2f1c" opacity=".16" />
          <rect x="430" y="330" width="100" height="44" fill="#1b1f1d" opacity=".14" />
        </g>
      )}
    </svg>
  );
}
