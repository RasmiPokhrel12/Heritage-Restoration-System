import { useEffect, useMemo, useState } from 'react';
import { api, media } from '../api/client.js';
import BeforeAfter from './BeforeAfter.jsx';
import Dropzone from './Dropzone.jsx';
import { pct, prettyLabel } from '../utils.js';

const MAX_MB = 10;
const TYPES = ['image/jpeg', 'image/png', 'image/webp'];

const PROCESS_STEPS = [
  { num: '01', label: 'Upload Image' },
  { num: '02', label: 'AI-Based Damage Restoration' },
  { num: '03', label: 'Image Enhancement' },
  { num: '04', label: 'Restored Image' },
];

const STAGE_LABELS = {
  queued: 'Queued for processing',
  preprocessing: 'Preparing image and normalizing contrast',
  damage_detection: 'Detecting cracks and damaged regions',
  restoration: 'Inpainting damaged regions with LaMa',
  enhancement: 'Sharpening architectural details with ESRGAN',
  recognition: 'Recognizing heritage monument',
  retrieval: 'Retrieving monument history',
  done: 'Restoration complete',
};

function activeProcessStep(file, job) {
  if (!job) return file ? 1 : 0;
  if (job.status === 'done') return 4;
  if (job.stage === 'enhancement') return 2;
  if (['recognition', 'retrieval'].includes(job.stage)) return 3;
  if (['preprocessing', 'damage_detection', 'restoration', 'queued'].includes(job.stage)) return 1;
  return 0;
}

