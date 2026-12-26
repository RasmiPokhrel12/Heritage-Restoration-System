import { useEffect, useState } from 'react';
import { api, media } from '../api/client.js';
import { useAsync } from '../hooks/useAsync.js';
import { pct, prettyLabel } from '../utils.js';
import { scrollToSection } from './Navbar.jsx';
import { ErrorBox, Loading } from './State.jsx';

export default function HeritageInfoSection({
  restorationJob,
  resolvedMonument,
  onSelectManualMonument,
  onClearManualMonument,
  onExploreTour,
}) {
  const artifactsState = useAsync(() => api.artifacts(), []);
  const [selectedArtifactId, setSelectedArtifactId] = useState('');
  const [lookupBusy, setLookupBusy] = useState(false);
  const [lookupError, setLookupError] = useState(null);

  const hasCompletedJob = Boolean(restorationJob?.status === 'done' && !restorationJob.is_demo);
  const isUncertain = Boolean(
    hasCompletedJob &&
      (!restorationJob.artifact || (restorationJob.recognition?.confidence ?? 0) < 0.5),
  );

  // Sync dropdown value when resolvedMonument changes
  useEffect(() => {
    if (resolvedMonument?.artifact?.artifact_id) {
      setSelectedArtifactId(String(resolvedMonument.artifact.artifact_id));
    } else {
      setSelectedArtifactId('');
    }
  }, [resolvedMonument?.artifact?.artifact_id]);

  const applyManualSelection = async (artifactIdStr) => {
    setSelectedArtifactId(artifactIdStr);
    setLookupError(null);
    if (!artifactIdStr) {
      onClearManualMonument?.();
      return;
    }
    const artifact = (artifactsState.data || []).find(
      (a) => String(a.artifact_id) === artifactIdStr,
    );
    if (!artifact) return;

    setLookupBusy(true);
    try {
      let site = null;
      let tours = [];
      if (artifact.site_id) {
        const siteDetail = await api.site(artifact.site_id);
        site = siteDetail;
        tours = artifact.category === 'Monument' ? (siteDetail.tours || []) : [];
      }
      onSelectManualMonument?.({ artifact, site, tours });
    } catch (err) {
      setLookupError(err.message || 'Could not load monument details from the backend.');
    } finally {
      setLookupBusy(false);
    }
  };

  const activeArtifact = resolvedMonument?.artifact || null;
  const activeSite = resolvedMonument?.site || null;
  const activeTours = resolvedMonument?.tours || [];

  const previewImage =
    (hasCompletedJob && media(restorationJob.enhanced_url || restorationJob.restored_url)) ||
    (activeSite?.cover_url ? media(activeSite.cover_url) : null);

  return (
    <section id="heritage-info" className="section section--sandstone">
      <div className="wrap">
        <header className="section-head">
          <p className="eyebrow">Heritage Information</p>
          <h2>Discover the Story Behind the Heritage.</h2>
          <p className="section-desc">
            Behind every monument lies a story of history, art, architecture, and cultural identity.
          </p>
        </header>

        {hasCompletedJob && isUncertain && (
          <div className="story-notice" role="status">
            <strong>
              {restorationJob.artifact
                ? `Monument identification is uncertain (${pct(restorationJob.recognition?.confidence ?? 0)} confidence).`
                : 'No matching monument record was automatically identified for this image.'}
            </strong>{' '}
            {restorationJob.recognition?.top_k?.length > 0 && (
              <span>
                Model candidates:{' '}
                {restorationJob.recognition.top_k
                  .map(([lbl, p]) => `${prettyLabel(lbl)} (${pct(p)})`)
                  .join(', ')}
                .{' '}
              </span>
            )}
            Please confirm or select the correct monument from the database below.
          </div>
        )}

        <div className="heritage-controls">
          <div className="heritage-controls__field">
            <label htmlFor="monument-select">
              {hasCompletedJob ? 'Confirm or Correct Monument' : 'Select Monument Record from Database'}
            </label>
            <div className="heritage-controls__row">
              <select
                id="monument-select"
                value={selectedArtifactId}
                onChange={(e) => applyManualSelection(e.target.value)}
                disabled={artifactsState.loading || lookupBusy}
              >
                <option value="">
                  {artifactsState.loading
                    ? 'Loading heritage records…'
                    : '— Select a monument or artifact —'}
                </option>
                {(artifactsState.data || []).map((a) => (
                  <option key={a.artifact_id} value={String(a.artifact_id)}>
                    {a.name} ({a.category}{a.location ? ` · ${a.location}` : ''})
                  </option>
                ))}
              </select>
              {resolvedMonument?.source === 'manual' && (
                <button
                  type="button"
                  className="btn btn--ghost btn--sm"
                  onClick={() => applyManualSelection('')}
                >
                  Clear Manual Selection
                </button>
              )}
            </div>
          </div>
          {artifactsState.error && (
            <ErrorBox error={artifactsState.error} onRetry={artifactsState.reload} />
          )}
          {lookupBusy && <Loading label="Loading monument record" />}
          {lookupError && <p className="msg msg--error" role="alert">{lookupError}</p>}
        </div>

        {!activeArtifact ? (
          <div className="workspace__empty">
            <p>
              {hasCompletedJob
                ? 'Select a monument above to view its verified historical background and linked virtual tour.'
                : 'Restore a heritage photograph above to retrieve its monument information from the database, or choose a monument manually.'}
            </p>
          </div>
        ) : (
          <article className="story-editorial" aria-label={activeArtifact.name}>
            {previewImage && (
              <figure className="story-editorial__media">
                <img src={previewImage} alt={activeArtifact.name} />
                <figcaption>
                  {activeArtifact.location || activeSite?.location || 'Nepal'}
                  {resolvedMonument.source === 'auto' && restorationJob?.recognition
                    ? ` · Recognized (${pct(restorationJob.recognition.confidence)})`
                    : ' · Manually confirmed record'}
                </figcaption>
              </figure>
            )}

            <div className="story-editorial__body">
              <p className="eyebrow">
                {activeArtifact.category}
                {activeSite?.name ? ` · ${activeSite.name}` : ''}
              </p>
              <h3>{activeArtifact.name}</h3>

              <dl className="story-meta">
                <div>
                  <dt>Location</dt>
                  <dd>{activeArtifact.location || activeSite?.location || 'Not specified'}</dd>
                </div>
                <div>
                  <dt>Historical Period</dt>
                  <dd>{activeArtifact.historical_period || activeSite?.period || 'Not specified'}</dd>
                </div>
                <div>
                  <dt>Architectural Style</dt>
                  <dd>{activeArtifact.architectural_style || 'Not specified'}</dd>
                </div>
              </dl>

              {activeArtifact.historical_background && (
                <div className="story-block">
                  <h4>Historical Background</h4>
                  <p>{activeArtifact.historical_background}</p>
                </div>
              )}

              {activeArtifact.cultural_significance && (
                <div className="story-block">
                  <h4>Cultural Significance</h4>
                  <p>{activeArtifact.cultural_significance}</p>
                </div>
              )}

              <div className="row">
                {activeTours.length > 0 ? (
                  <button
                    type="button"
                    className="btn btn--primary"
                    onClick={() => {
                      onExploreTour?.(activeTours[0].tour_id);
                      scrollToSection('virtual-tour');
                    }}
                  >
                    Explore Virtual Tour
                  </button>
                ) : (
                  <p className="msg msg--error" role="status">
                    Virtual tour for this monument is currently unavailable.
                  </p>
                )}
              </div>
            </div>
          </article>
        )}
      </div>
    </section>
  );
}
