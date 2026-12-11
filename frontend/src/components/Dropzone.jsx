import { useRef, useState } from 'react';

/** Click-or-drop image picker. The hidden <input> keeps it keyboard and screen-reader accessible. */
export default function Dropzone({ file, previewUrl, onFile, disabled }) {
  const [over, setOver] = useState(false);
  const input = useRef(null);
  const pick = (f) => f && onFile(f);

  return (
    <label className={`drop${over ? ' drop--over' : ''}${disabled ? ' drop--disabled' : ''}`}
           onDragOver={(e) => { e.preventDefault(); if (!disabled) setOver(true); }}
           onDragLeave={() => setOver(false)}
           onDrop={(e) => { e.preventDefault(); setOver(false); if (!disabled) pick(e.dataTransfer.files?.[0]); }}>
      <input ref={input} type="file" accept="image/jpeg,image/png,image/webp" disabled={disabled}
             onChange={(e) => pick(e.target.files?.[0])} />
      {previewUrl ? (
        <>
          <img src={previewUrl} alt="Selected upload preview" />
          <span className="drop__name">{file.name} · {(file.size / 1024 / 1024).toFixed(1)} MB. {disabled ? '' : 'Click to choose another.'}</span>
        </>
      ) : (
        <span className="drop__empty">
          <strong>Drop a photo of a damaged monument here</strong>
          <span>or click to browse. JPG, PNG or WebP, up to 10 MB.</span>
        </span>
      )}
    </label>
  );
}
