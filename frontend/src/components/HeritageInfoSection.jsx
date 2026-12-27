import { media } from '../api/client.js';
import { pct } from '../utils.js';
import { scrollToSection } from './Navbar.jsx';
import { ErrorBox, Loading } from './State.jsx';

export default function HeritageInfoSection({
  restorationJob,
  resolvedMonument,
  onExploreTour,
}) {
  const hasCompletedJob = Boolean(restorationJob?.status === 'done' && !restorationJob.is_demo);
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

        {!activeArtifact ? (
          <div className="workspace__empty">
            <p>
              {hasCompletedJob
                ? 'No verified monument record was identified for this image.'
                : 'Restore a heritage photograph above to retrieve its monument information from the database.'}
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
