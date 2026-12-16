import { useEffect, useMemo, useState } from 'react';
import { Link } from 'react-router-dom';
import { api, media } from '../api/client.js';
import BeforeAfter from '../components/BeforeAfter.jsx';
import Dropzone from '../components/Dropzone.jsx';
import PipelineProgress from '../components/PipelineProgress.jsx';
import ArtifactCard from '../components/ArtifactCard.jsx';
import { useTitle } from '../hooks/useAsync.js';
import { pct, prettyLabel } from '../utils.js';

const MAX_MB = 10;
const TYPES = ['image/jpeg', 'image/png', 'image/webp'];

export default function Restore() {
  useTitle('Restore an image');
  const [file, setFile] = useState(null);
  const [share, setShare] = useState(false);
  const [job, setJob] = useState(null);
  const [error, setError] = useState(null);
  const [pollError, setPollError] = useState(null);
  const [view, setView] = useState('compare');

  const previewUrl = useMemo(() => (file ? URL.createObjectURL(file) : null), [file]);
  useEffect(() => () => previewUrl && URL.revokeObjectURL(previewUrl), [previewUrl]);

  const running = job && (job.status === 'queued' || job.status === 'processing');

  // Poll the job until it finishes.
  useEffect(() => {
    if (!running || pollError) return undefined;
    const t = setTimeout(async () => {
      try { setJob(await api.restoration(job.job_id)); }
      catch (e) { setPollError(e.message); }
    }, 900);
    return () => clearTimeout(t);
  }, [job, running, pollError]);

  const choose = (f) => {
    setError(null); setPollError(null); setJob(null); setFile(null);
    if (!TYPES.includes(f.type)) return setError('Choose a JPG, PNG or WebP image.');
    if (f.size > MAX_MB * 1024 * 1024) return setError(`That image is larger than ${MAX_MB} MB.`);
    setFile(f);
  };

  const submit = async () => {
    setError(null); setPollError(null);
    if (!file) return setError('Choose an image before starting restoration.');
    try { setJob(await api.startRestoration(file, share)); }
    catch (e) { setError(e.message); }
  };

  const reset = () => { setFile(null); setJob(null); setError(null); setPollError(null); setView('compare'); };
  const done = job?.status === 'done';

  return (
    <div className="wrap page">
      <h1>Restore an image</h1>
      <p className="lead lead--dark">Upload one photo. The result appears here with the monument's name and history.</p>

      <div className="restore">
        <section className="panel" aria-label="Upload">
          <Dropzone file={file} previewUrl={previewUrl} onFile={choose} disabled={!!running} />
          <label className="check">
            <input type="checkbox" checked={share} onChange={(e) => setShare(e.target.checked)} disabled={!!running} />
            <span>If identified as a monument, share the restored image with its published tour</span>
          </label>
          <div className="row">
            <button className="btn btn--primary" onClick={submit} disabled={!file || !!running || done}>
              {running ? 'Restoring…' : 'Restore image'}
            </button>
            {(file || job) && !running && <button className="btn btn--ghost" onClick={reset}>Start over</button>}
          </div>
          {error && <p className="msg msg--error" role="alert">{error}</p>}
        </section>

        <section className="panel" aria-label="Result">
          {!job && <p className="muted">Your restored image will appear here.</p>}
          {job && !done && job.status !== 'failed' && (
            <>
              <h2 className="h3">Working on it</h2>
              <PipelineProgress job={job} />
              {pollError && (
                <p className="msg msg--error" role="alert">
                  Could not check this job: {pollError}
                  <button className="btn btn--ghost" onClick={() => setPollError(null)}>Retry status check</button>
                </p>
              )}
            </>
          )}
          {job?.status === 'failed' && (
            <div className="msg msg--error" role="alert">
              <strong>Restoration failed.</strong> {job.error}
              <p>Try a different image, or ask the AI team to check the model logs.</p>
            </div>
          )}
          {done && job.is_demo && (
            <p className="msg msg--error" role="alert">
              The backend is configured with test-only AI providers. Results are withheld; configure the real models before processing uploads.
            </p>
          )}
          {done && !job.is_demo && (
            <div className="result">
              <div className="seg" role="tablist" aria-label="Result view">
                <button role="tab" aria-selected={view === 'compare'} onClick={() => setView('compare')}>Original and restored</button>
                <button role="tab" aria-selected={view === 'enhanced'} onClick={() => setView('enhanced')}>Enhanced image</button>
                <button role="tab" aria-selected={view === 'mask'} onClick={() => setView('mask')}>Detected damage</button>
              </div>
              {view === 'compare' ? (
                <BeforeAfter beforeLabel="Original" afterLabel="Restored"
                  before={<img src={media(job.original_url)} alt="Original upload" />}
                  after={<img src={media(job.restored_url)} alt="Restored result" />} />
              ) : view === 'enhanced' ? (
                job.enhanced_url ? (
                  <figure className="maskfig">
                    <img src={media(job.enhanced_url)} alt="ESRGAN-enhanced restored image" />
                    <figcaption>Enhanced result produced by the backend processing pipeline.</figcaption>
                  </figure>
                ) : <p className="msg msg--error" role="alert">The backend did not return an enhanced image for this job.</p>
              ) : (
                <figure className="maskfig">
                  <img src={media(job.mask_url)} alt="Detected damage shown in white" />
                  <figcaption>White areas were marked as damaged ({pct(job.damage_ratio ?? 0, 1)} of the image).</figcaption>
                </figure>
              )}
              <a className="btn btn--ghost" href={media(job.restored_url)} download="restored-heritage.jpg">Download restored image</a>
              {job.enhanced_url && <a className="btn btn--ghost" href={media(job.enhanced_url)} download="enhanced-heritage.jpg">Download enhanced image</a>}

              {job.recognition && (
                <div className="recog">
                  <h2 className="h3">What the system sees</h2>
                  <p className="recog__name">{job.artifact?.name || prettyLabel(job.recognition.label)}</p>
                  <div className="bar" role="img" aria-label={`Confidence ${pct(job.recognition.confidence)}`}>
                    <span style={{ width: pct(job.recognition.confidence) }} />
                  </div>
                  <p className="muted">Confidence {pct(job.recognition.confidence)}.
                    {job.recognition.confidence < 0.5 && ' This is low, so treat the match as a suggestion.'}</p>
                  {job.recognition.top_k.length > 1 && (
                    <p className="muted">Other possibilities: {job.recognition.top_k.slice(1).map(([l, p]) => `${prettyLabel(l)} (${pct(p)})`).join(', ')}.</p>
                  )}
                </div>
              )}
              {job.artifact ? (
                <>
                  <ArtifactCard artifact={job.artifact} />
                  {share && !job.share_to_tour && (
                    <p className="msg msg--note">This image was not shared because no published monument tour is available.</p>
                  )}
                  <div className="row">
                    {job.site && <Link className="btn btn--ghost" to={`/explore/${job.site.site_id}`}>About {job.site.name}</Link>}
                    {(job.tours || []).map((tour) => (
                      <Link key={tour.tour_id} className="btn btn--primary" to={`/tours/${tour.tour_id}`}>Visit {tour.title}</Link>
                    ))}
                  </div>
                </>
              ) : job.recognition && (
                <p className="msg msg--note">No history record exists for this monument yet. An administrator can add one.</p>
              )}
            </div>
          )}
        </section>
      </div>
    </div>
  );
}
