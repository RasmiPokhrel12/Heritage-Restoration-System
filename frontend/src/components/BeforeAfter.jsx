import { useRef, useState } from 'react';

const clamp = (v, lo, hi) => Math.min(hi, Math.max(lo, v));

/** Draggable (and keyboard-operable) before/after comparison. `before` and `after` are any React nodes. */
export default function BeforeAfter({ before, after, beforeLabel = 'Damaged', afterLabel = 'Restored', initial = 50 }) {
  const [pos, setPos] = useState(initial);
  const box = useRef(null);
  const dragging = useRef(false);

  const move = (clientX) => {
    const r = box.current.getBoundingClientRect();
    setPos(clamp(((clientX - r.left) / r.width) * 100, 0, 100));
  };
  const onKey = (e) => {
    if (e.key === 'ArrowLeft') setPos((p) => clamp(p - 4, 0, 100));
    if (e.key === 'ArrowRight') setPos((p) => clamp(p + 4, 0, 100));
    if (e.key === 'Home') setPos(0);
    if (e.key === 'End') setPos(100);
  };

  return (
    <div className="ba" ref={box}
         onPointerDown={(e) => { dragging.current = true; e.currentTarget.setPointerCapture(e.pointerId); move(e.clientX); }}
         onPointerMove={(e) => dragging.current && move(e.clientX)}
         onPointerUp={() => { dragging.current = false; }}>
      <div className="ba__after">{after}</div>
      <div className="ba__before" style={{ clipPath: `inset(0 ${100 - pos}% 0 0)` }}>{before}</div>
      <span className="ba__tag ba__tag--left">{beforeLabel}</span>
      <span className="ba__tag ba__tag--right">{afterLabel}</span>
      <div className="ba__handle" style={{ left: `${pos}%` }} tabIndex={0} role="slider" onKeyDown={onKey}
           aria-label={`Compare ${beforeLabel.toLowerCase()} and ${afterLabel.toLowerCase()}`}
           aria-valuemin={0} aria-valuemax={100} aria-valuenow={Math.round(pos)}>
        <span className="ba__grip" aria-hidden="true" />
      </div>
    </div>
  );
}