export default function RestorationSection({ onJobUpdate }) {
  const [file, setFile] = useState(null);
  const [share, setShare] = useState(false);
  const [job, setJob] = useState(null);
  const [error, setError] = useState(null);
  const [pollError, setPollError] = useState(null);
  const [view, setView] = useState('slider');

  const previewUrl = useMemo(() => (file ? URL.createObjectURL(file) : null), [file]);
  useEffect(() => () => previewUrl && URL.revokeObjectURL(previewUrl), [previewUrl]);

  const running = Boolean(job && (job.status === 'queued' || job.status === 'processing'));
  const done = job?.status === 'done';

  useEffect(() => {
    onJobUpdate?.(job);
  }, [job, onJobUpdate]);

  // Poll the backend job until processing finishes.
  useEffect(() => {
    if (!running || pollError) return undefined;
    const t = setTimeout(async () => {
      try { setJob(await api.restoration(job.job_id)); }
      catch (e) { setPollError(e.message); }
    }, 900);
    return () => clearTimeout(t);
  }, [job, running, pollError]);

  const choose = (f) => {
    setError(null);
    setPollError(null);
    setJob(null);
    setFile(null);
    if (!TYPES.includes(f.type)) return setError('Choose a JPG, PNG, or WebP image.');
    if (f.size > MAX_MB * 1024 * 1024) return setError(`Image exceeds the ${MAX_MB} MB upload limit.`);
    setFile(f);
  };

  const submit = async () => {
    setError(null);
    setPollError(null);
    if (!file) return setError('Select a damaged heritage photograph before starting restoration.');
    try { setJob(await api.startRestoration(file, share)); }
    catch (e) { setError(e.message); }
  };

  const reset = () => {
    setFile(null);
    setJob(null);
    setError(null);
    setPollError(null);
    setView('slider');
  };

  const currentStep = activeProcessStep(file, job);

  return (
    <section id="restoration" className="section section--ivory">
      <div className="wrap">
        <header className="section-head">
          <p className="eyebrow">AI Heritage Restoration</p>
          <h2>Give History a Second Life.</h2>
          <p className="section-desc">
            Every damaged photograph holds a piece of history. Through artificial intelligence, we aim to restore and preserve the visual stories of Nepal&apos;s architectural heritage.
          </p>
        </header>

        <ol className="process-strip" aria-label="Restoration process">
          {PROCESS_STEPS.map((step, i) => {
            const stateClass =
              job?.status === 'failed' && i === currentStep
                ? 'is-failed'
                : done || i < currentStep
                  ? 'is-done'
                  : i === currentStep && (running || (file && i === 0))
                    ? 'is-active'
                    : '';
            return (
              <li key={step.num} className={`process-step ${stateClass}`}>
                <span className="process-step__num">{step.num}</span>
                <span className="process-step__label">{step.label}</span>
              </li>
            );
          })}
        </ol>

        <div className="workspace">
          <div className="workspace__panel" aria-label="Upload photograph">
            <h3 className="panel-title">Upload Damaged Photograph</h3>
            <Dropzone file={file} previewUrl={previewUrl} onFile={choose} disabled={running} />

            <label className="check">
              <input
                type="checkbox"
                checked={share}
                onChange={(e) => setShare(e.target.checked)}
                disabled={running}
              />
              <span>If identified as a monument, include the restored image in its virtual tour</span>
            </label>

            <div className="row">
              <button
                type="button"
                className="btn btn--primary"
                onClick={submit}
                disabled={!file || running || done}
              >
                {running ? 'Restoring Image…' : 'Restore Image'}
              </button>
              {(file || job) && !running && (
                <button type="button" className="btn btn--ghost" onClick={reset}>
                  Reset
                </button>
              )}
            </div>

            {error && <p className="msg msg--error" role="alert">{error}</p>}
          </div>

          <div className="workspace__panel" aria-label="Restoration output">
            <h3 className="panel-title">Restoration Output</h3>

            {!job && (
              <div className="workspace__empty">
                <p>
                  {file
                    ? 'Photograph selected and ready. Click "Restore Image" to run damage segmentation, LaMa restoration, ESRGAN enhancement, and monument recognition.'
                    : 'Upload a photograph on the left to preview it and begin AI restoration.'}
                </p>
              </div>
            )}

            {job && !done && job.status !== 'failed' && (
              <div className="progress-box" aria-live="polite">
                <div className="progress-box__head">
                  <span className="spinner" aria-hidden="true" />
                  <strong>{STAGE_LABELS[job.stage] || 'Processing restoration job'}</strong>
                </div>
                <div className="progress-bar" role="progressbar" aria-valuenow={job.progress} aria-valuemin={0} aria-valuemax={100}>
                  <span style={{ width: `${Math.max(8, job.progress)}%` }} />
                </div>
                {pollError && (
                  <div className="msg msg--error" role="alert">
                    <p>Could not check job status: {pollError}</p>
                    <button type="button" className="btn btn--ghost btn--sm" onClick={() => setPollError(null)}>
                      Retry status check
                    </button>
                  </div>
                )}
              </div>
            )}

            {job?.status === 'failed' && (
              <div className="msg msg--error" role="alert">
                <strong>Restoration could not complete.</strong>
                <p>{job.error}</p>
              </div>
            )}

            {done && job.is_demo && (
              <p className="msg msg--error" role="alert">
                The backend is running in test-only mode. Real AI model checkpoints are required to display restoration results.
              </p>
            )}

            {done && !job.is_demo && (
              <div className="result">
                <div className="seg" role="tablist" aria-label="Comparison view">
                  <button type="button" role="tab" aria-selected={view === 'slider'} onClick={() => setView('slider')}>
                    Comparison Slider
                  </button>
                  <button type="button" role="tab" aria-selected={view === 'side'} onClick={() => setView('side')}>
                    Original &amp; Restored
                  </button>
                  <button type="button" role="tab" aria-selected={view === 'enhanced'} onClick={() => setView('enhanced')}>
                    Enhanced Image
                  </button>
                  <button type="button" role="tab" aria-selected={view === 'mask'} onClick={() => setView('mask')}>
                    Damage Mask
                  </button>
                </div>

                {view === 'slider' && (
                  <BeforeAfter
                    beforeLabel="Original"
                    afterLabel="Restored"
                    before={<img src={media(job.original_url)} alt="Original uploaded heritage photograph" />}
                    after={<img src={media(job.restored_url)} alt="AI-restored heritage photograph" />}
                  />
                )}

                {view === 'side' && (
                  <div className="compare-pair">
                    <figure className="compare-pair__item">
                      <img src={media(job.original_url)} alt="Original uploaded heritage photograph" />
                      <figcaption>Original Upload</figcaption>
                    </figure>
                    <figure className="compare-pair__item">
                      <img src={media(job.restored_url)} alt="AI-restored heritage photograph" />
                      <figcaption>Restored Result</figcaption>
                    </figure>
                  </div>
                )}

                {view === 'enhanced' && (
                  job.enhanced_url ? (
                    <figure className="maskfig">
                      <img src={media(job.enhanced_url)} alt="ESRGAN-enhanced heritage photograph" />
                      <figcaption>Super-resolution enhanced output.</figcaption>
                    </figure>
                  ) : (
                    <p className="msg msg--error" role="alert">No enhanced output was returned for this job.</p>
                  )
                )}

                {view === 'mask' && (
                  <figure className="maskfig">
                    <img src={media(job.mask_url)} alt="Detected surface damage mask" />
                    <figcaption>Detected damage regions ({pct(job.damage_ratio ?? 0, 1)} of image area).</figcaption>
                  </figure>
                )}

                <div className="row">
                  <a className="btn btn--primary" href={media(job.restored_url)} download="restored-heritage.jpg">
                    Download Restored Image
                  </a>
                  {job.enhanced_url && (
                    <a className="btn btn--ghost" href={media(job.enhanced_url)} download="enhanced-heritage.jpg">
                      Download Enhanced Image
                    </a>
                  )}
                </div>

                {job.recognition && (
                  <div className="recog-summary">
                    <div>
                      <span className="eyebrow">Identified Subject</span>
                      <p className="recog-summary__name">
                        {job.artifact?.name || prettyLabel(job.recognition.label)}
                      </p>
                    </div>
                    <span className="recog-summary__conf">
                      Confidence: {pct(job.recognition.confidence)}
                    </span>
                  </div>
                )}
              </div>
            )}
          </div>
        </div>
      </div>
    </section>
  );
}
