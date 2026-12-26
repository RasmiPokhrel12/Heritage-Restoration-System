import { Component, lazy, Suspense, useEffect, useState } from 'react';
import { api, media } from '../api/client.js';
import { Empty, ErrorBox, Loading } from './State.jsx';

const TourScene = lazy(() => import('./TourScene.jsx'));

class SceneBoundary extends Component {
  state = { failed: false };
  static getDerivedStateFromError() { return { failed: true }; }
  componentDidUpdate(prevProps) {
    if (prevProps.tourId !== this.props.tourId && this.state.failed) {
      this.setState({ failed: false });
    }
  }
  render() {
    return this.state.failed
      ? <div className="state state--error">The 3D gallery could not start. WebGL may be disabled or an exhibit texture failed to load.</div>
      : this.props.children;
  }
}

export default function VirtualTourSection({
  resolvedMonument,
  activeTourId,
  onSelectTour,
}) {
  const [tourDetail, setTourDetail] = useState(null);
  const [tourLoading, setTourLoading] = useState(false);
  const [tourError, setTourError] = useState(null);
  const [exhibitIndex, setExhibitIndex] = useState(null);
  const [viewerOpen, setViewerOpen] = useState(false);

  const activeArtifact = resolvedMonument?.artifact || null;
  const activeSite = resolvedMonument?.site || null;
  const availableTours = resolvedMonument?.tours || [];

  // Reset the 3D tour viewer whenever the resolved monument changes.
  useEffect(() => {
    setTourDetail(null);
    setTourError(null);
    setExhibitIndex(null);
    setViewerOpen(false);
  }, [activeArtifact?.artifact_id, activeSite?.site_id]);

  // When an activeTourId matching the current monument is triggered, open and fetch it.
  useEffect(() => {
    if (!activeTourId || !availableTours.some((t) => t.tour_id === activeTourId)) {
      return undefined;
    }
    let alive = true;
    setViewerOpen(true);
    setTourLoading(true);
    setTourError(null);
    setExhibitIndex(null);
    api.tour(activeTourId).then(
      (data) => {
        if (!alive) return;
        setTourDetail(data);
        setTourLoading(false);
      },
      (err) => {
        if (!alive) return;
        setTourError(err);
        setTourLoading(false);
      },
    );
    return () => { alive = false; };
  }, [activeTourId, availableTours]);

  const n = tourDetail?.exhibits?.length || 0;
  const step = (d) => setExhibitIndex((i) => (n ? ((i ?? (d > 0 ? -1 : 0)) + d + n) % n : null));

  useEffect(() => {
    if (!viewerOpen || !tourDetail) return undefined;
    const onKey = (e) => {
      if (e.target.closest('input,textarea,select')) return;
      if (e.key === 'ArrowRight') step(1);
      if (e.key === 'ArrowLeft') step(-1);
      if (e.key === 'Escape') setExhibitIndex(null);
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  });

  const launchTour = (tourId) => {
    if (!tourId) return;
    onSelectTour?.(tourId);
    setViewerOpen(true);
    const stageEl = document.getElementById('tour-stage-view');
    if (stageEl) stageEl.scrollIntoView({ behavior: 'smooth', block: 'start' });
  };

  const currentExhibit = exhibitIndex != null && tourDetail ? tourDetail.exhibits[exhibitIndex] : null;
  const primaryTour = availableTours[0] || null;

  return (
    <section id="virtual-tour" className="section section--ivory">
      <div className="wrap">
        <header className="section-head">
          <p className="eyebrow">3D Heritage Gallery</p>
          <h2>Experience Nepal&apos;s Heritage.</h2>
          <p className="section-desc">
            Step beyond photographs and explore the architectural beauty of Nepal through an immersive virtual experience.
          </p>
        </header>

        {!activeArtifact && (
          <div className="workspace__empty">
            <p>
              Restore a heritage monument photograph (or confirm a monument in the Heritage Information section above) to load its connected 3D virtual tour.
            </p>
          </div>
        )}

        {activeArtifact && availableTours.length === 0 && (
          <div className="msg msg--error" role="status">
            <strong>Virtual tour for this monument is currently unavailable.</strong>
            <p>
              No published 3D virtual tour is linked to {activeArtifact.name} in the database.
            </p>
          </div>
        )}

        {activeArtifact && primaryTour && (
          <div className="linked-tour-banner">
            {activeSite?.cover_url && (
              <img
                className="linked-tour-banner__img"
                src={media(activeSite.cover_url)}
                alt={activeSite.name}
              />
            )}
            <div className="linked-tour-banner__body">
              <p className="eyebrow">Connected Virtual Tour</p>
              <h3>{primaryTour.title}</h3>
              <p className="muted">
                {activeArtifact.name}
                {activeSite?.location ? ` · ${activeSite.location}` : ''}
              </p>
              <p>{primaryTour.description || activeSite?.description}</p>
              <div className="row">
                {availableTours.map((t) => (
                  <button
                    key={t.tour_id}
                    type="button"
                    className={
                      viewerOpen && activeTourId === t.tour_id
                        ? 'btn btn--gold'
                        : 'btn btn--primary'
                    }
                    onClick={() => launchTour(t.tour_id)}
                  >
                    {availableTours.length > 1
                      ? `Explore Virtual Tour: ${t.title}`
                      : 'Explore Virtual Tour'}
                  </button>
                ))}
              </div>
            </div>
          </div>
        )}

        {viewerOpen && (
          <div id="tour-stage-view" className="tour-viewer-wrap">
            {tourLoading && <Loading label="Loading 3D heritage gallery" />}
            {tourError && (
              <ErrorBox
                error={tourError}
                onRetry={() => activeTourId && launchTour(activeTourId)}
              />
            )}

            {!tourLoading && !tourError && tourDetail && (
              tourDetail.exhibits.length === 0 ? (
                <Empty>Virtual tour for this monument is currently unavailable (no exhibits configured).</Empty>
              ) : (
                <div className="tour">
                  <div className="tour__stage">
                    <SceneBoundary tourId={tourDetail.tour_id}>
                      <Suspense fallback={<Loading label="Initializing 3D gallery" />}>
                        <TourScene
                          exhibits={tourDetail.exhibits}
                          index={exhibitIndex}
                          onSelect={setExhibitIndex}
                        />
                      </Suspense>
                    </SceneBoundary>
                    <p className="tour__hint">
                      Drag to look around · Scroll to zoom · Click a framed exhibit to inspect
                    </p>
                  </div>

                  <aside className="tour__panel" aria-label="Exhibit information">
                    <p className="eyebrow">Active Virtual Tour</p>
                    <h3 className="tour__panel-title">{tourDetail.title}</h3>

                    {currentExhibit ? (
                      <div className="tour__excerpt">
                        <h4>{currentExhibit.title}</h4>
                        <p>{currentExhibit.description || 'No description recorded for this exhibit.'}</p>
                        {currentExhibit.source === 'restoration' && (
                          <p className="muted">Restored image contributed from visitor restoration.</p>
                        )}
                      </div>
                    ) : (
                      <div className="tour__excerpt">
                        <h4>{tourDetail.site_name}</h4>
                        <p>{tourDetail.description}</p>
                      </div>
                    )}

                    <div className="row">
                      <button type="button" className="btn btn--ghost btn--sm" onClick={() => step(-1)}>
                        Previous
                      </button>
                      <button type="button" className="btn btn--primary btn--sm" onClick={() => step(1)}>
                        Next Exhibit
                      </button>
                      {currentExhibit && (
                        <button type="button" className="btn btn--ghost btn--sm" onClick={() => setExhibitIndex(null)}>
                          Overview
                        </button>
                      )}
                    </div>

                    <h4 className="tour__list-head">Exhibits ({tourDetail.exhibits.length})</h4>
                    <ul className="exlist">
                      {tourDetail.exhibits.map((ex, i) => (
                        <li key={`${ex.image_url}-${i}`}>
                          <button
                            type="button"
                            className={i === exhibitIndex ? 'is-active' : ''}
                            onClick={() => setExhibitIndex(i)}
                          >
                            {ex.title}
                          </button>
                        </li>
                      ))}
                    </ul>
                  </aside>
                </div>
              )
            )}
          </div>
        )}
      </div>
    </section>
  );
}
